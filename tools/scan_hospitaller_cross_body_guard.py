"""Inspect blade and arm geometry for a torso-led, blade-down guard."""

import itertools
import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "out", "hospitaller-trial",
                      "hospitaller-diagonal-right-staged-high-guard-trial.blend")
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
target = bpy.data.objects["Right sword grip target"]
left_pole = bpy.data.objects["Left elbow high-guard pole"]
left_constraint = rig.pose.bones["mixamorig:LeftHand"].constraints[
    "Two-handed Norman sword grip"]
scene.frame_set(34)


def sword_axis():
    grip = bpy.data.objects["SwordGrip_low"]
    blade = bpy.data.objects["SwordBlade_low"]
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - center).length)
    return (tip - center).normalized()


def points(side):
    upper = rig.pose.bones[f"mixamorig:{side}Arm"]
    fore = rig.pose.bones[f"mixamorig:{side}ForeArm"]
    hand = rig.pose.bones[f"mixamorig:{side}Hand"]
    shoulder = rig.matrix_world @ upper.head
    elbow = rig.matrix_world @ upper.tail
    wrist = rig.matrix_world @ fore.tail
    grip = bpy.data.objects[f"{side} sword grip target"].matrix_world.translation
    bend = math.degrees((upper.tail - upper.head).angle(fore.tail - fore.head))
    error = (rig.matrix_world @ hand.tail - grip).length
    return (tuple(round(v, 2) for v in shoulder),
            tuple(round(v, 2) for v in elbow),
            tuple(round(v, 2) for v in wrist), round(bend, 1), round(error, 3))


def wrist_swing(side):
    hand = rig.pose.bones[f"mixamorig:{side}Hand"]
    parent = hand.parent
    relative = parent.matrix.inverted() @ hand.matrix
    rest = parent.bone.matrix_local.inverted() @ hand.bone.matrix_local
    rotation = (rest.inverted() @ relative).to_quaternion()
    twist = Quaternion((rotation.w, 0, rotation.y, 0)).normalized()
    return math.degrees((rotation @ twist.inverted()).angle)


def forearm_twist(side):
    fore = rig.pose.bones[f"mixamorig:{side}ForeArm"]
    relative = fore.parent.matrix.inverted() @ fore.matrix
    rest = fore.parent.bone.matrix_local.inverted() @ fore.bone.matrix_local
    rotation = (rest.inverted() @ relative).to_quaternion()
    degrees = math.degrees(2 * math.atan2(rotation.y, rotation.w))
    return (degrees + 180) % 360 - 180


print("BODY_BONES", [bone.name for bone in rig.pose.bones
                     if any(part in bone.name for part in ("Spine", "Shoulder"))])
print("TARGET_PARENT", target.parent.name if target.parent else None)
print("BASE", tuple(round(v, 2) for v in sword_axis()),
      "RIGHT", points("Right"), "LEFT", points("Left"),
      "POLE", tuple(left_pole.location), "ANGLE", math.degrees(left_constraint.pole_angle))

base_rotation = target.rotation_quaternion.copy()
base_location = target.location.copy()
base_axis = sword_axis().copy()
body_names = ("Hips", "Spine1", "Spine2")
body = {name: rig.pose.bones.get(f"mixamorig:{name}") for name in body_names}
base_body = {name: bone.rotation_quaternion.copy() for name, bone in body.items()
             if bone is not None}
print("BODY_FOUND", list(base_body))

rows = []
for turn in (-15, -25, -35):
    for name, bone in body.items():
        if bone is None:
            continue
        share = {"Hips": 0.3, "Spine1": 0.4, "Spine2": 0.3}[name]
        rest = bone.bone.matrix_local.to_quaternion()
        local_turn = (rest.inverted() @ Quaternion((0, 0, 1),
                      math.radians(turn * share)) @ rest)
        bone.rotation_quaternion = local_turn @ base_body[name]
    for x_shift, y_shift, z_shift, pitch, angle in itertools.product(
            (0.0, 0.2, 0.4), (0.2, 0.4, 0.6), (-0.2, -0.4, -0.6),
            (0.25, 0.4, 0.55), (-45, 0, 45)):
        target.location = base_location + Vector((x_shift, y_shift, z_shift))
        desired = Vector((0, -math.sqrt(1 - pitch ** 2), -pitch))
        target.rotation_quaternion = (base_axis.rotation_difference(desired)
                                      @ base_rotation)
        left_constraint.pole_angle = math.radians(angle)
        left_pole.location = Vector((0.0, -1.2, 3.6))
        bpy.context.view_layer.update()
        left = points("Left")
        right = points("Right")
        # Front is negative Y. Favor an elbow in front of the shoulder.
        left_front = left[1][1] - left[0][1]
        score = (max(0, left_front + 0.08) * 100) ** 2
        score += max(0, 40 - left[3]) ** 2 + max(0, left[3] - 130) ** 2
        score += max(0, 35 - right[3]) ** 2
        score += (left[4] * 500) ** 2 + (right[4] * 500) ** 2
        rows.append((round(score, 1), turn, x_shift, y_shift, z_shift,
                     pitch, angle, left, right))

for row in sorted(rows)[:30]:
    print("CANDIDATE", row)

for name, bone in body.items():
    if bone is None:
        continue
    share = {"Hips": 0.3, "Spine1": 0.4, "Spine2": 0.3}[name]
    rest = bone.bone.matrix_local.to_quaternion()
    local_turn = (rest.inverted() @ Quaternion((0, 0, 1),
                  math.radians(-20 * share)) @ rest)
    bone.rotation_quaternion = local_turn @ base_body[name]
target.location = base_location + Vector((0.2, 0.2, -0.4))
desired = Vector((0, -math.sqrt(1 - 0.4 ** 2), -0.4))
target.rotation_quaternion = base_axis.rotation_difference(desired) @ base_rotation
left_constraint.pole_angle = math.radians(135)
pole_rows = []
for x, y, z in itertools.product((-2, -1, 0, 1, 2),
                                  (-3, -2, -1, 0, 1),
                                  (2.5, 3.2, 3.9, 4.6, 5.3)):
    left_pole.location = Vector((x, y, z))
    bpy.context.view_layer.update()
    left = points("Left")
    shoulder, elbow = Vector(left[0]), Vector(left[1])
    score = max(0, elbow.y - shoulder.y + 0.1) ** 2 * 10000
    score += max(0, 40 - left[3]) ** 2
    pole_rows.append((round(score, 1), (x, y, z), left))
for row in sorted(pole_rows)[:20]:
    print("FIXED_POLE", row)

cross_rows = []
left_constraint.pole_angle = math.radians(135)
left_pole.location = Vector((-1, 1, 3.2))
for turn in (-10, -20, -30):
    for name, bone in body.items():
        if bone is None:
            continue
        share = {"Hips": 0.3, "Spine1": 0.4, "Spine2": 0.3}[name]
        rest = bone.bone.matrix_local.to_quaternion()
        local_turn = (rest.inverted() @ Quaternion((0, 0, 1),
                      math.radians(turn * share)) @ rest)
        bone.rotation_quaternion = local_turn @ base_body[name]
    for x_shift, y_shift, z_shift, pitch in itertools.product(
            (0.2, 0.4, 0.6), (-0.2, 0.0, 0.2), (-0.2, -0.4, -0.6),
            (0.25, 0.4, 0.55)):
        target.location = base_location + Vector((x_shift, y_shift, z_shift))
        desired = Vector((0, -math.sqrt(1 - pitch ** 2), -pitch))
        target.rotation_quaternion = base_axis.rotation_difference(desired) @ base_rotation
        bpy.context.view_layer.update()
        left, right = points("Left"), points("Right")
        shoulder, elbow, wrist = map(Vector, left[:3])
        score = max(0, elbow.y - shoulder.y + 0.12) ** 2 * 10000
        score += max(0, wrist.y - shoulder.y + 0.12) ** 2 * 10000
        score += max(0, 45 - left[3]) ** 2 + max(0, left[3] - 125) ** 2
        score += max(0, 40 - right[3]) ** 2
        score += (left[4] * 500) ** 2 + (right[4] * 500) ** 2
        cross_rows.append((round(score, 1), turn, x_shift, y_shift,
                           z_shift, pitch, left, right))
for row in sorted(cross_rows)[:30]:
    print("CROSS_CANDIDATE", row)

roll_rows = []
left_pole.location = Vector((-1, 1, 3.2))
for turn in (-10, -20):
    for name, bone in body.items():
        if bone is None:
            continue
        share = {"Hips": 0.3, "Spine1": 0.4, "Spine2": 0.3}[name]
        rest = bone.bone.matrix_local.to_quaternion()
        local_turn = (rest.inverted() @ Quaternion((0, 0, 1),
                      math.radians(turn * share)) @ rest)
        bone.rotation_quaternion = local_turn @ base_body[name]
    for x_shift, y_shift, z_shift, pitch, roll in itertools.product(
            (0.0, 0.2, 0.4), (-0.2, 0.0), (-0.2, -0.4),
            (0.25, 0.4, 0.55), range(-180, 181, 30)):
        target.location = base_location + Vector((x_shift, y_shift, z_shift))
        desired = Vector((0, -math.sqrt(1 - pitch ** 2), -pitch))
        target.rotation_quaternion = (Quaternion(desired, math.radians(roll))
                                      @ base_axis.rotation_difference(desired)
                                      @ base_rotation)
        bpy.context.view_layer.update()
        left, right = points("Left"), points("Right")
        left_swing, right_swing = wrist_swing("Left"), wrist_swing("Right")
        shoulder, elbow, wrist = map(Vector, left[:3])
        score = max(0, elbow.y - shoulder.y + 0.12) ** 2 * 10000
        score += max(0, wrist.y - shoulder.y + 0.12) ** 2 * 10000
        score += max(0, 45 - left[3]) ** 2 + max(0, 40 - right[3]) ** 2
        score += max(0, left_swing - 75) ** 2
        score += max(0, right_swing - 75) ** 2
        score += (left[4] * 500) ** 2 + (right[4] * 500) ** 2
        roll_rows.append((round(score, 1), turn, x_shift, y_shift, z_shift,
                          pitch, roll, round(left_swing, 1), round(right_swing, 1),
                          left, right))
for row in sorted(roll_rows)[:30]:
    print("ROLL_CANDIDATE", row)

for name, bone in body.items():
    if bone is None:
        continue
    share = {"Hips": 0.3, "Spine1": 0.4, "Spine2": 0.3}[name]
    rest = bone.bone.matrix_local.to_quaternion()
    local_turn = (rest.inverted() @ Quaternion((0, 0, 1),
                  math.radians(-10 * share)) @ rest)
    bone.rotation_quaternion = local_turn @ base_body[name]
target.location = base_location + Vector((0.2, -0.2, -0.2))
desired = Vector((0, -math.sqrt(1 - 0.4 ** 2), -0.4))
for roll in range(-180, 181, 15):
    target.rotation_quaternion = (Quaternion(desired, math.radians(roll))
                                  @ base_axis.rotation_difference(desired)
                                  @ base_rotation)
    bpy.context.view_layer.update()
    print("ROLL_PROFILE", roll, round(wrist_swing("Right"), 1),
          round(forearm_twist("Right"), 1),
          round(wrist_swing("Left"), 1),
          round(forearm_twist("Left"), 1))

target.rotation_quaternion = (Quaternion(desired, math.radians(-180))
                              @ base_axis.rotation_difference(desired)
                              @ base_rotation)
right_pole = bpy.data.objects["Right elbow flat high-guard pole"]
right_pole.location = Vector((-0.5, 0, 3.5))
left_rows = []
for x, y, z, angle in itertools.product(
        (-2, -1, 0, 1, 2), (-2, -1, 0, 1, 2),
        (2.5, 3, 3.5, 4, 4.5), range(-180, 180, 30)):
    left_pole.location = Vector((x, y, z))
    left_constraint.pole_angle = math.radians(angle)
    bpy.context.view_layer.update()
    left = points("Left")
    left_swing = wrist_swing("Left")
    left_twist = forearm_twist("Left")
    shoulder, elbow, wrist = map(Vector, left[:3])
    score = max(0, elbow.y - shoulder.y + 0.15) ** 2 * 10000
    score += max(0, wrist.y - shoulder.y + 0.1) ** 2 * 10000
    score += max(0, left_swing - 75) ** 2
    score += max(0, 45 - left[3]) ** 2
    score += max(0, abs(left_twist) - 75) ** 2
    left_rows.append((round(score, 1), (x, y, z, angle),
                      round(left_swing, 1), round(left_twist, 1), left))
for row in sorted(left_rows)[:30]:
    print("HALF_ROLL_LEFT", row)
