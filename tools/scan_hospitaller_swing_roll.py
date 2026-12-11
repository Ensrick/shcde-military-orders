"""Measure how much edge roll the raised guard's two-handed IK can support."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "out", "hospitaller-trial",
                    "hospitaller-raised-shoulder-guard-trial.blend")
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
scene.frame_set(40)
rig = bpy.data.objects["Templar"]
target = bpy.data.objects["Right sword grip target"]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]
hand = rig.pose.bones["mixamorig:RightHand"]
upper = rig.pose.bones["mixamorig:RightArm"]
fore = rig.pose.bones["mixamorig:RightForeArm"]
center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
             Vector()) / len(grip.data.vertices)
tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
          key=lambda point: (point - center).length)
axis = (tip - center).normalized()
original_location = target.location.copy()
original_rotation = target.rotation_quaternion.copy()


def measure():
    bpy.context.view_layer.update()
    elbow = math.degrees((upper.tail - upper.head).angle(fore.tail - fore.head))
    error = ((rig.matrix_world @ hand.tail) - target.matrix_world.translation).length
    relative = hand.parent.matrix.inverted() @ hand.matrix
    rest = hand.parent.bone.matrix_local.inverted() @ hand.bone.matrix_local
    wrist = math.degrees((rest.inverted() @ relative).to_quaternion().angle)
    return tuple(round(value, 2) for value in (elbow, error, wrist))


for height in (0, 0.1, 0.2, 0.3):
    for roll in (0, 30, 45, 60, 75, 90, 110, -30, -60, -90,
                 -110, -120, -135, -150, -165, -180):
        turn = Quaternion(axis, math.radians(roll))
        target.location = center + Vector((0, 0, height)) + turn @ (
            original_location - center)
        target.rotation_quaternion = turn @ original_rotation
        print("ROLL", height, roll, measure())
