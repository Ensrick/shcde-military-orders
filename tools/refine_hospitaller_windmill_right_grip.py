"""Orient the right palm around the hilt without changing the blade path."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = os.path.join(OUT, "hospitaller-windmill-diagonal-guided-hands-v4.blend")
PREFIX = os.environ.get("WINDMILL_PREFIX", "hospitaller-windmill-diagonal-regrip-v5")
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
right_target = bpy.data.objects["Right sword grip target"]
left_target = bpy.data.objects["Left sword grip target"]
parts = [bpy.data.objects[name] for name in
         ("SwordBlade_low", "SwordGuard_low", "SwordGrip_low", "SwordPommel_low")]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]
roll_keys = ((34, 0), (38, 20), (40, 35), (42, 45), (44, 60),
             (46, 70), (48, 60), (50, 48), (52, 68),
             (54, 80), (56, 90), (64, 90))


def roll_at(frame):
    for before, after in zip(roll_keys, roll_keys[1:]):
        if before[0] <= frame <= after[0]:
            t = (frame - before[0]) / (after[0] - before[0])
            return before[1] + (after[1] - before[1]) * t
    raise ValueError(frame)


source_pose = {}
for frame in range(34, 65):
    scene.frame_set(frame)
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - center).length)
    source_pose[frame] = (
        center, (tip - center).normalized(), right_target.location.copy(),
        right_target.rotation_quaternion.copy(), left_target.matrix_world.copy(),
        [part.matrix_world.copy() for part in parts])

for frame in range(34, 65):
    scene.frame_set(frame)
    (center, axis, location, rotation,
     left_matrix, part_matrices) = source_pose[frame]
    turn = Quaternion(axis, math.radians(roll_at(frame)))
    right_target.location = center + turn @ (location - center)
    right_target.rotation_quaternion = turn @ rotation
    right_target.keyframe_insert(data_path="location", frame=frame)
    right_target.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    bpy.context.view_layer.update()
    # Weapon parts share a hand-bone parent. Their per-frame local offsets
    # cancel only the palm rotation, preserving the existing rigid cut arc.
    for part, matrix in zip(parts, part_matrices):
        part.rotation_mode = "QUATERNION"
        part.matrix_world = matrix
        part.keyframe_insert(data_path="location", frame=frame)
        part.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    bpy.context.view_layer.update()
    left_target.matrix_world = left_matrix
    left_target.keyframe_insert(data_path="location", frame=frame)
    left_target.keyframe_insert(data_path="rotation_quaternion", frame=frame)

camera = scene.camera
look = Vector((0, -0.3, 3.35))
for view, angle in (("front", 0.0), ("threequarter", 0.65),
                    ("side", 1.2), ("rear-threequarter", 2.5)):
    if os.environ.get("PREVIEW_VIEW") not in (None, view):
        continue
    direction = Vector((math.sin(angle), -math.cos(angle), 0.35)).normalized()
    camera.location = look + direction * 18.0
    camera.rotation_euler = (look - camera.location).to_track_quat(
        "-Z", "Y").to_euler()
    camera.data.ortho_scale = 10.0
    for frame in range(12, 65, 2):
        scene.frame_set(frame)
        scene.render.filepath = os.path.join(OUT, f"{PREFIX}-{view}-{frame:03d}.png")
        bpy.ops.render.render(write_still=True)

scene.frame_set(34)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PREFIX}.blend"))
