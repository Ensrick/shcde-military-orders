"""Screen arm centerlines against a skinned, torso-only convex proxy."""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hospitaller_torso_proxy import TorsoProxy


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
PREFIX = os.environ.get("LEFT_ATTACK_PREFIX", "hospitaller-left-palm-attack-v5")
bpy.ops.wm.open_mainfile(filepath=os.environ.get("LEFT_ATTACK_SCENE") or os.path.join(OUT, PREFIX + ".blend"))
scene, rig, body = bpy.context.scene, bpy.data.objects["Templar"], bpy.data.objects["Body"]
torso = TorsoProxy(body)
print("TORSO_PROXY_VERTICES", len(torso.indices))
minimum = {side: (math.inf, None) for side in ("Right", "Left")}
for frame in range(8, 93):
    scene.frame_set(frame)
    torso.update()
    frame_minimum = {}
    shoulders = {side: rig.matrix_world @ rig.pose.bones[f"mixamorig:{side}Arm"].head for side in minimum}
    leftward = (shoulders["Left"] - shoulders["Right"]).normalized()
    forward = Vector((leftward.y, -leftward.x, 0)).normalized()
    chest = (shoulders["Left"] + shoulders["Right"]) / 2
    for side in minimum:
        arm = rig.pose.bones[f"mixamorig:{side}Arm"]
        hand_bone = rig.pose.bones[f"mixamorig:{side}Hand"]
        clearance = torso.arm_clearance(shoulders[side], rig.matrix_world @ arm.tail, rig.matrix_world @ hand_bone.head)
        frame_minimum[side] = clearance
        if clearance < minimum[side][0]:
            minimum[side] = clearance, frame
    if frame in (16, 24, 32, 38, 42, 46, 50, 54, 58, 62, 66, 70, 86):
        hand = rig.matrix_world @ rig.pose.bones["mixamorig:LeftHand"].head
        print("BODY_CLEARANCE", frame, "YAW", round(math.degrees(math.atan2(leftward.y, leftward.x)), 1),
              "LEFT_HAND", tuple(round(v, 3) for v in hand), "HAND_FORWARD", round((hand - chest).dot(forward), 3),
              "ARM_HULL", {k: round(v, 4) for k, v in frame_minimum.items()})
print("BODY_CLEARANCE_MINIMUM", minimum, "(centerline proxy, not full arm mesh collision)")
