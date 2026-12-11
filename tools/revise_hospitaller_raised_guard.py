"""Raise the cross-body guard and add shoulder turn in a separate trial."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = os.path.join(OUT, "hospitaller-head-forward-spaced-grip-trial.blend")
PREFIX = "hospitaller-raised-shoulder-guard-trial"
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
target = bpy.data.objects["Right sword grip target"]
spine = rig.pose.bones["mixamorig:Spine2"]
head = rig.pose.bones["mixamorig:Head"]
neck = rig.pose.bones["mixamorig:Neck"]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]


def blade_geometry():
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - center).length)
    return center, tip, (tip - center).normalized()


scene.frame_set(12)
ready_head_world = (rig.matrix_world @ head.matrix).to_quaternion()
weights = {1: 0, 12: 0, 20: 0, 22: 0.12, 24: 0.30, 26: 0.50,
           28: 0.70, 30: 0.85, 32: 0.95, 34: 1.0, 40: 1.0,
           42: 0.80, 44: 0.55, 46: 0.25, 48: 0, 52: 0, 90: 0}
frames = sorted(set(weights) | set(range(12, 53)))
old_pose = {}
for frame in frames:
    scene.frame_set(frame)
    old_pose[frame] = (target.location.copy(), target.rotation_quaternion.copy(),
                       spine.rotation_quaternion.copy(),
                       neck.rotation_quaternion.copy(),
                       head.rotation_quaternion.copy())

scene.frame_set(34)
old_axis = blade_geometry()[2]
new_axis = Vector((0, -math.sqrt(1 - 0.04 ** 2), 0.04))
rotation_delta = old_axis.rotation_difference(new_axis)
location_delta = Vector((0, 0, 0.12))
rest = spine.bone.matrix_local.to_quaternion()
shoulder_turn = (rest.inverted() @ Quaternion((0, 0, 1), math.radians(-5))
                 @ rest)


def blend_weight(frame):
    if frame in weights:
        return weights[frame]
    before = max(key for key in weights if key < frame)
    after = min(key for key in weights if key > frame)
    fraction = (frame - before) / (after - before)
    return weights[before] * (1 - fraction) + weights[after] * fraction


identity = Quaternion((1, 0, 0, 0))
for frame in frames:
    scene.frame_set(frame)
    old_location, old_rotation, old_spine, old_neck, old_head = old_pose[frame]
    weight = blend_weight(frame)
    target.location = old_location + location_delta * weight
    target.rotation_quaternion = (identity.slerp(rotation_delta, weight)
                                  @ old_rotation)
    spine.rotation_quaternion = (identity.slerp(shoulder_turn, weight)
                                 @ old_spine)
    target.keyframe_insert(data_path="location", frame=frame)
    target.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    spine.keyframe_insert(data_path="rotation_quaternion", frame=frame)

    neck.rotation_quaternion = old_neck
    head.rotation_quaternion = old_head
    bpy.context.view_layer.update()
    current_head = (rig.matrix_world @ head.matrix).to_quaternion()
    yaw = (current_head @ ready_head_world.inverted()).to_euler("XYZ").z
    current_neck = (rig.matrix_world @ neck.matrix).to_quaternion()
    neck_turn = Quaternion((0, 0, 1), -yaw * 0.6)
    neck.rotation_quaternion = (old_neck @ current_neck.inverted()
                                @ neck_turn @ current_neck)
    bpy.context.view_layer.update()
    current_head = (rig.matrix_world @ head.matrix).to_quaternion()
    head.rotation_quaternion = (old_head @ current_head.inverted()
                                @ ready_head_world)
    neck.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    head.keyframe_insert(data_path="rotation_quaternion", frame=frame)

camera = scene.camera
look = Vector((0, -0.2, 3.45))
for view, angle in (("front", 0.0), ("threequarter", 0.65),
                    ("side", 1.2), ("rear-threequarter", 2.5)):
    if os.environ.get("PREVIEW_VIEW") not in (None, view):
        continue
    direction = Vector((math.sin(angle), -math.cos(angle), 0.35)).normalized()
    camera.location = look + direction * 18.0
    camera.rotation_euler = (look - camera.location).to_track_quat(
        "-Z", "Y").to_euler()
    camera.data.ortho_scale = 10.0
    for frame in range(12, 53, 2):
        scene.frame_set(frame)
        scene.render.filepath = os.path.join(OUT, f"{PREFIX}-{view}-{frame:03d}.png")
        bpy.ops.render.render(write_still=True)

scene.frame_set(34)
center, tip, axis = blade_geometry()
head_world = (rig.matrix_world @ head.matrix).to_quaternion()
print("HELD_GRIP", tuple(round(v, 3) for v in center))
print("HELD_TIP", tuple(round(v, 3) for v in tip))
print("HELD_AXIS", tuple(round(v, 3) for v in axis))
print("HEAD_RESIDUAL_DEG", round(math.degrees(
    (head_world @ ready_head_world.inverted()).angle), 3))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PREFIX}.blend"))
