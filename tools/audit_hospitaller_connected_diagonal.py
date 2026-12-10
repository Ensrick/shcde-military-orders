"""Audit planted feet, two-hand grip, and gaze in the connected strike."""

import math
import os

import bpy


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.environ.get("AUDIT_SCENE") or os.path.join(
    ROOT, "out", "hospitaller-trial",
    "hospitaller-connected-diagonal-strike-trial.blend")
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
head = rig.pose.bones["mixamorig:Head"]
scene.frame_set(12)
ready_head = (rig.matrix_world @ head.matrix).to_quaternion()
maximum = {name: (0, None) for name in
           ("RightHand", "LeftHand", "RightFoot", "LeftFoot", "Head")}

for frame in range(12, min(scene.frame_end, 66) + 1):
    scene.frame_set(frame)
    values = {}
    for side in ("Right", "Left"):
        hand = rig.pose.bones[f"mixamorig:{side}Hand"]
        hand_target = bpy.data.objects[f"{side} sword grip target"]
        foot = rig.pose.bones[f"mixamorig:{side}Foot"]
        foot_target = bpy.data.objects[f"{side} planted foot target"]
        values[f"{side}Hand"] = ((rig.matrix_world @ hand.tail)
                                - hand_target.matrix_world.translation).length
        values[f"{side}Foot"] = ((rig.matrix_world @ foot.tail)
                                - foot_target.matrix_world.translation).length
    values["Head"] = math.degrees((
        (rig.matrix_world @ head.matrix).to_quaternion()
        @ ready_head.inverted()).angle)
    for name, error in values.items():
        if error > maximum[name][0]:
            maximum[name] = (error, frame)
    if frame in (12, 34, 40, 44, 48, 50, 52, 54, 56, 60, 66):
        right_foot = bpy.data.objects["Right planted foot target"]
        print("FRAME", frame,
              "RIGHT_FOOT", tuple(round(v, 3) for v in right_foot.location),
              "ROOT", tuple(round(v, 3) for v in rig.location),
              "ERRORS", {name: round(error, 3)
                        for name, error in values.items()})

for name, (error, frame) in maximum.items():
    print("MAX", name, round(error, 3), frame)
