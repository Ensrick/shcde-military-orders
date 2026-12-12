"""Compare existing reviewed preparation to the cut's initial guard."""

import json
import os

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")


def pose(prefix, frame):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, prefix + ".blend"))
    bpy.context.scene.frame_set(frame)
    rig = bpy.data.objects["Templar"]
    return {b.name: (rig.matrix_world @ b.matrix).copy() for b in rig.pose.bones}


target = pose("hospitaller-shoulder-led-cut-v2", 34)
guard = pose("hospitaller-following-gaze-guard-trial", 34)
for name, matrix in target.items():
    other = guard[name]
    position = (matrix.translation - other.translation).length
    angle = matrix.to_quaternion().rotation_difference(other.to_quaternion()).angle * 180 / 3.141592653589793
    angle = min(angle, 360 - angle)
    if position > .0001 or angle > .1:
        print(name, position, angle)
