"""Test right-elbow steering for a flatter high sword guard."""

import itertools
import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "out", "hospitaller-trial",
                      "hospitaller-diagonal-right-high-guard-trial.blend")
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
scene.frame_set(34)
rig = bpy.data.objects["Templar"]
scene.frame_set(12)
ready_right_elbow = rig.matrix_world @ rig.pose.bones["mixamorig:RightArm"].tail
scene.frame_set(34)
target = bpy.data.objects["Right sword grip target"]
high_axis = Vector((0, -math.sqrt(1 - 0.70 ** 2), 0.70))
flat_axis = Vector((0, -math.sqrt(1 - 0.40 ** 2), 0.40))
target.location += Vector((0.10, -0.15, 0.0))
target.rotation_quaternion = (high_axis.rotation_difference(flat_axis)
                              @ target.rotation_quaternion)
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
    return (round(elbow.y - shoulder.y, 2), round(bend, 1),
            round(swing, 1), round(twist, 1), round(error, 3))


print("NO_RIGHT_POLE", metrics("Right"), "Left", metrics("Left"))
pole = bpy.data.objects.new("Right elbow pole trial", None)
scene.collection.objects.link(pole)
constraint = rig.pose.bones["mixamorig:RightHand"].constraints[
    "Two-handed Norman sword grip"]
constraint.pole_target = pole
rows = []
for x, y, z, angle in itertools.product(
        (-1.5, -1.0, -0.5), (0.0, 0.5, 1.0), (3.3, 3.7, 4.1),
        range(-180, 180, 15)):
    pole.location = Vector((x, y, z))
    constraint.pole_angle = math.radians(angle)
    bpy.context.view_layer.update()
    right = metrics("Right")
    elbow_back, bend, swing, twist, error = right
    score = max(0, swing - 72) ** 2
    score += max(0, abs(twist) - 72) ** 2
    score += max(0, 35 - bend) ** 2
    score += max(0, -elbow_back) ** 2 * 2000
    score += (error * 500) ** 2
    rows.append((round(score, 1), (x, y, z, angle), right))

for row in sorted(rows)[:20]:
    print("RIGHT_POLE", row)

scene.frame_set(12)
constraint.pole_angle = math.radians(30)
ready_rows = []
for x, y, z in itertools.product(
        (-1.5, -1.0, -0.5, 0.0),
        (-1.0, -0.5, 0.0, 0.5),
        (2.4, 2.8, 3.2, 3.6, 4.0)):
    pole.location = Vector((x, y, z))
    bpy.context.view_layer.update()
    elbow = rig.matrix_world @ rig.pose.bones["mixamorig:RightArm"].tail
    ready_rows.append((round((elbow - ready_right_elbow).length, 3),
                       (x, y, z), metrics("Right")))
for row in sorted(ready_rows)[:10]:
    print("RIGHT_READY_POLE", row)

fine_rows = []
for x, y, z in itertools.product(
        (-0.10, -0.05, 0.0, 0.05, 0.10),
        (0.35, 0.45, 0.55, 0.65),
        (3.85, 3.95, 4.05, 4.15)):
    pole.location = Vector((x, y, z))
    bpy.context.view_layer.update()
    elbow = rig.matrix_world @ rig.pose.bones["mixamorig:RightArm"].tail
    fine_rows.append((round((elbow - ready_right_elbow).length, 4),
                      (x, y, z)))
for row in sorted(fine_rows)[:5]:
    print("RIGHT_READY_FINE", row)
