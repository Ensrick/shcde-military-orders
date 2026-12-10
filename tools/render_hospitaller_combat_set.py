"""Render two consistent views of the complete attack-and-return set."""

import json
import math
import os

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
with open(os.path.join(OUT, "combat-recovery-manifest.json"), encoding="utf-8") as handle:
    manifest = json.load(handle)
for clip in manifest:
    if os.environ.get("COMBAT_CLIP") not in (None, clip["label"]):
        continue
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, clip["output"] + ".blend"))
    scene, camera = bpy.context.scene, bpy.context.scene.camera
    scene.render.resolution_x = scene.render.resolution_y = 480
    scene.render.resolution_percentage = 100
    look = Vector((0, -.1, 3.45))
    for view, angle in (("threequarter", .65), ("side", 1.2)):
        if os.environ.get("COMBAT_VIEW") not in (None, view):
            continue
        camera.location = look + Vector((math.sin(angle), -math.cos(angle), .25)).normalized() * 18
        camera.rotation_euler = (look - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera.data.ortho_scale = 8
        frames = (map(int, os.environ["COMBAT_FRAMES"].split(",")) if os.environ.get("COMBAT_FRAMES") else range(1, 129))
        for frame in frames:
            scene.frame_set(frame)
            scene.render.filepath = os.path.join(OUT, f'{clip["output"]}-{view}-{frame:03d}.png')
            bpy.ops.render.render(write_still=True)
