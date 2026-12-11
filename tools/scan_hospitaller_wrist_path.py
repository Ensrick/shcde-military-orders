"""Inspect elbow-pole alternatives without saving changes to the trial."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
bpy.ops.wm.open_mainfile(filepath=os.environ.get("WRIST_SCENE") or os.path.join(
    OUT, "hospitaller-left-hip-cut-v2.blend"))
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
for frame in (float(v) for v in os.environ.get("WRIST_FRAMES", "56,57,58,59,60,61").split(",")):
    scene.frame_set(int(frame), subframe=frame % 1)
    for side, name in (("Right", "Right elbow flat high-guard pole"),
                       ("Left", "Left elbow high-guard pole")):
        pole = bpy.data.objects[name]
        held = pole.location.copy()
        arm = rig.pose.bones[f"mixamorig:{side}Arm"]
        fore = rig.pose.bones[f"mixamorig:{side}ForeArm"]
        hand = rig.pose.bones[f"mixamorig:{side}Hand"]
        shoulder = rig.matrix_world @ arm.head
        wrist = rig.matrix_world @ hand.head
        old_elbow = rig.matrix_world @ arm.tail
        axis = (wrist - shoulder).normalized()
        origin = shoulder.lerp(wrist, 0.5)
        radial = held - origin
        radial -= axis * radial.dot(axis)
        radial.normalize()
        neutral = wrist - (rig.matrix_world @ hand.matrix).to_quaternion() @ Vector((0, fore.length, 0))
        residual = (neutral - shoulder).length - arm.length
        choices = []
        for angle in range(-180, 180, 5):
            pole.location = origin + (Quaternion(axis, math.radians(angle)) @ radial) * 1.5
            bpy.context.view_layer.update()
            elbow = rig.matrix_world @ arm.tail
            alignment = math.degrees((fore.tail - fore.head).angle(hand.tail - hand.head))
            choices.append((alignment, angle, tuple(round(v, 3) for v in elbow),
                            round((elbow - old_elbow).length, 3)))
        print("WRIST_PATH", frame, side, "NEUTRAL", tuple(round(v, 3) for v in neutral),
              "REACH_RESIDUAL", round(residual, 3), "BEST", sorted(choices)[:5])
        pole.location = held
        bpy.context.view_layer.update()
