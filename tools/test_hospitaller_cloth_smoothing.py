"""Compare post-simulation smoothing without changing cloth physics."""

import math
import os

import bpy
from mathutils import Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
bpy.ops.wm.open_mainfile(filepath=os.path.join(
    OUT, "hospitaller-ready-to-140pct-vertical-idle.blend"))
scene = bpy.context.scene
camera = scene.camera
factor = float(os.environ.get("SMOOTH_FACTOR", "0.5"))
iterations = int(os.environ.get("SMOOTH_ITERATIONS", "3"))
label = os.environ.get("SMOOTH_LABEL", "medium")
prefix = f"hospitaller-cloth-smooth-{label}"

for name in ("Hospitaller back cape", "Hospitaller shoulder mantle"):
    garment = bpy.data.objects[name]
    pin_group = garment.vertex_groups["Cape neckline pins" if "cape" in name
                                     else "Mantle neckline and shoulder pins"]
    smooth_group = garment.vertex_groups.new(name="Cloth wrinkle smoothing")
    for vertex in garment.data.vertices:
        try:
            weight = 1.0 - pin_group.weight(vertex.index)
        except RuntimeError:
            weight = 1.0
        if weight > 0:
            smooth_group.add([vertex.index], weight, "REPLACE")
    smooth = garment.modifiers.new("Post-cloth wrinkle smoothing", "SMOOTH")
    smooth.factor = factor
    smooth.iterations = iterations
    smooth.vertex_group = smooth_group.name
    garment.modifiers.move(len(garment.modifiers) - 1, 1)


def render(frame, angle, suffix):
    center = Vector((0, 0, 2.3))
    direction = Vector((math.sin(angle), -math.cos(angle), 0.35)).normalized()
    camera.location = center + direction * 18.0
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = 8.6
    scene.render.filepath = os.path.join(OUT, f"{prefix}-{frame:03d}-{suffix}.png")
    bpy.ops.render.render(write_still=True)


full_preview = os.environ.get("FULL_PREVIEW") == "1"
for frame in range(1, 106):
    scene.frame_set(frame)
    if frame in (55, 75, 95, 105) or (full_preview and frame >= 55 and frame % 2 == 1):
        render(frame, 0.2, "front")
        if frame in (55, 75, 95, 105):
            render(frame, 1.2, "side")

scene.frame_set(105)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{prefix}.blend"))
print("CLOTH_SMOOTH", factor, iterations, label)
