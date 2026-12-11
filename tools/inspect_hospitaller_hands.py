"""Inspect finger pose data in the purchased static Templar files."""

import os

import bpy


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "out", "source", "crusader-knights")
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
for path in (
    os.path.join(SOURCE, "Templar-Pose.blend"),
    os.path.join(SOURCE, "Templar-A-Pose.blend"),
    os.path.join(OUT, "hospitaller-norman-170pct-guard-plus60.blend"),
):
    bpy.ops.wm.open_mainfile(filepath=path)
    rig = bpy.data.objects["Templar"]
    print("FILE", os.path.basename(path))
    for side in ("Right", "Left"):
        for bone in rig.pose.bones:
            if bone.name.startswith(f"mixamorig:{side}Hand"):
                print("FINGER", bone.name,
                      "mode", bone.rotation_mode,
                      "quat", tuple(round(x, 3) for x in bone.rotation_quaternion),
                      "euler", tuple(round(x, 3) for x in bone.rotation_euler))
