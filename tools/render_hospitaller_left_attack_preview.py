"""Render saved attack scenes without rebuilding their bone animation."""

import math
import os

import bpy
from mathutils import Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
PREFIX = os.environ.get("LEFT_ATTACK_PREFIX", "hospitaller-left-palm-attack-v7")
bpy.ops.wm.open_mainfile(filepath=os.environ.get("LEFT_ATTACK_SCENE") or os.path.join(OUT, PREFIX + ".blend"))
scene = bpy.context.scene
camera = scene.camera
look = Vector((0, -0.10, 3.45))
frames = (tuple(int(v) for v in os.environ["RENDER_FRAMES"].split(","))
          if os.environ.get("RENDER_FRAMES") else range(1, int(os.environ.get("RENDER_END", "96")) + 1))
for view, angle in (("front", 0), ("threequarter", 0.65), ("side", 1.2),
                    ("left-threequarter", -0.65), ("rear-threequarter", 2.5)):
    if os.environ.get("PREVIEW_VIEWS") and view not in os.environ["PREVIEW_VIEWS"].split(","):
        continue
    if os.environ.get("PREVIEW_VIEW") not in (None, view):
        continue
    camera.location = look + Vector((math.sin(angle), -math.cos(angle), 0.25)).normalized() * 18
    camera.rotation_euler = (look - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = 8
    for frame in frames:
        scene.frame_set(frame)
        scene.render.filepath = os.path.join(OUT, f"{PREFIX}-{view}-{frame:03d}.png")
        bpy.ops.render.render(write_still=True)
