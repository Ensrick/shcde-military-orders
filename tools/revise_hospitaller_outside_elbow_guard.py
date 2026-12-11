"""Turn hips and chest before lifting the right elbow into an outside guard."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = os.path.join(OUT, "hospitaller-raised-shoulder-guard-trial.blend")
PREFIX = "hospitaller-outside-elbow-guard-trial"
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
scene.frame_end = 52
rig = bpy.data.objects["Templar"]
target = bpy.data.objects["Right sword grip target"]
body = {name: rig.pose.bones[f"mixamorig:{name}"]
        for name in ("Hips", "Spine1", "Spine2")}
neck = rig.pose.bones["mixamorig:Neck"]
head = rig.pose.bones["mixamorig:Head"]
right_foot = bpy.data.objects["Right planted foot target"]
right_pole = bpy.data.objects["Right elbow flat high-guard pole"]
left_pole = bpy.data.objects["Left elbow high-guard pole"]

scene.frame_set(12)
ready_head_world = (rig.matrix_world @ head.matrix).to_quaternion()
old_pose = {}
for frame in range(12, 41):
    scene.frame_set(frame)
    old_pose[frame] = {
        "target": target.location.copy(),
        "target_rot": target.rotation_quaternion.copy(),
        "body": {name: bone.rotation_quaternion.copy()
                 for name, bone in body.items()},
        "neck": neck.rotation_quaternion.copy(),
        "head": head.rotation_quaternion.copy(),
        "root": rig.location.copy(),
        "foot": right_foot.location.copy(),
        "right_pole": right_pole.location.copy(),
        "left_pole": left_pole.location.copy(),
    }

weights = {12: 0, 20: 0, 22: 0.25, 24: 0.55, 26: 0.80,
           28: 1.0, 34: 1.0, 40: 1.0, 52: 1.0}
right_pole_path = {
    20: Vector((0.05, 0.55, 3.95)),
    22: Vector((0.5, -1.0, 3.5)),
    24: Vector((0.5, -0.5, 3.0)),
    25: Vector((0.5, -1.0, 2.5)),
    26: Vector((0.0, -1.0, 2.5)),
    27: Vector((0.0, 0.0, 2.5)),
    28: Vector((-0.5, -0.5, 2.5)),
    30: Vector((-0.75, -0.75, 2.75)),
    34: Vector((-1.0, -1.0, 3.0)),
    40: Vector((-1.0, -1.0, 3.0)),
    52: Vector((-1.0, -1.0, 3.0)),
}


def weight_at(frame):
    if frame in weights:
        return weights[frame]
    before = max(key for key in weights if key < frame)
    after = min(key for key in weights if key > frame)
    t = (frame - before) / (after - before)
    return weights[before] * (1 - t) + weights[after] * t


def pole_at(frame, original):
    if frame <= 20:
        return original
    if frame in right_pole_path:
        return right_pole_path[frame]
    before = max(key for key in right_pole_path if key < frame)
    after = min(key for key in right_pole_path if key > frame)
    t = (frame - before) / (after - before)
    return right_pole_path[before].lerp(right_pole_path[after], t)


for frame in range(12, 53):
    scene.frame_set(frame)
    old = old_pose[min(frame, 40)]
    weight = weight_at(frame)
    target.location = old["target"] + Vector((-0.22, 0.35, 0.1)) * weight
    target.rotation_quaternion = old["target_rot"]
    target.keyframe_insert(data_path="location", frame=frame)
    for name, angle in (("Hips", -12), ("Spine1", -3), ("Spine2", -6)):
        bone = body[name]
        rest = bone.bone.matrix_local.to_quaternion()
        turn = (rest.inverted() @ Quaternion((0, 0, 1),
                math.radians(angle * weight)) @ rest)
        bone.rotation_quaternion = turn @ old["body"][name]
        bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)

    rig.location = old["root"]
    right_foot.location = old["foot"]
    right_pole.location = pole_at(frame, old["right_pole"])
    left_pole.location = old["left_pole"]
    right_pole.keyframe_insert(data_path="location", frame=frame)
    if frame > 40:
        rig.keyframe_insert(data_path="location", frame=frame)
        right_foot.keyframe_insert(data_path="location", frame=frame)
        left_pole.keyframe_insert(data_path="location", frame=frame)
        target.keyframe_insert(data_path="rotation_quaternion", frame=frame)

    neck.rotation_quaternion = old["neck"]
    head.rotation_quaternion = old["head"]
    bpy.context.view_layer.update()
    current_head = (rig.matrix_world @ head.matrix).to_quaternion()
    yaw = (current_head @ ready_head_world.inverted()).to_euler("XYZ").z
    current_neck = (rig.matrix_world @ neck.matrix).to_quaternion()
    neck_turn = Quaternion((0, 0, 1), -yaw * 0.6)
    neck.rotation_quaternion = (old["neck"] @ current_neck.inverted()
                                @ neck_turn @ current_neck)
    bpy.context.view_layer.update()
    current_head = (rig.matrix_world @ head.matrix).to_quaternion()
    head.rotation_quaternion = (old["head"] @ current_head.inverted()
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
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PREFIX}.blend"))
