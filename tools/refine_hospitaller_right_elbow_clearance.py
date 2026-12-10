"""Tuck the raised right elbow without moving the sword or its hand contact."""

import json
import math
import os

import bpy
from mathutils import Quaternion, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = "hospitaller-left-palm-attack-v7"
PREFIX = os.environ.get("LEFT_ATTACK_PREFIX", "hospitaller-left-palm-attack-v8")
ANGLE = float(os.environ.get("RIGHT_ELBOW_TUCK", "6"))
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, SOURCE + ".blend"))
scene, rig = bpy.context.scene, bpy.data.objects["Templar"]
parts = ("RightArm", "RightForeArm", "RightHand")
bones = [rig.pose.bones["mixamorig:" + part] for part in parts]


def ease(t):
    t = max(0, min(1, t))
    return t * t * (3 - 2 * t)


def set_world_rotation(bone, rotation):
    parent = (rig.matrix_world @ bone.parent.matrix).to_quaternion()
    rest = (bone.parent.bone.matrix_local.inverted() @ bone.bone.matrix_local).to_quaternion()
    local = (parent @ rest).inverted() @ rotation
    if local.dot(bone.rotation_quaternion) < 0:
        local.negate()
    bone.rotation_quaternion = local
    bpy.context.view_layer.update()
    bone.keyframe_insert(data_path="rotation_quaternion", frame=scene.frame_current_final)


# Capture the entire source first so inserted keys cannot influence later samples.
samples = []
for sample in range(4, 96 * 4 + 1):
    frame = sample / 4
    scene.frame_set(int(frame), subframe=frame % 1)
    arm, fore, hand = bones
    samples.append((frame, [rig.matrix_world @ point for point in
                           (arm.head, arm.tail, hand.head, hand.tail,
                            rig.pose.bones["mixamorig:LeftArm"].head)],
                    [(rig.matrix_world @ bone.matrix).to_quaternion() for bone in bones]))

report = []
for frame, points, rotations in samples:
    scene.frame_set(int(frame), subframe=frame % 1)
    shoulder, elbow, wrist, palm, other_shoulder = points
    # The wrist has no spare travel at 45-46.5; leave that interval alone.
    weight = (ease((frame - 28) / 12) * (1 - ease((frame - 40) / 4))
              + ease((frame - 47) / 3) * (1 - ease((frame - 54) / 6)))
    axis = (wrist - shoulder).normalized()
    inward = (other_shoulder - shoulder).normalized()
    target = inward - Vector((0, 0, .35))
    tangent = axis.cross(elbow - shoulder)
    sign = 1 if tangent.dot(target) > 0 else -1
    angle = math.radians(ANGLE) * weight * sign
    hand_y = (palm - wrist).normalized()

    def bend(a):
        candidate = shoulder + Quaternion(axis, a) @ (elbow - shoulder)
        return math.degrees((wrist - candidate).angle(hand_y))

    # A pole adjustment cannot be allowed to compensate by bending the wrist.
    limit = max(35.0001, bend(0) + .0001)
    if bend(angle) > limit:
        low, high = 0.0, 1.0
        for _ in range(25):
            mid = (low + high) / 2
            if bend(angle * mid) <= limit:
                low = mid
            else:
                high = mid
        angle *= low
    turn = Quaternion(axis, angle)
    for bone, rotation in zip(bones, (turn @ rotations[0], turn @ rotations[1], rotations[2])):
        set_world_rotation(bone, rotation)
    new_elbow = rig.matrix_world @ bones[0].tail
    report.append({"frame": frame, "pole_degrees": math.degrees(angle),
                   "inward_change": (new_elbow - elbow).dot(inward),
                   "elbow_shift": (new_elbow - elbow).length})

for layer in rig.animation_data.action.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for curve in bag.fcurves:
                for key in curve.keyframe_points:
                    key.interpolation = "LINEAR"
scene["right_elbow_tuck_source"] = SOURCE
scene["right_elbow_tuck_degrees"] = ANGLE
scene.frame_set(47)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, PREFIX + ".blend"))
with open(os.path.join(OUT, PREFIX + "-elbow-tuck.json"), "w") as handle:
    json.dump(report, handle, indent=2)
print("ELBOW_TUCK", max(row["elbow_shift"] for row in report),
      max(row["inward_change"] for row in report))
