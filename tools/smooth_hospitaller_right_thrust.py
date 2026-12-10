"""Filter right grip/pole motion, then refit exact rigid arm lengths."""

import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hospitaller_torso_proxy import TorsoProxy
from hospitaller_helmet_proxy import HelmetProxy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = os.environ.get("SMOOTH_SOURCE", "hospitaller-right-lowered-elbow-v19")
PREFIX = os.environ.get("HOLD_PREFIX", "hospitaller-right-smooth-elbow-v20")
SIGMA = float(os.environ.get("RIGHT_SMOOTH_SIGMA", "4"))


def ease(t):
    t = max(0, min(1, t))
    return t ** 3 * (10 - 15 * t + 6 * t * t)


def bones(rig):
    return [rig.pose.bones["mixamorig:Right" + p] for p in ("Arm", "ForeArm", "Hand")]


bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-following-gaze-guard-trial.blend"))
bpy.context.scene.frame_set(12)
rig = bpy.data.objects["Templar"]
arm, fore, hand = bones(rig)
upper, lower = (rig.matrix_world.to_3x3() @ (b.tail - b.head) for b in (arm, fore))
l1, l2 = upper.length, lower.length
upper.normalize()
lower.normalize()
hinge = upper.cross(lower).normalized()
calibration = Matrix((hinge, upper, hinge.cross(upper))) @ (rig.matrix_world @ arm.matrix).to_3x3()
hand_q = (rig.matrix_world @ hand.matrix).to_quaternion()
fore_hand = hand_q.inverted() @ (rig.matrix_world @ fore.matrix).to_quaternion()
palm_offset = hand_q.inverted() @ (rig.matrix_world @ (hand.head - hand.tail))
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, SOURCE + ".blend"))
scene, rig = bpy.context.scene, bpy.data.objects["Templar"]
torso, helmet = TorsoProxy(bpy.data.objects["Body"]), HelmetProxy(bpy.data.objects["Helmet"])
data = {}
for tick in range(48, 385):
    frame = tick / 4
    scene.frame_set(int(frame), subframe=frame % 1)
    arm, fore, hand = bones(rig)
    weapon_q = bpy.data.objects["Thrust sword and fixed handle contacts"].matrix_world.to_quaternion()
    hips_q = (rig.matrix_world @ rig.pose.bones["mixamorig:Hips"].matrix).to_quaternion()
    grip, blade = bpy.data.objects["SwordGrip_low"], bpy.data.objects["SwordBlade_low"]
    center = sum((grip.matrix_world @ v.co for v in grip.data.vertices), Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ v.co for v in blade.data.vertices), key=lambda p: (p - center).length)
    axis = (tip - center).normalized()
    contact = rig.matrix_world @ hand.tail
    shoulder = rig.matrix_world @ arm.head
    data[frame] = dict(weapon_q=weapon_q, hips_q=hips_q, center=center, axis=axis,
        hand=weapon_q.inverted() @ (rig.matrix_world @ hand.matrix).to_quaternion(),
        contact=weapon_q.inverted() @ (contact - center),
        pole=hips_q.inverted() @ (rig.matrix_world @ arm.tail - shoulder),
        rotations=[(rig.matrix_world @ b.matrix).to_quaternion() for b in (arm, fore, hand)])


def filtered(frame):
    current = data[frame]
    q, contact, pole, total = np.zeros(4), Vector(), Vector(), 0.0
    for delta in range(-12, 13):
        neighbor = max(12, min(96, frame + delta / 4))
        row = data[neighbor]
        rotation = row["hand"].copy()
        if rotation.dot(current["hand"]) < 0:
            rotation.negate()
        weight = math.exp(-.5 * (delta / SIGMA) ** 2)
        q += np.asarray(tuple(rotation)) * weight
        contact += row["contact"] * weight
        pole += row["pole"] * weight
        total += weight
    return Quaternion(tuple(q / np.linalg.norm(q))), contact / total, pole / total


last_q, report, finish = {}, [], None


def rotate(bone, q, frame):
    parent = (rig.matrix_world @ bone.parent.matrix).to_quaternion()
    rest = (bone.parent.bone.matrix_local.inverted() @ bone.bone.matrix_local).to_quaternion()
    local = (parent @ rest).inverted() @ q
    if bone.name in last_q and local.dot(last_q[bone.name]) < 0:
        local.negate()
    bone.rotation_mode = "QUATERNION"
    bone.rotation_quaternion = local
    last_q[bone.name] = local.copy()
    bpy.context.view_layer.update()
    bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)


for tick in range(48, 385):
    frame = tick / 4
    scene.frame_set(int(frame), subframe=frame % 1)
    arm, fore, hand = bones(rig)
    row = data[frame]
    shoulder = rig.matrix_world @ arm.head
    weight = ease((frame - 12) / 2)
    if frame <= 38:
        weight *= 1 - ease((frame - 32) / 2)
    else:
        weight *= ease((frame - 38) / 2)
    if frame > 56:
        rotations = finish
    elif weight < .000001:
        rotations = row["rotations"]
    else:
        local_q, local_contact, pole = filtered(frame)
        q = row["weapon_q"] @ row["hand"].slerp(local_q, weight)
        source_contact = row["weapon_q"] @ row["contact"]
        offset = row["weapon_q"] @ row["contact"].lerp(local_contact, weight)
        along = source_contact.dot(row["axis"])
        radial = offset - row["axis"] * offset.dot(row["axis"])
        original_radius = (source_contact - row["axis"] * along).length
        contact = row["center"] + row["axis"] * along + radial.normalized() * original_radius
        wrist = contact + q @ palm_offset
        delta = wrist - shoulder
        distance = delta.length
        if not abs(l1 - l2) < distance < l1 + l2:
            raise RuntimeError(f"Filtered grip is unreachable at {frame}")
        direction = delta.normalized()
        along_arm = (l1 * l1 - l2 * l2 + distance * distance) / (2 * distance)
        circle = shoulder + direction * along_arm
        radius = math.sqrt(max(0, l1 * l1 - along_arm * along_arm))
        hand_y = q @ Vector((0, 1, 0))
        radial = -hand_y + direction * hand_y.dot(direction)
        cosine = (l2 * math.cos(math.radians(45)) - (distance - along_arm) * hand_y.dot(direction)) / (radius * radial.length)
        if cosine > 1.00001:
            raise RuntimeError(f"Filtered wrist lacks a 45-degree solution at {frame}")
        radial.normalize()
        limit = math.acos(max(-1, min(1, cosine)))
        guide = shoulder + row["hips_q"] @ row["pole"].lerp(pole, weight)
        desired = guide - circle
        desired -= direction * desired.dot(direction)
        theta = math.atan2(direction.dot(radial.cross(desired)), radial.dot(desired))
        theta = max(-limit, min(limit, theta))
        elbow = circle + Quaternion(direction, theta) @ radial * radius
        upper, lower = (elbow - shoulder).normalized(), (wrist - elbow).normalized()
        hinge = upper.cross(lower).normalized()
        upper_q = (Matrix((hinge, upper, hinge.cross(upper))).transposed() @ calibration).to_quaternion()
        fore_q = q @ fore_hand
        fore_q = (fore_q @ Vector((0, 1, 0))).rotation_difference(lower) @ fore_q
        rotations = (upper_q, fore_q, q)
        torso.update()
        helmet.update()
        report.append(dict(frame=frame, torso=torso.arm_clearance(shoulder, elbow, wrist),
            helmet=helmet.limb_clearance(shoulder, elbow, wrist, contact),
            height=elbow.z - shoulder.z, wrist_bend=math.degrees(lower.angle(hand_y))))
    for bone, q in zip((arm, fore, hand), rotations):
        rotate(bone, q, frame)
    target = bpy.data.objects["Right sword grip target"]
    target.location = target.parent.matrix_world.inverted() @ (rig.matrix_world @ hand.tail)
    target.keyframe_insert(data_path="location", frame=frame)
    if frame == 56:
        finish = rotations
for obj in (rig, bpy.data.objects["Right sword grip target"]):
    for layer in obj.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation = "LINEAR"
scene["right_smooth_source"] = SOURCE
scene["right_smooth_sigma"] = SIGMA
scene["shared_hold_source"] = SOURCE
scene.frame_set(56)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, PREFIX + ".blend"))
with open(os.path.join(OUT, PREFIX + "-smooth-fit.json"), "w", encoding="utf-8") as handle:
    json.dump(report, handle, indent=2)
print("RIGHT_SMOOTH_SAVED", PREFIX)
