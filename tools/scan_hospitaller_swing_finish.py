"""Search reachable two-hand placements for the diagonal cut finish."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "out", "hospitaller-trial",
                    "hospitaller-connected-diagonal-strike-trial.blend")
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
target = bpy.data.objects["Right sword grip target"]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]
scene.frame_set(40)
center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
             Vector()) / len(grip.data.vertices)
tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
          key=lambda point: (point - center).length)
axis = (tip - center).normalized()
old_location = target.location.copy()
old_rotation = target.rotation_quaternion.copy()
scene.frame_set(56)


def measure():
    bpy.context.view_layer.update()
    values = []
    for side in ("Right", "Left"):
        hand = rig.pose.bones[f"mixamorig:{side}Hand"]
        upper = rig.pose.bones[f"mixamorig:{side}Arm"]
        fore = rig.pose.bones[f"mixamorig:{side}ForeArm"]
        grip_target = bpy.data.objects[f"{side} sword grip target"]
        elbow = math.degrees((upper.tail - upper.head).angle(fore.tail - fore.head))
        error = ((rig.matrix_world @ hand.tail)
                 - grip_target.matrix_world.translation).length
        relative = hand.parent.matrix.inverted() @ hand.matrix
        rest = hand.parent.bone.matrix_local.inverted() @ hand.bone.matrix_local
        wrist = math.degrees((rest.inverted() @ relative).to_quaternion().angle)
        values.append((elbow, error, wrist))
    return values


choices = []
for x in (-0.4, -0.3, -0.2, -0.1, 0.0):
    for y in (-0.9, -1.0, -1.1):
        for z in (3.2, 3.3, 3.4, 3.5):
            for desired_axis in ((0.2, -0.87, -0.45),
                                 (0.35, -0.83, -0.43),
                                 (0.5, -0.7, -0.5)):
                desired_axis = Vector(desired_axis).normalized()
                align = axis.rotation_difference(desired_axis)
                for roll in (0, 15, 30, 45, 60):
                    turn = Quaternion(desired_axis, math.radians(roll)) @ align
                    desired_center = Vector((x, y, z))
                    target.location = (desired_center
                                       + turn @ (old_location - center))
                    target.rotation_quaternion = turn @ old_rotation
                    right, left = measure()
                    score = (sum(error * 300 for _, error, _ in (right, left))
                             + sum(max(0, 30 - elbow) * 2 for elbow, _, _ in
                                   (right, left))
                             + sum(max(0, wrist - 100) for _, _, wrist in
                                   (right, left))
                             + max(0, left[0] - 120))
                    choices.append((score, (x, y, z), tuple(desired_axis),
                                    roll, right, left))

choices.sort(key=lambda item: (item[0], abs(item[3] - 45),
                               abs(item[1][0] + 0.2),
                               abs(item[1][2] - 3.4)))
for score, location, desired_axis, roll, right, left in choices[:40]:
    print("FINISH", round(score, 1), location,
          tuple(round(value, 2) for value in desired_axis), roll,
          tuple(round(value, 2) for value in right),
          tuple(round(value, 2) for value in left))
