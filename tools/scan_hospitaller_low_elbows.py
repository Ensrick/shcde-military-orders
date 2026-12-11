"""Measure lower elbow solutions before changing the fixed-grip cut."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
PATH = os.environ.get("LOW_ELBOW_SCENE") or os.path.join(
    OUT, "hospitaller-centered-crouching-cut-v3.blend")
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
pivot = bpy.data.objects["Overhead sword and fixed grips"]


def measure(side):
    upper = rig.pose.bones[f"mixamorig:{side}Arm"]
    hand = rig.pose.bones[f"mixamorig:{side}Hand"]
    relative = hand.parent.matrix.inverted() @ hand.matrix
    rest = hand.parent.bone.matrix_local.inverted() @ hand.bone.matrix_local
    rotation = (rest.inverted() @ relative).to_quaternion()
    twist = Quaternion((rotation.w, 0, rotation.y, 0)).normalized()
    swing = math.degrees((rotation @ twist.inverted()).angle)
    return rig.matrix_world @ upper.tail, swing


for frame in tuple(int(v) for v in os.environ.get("LOW_ELBOW_FRAMES", "60,62,66").split(",")):
    scene.frame_set(frame)
    held = pivot.location.copy()
    abdomen = rig.matrix_world @ rig.pose.bones["mixamorig:Spine1"].head
    for dy in (0, -0.15, -0.30):
        pivot.location = held + Vector((0, dy, 0))
        bpy.context.view_layer.update()
        for side, name in (("Right", "Right elbow flat high-guard pole"),
                           ("Left", "Left elbow high-guard pole")):
            pole = bpy.data.objects[name]
            upper = rig.pose.bones[f"mixamorig:{side}Arm"]
            hand = rig.pose.bones[f"mixamorig:{side}Hand"]
            shoulder = rig.matrix_world @ upper.head
            wrist = rig.matrix_world @ hand.head
            axis = (wrist - shoulder).normalized()
            origin = shoulder.lerp(wrist, 0.5)
            radial = axis.cross(Vector((0, 0, 1))).normalized()
            choices = []
            for angle in range(0, 360, 3):
                pole.location = origin + Quaternion(axis, math.radians(angle)) @ radial * 1.5
                bpy.context.view_layer.update()
                elbow, swing = measure(side)
                score = abs(elbow.z - (abdomen.z + 0.12)) * 100
                score += max(0, swing - 60) ** 2 * 0.06
                score += max(0, elbow.y - abdomen.y - 0.18) * 100
                choices.append((score, angle, elbow.copy(), swing))
            choices.sort(key=lambda row: row[0])
            print("LOW_SCAN", frame, side, "HILT_Y_OFFSET", dy,
                  "STOMACH_Z", round(abdomen.z, 3))
            for score, angle, elbow, swing in choices[:4]:
                print("CHOICE", round(score, 1), angle,
                      "ELBOW", tuple(round(v, 3) for v in elbow),
                      "WRIST", round(swing, 1))
