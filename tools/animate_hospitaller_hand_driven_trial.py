"""Try a sword driven by the right hand, with the left hand following its hilt."""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from animate_hospitaller_attacks import (  # noqa: E402
    ACTION_POSES, BODY_POSES, add_foot_targets, bone_world_rotation,
    soften_cloth_wrinkles, sword_geometry, vector,
)


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
READY = os.path.join(OUT, "hospitaller-norman-140pct-guard-plus60.blend")
LABEL = os.environ.get("ATTACK", "overhead-strike")
PREP_ONLY = os.environ.get("PREP_ONLY") == "1"
PREFIX = f"hospitaller-hand-driven-{LABEL}{'-prep' if PREP_ONLY else ''}-trial"

bpy.ops.wm.open_mainfile(filepath=READY)
scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 90
scene.render.fps = 24
scene.render.image_settings.file_format = "PNG"
rig = bpy.data.objects["Templar"]
camera = scene.camera
ready_center, ready_axis = sword_geometry()
ready_root = rig.location.copy()
right_target = bpy.data.objects["Right sword grip target"]
left_target = bpy.data.objects["Left sword grip target"]
right_target_location = right_target.matrix_world.translation.copy()
right_hand_world = rig.matrix_world @ rig.pose.bones["mixamorig:RightHand"].matrix
left_hand_world = rig.matrix_world @ rig.pose.bones["mixamorig:LeftHand"].matrix
body_bones = {name: rig.pose.bones[f"mixamorig:{name}"]
              for name in ("Hips", "Spine1")}
ready_body_rotations = {name: bone.rotation_quaternion.copy()
                        for name, bone in body_bones.items()}
foot_targets = add_foot_targets(scene, rig)
soften_cloth_wrinkles()

right_target.rotation_mode = "QUATERNION"
right_target.matrix_world = (Matrix.Translation(right_target_location)
                             @ right_hand_world.to_quaternion().to_matrix().to_4x4())
right_constraint = rig.pose.bones["mixamorig:RightHand"].constraints[
    "Two-handed Norman sword grip"]
right_constraint.use_rotation = True

left_world = (Matrix.Translation(left_target.matrix_world.translation)
              @ left_hand_world.to_quaternion().to_matrix().to_4x4())
left_target.rotation_mode = "QUATERNION"
left_target.parent = bpy.data.objects["SwordGrip_low"]
left_target.matrix_parent_inverse = Matrix.Identity(4)
left_target.matrix_world = left_world
left_constraint = rig.pose.bones["mixamorig:LeftHand"].constraints[
    "Two-handed Norman sword grip"]
left_constraint.use_rotation = True
bpy.context.view_layer.update()


def key_pose(frame, center, axis):
    scene.frame_set(frame)
    body = BODY_POSES[LABEL].get(frame, {})
    offset = Vector((0, body.get("root_y", 0), body.get("drop", 0)))
    rig.location = ready_root + offset
    rig.keyframe_insert(data_path="location", frame=frame)
    for side in ("Left", "Right"):
        target, base = foot_targets[side]
        target.location = base + Vector((
            0, body.get(f"{side.lower()}_step", 0),
            body.get(f"{side.lower()}_lift", 0)))
        target.keyframe_insert(data_path="location", frame=frame)
    pitch = body.get("pitch", 0)
    turn = body.get("turn", 0)
    for name, bone in body_bones.items():
        share = 0.35 if name == "Hips" else 0.65
        bone.rotation_quaternion = (bone_world_rotation(
            bone, pitch * share, turn * share)
            @ ready_body_rotations[name])
        bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    transform = Matrix.Translation(offset)
    if center is not None:
        transform = (Matrix.Translation(center + offset)
                     @ ready_axis.rotation_difference(axis.normalized()).to_matrix().to_4x4()
                     @ Matrix.Translation(-ready_center))
    right_target.location = transform @ right_target_location
    right_target.rotation_quaternion = (transform.to_quaternion()
                                        @ right_hand_world.to_quaternion())
    right_target.keyframe_insert(data_path="location", frame=frame)
    right_target.keyframe_insert(data_path="rotation_quaternion", frame=frame)


poses = ACTION_POSES[LABEL]
if PREP_ONLY and LABEL == "diagonal-from-right":
    poses = (
        (1, None, None),
        (12, None, None),
        (22, (-0.28, -0.66, 3.78), (0.0, -0.82, 0.57)),
        (34, (-0.48, -0.58, 4.08), (0.0, -0.82, 0.57)),
        (40, (-0.48, -0.58, 4.08), (0.0, -0.82, 0.57)),
        (52, None, None),
        (90, None, None),
    )

for frame, center, axis in poses:
    key_pose(frame, vector(center), vector(axis))


def camera_at(angle):
    center = Vector((0, -0.2, 3.45))
    direction = Vector((math.sin(angle), -math.cos(angle), 0.35)).normalized()
    camera.location = center + direction * 18.0
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = 12.0 if LABEL == "overhead-strike" else 10.0


samples = ((12, 22, 34, 40, 52, 90) if PREP_ONLY else
           (12, 34, 40, 44, 45, 47, 49, 54, 56, 64, 90))
for frame in range(1, 91):
    scene.frame_set(frame)
    if frame in samples:
        for side in ("Left", "Right"):
            hand = rig.pose.bones[f"mixamorig:{side}Hand"]
            target = bpy.data.objects[f"{side} sword grip target"]
            distance = ((rig.matrix_world @ hand.tail)
                        - target.matrix_world.translation).length
            print("HAND", frame, side, round(distance, 4))
        camera_at(0.2)
        scene.render.filepath = os.path.join(OUT, f"{PREFIX}-front-{frame:03d}.png")
        bpy.ops.render.render(write_still=True)
        camera_at(1.2)
        scene.render.filepath = os.path.join(OUT, f"{PREFIX}-side-{frame:03d}.png")
        bpy.ops.render.render(write_still=True)

camera_at(0.2)
scene.frame_set(90)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PREFIX}.blend"))
