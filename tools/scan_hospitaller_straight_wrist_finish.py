"""Find fixed-grip weapon poses compatible with nearly neutral wrists."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-abdomen-elbow-cut-v2.blend"))
scene = bpy.context.scene
scene.frame_set(66)
rig = bpy.data.objects["Templar"]
pivot = bpy.data.objects["Overhead sword and fixed grips"]
held_q = pivot.rotation_quaternion.copy()
held_inverse = pivot.matrix_world.inverted()
blade = bpy.data.objects["SwordBlade_low"]
grip = bpy.data.objects["SwordGrip_low"]
center = sum((grip.matrix_world @ v.co for v in grip.data.vertices), Vector()) / len(grip.data.vertices)
tip = max((blade.matrix_world @ v.co for v in blade.data.vertices), key=lambda p: (p - center).length)
axis_local = held_q.inverted() @ (tip - center).normalized()
blade_length = (tip - center).length
shoulders, lengths, neutral_elbows = {}, {}, {}
for side in ("Right", "Left"):
    upper = rig.pose.bones[f"mixamorig:{side}Arm"]
    fore = rig.pose.bones[f"mixamorig:{side}ForeArm"]
    hand = rig.pose.bones[f"mixamorig:{side}Hand"]
    shoulder = rig.matrix_world @ upper.head
    wrist = rig.matrix_world @ hand.head
    hand_q = (rig.matrix_world @ hand.matrix).to_quaternion()
    neutral_forearm = hand_q @ Vector((0, 1, 0))
    fore_length = ((rig.matrix_world @ fore.tail) - (rig.matrix_world @ fore.head)).length
    neutral_elbows[side] = held_inverse @ wrist - (held_q.inverted() @ neutral_forearm) * fore_length
    shoulders[side] = shoulder
    lengths[side] = ((rig.matrix_world @ upper.tail) - shoulder).length
    print("CURRENT", side, "HAND_FOREARM_ANGLE", round(math.degrees(
        (fore.tail - fore.head).angle(hand.tail - hand.head)), 1))

choices = []
for x in (0.35, 0.50, 0.65):
    for y in (-0.60, -0.40, -0.20):
        for z in (1.75, 1.85, 1.95):
            position = Vector((x, y, z))
            for rx in range(-45, 46, 15):
                for ry in range(-180, 181, 15):
                    for rz in range(-90, 91, 15):
                        q = (Quaternion((0, 0, 1), math.radians(rz))
                             @ Quaternion((1, 0, 0), math.radians(rx))
                             @ Quaternion(held_q @ axis_local, math.radians(ry)) @ held_q)
                        axis = q @ axis_local
                        point = position + axis * blade_length
                        if point.z < 0.25 or axis.y > 0.20 or axis.z > -0.15:
                            continue
                        elbows = {side: position + q @ local for side, local in neutral_elbows.items()}
                        reach = sum(((elbows[side] - shoulders[side]).length - lengths[side]) ** 2
                                    for side in elbows)
                        height = sum((elbow.z - 2.40) ** 2 for elbow in elbows.values())
                        forward = sum(max(0, elbow.y + 0.12) ** 2 for elbow in elbows.values())
                        side_error = max(0, elbows["Right"].x + 0.05) ** 2
                        side_error += max(0, 0.30 - elbows["Left"].x) ** 2
                        score = reach * 1500 + height * 200 + forward * 400 + side_error * 800
                        score += (abs(rx) + abs(ry) + abs(rz)) * 0.01
                        score += max(0, axis.x - 0.60) ** 2 * 50
                        choices.append((score, (x, y, z), (rx, ry, rz), q.copy(), reach,
                                        elbows, axis, point))
choices.sort(key=lambda row: row[0])
for score, position, angles, q, reach, elbows, axis, point in choices[:16]:
    print("STRAIGHT_FINISH", round(score, 2), "HILT", position, "DELTA_XYZ", angles,
          "Q", tuple(round(v, 6) for v in q), "REACH_RESIDUAL", round(math.sqrt(reach), 3),
          "ELBOWS", {side: tuple(round(v, 3) for v in elbow) for side, elbow in elbows.items()},
          "BLADE_AXIS", tuple(round(v, 3) for v in axis))
