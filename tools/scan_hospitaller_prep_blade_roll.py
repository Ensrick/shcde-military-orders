"""Scan blade-axis roll for a comfortable two-hand diagonal preparation."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "out", "hospitaller-trial",
                    "hospitaller-hand-driven-diagonal-from-right-prep-trial.blend")
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
scene.frame_set(34)
rig = bpy.data.objects["Templar"]
target = bpy.data.objects["Right sword grip target"]
baseline = target.rotation_quaternion.copy()
blade_axis = Vector((0.0, -0.82, 0.57)).normalized()


def swing_twist(bone):
    parent = bone.parent
    relative = parent.matrix.inverted() @ bone.matrix
    rest = parent.bone.matrix_local.inverted() @ bone.bone.matrix_local
    rotation = (rest.inverted() @ relative).to_quaternion()
    twist = Quaternion((rotation.w, 0.0, rotation.y, 0.0)).normalized()
    swing = rotation @ twist.inverted()
    signed_twist = math.degrees(2 * math.atan2(twist.y, twist.w))
    return math.degrees(swing.angle), (signed_twist + 180) % 360 - 180


rows = []
for degrees in range(-180, 181, 15):
    target.rotation_quaternion = Quaternion(blade_axis, math.radians(degrees)) @ baseline
    bpy.context.view_layer.update()
    result = []
    score = 0.0
    for side in ("Right", "Left"):
        hand = rig.pose.bones[f"mixamorig:{side}Hand"]
        wrist_swing, _ = swing_twist(hand)
        grip = bpy.data.objects[f"{side} sword grip target"]
        error = ((rig.matrix_world @ hand.tail)
                 - grip.matrix_world.translation).length
        upper = rig.pose.bones[f"mixamorig:{side}Arm"]
        fore = rig.pose.bones[f"mixamorig:{side}ForeArm"]
        _, forearm_twist = swing_twist(fore)
        elbow = math.degrees((upper.tail - upper.head).angle(
            fore.tail - fore.head))
        result.append((side, "wrist_swing", round(wrist_swing, 1),
                       "forearm_twist", round(forearm_twist, 1),
                       "grip_error_m", round(error, 3),
                       "elbow", round(elbow, 1)))
        score += max(0.0, wrist_swing - 65) ** 2
        score += max(0.0, abs(forearm_twist) - 75) ** 2
        score += (error * 400.0) ** 2
        score += max(0.0, 12 - elbow) ** 2
    rows.append((round(score, 1), degrees, result))

for row in sorted(rows)[:10]:
    print("ROLL", row)
