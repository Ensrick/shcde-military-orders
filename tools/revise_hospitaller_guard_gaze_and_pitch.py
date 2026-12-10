"""Lower the guard point slightly and let the head follow part of the turn."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = os.path.join(OUT, "hospitaller-outside-elbow-guard-trial.blend")
PREFIX = "hospitaller-following-gaze-guard-trial"
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
target = bpy.data.objects["Right sword grip target"]
neck = rig.pose.bones["mixamorig:Neck"]
head = rig.pose.bones["mixamorig:Head"]
right_shoulder = rig.pose.bones["mixamorig:RightShoulder"]
left_shoulder = rig.pose.bones["mixamorig:LeftShoulder"]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]


def sword_geometry():
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - center).length)
    return center, tip, (tip - center).normalized()


def shoulder_heading():
    right = rig.matrix_world @ right_shoulder.head
    left = rig.matrix_world @ left_shoulder.head
    side = right - left
    return math.atan2(side.y, side.x)


scene.frame_set(12)
ready_head_world = (rig.matrix_world @ head.matrix).to_quaternion()
ready_shoulder_heading = shoulder_heading()
old_pose = {}
for frame in range(12, 53):
    scene.frame_set(frame)
    old_pose[frame] = (target.location.copy(),
                       target.rotation_quaternion.copy(),
                       neck.rotation_quaternion.copy(),
                       head.rotation_quaternion.copy())

scene.frame_set(34)
old_axis = sword_geometry()[2]
new_axis = Vector((0, -math.sqrt(1 - 0.03 ** 2), -0.03))
rotation_delta = old_axis.rotation_difference(new_axis)
identity = Quaternion((1, 0, 0, 0))
weights = {12: 0, 20: 0, 22: 0.25, 24: 0.55, 26: 0.80,
           28: 1.0, 34: 1.0, 40: 1.0, 52: 1.0}


def weight_at(frame):
    if frame in weights:
        return weights[frame]
    before = max(key for key in weights if key < frame)
    after = min(key for key in weights if key > frame)
    t = (frame - before) / (after - before)
    return weights[before] * (1 - t) + weights[after] * t


for frame in range(12, 53):
    scene.frame_set(frame)
    old_location, old_rotation, old_neck, old_head = old_pose[frame]
    target.location = old_location + Vector((-0.06, 0, 0)) * weight_at(frame)
    target.rotation_quaternion = (identity.slerp(rotation_delta, weight_at(frame))
                                  @ old_rotation)
    target.keyframe_insert(data_path="location", frame=frame)
    target.keyframe_insert(data_path="rotation_quaternion", frame=frame)

    shoulder_yaw = shoulder_heading() - ready_shoulder_heading
    shoulder_yaw = (shoulder_yaw + math.pi) % (2 * math.pi) - math.pi
    desired_head_world = (Quaternion((0, 0, 1), shoulder_yaw * 0.25)
                          @ ready_head_world)
    neck.rotation_quaternion = old_neck
    head.rotation_quaternion = old_head
    bpy.context.view_layer.update()
    current_head = (rig.matrix_world @ head.matrix).to_quaternion()
    correction_yaw = (current_head @ desired_head_world.inverted()).to_euler("XYZ").z
    current_neck = (rig.matrix_world @ neck.matrix).to_quaternion()
    neck_turn = Quaternion((0, 0, 1), -correction_yaw * 0.6)
    neck.rotation_quaternion = (old_neck @ current_neck.inverted()
                                @ neck_turn @ current_neck)
    bpy.context.view_layer.update()
    current_head = (rig.matrix_world @ head.matrix).to_quaternion()
    head.rotation_quaternion = (old_head @ current_head.inverted()
                                @ desired_head_world)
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
center, tip, axis = sword_geometry()
head_yaw = ((rig.matrix_world @ head.matrix).to_quaternion()
            @ ready_head_world.inverted()).to_euler("XYZ").z
shoulder_yaw = shoulder_heading() - ready_shoulder_heading
shoulder_yaw = (shoulder_yaw + math.pi) % (2 * math.pi) - math.pi
print("HELD_GRIP", tuple(round(v, 3) for v in center))
print("HELD_TIP", tuple(round(v, 3) for v in tip))
print("HELD_AXIS", tuple(round(v, 3) for v in axis))
print("HEAD_YAW_DEG", round(math.degrees(head_yaw), 2))
print("SHOULDER_YAW_DEG", round(math.degrees(shoulder_yaw), 2))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PREFIX}.blend"))
