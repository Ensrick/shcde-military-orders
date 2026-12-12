"""Build a high, body-led diagonal guard with the left elbow behind."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = os.path.join(OUT, "hospitaller-diagonal-right-flatter-prep-trial.blend")
PREFIX = "hospitaller-diagonal-right-high-guard-trial"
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
baseline_center = Vector((-0.48, -0.90, 3.75))
baseline_axis = Vector((0, -math.sqrt(1 - 0.55 ** 2), 0.55))
held_center = Vector((-0.65, -0.25, 4.10))
held_axis = Vector((0, -math.sqrt(1 - 0.70 ** 2), 0.70))
held_location = baseline_location + held_center - baseline_center
held_rotation = (baseline_axis.rotation_difference(held_axis)
                 @ baseline_rotation)

pole = bpy.data.objects.new("Left elbow high-guard pole", None)
scene.collection.objects.link(pole)
pole.empty_display_size = 0.10
left_constraint = rig.pose.bones["mixamorig:LeftHand"].constraints[
    "Two-handed Norman sword grip"]
left_constraint.pole_target = pole
left_constraint.pole_angle = math.radians(-105)
ready_pole = Vector((1.0, -1.0, 4.0))
held_pole = Vector((0.2, 0.3, 3.3))

for frame, fraction, extra_turn in (
        (1, 0.0, 0.0), (12, 0.0, 0.0),
        (22, 0.5, -5.0), (34, 1.0, -10.0),
        (40, 1.0, -10.0), (52, 0.0, 0.0),
        (90, 0.0, 0.0)):
    scene.frame_set(frame)
    pole.location = ready_pole.lerp(held_pole, fraction)
    pole.keyframe_insert(data_path="location", frame=frame)
    if frame in (22, 34, 40):
        target.location = ready_location.lerp(held_location, fraction)
        target.rotation_quaternion = ready_rotation.slerp(
            held_rotation, fraction)
        target.keyframe_insert(data_path="location", frame=frame)
        target.keyframe_insert(data_path="rotation_quaternion", frame=frame)
        for name, share in (("Hips", 0.35), ("Spine1", 0.65)):
            bone = rig.pose.bones[f"mixamorig:{name}"]
            rest = bone.bone.matrix_local.to_quaternion()
            local_turn = (rest.inverted()
                          @ Quaternion((0, 0, 1),
                                       math.radians(extra_turn * share))
                          @ rest)
            bone.rotation_quaternion = local_turn @ bone.rotation_quaternion
            bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)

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
