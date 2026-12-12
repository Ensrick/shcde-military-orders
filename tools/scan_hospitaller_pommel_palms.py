"""Find open palm orientations for a two-hand pommel rest."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
bpy.ops.wm.open_mainfile(filepath=os.path.join(
    OUT, "hospitaller-pommel-idle-lowered-trial.blend"))
rig = bpy.data.objects["Templar"]
bpy.data.objects["Right sword grip target"].location += Vector((0.15, 0, 0.03))
bpy.data.objects["Left sword grip target"].location += Vector((-0.16, 0, -0.11))
bpy.context.view_layer.update()

for side, desired_normal, desired_palm in (
    ("Right", Vector((0, 0, 1)), Vector((0, -0.94, 2.90))),
    ("Left", Vector((0, 0, 1)), Vector((0, -0.94, 3.02))),
):
    hand = rig.pose.bones[f"mixamorig:{side}Hand"]
    forearm = rig.pose.bones[f"mixamorig:{side}ForeArm"]
    original = hand.rotation_quaternion.copy()
    rows = []
    for x in range(-90, 91, 30):
        for y in range(-90, 91, 30):
            for z in range(-90, 91, 30):
                delta = (Quaternion((1, 0, 0), math.radians(x))
                         @ Quaternion((0, 1, 0), math.radians(y))
                         @ Quaternion((0, 0, 1), math.radians(z)))
                hand.rotation_quaternion = delta @ original
                bpy.context.view_layer.update()
                wrist = rig.matrix_world @ hand.head
                index = rig.matrix_world @ rig.pose.bones[
                    f"mixamorig:{side}HandIndex1"].head
                pinky = rig.matrix_world @ rig.pose.bones[
                    f"mixamorig:{side}HandPinky1"].head
                palm = wrist.lerp((index + pinky) / 2, 0.7)
                normal = (index - wrist).cross(pinky - wrist).normalized()
                normal_error = math.degrees(math.acos(max(-1, min(1, normal.dot(
                    desired_normal)))))
                wrist_angle = math.degrees((forearm.tail - forearm.head).angle(
                    hand.tail - hand.head))
                score = (normal_error + 2 * max(0, wrist_angle - 20)
                         + 30 * (palm - desired_palm).length)
                rows.append((round(score, 2), (x, y, z), round(normal_error, 1),
                             round(wrist_angle, 1),
                             tuple(round(v, 2) for v in palm),
                             tuple(round(v, 2) for v in normal)))
    hand.rotation_quaternion = original
    bpy.context.view_layer.update()
    print("PALM_SCAN", side, "(score, local_xyz_deg, normal_error, wrist_angle, palm, normal)")
    for row in sorted(rows)[:12]:
        print("PALM_SCAN", row)
