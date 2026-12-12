"""Test fewer cape rows while preserving its vertical fold columns."""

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
cape = bpy.data.objects["Hospitaller back cape"]
old = cape.data
columns = 41
if len(old.vertices) != 33 * columns:
    raise RuntimeError("Unexpected cape topology")
rows = (0, 2, 4, 6, 8, 11, 14, 17, 20, 23, 26, 29, 32)
indices = [row * columns + column for row in rows for column in range(columns)]
positions = [old.vertices[index].co.copy() for index in indices]
faces = []
for row in range(len(rows) - 1):
    for column in range(columns - 1):
        i = row * columns + column
        faces.append((i, i + 1, i + columns + 1, i + columns))

old_uv = {}
old_layer = old.uv_layers.active
for polygon in old.polygons:
    for loop_index in polygon.loop_indices:
        old_uv[old.loops[loop_index].vertex_index] = old_layer.data[loop_index].uv.copy()

new = bpy.data.meshes.new("Hospitaller cape coarse vertical grid")
new.from_pydata(positions, [], faces)
new.update()
for material in old.materials:
    new.materials.append(material)
layer = new.uv_layers.new(name=old_layer.name)
for polygon in new.polygons:
    polygon.use_smooth = True
    for loop_index in polygon.loop_indices:
        new_index = new.loops[loop_index].vertex_index
        layer.data[loop_index].uv = old_uv[indices[new_index]]

pins = cape.vertex_groups["Cape neckline pins"]
weights = []
for index in indices:
    try:
        weights.append(pins.weight(index))
    except RuntimeError:
        weights.append(0.0)
cape.data = new
for index, weight in enumerate(weights):
    if weight > 0:
        pins.add([index], weight, "REPLACE")


def render(frame, angle, suffix):
    center = Vector((0, 0, 2.3))
    direction = Vector((math.sin(angle), -math.cos(angle), 0.35)).normalized()
    camera.location = center + direction * 18.0
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = 8.6
    scene.render.filepath = os.path.join(
        OUT, f"hospitaller-coarse-cape-{frame:03d}-{suffix}.png")
    bpy.ops.render.render(write_still=True)


for frame in range(1, 106):
    scene.frame_set(frame)
    if frame in (55, 75, 95, 105):
        render(frame, 0.2, "front")
        render(frame, 1.2, "side")

scene.frame_set(105)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(
    OUT, "hospitaller-coarse-cape.blend"))
print("CAPE_TOPOLOGY", len(old.vertices), len(new.vertices))
