"""Test palm rotation about the hilt without changing the sword's cut plane."""

import math
import os

import bpy
from mathutils import Matrix, Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.environ.get("REGRIP_SCENE") or os.path.join(
    ROOT, "out", "hospitaller-trial", "hospitaller-windmill-diagonal-lowered-hilt-v3.blend")
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
left_target = bpy.data.objects["Left sword grip target"]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]


def swing(bone):
    relative = bone.parent.matrix.inverted() @ bone.matrix
    rest = bone.parent.bone.matrix_local.inverted() @ bone.bone.matrix_local
    rotation = (rest.inverted() @ relative).to_quaternion()
    twist = Quaternion((rotation.w, 0, rotation.y, 0)).normalized()
    return math.degrees((rotation @ twist.inverted()).angle)


for frame in (48, 50, 52, 54, 56):
    scene.frame_set(frame)
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - center).length)
    axis = (tip - center).normalized()
    original = left_target.matrix_world.copy()
    rows = []
    for degrees in range(-180, 181, 15):
        point = original.translation.copy()
        turn = (Matrix.Translation(point)
                @ Quaternion(axis, math.radians(degrees)).to_matrix().to_4x4()
                @ Matrix.Translation(-point))
        left_target.matrix_world = turn @ original
        bpy.context.view_layer.update()
        hand = rig.pose.bones["mixamorig:LeftHand"]
        wrist = swing(hand)
        error = ((rig.matrix_world @ hand.tail)
                 - left_target.matrix_world.translation).length
        rows.append((round(wrist, 1), degrees, round(error, 3)))
    left_target.matrix_world = original
    print("REGRIP", frame, sorted(rows)[:8])
