"""Stage elbow travel before blade rotation in the high-guard transition."""

import math
import os

import bpy
from mathutils import Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = os.path.join(
    OUT, "hospitaller-diagonal-right-continuous-high-guard-trial.blend")
PREFIX = "hospitaller-diagonal-right-staged-high-guard-trial"
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
target = bpy.data.objects["Right sword grip target"]
right_pole = bpy.data.objects["Right elbow flat high-guard pole"]
left_pole = bpy.data.objects["Left elbow high-guard pole"]
scene.frame_set(12)
ready_rotation = target.rotation_quaternion.copy()
scene.frame_set(34)
held_rotation = target.rotation_quaternion.copy()
right_ready = Vector((0.05, 0.55, 3.95))
right_held = Vector((-0.5, 0.0, 3.3))
left_ready = Vector((0.0, 1.0, 4.0))
left_held = Vector((-1.0, -1.0, 4.0))

# Frame, right elbow travel, left elbow travel, blade rotation.
staging = (
    (1, 0.0, 0.0, 0.0),
    (12, 0.0, 0.0, 0.0),
    (20, 0.0, 0.0, 0.0),
    (22, 0.25, 0.50, 0.0),
    (24, 0.75, 1.00, 0.0),
    (28, 0.75, 1.00, 0.25),
    (30, 0.75, 1.00, 0.50),
    (32, 1.00, 1.00, 0.75),
    (34, 1.00, 1.00, 1.00),
    (40, 1.00, 1.00, 1.00),
    (42, 1.00, 1.00, 0.75),
    (44, 0.75, 1.00, 0.25),
    (46, 0.25, 0.50, 0.0),
    (48, 0.00, 0.00, 0.0),
    (52, 0.00, 0.00, 0.0),
    (90, 0.00, 0.00, 0.0),
)
for frame, right_fraction, left_fraction, blade_fraction in staging:
    scene.frame_set(frame)
    right_pole.location = right_ready.lerp(right_held, right_fraction)
    left_pole.location = left_ready.lerp(left_held, left_fraction)
    target.rotation_quaternion = ready_rotation.slerp(
        held_rotation, blade_fraction)
    right_pole.keyframe_insert(data_path="location", frame=frame)
    left_pole.keyframe_insert(data_path="location", frame=frame)
    target.keyframe_insert(data_path="rotation_quaternion", frame=frame)

camera = scene.camera
samples = (tuple(range(12, 53, 2)) if os.environ.get("PREVIEW_ALL") == "1" else
           (12, 20, 22, 24, 26, 28, 30, 32, 34, 40, 42, 44, 46, 48, 52))
for frame in samples:
    scene.frame_set(frame)
    for side in ("Right", "Left"):
        hand = rig.pose.bones[f"mixamorig:{side}Hand"]
        grip = bpy.data.objects[f"{side} sword grip target"]
        error = ((rig.matrix_world @ hand.tail)
                 - grip.matrix_world.translation).length
        print("GRIP", frame, side, round(error, 4))
    look = Vector((0, -0.2, 3.45))
    angle = 1.2
    direction = Vector((math.sin(angle), -math.cos(angle), 0.35)).normalized()
    camera.location = look + direction * 18.0
    camera.rotation_euler = (look - camera.location).to_track_quat(
        "-Z", "Y").to_euler()
    camera.data.ortho_scale = 10.0
    scene.render.filepath = os.path.join(OUT, f"{PREFIX}-side-{frame:03d}.png")
    bpy.ops.render.render(write_still=True)

scene.frame_set(34)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PREFIX}.blend"))
