"""Scan right-palm roll while keeping its sword grip point on the hilt."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "out", "hospitaller-trial",
                    "hospitaller-windmill-diagonal-guided-hands-v4.blend")
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
target = bpy.data.objects["Right sword grip target"]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]
right_shoulder = rig.pose.bones["mixamorig:RightShoulder"]
left_shoulder = rig.pose.bones["mixamorig:LeftShoulder"]
right_arm = rig.pose.bones["mixamorig:RightArm"]


def wrist_swing():
    bone = rig.pose.bones["mixamorig:RightHand"]
    relative = bone.parent.matrix.inverted() @ bone.matrix
    rest = bone.parent.bone.matrix_local.inverted() @ bone.bone.matrix_local
    rotation = (rest.inverted() @ relative).to_quaternion()
    twist = Quaternion((rotation.w, 0, rotation.y, 0)).normalized()
    return math.degrees((rotation @ twist.inverted()).angle)


for frame in (40, 42, 44, 46, 48, 50, 52, 54, 56):
    scene.frame_set(frame)
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - center).length)
    axis = (tip - center).normalized()
    original_location = target.location.copy()
    original_rotation = target.rotation_quaternion.copy()
    rows = []
    for degrees in range(-90, 91, 10):
        turn = Quaternion(axis, math.radians(degrees))
        target.location = center + turn @ (original_location - center)
        target.rotation_quaternion = turn @ original_rotation
        bpy.context.view_layer.update()
        shoulder_r = rig.matrix_world @ right_shoulder.head
        shoulder_l = rig.matrix_world @ left_shoulder.head
        outward = ((rig.matrix_world @ right_arm.tail - shoulder_r)
                   .dot((shoulder_r - shoulder_l).normalized()))
        rows.append((round(wrist_swing(), 1), degrees, round(outward, 2)))
    target.location = original_location
    target.rotation_quaternion = original_rotation
    print("RIGHT_REGRIP", frame, sorted(rows)[:6])
