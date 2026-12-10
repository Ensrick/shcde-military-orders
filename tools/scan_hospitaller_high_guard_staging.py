"""Search staged pole and blade rotations around the wrist-bend spike."""

import itertools
import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "out", "hospitaller-trial",
                      "hospitaller-diagonal-right-continuous-high-guard-trial.blend")
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
target = bpy.data.objects["Right sword grip target"]
right_pole = bpy.data.objects["Right elbow flat high-guard pole"]
left_pole = bpy.data.objects["Left elbow high-guard pole"]
scene.frame_set(12)
ready_rotation = target.rotation_quaternion.copy()
scene.frame_set(34)
held_rotation = target.rotation_quaternion.copy()
right_ready = Vector((0.05, 0.55, 3.95))
right_held = Vector((-0.5, 0.0, 3.3))
left_ready = Vector((0.0, 1.0, 4.0))
left_held = Vector((-1.0, -1.0, 4.0))


def swing_twist(bone):
    parent = bone.parent
    relative = parent.matrix.inverted() @ bone.matrix
    rest = parent.bone.matrix_local.inverted() @ bone.bone.matrix_local
    rotation = (rest.inverted() @ relative).to_quaternion()
    twist = Quaternion((rotation.w, 0.0, rotation.y, 0.0)).normalized()
    swing = rotation @ twist.inverted()
    signed_twist = math.degrees(2 * math.atan2(twist.y, twist.w))
    return math.degrees(swing.angle), (signed_twist + 180) % 360 - 180


for frame in (20, 22, 24, 26, 28, 30, 32, 42, 44, 46):
    scene.frame_set(frame)
    rows = []
    for right_fraction, left_fraction, blade_fraction in itertools.product(
            (0.0, 0.25, 0.5, 0.75, 1.0), repeat=3):
        right_pole.location = right_ready.lerp(right_held, right_fraction)
        left_pole.location = left_ready.lerp(left_held, left_fraction)
        target.rotation_quaternion = ready_rotation.slerp(
            held_rotation, blade_fraction)
        bpy.context.view_layer.update()
        score = 0.0
        values = []
        for side in ("Right", "Left"):
            hand = rig.pose.bones[f"mixamorig:{side}Hand"]
            fore = rig.pose.bones[f"mixamorig:{side}ForeArm"]
            swing, _ = swing_twist(hand)
            _, twist = swing_twist(fore)
            score += max(0, swing - 75) ** 2
            score += max(0, abs(twist) - 75) ** 2
            values.append((round(swing, 1), round(twist, 1)))
        rows.append((round(score, 1), right_fraction,
                     left_fraction, blade_fraction, values))
    print("STAGING", frame, sorted(rows)[:8])
