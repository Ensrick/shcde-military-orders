"""Replace the left-diagonal open-blade support with a closed lower-hilt grip."""

import json
import math
import os
import sys
from functools import lru_cache

import bpy
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hospitaller_torso_proxy import TorsoProxy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
PREFIX = os.environ.get("LEFT_ATTACK_PREFIX", "hospitaller-left-pommel-grip-v9")
SIDE = os.environ.get("ELBOW_SIDE", "Left")
TUCK = os.environ.get("ELBOW_TUCK", "0") == "1"
SOURCE = os.environ.get("ELBOW_SOURCE", "hospitaller-left-palm-attack-v8")
FLOW = float(os.environ.get("ELBOW_FLOW", "4000")) if TUCK else 4000
GUIDE = float(os.environ.get("ELBOW_GUIDE", "1500"))
if SIDE not in ("Right", "Left"):
    raise ValueError("ELBOW_SIDE must be Right or Left")
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-following-gaze-guard-trial.blend"))
bpy.context.scene.frame_set(12)
rig = bpy.data.objects["Templar"]
arm, fore, hand = [rig.pose.bones["mixamorig:" + SIDE + p] for p in ("Arm", "ForeArm", "Hand")]
ready_q = {p: (rig.matrix_world @ b.matrix).to_quaternion() for p, b in zip(("Arm", "ForeArm", "Hand"), (arm, fore, hand))}
finger_pose = {bone.name: bone.rotation_quaternion.copy() for bone in rig.pose.bones
               if bone.name.startswith("mixamorig:" + SIDE + "Hand") and bone != hand}
grip, blade = bpy.data.objects["SwordGrip_low"], bpy.data.objects["SwordBlade_low"]
ready_center = sum((grip.matrix_world @ v.co for v in grip.data.vertices), Vector()) / len(grip.data.vertices)
tip = max((blade.matrix_world @ v.co for v in blade.data.vertices), key=lambda p: (p - ready_center).length)
ready_axis = (tip - ready_center).normalized()
ready_wrist = (rig.matrix_world @ hand.head) - ready_center
ready_tail = (rig.matrix_world @ hand.tail) - ready_center
along = ready_tail.dot(ready_axis)
anchor_offset = ready_axis * along
upper, lower = (arm.tail - arm.head).normalized(), (fore.tail - fore.head).normalized()
l1, l2 = (rig.matrix_world.to_3x3() @ (arm.tail - arm.head)).length, (rig.matrix_world.to_3x3() @ (fore.tail - fore.head)).length
upper = (rig.matrix_world.to_3x3() @ upper).normalized()
lower = (rig.matrix_world.to_3x3() @ lower).normalized()
hinge = upper.cross(lower).normalized()
hinge_basis = Matrix((hinge, upper, hinge.cross(upper))).transposed()
hinge_local = hinge_basis.transposed() @ ready_q["Arm"].to_matrix()
fore_hand = ready_q["Hand"].inverted() @ ready_q["ForeArm"]
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, SOURCE + ".blend"))
scene, rig = bpy.context.scene, bpy.data.objects["Templar"]
arm, fore, hand = [rig.pose.bones["mixamorig:" + SIDE + p] for p in ("Arm", "ForeArm", "Hand")]
pivot = bpy.data.objects["Left attack sword and right grip"]
target = bpy.data.objects[SIDE + " sword grip target"]
torso = TorsoProxy(bpy.data.objects["Body"])
samples = []
for sample in range(4, 96 * 4 + 1):
    frame = sample / 4
    scene.frame_set(int(frame), subframe=frame % 1)
    samples.append((frame, pivot.location.copy(), pivot.rotation_quaternion.copy(), rig.matrix_world @ arm.tail,
                    rig.matrix_world @ hand.head, (rig.matrix_world @ hand.matrix).to_quaternion(),
                    {p: (rig.matrix_world @ b.matrix).to_quaternion() for p, b in zip(("Arm", "ForeArm", "Hand"), (arm, fore, hand))}))
previous_q, previous_elbow, previous_roll = {}, None, 0.0
previous_velocity = Vector()


def ease(t):
    t = max(0, min(1, t))
    return t * t * (3 - 2 * t)


def set_rotation(bone, rotation):
    parent = (rig.matrix_world @ bone.parent.matrix).to_quaternion()
    rest = (bone.parent.bone.matrix_local.inverted() @ bone.bone.matrix_local).to_quaternion()
    local = (parent @ rest).inverted() @ rotation
    if bone.name in previous_q and local.dot(previous_q[bone.name]) < 0:
        local.negate()
    bone.rotation_quaternion = local
    previous_q[bone.name] = local.copy()
    bpy.context.view_layer.update()
    bone.keyframe_insert(data_path="rotation_quaternion", frame=scene.frame_current_final)


report = []
for frame, center, rotation, goal, source_wrist, source_hand_q, source_rotations in samples:
    scene.frame_set(int(frame), subframe=frame % 1)
    torso.update()
    shoulder = rig.matrix_world @ arm.head
    axis = rotation @ ready_axis
    amount = ease((frame - 8) / 12) * (1 - ease((frame - 74) / 18))
    continuity = 1 - ease((frame - 74) / 14)
    anchor = center + rotation @ anchor_offset
    tuck_weight = ease((frame - 46) / 8) * (1 - ease((frame - 74) / 14)) if TUCK else 0
    finish = ease((frame - 66) / 8)
    other = "Right" if SIDE == "Left" else "Left"
    outward = (shoulder - rig.matrix_world @ rig.pose.bones["mixamorig:" + other + "Arm"].head).normalized()
    outward.z = 0
    outward.normalize()
    forward = Vector((outward.y, -outward.x, 0)) * (1 if SIDE == "Left" else -1)
    tuck_goal = shoulder + forward * .40 + outward * (.12 + .30 * finish) - Vector((0, 0, .40 - .15 * finish))
    goal = goal.lerp(tuck_goal, tuck_weight)

    @lru_cache(maxsize=None)
    def candidate(roll):
        turn = Quaternion(axis, math.radians(roll) * amount)
        wrist = anchor + turn @ (source_wrist - anchor if TUCK else rotation @ (ready_wrist - anchor_offset))
        q = turn @ (source_hand_q if TUCK else rotation @ ready_q["Hand"])
        delta = wrist - shoulder
        distance = delta.length
        if not abs(l1 - l2) < distance < l1 + l2:
            return 1e9 + distance, None
        direction = delta.normalized()
        along_circle = (l1 * l1 - l2 * l2 + distance * distance) / (2 * distance)
        circle = shoulder + direction * along_circle
        radius = math.sqrt(max(0, l1 * l1 - along_circle * along_circle))
        hand_y = q @ Vector((0, 1, 0))
        radial = -hand_y + direction * hand_y.dot(direction)
        projected = radial.length
        if projected < .0001:
            return 1e9, None
        radial.normalize()
        cosine = ((l2 * math.cos(math.radians(35.0002)) - (distance - along_circle) * hand_y.dot(direction))
                  / (radius * projected))
        if cosine > 1:
            return 1e8 + cosine, None
        limit = math.acos(max(-1, min(1, cosine)))

        @lru_cache(maxsize=None)
        def elbow_score(theta):
            elbow = circle + Quaternion(direction, theta) @ radial * radius
            bend = math.degrees((wrist - elbow).angle(hand_y))
            clearance = torso.arm_clearance(shoulder, elbow, wrist)
            travel = (elbow - (previous_elbow if previous_elbow is not None else goal)).length_squared
            acceleration = (elbow - (previous_elbow if previous_elbow is not None else goal) - previous_velocity).length_squared
            score = ((elbow - goal).length_squared * 50 + travel * FLOW * continuity + acceleration * FLOW * continuity
                     + max(0, math.sqrt(travel) - .08) ** 2 * 1000000
                     + max(0, .05 - clearance) ** 2 * 500000
                     + max(0, bend - 28) ** 2 * .08)
            if TUCK:
                # Follow a downward, narrow elbow guide until the late follow-through.
                height_limit = shoulder.z - .10 + max(0, wrist.z - shoulder.z) * .65 + .15 * finish
                width_limit = .22 + .45 * finish
                score += tuck_weight * ((elbow - goal).length_squared * GUIDE
                                        + max(0, elbow.z - height_limit) ** 2 * 6000
                                        + max(0, (elbow - shoulder).dot(outward) - width_limit) ** 2 * 3000)
            return score, elbow, bend, clearance

        desired = goal - circle
        desired -= direction * desired.dot(direction)
        theta = math.atan2(direction.dot(radial.cross(desired)), radial.dot(desired))
        angles = [max(-limit, min(limit, theta))] + [-limit + 2 * limit * i / 12 for i in range(13)]
        best = min(angles, key=lambda a: elbow_score(a)[0])
        low, high = max(-limit, best - limit / 6), min(limit, best + limit / 6)
        ratio = (math.sqrt(5) - 1) / 2
        for _ in range(20):
            a, b = high - ratio * (high - low), low + ratio * (high - low)
            if elbow_score(a)[0] < elbow_score(b)[0]:
                high = b
            else:
                low = a
        score, elbow, bend, clearance = elbow_score((low + high) / 2)
        score += (roll - previous_roll) ** 2 * .02 * continuity + roll ** 2 * .0002
        return score, (wrist, q, elbow, bend, clearance)

    if TUCK and not tuck_weight:
        for p, bone in zip(("Arm", "ForeArm", "Hand"), (arm, fore, hand)):
            set_rotation(bone, source_rotations[p])
        previous_elbow, previous_roll = rig.matrix_world @ arm.tail, 0.0
        previous_velocity = Vector()
    elif frame <= 8 or frame >= 92:
        for p, bone in zip(("Arm", "ForeArm", "Hand"), (arm, fore, hand)):
            set_rotation(bone, ready_q[p])
        previous_elbow, previous_roll = rig.matrix_world @ arm.tail, 0.0
        previous_velocity = Vector()
    else:
        if TUCK:
            bound = 100 * tuck_weight
            low, high = max(-bound, previous_roll - 2), min(bound, previous_roll + 2)
            if low > high:
                low = high = max(-bound, min(bound, previous_roll))
            choices = [low + (high - low) * i / 8 for i in range(9)]
        else:
            low, high = -160, 160
            choices = [previous_roll] + list(range(-150, 151, 10))
        roll = min(choices, key=lambda r: candidate(r)[0])
        for step in (5, 2, 1, .5, .125, .03125):
            roll = min((max(low, min(high, roll + step * sign)) for sign in (-1, 0, 1)), key=lambda r: candidate(r)[0])
        _, result = candidate(roll)
        if result is None:
            raise RuntimeError(f"Lower grip unreachable at {frame}")
        wrist, q, elbow, bend, clearance = result
        upper, lower = (elbow - shoulder).normalized(), (wrist - elbow).normalized()
        hinge = upper.cross(lower).normalized()
        upper_q = (Matrix((hinge, upper, hinge.cross(upper))).transposed() @ hinge_local).to_quaternion()
        fore_q = q @ fore_hand
        fore_q = (fore_q @ Vector((0, 1, 0))).rotation_difference(lower) @ fore_q
        for bone, quaternion in ((arm, upper_q), (fore, fore_q), (hand, q)):
            set_rotation(bone, quaternion)
        previous_velocity = elbow - previous_elbow
        previous_elbow, previous_roll = elbow.copy(), roll
        report.append({"frame": frame, "roll": roll, "bend": bend, "torso_clearance": clearance})
    for name, quaternion in finger_pose.items():
        bone = rig.pose.bones[name]
        bone.rotation_quaternion = quaternion
        bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    tail_world = rig.matrix_world @ hand.tail
    target.location = target.parent.matrix_world.inverted() @ tail_world if target.parent else tail_world
    target.keyframe_insert(data_path="location", frame=frame)

for obj in (rig, target):
    for layer in obj.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation = "LINEAR"
if SIDE == "Left":
    scene["left_grip_mode"] = "Closed lower grip near pommel, not open blade support"
    scene["left_grip_along"] = along
    scene["left_grip_radius"] = (ready_tail - anchor_offset).length
if TUCK:
    scene[SIDE.lower() + "_elbow_tuck"] = "Lower/narrow through swing, late opening 66-74"
scene.frame_set(38)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, PREFIX + ".blend"))
with open(os.path.join(OUT, PREFIX + "-" + SIDE.lower() + "-fit.json"), "w") as handle:
    json.dump(report, handle, indent=2)
print("LEFT_POMMEL_GRIP", along, "min_clearance", min(row["torso_clearance"] for row in report))
