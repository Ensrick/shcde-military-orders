"""Keep the windmill grip and right elbow outside during the cut."""

import math
import os

import bpy
from mathutils import Matrix, Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = os.path.join(OUT, "hospitaller-windmill-diagonal-lowered-hilt-v3.blend")
PREFIX = os.environ.get("WINDMILL_PREFIX", "hospitaller-windmill-diagonal-guided-hands-v4")
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
left_target = bpy.data.objects["Left sword grip target"]
right_pole = bpy.data.objects["Right elbow flat high-guard pole"]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]


def lerp_keys(keys, frame):
    for before, after in zip(keys, keys[1:]):
        if before[0] <= frame <= after[0]:
            t = (frame - before[0]) / (after[0] - before[0])
            return (Vector(before[1]).lerp(Vector(after[1]), t)
                    if isinstance(before[1], tuple)
                    else before[1] + (after[1] - before[1]) * t)
    raise ValueError(frame)


pole_keys = (
    (40, (-1.30, -0.80, 3.30)),
    (44, (-0.80, -0.25, 3.80)),
    (46, (-0.40, 0.00, 4.00)),
    (48, (0.00, 0.50, 4.00)),
    (50, (0.00, 0.00, 4.00)),
    (52, (0.00, 0.50, 4.00)),
    (54, (0.00, -0.50, 4.50)),
    (56, (0.00, -1.00, 4.00)),
    (64, (0.00, -1.00, 4.00)),
)
left_roll_keys = ((40, 0), (44, 30), (46, 50), (48, 65),
                  (50, 90), (52, 120), (54, 160), (56, 180), (64, 180))

source_pose = {}
for frame in range(40, 65):
    scene.frame_set(frame)
    original = left_target.matrix_world.copy()
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - center).length)
    source_pose[frame] = (original, (tip - center).normalized())

for frame in range(40, 65):
    scene.frame_set(frame)
    original, axis = source_pose[frame]
    point = original.translation.copy()
    rotation = Quaternion(axis, math.radians(lerp_keys(left_roll_keys, frame)))
    turn = (Matrix.Translation(point) @ rotation.to_matrix().to_4x4()
            @ Matrix.Translation(-point))
    left_target.matrix_world = turn @ original
    left_target.keyframe_insert(data_path="location", frame=frame)
    left_target.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    right_pole.location = lerp_keys(pole_keys, frame)
    right_pole.keyframe_insert(data_path="location", frame=frame)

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
