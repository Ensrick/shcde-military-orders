"""Render candidate edge-up loading poses from the approved body motion."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = os.path.join(OUT, "hospitaller-connected-overhead-cut-v6.blend")
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
target = bpy.data.objects["Right sword grip target"]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]


def sword_geometry():
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - center).length)
    return center, tip, (tip - center).normalized()


scene.frame_set(34)
held_center, _, held_axis = sword_geometry()
held_location = target.location.copy()
held_rotation = target.rotation_quaternion.copy()
scene.frame_set(40)
candidates = (
    ("out-back", (-0.8, 0.0, 3.8), (-0.4, -0.3, 0.87), 60),
    ("upright", (-0.8, 0.0, 3.6), (0.0, -0.3, 0.95), 60),
    ("compact", (-0.6, 0.0, 3.6), (-0.4, -0.3, 0.87), 60),
)
camera = scene.camera
look = Vector((0, -0.3, 3.4))
for name, center, axis, roll in candidates:
    axis = Vector(axis).normalized()
    turn = (Quaternion(axis, math.radians(roll))
            @ held_axis.rotation_difference(axis))
    target.location = Vector(center) + turn @ (held_location - held_center)
    target.rotation_quaternion = turn @ held_rotation
    target.keyframe_insert(data_path="location", frame=40)
    target.keyframe_insert(data_path="rotation_quaternion", frame=40)
    bpy.context.view_layer.update()
    actual_center, tip, _ = sword_geometry()
    print("CANDIDATE", name,
          "GRIP", tuple(round(v, 2) for v in actual_center),
          "TIP", tuple(round(v, 2) for v in tip))
    for view, angle in (("front", 0.0), ("threequarter", 0.65),
                        ("side", 1.2)):
        direction = Vector((math.sin(angle), -math.cos(angle), 0.35)).normalized()
        camera.location = look + direction * 18.0
        camera.rotation_euler = (look - camera.location).to_track_quat(
            "-Z", "Y").to_euler()
        camera.data.ortho_scale = 10.0
        scene.render.filepath = os.path.join(
            OUT, f"hospitaller-load-{name}-{view}.png")
        bpy.ops.render.render(write_still=True)
