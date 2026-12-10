"""Compare reachable, fixed-grip wrist angles along the cut."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-left-hip-cut-v3.blend"))
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
pivot = bpy.data.objects["Overhead sword and fixed grips"]
blade = bpy.data.objects["SwordBlade_low"]
scene.frame_set(50)
held = {}
for side in ("Right", "Left"):
    arm, fore, hand = (rig.pose.bones[f"mixamorig:{side}{part}"] for part in ("Arm", "ForeArm", "Hand"))
    held[side] = (pivot.matrix_world.inverted() @ (rig.matrix_world @ hand.head),
                  pivot.rotation_quaternion.inverted() @ (rig.matrix_world @ hand.matrix).to_quaternion(),
                  arm.bone.length, fore.bone.length)
for frame in (54, 56, 57, 58, 59, 60, 61, 62):
    scene.frame_set(frame)
    position = pivot.location.copy()
    rotation = pivot.rotation_quaternion.copy()
    axis = (blade.matrix_world.to_3x3() @ Vector((0, 1, 0))).normalized()
    normal = (blade.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    shoulders = {side: rig.matrix_world @ rig.pose.bones[f"mixamorig:{side}Arm"].head for side in held}
    choices = []
    for dx in (-0.20, 0, 0.20):
        for dy in (-0.15, 0, 0.15):
            for dz in (-0.20, 0, 0.20):
                p = position + Vector((dx, dy, dz))
                for roll in range(-30, 31, 15):
                    for cut in range(-20, 21, 10):
                        q = Quaternion(axis, math.radians(roll)) @ Quaternion(normal, math.radians(cut)) @ rotation
                        angles, elbows = {}, {}
                        for side, (local_w, local_q, length1, length2) in held.items():
                            shoulder = shoulders[side]
                            wrist = p + q @ local_w
                            hand_y = (q @ local_q) @ Vector((0, 1, 0))
                            distance = (wrist - shoulder).length
                            if not abs(length1 - length2) < distance < length1 + length2:
                                break
                            direction = (wrist - shoulder).normalized()
                            along = (length1 * length1 - length2 * length2 + distance * distance) / (2 * distance)
                            center = shoulder + direction * along
                            radius = math.sqrt(max(0, length1 * length1 - along * along))
                            radial = wrist - hand_y * length2 - center
                            radial -= direction * radial.dot(direction)
                            if radial.length < 1e-5:
                                break
                            elbow = center + radial.normalized() * radius
                            angles[side] = math.degrees((wrist - elbow).angle(hand_y))
                            elbows[side] = elbow
                        if len(angles) != 2:
                            continue
                        score = sum(angle * angle for angle in angles.values())
                        score += (dx * dx + dy * dy + dz * dz) * 200
                        score += (roll * roll + cut * cut) * 0.12
                        score += sum(max(0, elbow.y + 0.10) ** 2 for elbow in elbows.values()) * 500
                        choices.append((score, (dx, dy, dz), (roll, cut),
                                        {s: round(v, 1) for s, v in angles.items()},
                                        {s: tuple(round(v, 3) for v in e) for s, e in elbows.items()}))
    print("SOCKET_PATH", frame, "BEST", sorted(choices)[:3])
