"""Render close views and report arm joint positions for a diagonal guard."""

import math
import os

import bpy
from mathutils import Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = os.environ.get("JOINT_SCENE") or os.path.join(
    OUT, "hospitaller-diagonal-right-flatter-prep-trial.blend")
PREFIX = os.environ.get("CLOSEUP_PREFIX", "hospitaller-diagonal-right-flatter-prep")
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
scene.frame_set(34)
rig = bpy.data.objects["Templar"]
for side in ("Right", "Left"):
    print("SIDE", side)
    for part in ("Shoulder", "Arm", "ForeArm", "Hand"):
        bone = rig.pose.bones.get(f"mixamorig:{side}{part}")
        if bone:
            head = rig.matrix_world @ bone.head
            tail = rig.matrix_world @ bone.tail
            print(part, "head", tuple(round(v, 3) for v in head),
                  "tail", tuple(round(v, 3) for v in tail))

camera = scene.camera
center = Vector((0, -0.32, 4.03))
for label, angle, height in (("front", 0.0, 0.10),
                             ("left", -0.95, 0.12),
                             ("right", 0.95, 0.12),
                             ("side", 1.55, 0.15),
                             ("above", 0.8, 0.80)):
    direction = Vector((math.sin(angle), -math.cos(angle), height)).normalized()
    camera.location = center + direction * 14.0
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = 3.9
    scene.render.filepath = os.path.join(OUT, f"{PREFIX}-close-{label}.png")
    bpy.ops.render.render(write_still=True)
