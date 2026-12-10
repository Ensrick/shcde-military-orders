"""Render the staged high guard without cape or mantle for rig inspection."""

import math
import os

import bpy
from mathutils import Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = os.path.join(OUT, "hospitaller-diagonal-right-staged-high-guard-trial.blend")
PREFIX = "hospitaller-diagonal-right-staged-uncloaked"

bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
for name in ("Hospitaller back cape", "Hospitaller shoulder mantle"):
    garment = bpy.data.objects[name]
    garment.hide_render = True
    garment.hide_viewport = True
    print("HIDDEN_FOR_PREVIEW", name)

camera = scene.camera
look = Vector((0, -0.2, 3.45))
views = (("front", 0.0), ("threequarter", 0.65), ("side", 1.2),
         ("rear-threequarter", 2.5))
for view, angle in views:
    if os.environ.get("PREVIEW_VIEW") not in (None, view):
        continue
    direction = Vector((math.sin(angle), -math.cos(angle), 0.35)).normalized()
    camera.location = look + direction * 18.0
    camera.rotation_euler = (look - camera.location).to_track_quat(
        "-Z", "Y").to_euler()
    camera.data.ortho_scale = 10.0
    for frame in range(12, 53, 2):
        scene.frame_set(frame)
        scene.render.filepath = os.path.join(
            OUT, f"{PREFIX}-{view}-{frame:03d}.png")
        bpy.ops.render.render(write_still=True)

scene.frame_set(34)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PREFIX}-preview.blend"))
