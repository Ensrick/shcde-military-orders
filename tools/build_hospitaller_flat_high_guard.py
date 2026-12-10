"""Level the high guard using guided bends at both elbows."""

import math
import os

import bpy
from mathutils import Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = os.path.join(OUT, "hospitaller-diagonal-right-high-guard-trial.blend")
PREFIX = "hospitaller-diagonal-right-flat-high-guard-trial"
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
target = bpy.data.objects["Right sword grip target"]
scene.frame_set(12)
ready_location = target.location.copy()
ready_rotation = target.rotation_quaternion.copy()
scene.frame_set(34)
high_location = target.location.copy()
high_rotation = target.rotation_quaternion.copy()
high_axis = Vector((0, -math.sqrt(1 - 0.70 ** 2), 0.70))
flat_axis = Vector((0, -math.sqrt(1 - 0.40 ** 2), 0.40))
held_location = high_location + Vector((0.10, -0.15, 0.0))
held_rotation = high_axis.rotation_difference(flat_axis) @ high_rotation

pole = bpy.data.objects.new("Right elbow flat high-guard pole", None)
scene.collection.objects.link(pole)
pole.empty_display_size = 0.10
right_constraint = rig.pose.bones["mixamorig:RightHand"].constraints[
    "Two-handed Norman sword grip"]
right_constraint.pole_target = pole
right_constraint.pole_angle = math.radians(30)
ready_pole = Vector((0.05, 0.55, 3.95))
held_pole = Vector((-0.5, 0.0, 3.3))

for frame, fraction in ((1, 0.0), (12, 0.0), (22, 0.5),
                        (34, 1.0), (40, 1.0), (52, 0.0), (90, 0.0)):
    scene.frame_set(frame)
    pole.location = ready_pole.lerp(held_pole, fraction)
    pole.keyframe_insert(data_path="location", frame=frame)
    if frame in (22, 34, 40):
        target.location = ready_location.lerp(held_location, fraction)
        target.rotation_quaternion = ready_rotation.slerp(
            held_rotation, fraction)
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
        look = Vector((0, -0.2, 3.45))
        direction = Vector((math.sin(angle), -math.cos(angle), 0.35)).normalized()
        camera.location = look + direction * 18.0
        camera.rotation_euler = (look - camera.location).to_track_quat(
            "-Z", "Y").to_euler()
        camera.data.ortho_scale = 10.0
        scene.render.filepath = os.path.join(OUT, f"{PREFIX}-{view}-{frame:03d}.png")
        bpy.ops.render.render(write_still=True)

scene.frame_set(34)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PREFIX}.blend"))
