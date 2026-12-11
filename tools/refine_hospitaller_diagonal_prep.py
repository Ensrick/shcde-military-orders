"""Retarget the diagonal guard to a reachable two-handed preparation."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = os.path.join(OUT, "hospitaller-hand-driven-diagonal-from-right-prep-trial.blend")
VARIANT = os.environ.get("PREP_VARIANT", "raised")
PREFIX = f"hospitaller-diagonal-right-{VARIANT}-prep-trial"
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
target = bpy.data.objects["Right sword grip target"]
scene.frame_set(12)
ready_location = target.location.copy()
ready_rotation = target.rotation_quaternion.copy()
scene.frame_set(34)
baseline_location = target.location.copy()
baseline_rotation = target.rotation_quaternion.copy()
baseline_center = Vector((-0.48, -0.58, 4.08))
baseline_axis = Vector((0.0, -0.82, 0.57)).normalized()
if VARIANT == "flatter":
    center = Vector((-0.48, -0.90, 3.75))
    pitch = 0.55
    roll = 0
else:
    center = Vector((-0.58, -0.68, 3.92))
    pitch = 0.72
    roll = -15
axis = Vector((0.0, -math.sqrt(1 - pitch ** 2), pitch))
held_location = baseline_location + center - baseline_center
held_rotation = (Quaternion(axis, math.radians(roll))
                 @ baseline_axis.rotation_difference(axis)
                 @ baseline_rotation)

for frame, fraction in ((22, 0.5), (34, 1.0), (40, 1.0)):
    scene.frame_set(frame)
    target.location = ready_location.lerp(held_location, fraction)
    target.rotation_quaternion = ready_rotation.slerp(held_rotation, fraction)
    target.keyframe_insert(data_path="location", frame=frame)
    target.keyframe_insert(data_path="rotation_quaternion", frame=frame)

camera = scene.camera
for frame in (12, 22, 28, 34, 40, 46, 52):
    scene.frame_set(frame)
    for side in ("Right", "Left"):
        hand = rig.pose.bones[f"mixamorig:{side}Hand"]
        grip = bpy.data.objects[f"{side} sword grip target"]
        error = ((rig.matrix_world @ hand.tail)
                 - grip.matrix_world.translation).length
        print("GRIP", frame, side, round(error, 4))
    for view, angle in (("front", 0.2), ("side", 1.2)):
        center_look = Vector((0, -0.2, 3.45))
        direction = Vector((math.sin(angle), -math.cos(angle), 0.35)).normalized()
        camera.location = center_look + direction * 18.0
        camera.rotation_euler = (center_look - camera.location).to_track_quat(
            "-Z", "Y").to_euler()
        camera.data.ortho_scale = 10.0
        scene.render.filepath = os.path.join(OUT, f"{PREFIX}-{view}-{frame:03d}.png")
        bpy.ops.render.render(write_still=True)

scene.frame_set(34)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PREFIX}.blend"))
