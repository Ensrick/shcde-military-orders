"""Find a high diagonal guard with the left elbow directed backward."""

import itertools
import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "out", "hospitaller-trial",
                      "hospitaller-diagonal-right-flatter-prep-trial.blend")
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
scene.frame_set(34)
rig = bpy.data.objects["Templar"]
scene.frame_set(12)
ready_left_elbow = rig.matrix_world @ rig.pose.bones["mixamorig:LeftArm"].tail
scene.frame_set(34)
target = bpy.data.objects["Right sword grip target"]
base_target_location = target.location.copy()
base_target_rotation = target.rotation_quaternion.copy()
target.location += Vector((-0.12, 0.50, 0.50))
bpy.context.view_layer.update()


def swing_twist(bone):
    parent = bone.parent
    relative = parent.matrix.inverted() @ bone.matrix
    rest = parent.bone.matrix_local.inverted() @ bone.bone.matrix_local
    rotation = (rest.inverted() @ relative).to_quaternion()
    twist = Quaternion((rotation.w, 0.0, rotation.y, 0.0)).normalized()
    swing = rotation @ twist.inverted()
    signed_twist = math.degrees(2 * math.atan2(twist.y, twist.w))
    return math.degrees(swing.angle), (signed_twist + 180) % 360 - 180


def metrics(side):
    upper = rig.pose.bones[f"mixamorig:{side}Arm"]
    fore = rig.pose.bones[f"mixamorig:{side}ForeArm"]
    hand = rig.pose.bones[f"mixamorig:{side}Hand"]
    grip = bpy.data.objects[f"{side} sword grip target"]
    elbow = rig.matrix_world @ upper.tail
    shoulder = rig.matrix_world @ upper.head
    bend = math.degrees((upper.tail - upper.head).angle(
        fore.tail - fore.head))
    swing, _ = swing_twist(hand)
    _, twist = swing_twist(fore)
    error = ((rig.matrix_world @ hand.tail)
             - grip.matrix_world.translation).length
    return (tuple(round(v, 2) for v in elbow),
            round(elbow.y - shoulder.y, 2), round(bend, 1),
            round(swing, 1), round(twist, 1), round(error, 3))


print("NO_POLE", "Right", metrics("Right"), "Left", metrics("Left"))
pole = bpy.data.objects.new("Left elbow pole trial", None)
scene.collection.objects.link(pole)
constraint = rig.pose.bones["mixamorig:LeftHand"].constraints[
    "Two-handed Norman sword grip"]
constraint.pole_target = pole
rows = []
for x, y, z, angle in itertools.product(
        (0.2, 0.5, 0.8), (0.3, 0.6, 0.9), (3.3, 3.7, 4.1),
        range(-180, 180, 15)):
    pole.location = Vector((x, y, z))
    constraint.pole_angle = math.radians(angle)
    bpy.context.view_layer.update()
    left = metrics("Left")
    elbow_y = left[1]
    bend, wrist_swing, fore_twist, error = left[2:]
    score = (max(0, 0.25 - elbow_y) * 100) ** 2
    score += max(0, 30 - bend) ** 2 + max(0, bend - 135) ** 2
    score += max(0, wrist_swing - 75) ** 2
    score += max(0, abs(fore_twist) - 75) ** 2
    score += (error * 500) ** 2
    rows.append((round(score, 1), (x, y, z, angle), left))

for row in sorted(rows)[:20]:
    print("POLE", row)

pole.location = Vector((0.2, 0.3, 3.3))
constraint.pole_angle = math.radians(-105)
body_bones = {name: rig.pose.bones[f"mixamorig:{name}"]
              for name in ("Hips", "Spine1")}
base_rotations = {name: bone.rotation_quaternion.copy()
                  for name, bone in body_bones.items()}
for turn in (-30, -20, -10, 0, 10, 20, 30):
    for name, bone in body_bones.items():
        share = 0.35 if name == "Hips" else 0.65
        rest = bone.bone.matrix_local.to_quaternion()
        local_turn = (rest.inverted()
                      @ Quaternion((0, 0, 1), math.radians(turn * share))
                      @ rest)
        bone.rotation_quaternion = local_turn @ base_rotations[name]
    bpy.context.view_layer.update()
    print("TORSO_TURN", turn, "Right", metrics("Right"),
          "Left", metrics("Left"))

for name, bone in body_bones.items():
    share = 0.35 if name == "Hips" else 0.65
    rest = bone.bone.matrix_local.to_quaternion()
    local_turn = (rest.inverted()
                  @ Quaternion((0, 0, 1), math.radians(-10 * share))
                  @ rest)
    bone.rotation_quaternion = local_turn @ base_rotations[name]
base_center = Vector((-0.48, -0.90, 3.75))
base_axis = Vector((0, -math.sqrt(1 - 0.55 ** 2), 0.55))
guard_rows = []
for x, y, z, pitch, roll in itertools.product(
        (-0.75, -0.65, -0.55), (-0.55, -0.40, -0.25),
        (4.10, 4.20, 4.30), (0.20, 0.40, 0.55, 0.70),
        (-30, -15, 0, 15)):
    center = Vector((x, y, z))
    axis = Vector((0, -math.sqrt(1 - pitch ** 2), pitch))
    target.location = base_target_location + center - base_center
    target.rotation_quaternion = (Quaternion(axis, math.radians(roll))
                                  @ base_axis.rotation_difference(axis)
                                  @ base_target_rotation)
    bpy.context.view_layer.update()
    left = metrics("Left")
    right = metrics("Right")
    score = 0.0
    for item in (left, right):
        _, _, bend, swing, twist, error = item
        score += max(0, 35 - bend) ** 2
        score += max(0, swing - 72) ** 2
        score += max(0, abs(twist) - 72) ** 2
        score += (error * 500) ** 2
    score += (max(0, 0.16 - left[1]) * 100) ** 2
    guard_rows.append((round(score, 1), (x, y, z, pitch, roll),
                       right, left))

print("HIGH_GUARD_SEARCH")
for row in sorted(guard_rows)[:20]:
    print("GUARD", row)
print("HIGH_GUARD_FLATTER")
for row in sorted(row for row in guard_rows if row[1][3] <= 0.40)[:12]:
    print("FLAT_GUARD", row)

scene.frame_set(12)
ready_rows = []
for angle in range(-180, 181, 10):
    constraint.pole_angle = math.radians(angle)
    bpy.context.view_layer.update()
    elbow = rig.matrix_world @ rig.pose.bones["mixamorig:LeftArm"].tail
    ready_rows.append((round((elbow - ready_left_elbow).length, 3),
                       angle, metrics("Left")))
for row in sorted(ready_rows)[:10]:
    print("READY_POLE", row)

constraint.pole_angle = math.radians(-105)
ready_location_rows = []
for x, y, z in itertools.product(
        (-1.0, -0.5, 0.0, 0.5, 1.0),
        (-1.0, -0.5, 0.0, 0.5, 1.0),
        (2.4, 2.8, 3.2, 3.6, 4.0)):
    pole.location = Vector((x, y, z))
    bpy.context.view_layer.update()
    elbow = rig.matrix_world @ rig.pose.bones["mixamorig:LeftArm"].tail
    ready_location_rows.append((round((elbow - ready_left_elbow).length, 3),
                                (x, y, z), metrics("Left")))
for row in sorted(ready_location_rows)[:10]:
    print("READY_POLE_LOCATION", row)
