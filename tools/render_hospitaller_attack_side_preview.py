"""Render a side inspection loop from a saved full-body attack scene."""

import math
import os

import bpy
from mathutils import Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
label = os.environ.get("ATTACK", "overhead-strike")
prefix = f"hospitaller-140pct-{label}"
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, f"{prefix}.blend"))
scene = bpy.context.scene
camera = scene.camera
center = Vector((0, -0.2, 3.45))
direction = Vector((math.sin(1.2), -math.cos(1.2), 0.35)).normalized()
camera.location = center + direction * 18.0
camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()

for frame in range(1, 91):
    scene.frame_set(frame)
    if frame >= 12 and (frame - 12) % 3 == 0:
        scene.render.filepath = os.path.join(OUT, f"{prefix}-side-{frame:03d}.png")
        bpy.ops.render.render(write_still=True)
