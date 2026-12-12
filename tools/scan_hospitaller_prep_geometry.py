"""Search nearby hilt positions and blade pitches for a reachable guard."""

import itertools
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
baseline_location = target.location.copy()
baseline_rotation = target.rotation_quaternion.copy()
baseline_center = Vector((-0.48, -0.58, 4.08))
baseline_axis = Vector((0.0, -0.82, 0.57)).normalized()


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
for x, y, z, pitch, roll in itertools.product(
        (-0.70, -0.58, -0.48), (-0.90, -0.80, -0.68),
        (3.75, 3.85, 3.95, 4.05),
        (0.35, 0.45, 0.55, 0.65, 0.72), (-15, 0, 15)):
    center = Vector((x, y, z))
    axis = Vector((0, -math.sqrt(1 - pitch ** 2), pitch))
    target.location = baseline_location + center - baseline_center
    target.rotation_quaternion = (Quaternion(axis, math.radians(roll))
                                  @ baseline_axis.rotation_difference(axis)
                                  @ baseline_rotation)
    bpy.context.view_layer.update()
    score = 0.0
    metrics = []
    for side in ("Right", "Left"):
        hand = rig.pose.bones[f"mixamorig:{side}Hand"]
        fore = rig.pose.bones[f"mixamorig:{side}ForeArm"]
        upper = rig.pose.bones[f"mixamorig:{side}Arm"]
        grip = bpy.data.objects[f"{side} sword grip target"]
        wrist_swing, _ = swing_twist(hand)
        _, forearm_twist = swing_twist(fore)
        elbow = math.degrees((upper.tail - upper.head).angle(
            fore.tail - fore.head))
        error = ((rig.matrix_world @ hand.tail)
                 - grip.matrix_world.translation).length
        metrics.append((side, round(wrist_swing, 1),
                        round(forearm_twist, 1), round(elbow, 1),
                        round(error, 3)))
        score += max(0, wrist_swing - 67) ** 2
        score += max(0, abs(forearm_twist) - 72) ** 2
        score += max(0, 20 - elbow) ** 2
        score += (error * 500) ** 2
    rows.append((round(score, 1), (x, y, z, pitch, roll), metrics))

print("BEST_ANY")
for row in sorted(rows)[:8]:
    print("GEOMETRY", row)
print("BEST_FLATTER")
for row in sorted(row for row in rows if row[1][3] <= 0.55)[:12]:
    print("GEOMETRY", row)
