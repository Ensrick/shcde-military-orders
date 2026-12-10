"""Keep the body/arm bake, give the raised transition natural neck clearance."""

import math
import os

import bpy
from mathutils import Quaternion, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = os.environ.get("LEFT_ATTACK_BASE", "hospitaller-left-lean-flow-clearance-trial")
PREFIX = os.environ.get("LEFT_ATTACK_PREFIX", "hospitaller-left-palm-attack-v7")
NECK_LEAN = float(os.environ.get("LEFT_ATTACK_NECK_CLEARANCE", "24"))
HEAD_LEAN = float(os.environ.get("LEFT_ATTACK_HEAD_CLEARANCE", "14"))
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-following-gaze-guard-trial.blend"))
bpy.context.scene.frame_set(12)
ready_rig = bpy.data.objects["Templar"]
ready_chest = (ready_rig.matrix_world @ ready_rig.pose.bones["mixamorig:Spine2"].matrix).to_quaternion()
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, SOURCE + ".blend"))
scene, rig = bpy.context.scene, bpy.data.objects["Templar"]


def ease(t):
    t = max(0, min(1, t))
    return t * t * (3 - 2 * t)


def set_world_rotation(bone, rotation):
    parent = (rig.matrix_world @ bone.parent.matrix).to_quaternion()
    rest = (bone.parent.bone.matrix_local.inverted() @ bone.bone.matrix_local).to_quaternion()
    local = (parent @ rest).inverted() @ rotation
    if local.dot(bone.rotation_quaternion) < 0:
        local.negate()
    bone.rotation_quaternion = local
    bpy.context.view_layer.update()
    bone.keyframe_insert(data_path="rotation_quaternion", frame=scene.frame_current_final)


for sample in range(4, 96 * 4 + 1):
    frame = sample / 4
    scene.frame_set(int(frame), subframe=frame % 1)
    weight = ease((frame - 38) / 8) * (1 - ease((frame - 50) / 14))
    if not weight:
        continue
    chest = (rig.matrix_world @ rig.pose.bones["mixamorig:Spine2"].matrix).to_quaternion()
    side = (chest @ ready_chest.inverted()) @ Vector((1, 0, 0))
    side.z = 0
    side.normalize()
    rotations = {part: (rig.matrix_world @ rig.pose.bones[f"mixamorig:{part}"].matrix).to_quaternion()
                 for part in ("Neck", "Head")}
    for part, angle in (("Neck", NECK_LEAN), ("Head", HEAD_LEAN)):
        rotation = Quaternion(side, -math.radians(angle) * weight) @ rotations[part]
        set_world_rotation(rig.pose.bones[f"mixamorig:{part}"], rotation)

for layer in rig.animation_data.action.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for curve in bag.fcurves:
                for key in curve.keyframe_points:
                    key.interpolation = "LINEAR"
scene["head_clearance_base_scene"] = SOURCE
scene["raised_neck_clearance_degrees"] = NECK_LEAN
scene["raised_head_clearance_degrees"] = HEAD_LEAN
scene.frame_set(47)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, PREFIX + ".blend"))
