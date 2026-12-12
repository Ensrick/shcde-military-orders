"""Screen a single smooth, shorter cut before baking its arms."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-left-hip-cut-v13.blend"))
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
pivot = bpy.data.objects["Overhead sword and fixed grips"]
blade = bpy.data.objects["SwordBlade_low"]
scene.frame_set(50)
rotation = pivot.rotation_quaternion.copy()
axis = -(blade.matrix_world.to_3x3() @ Vector((0, 1, 0))).normalized()
edge = (blade.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
normal = axis.cross(edge).normalized()
held = {}
for side in ("Right", "Left"):
    arm, fore, hand = (rig.pose.bones[f"mixamorig:{side}{part}"] for part in ("Arm", "ForeArm", "Hand"))
    held[side] = (pivot.matrix_world.inverted() @ (rig.matrix_world @ hand.head),
                  rotation.inverted() @ (rig.matrix_world @ hand.matrix).to_quaternion(),
                  arm.bone.length, fore.bone.length)
points = [pivot.location.copy(), Vector((-0.70, -1.80, 4.35)),
          Vector((0.10, -1.30, 2.15)), Vector((0.45, -0.75, 2.05))]
for frame in (54, 56, 58, 60, 62, 64, 66):
    scene.frame_set(frame)
    t = (frame - 50) / 16
    phase = t * t * (3 - 2 * t)
    p = ((1 - phase) ** 3 * points[0] + 3 * (1 - phase) ** 2 * phase * points[1]
         + 3 * (1 - phase) * phase ** 2 * points[2] + phase ** 3 * points[3])
    turn = Quaternion((0, 0, 1), math.radians(17.5 * phase)) @ Quaternion(normal, math.radians(165 * phase))
    shoulders = {side: rig.matrix_world @ rig.pose.bones[f"mixamorig:{side}Arm"].head
                 + Vector((0, 0, 0.10 * phase)) for side in held}
    choices = []
    for roll in range(-30, 46, 5):
        q = Quaternion((1, 0, 0), math.radians(-12 * phase)) @ Quaternion(turn @ axis, math.radians(roll)) @ turn @ rotation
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
        score += sum(max(0, elbow.y + 0.10) ** 2 for elbow in elbows.values()) * 500
        choices.append((score, roll, {s: round(v, 1) for s, v in angles.items()},
                        {s: tuple(round(v, 3) for v in e) for s, e in elbows.items()}))
    print("FLUID_PATH", frame, "HILT", tuple(round(v, 3) for v in p), "BEST", sorted(choices)[:3],
          "ROLL0", [row for row in choices if row[1] == 0])
