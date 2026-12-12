"""Measure contact, sockets, continuity, and ready-pose closure for the left attack."""

import json
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hospitaller_torso_proxy import TorsoProxy


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
PREFIX = os.environ.get("LEFT_ATTACK_PREFIX", "hospitaller-left-palm-attack-v7")
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-following-gaze-guard-trial.blend"))
bpy.context.scene.frame_set(12)
rig = bpy.data.objects["Templar"]
ready = {b.name: (rig.matrix_world @ b.matrix).copy() for b in rig.pose.bones}
ready_fingers = {b.name: b.rotation_quaternion.copy() for b in rig.pose.bones
                 if b.name.startswith("mixamorig:LeftHand") and b.name != "mixamorig:LeftHand"}

def blade_geometry():
    grip, blade = bpy.data.objects["SwordGrip_low"], bpy.data.objects["SwordBlade_low"]
    center = sum((grip.matrix_world @ v.co for v in grip.data.vertices), Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ v.co for v in blade.data.vertices), key=lambda p: (p - center).length)
    axis = (tip - center).normalized()
    edge = (blade.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
    return center, tip, axis, (edge - axis * edge.dot(axis)).normalized()

center, _, axis, _ = blade_geometry()
right_offset = rig.matrix_world @ rig.pose.bones["mixamorig:RightHand"].tail - center
right_along = right_offset.dot(axis)
right_radius = (right_offset - axis * right_along).length
left_offset = rig.matrix_world @ rig.pose.bones["mixamorig:LeftHand"].tail - center
left_along = left_offset.dot(axis)
left_radius = (left_offset - axis * left_along).length
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-left-palm-attack-v4.blend"))
bpy.context.scene.frame_set(38)
old_rig = bpy.data.objects["Templar"]
old_left_y = (old_rig.matrix_world @ old_rig.pose.bones["mixamorig:LeftHand"].head).y
old_chest = (old_rig.matrix_world @ old_rig.pose.bones["mixamorig:Spine2"].matrix).to_quaternion()
bpy.ops.wm.open_mainfile(filepath=os.environ.get("LEFT_ATTACK_SCENE") or os.path.join(OUT, PREFIX + ".blend"))
scene, rig = bpy.context.scene, bpy.data.objects["Templar"]
torso = TorsoProxy(bpy.data.objects["Body"])
closed_lower_grip = scene.get("left_grip_mode", "").startswith("Closed lower grip")
result = {"socket_error": 0, "right_grip_error": 0, "max_wrist_bend": 0,
          "max_elbow_quarter_step": 0, "max_hand_quarter_angle": 0,
          "ready_endpoint_error": 0, "ready_endpoint_angle": 0, "sole_angle": 0,
          "palm_contact_error": 0, "open_finger_angle": 0, "prep_left_elbow_outward": math.inf,
          "right_handle_axial_error": 0, "right_handle_radial_error": 0,
          "right_torso_clearance": math.inf, "left_torso_clearance": math.inf}
if closed_lower_grip:
    result.update(left_handle_axial_error=0, left_handle_radial_error=0, closed_finger_error=0)
previous = {}
blade_samples = {}
for sample in range(4, 96 * 4 + 1):
    frame = sample / 4
    scene.frame_set(int(frame), subframe=frame % 1)
    torso.update()
    center, tip, axis, edge = blade_geometry()
    if frame.is_integer():
        blade_samples[frame] = tip.copy(), axis.copy(), edge.copy()
    shoulders = {side: rig.matrix_world @ rig.pose.bones[f"mixamorig:{side}Arm"].head
                 for side in ("Right", "Left")}
    leftward = (shoulders["Left"] - shoulders["Right"]).normalized()
    for side in ("Right", "Left"):
        arm, fore, hand, foot = (rig.pose.bones[f"mixamorig:{side}{p}"] for p in ("Arm", "ForeArm", "Hand", "Foot"))
        elbow = rig.matrix_world @ arm.tail
        clearance = torso.arm_clearance(shoulders[side], elbow, rig.matrix_world @ hand.head)
        key = side.lower() + "_torso_clearance"
        result[key] = min(result[key], clearance)
        hand_q = (rig.matrix_world @ hand.matrix).to_quaternion()
        result["socket_error"] = max(result["socket_error"], (arm.tail - fore.head).length,
                                     (fore.tail - hand.head).length, (arm.head - arm.parent.tail).length)
        bend = math.degrees((fore.tail - fore.head).angle(hand.tail - hand.head))
        if bend > result["max_wrist_bend"] + 0.2 and bend > 35.3:
            print("WRIST_LIMIT", side, frame, round(bend, 2))
        result["max_wrist_bend"] = max(result["max_wrist_bend"], bend)
        sole = (rig.matrix_world @ foot.matrix).to_quaternion().rotation_difference(ready[foot.name].to_quaternion())
        result["sole_angle"] = max(result["sole_angle"], math.degrees(sole.angle))
        if side == "Right":
            error = ((rig.matrix_world @ hand.tail) - bpy.data.objects["Right sword grip target"].matrix_world.translation).length
            result["right_grip_error"] = max(result["right_grip_error"], error)
            offset = rig.matrix_world @ hand.tail - center
            along = offset.dot(axis)
            result["right_handle_axial_error"] = max(result["right_handle_axial_error"], abs(along - right_along))
            result["right_handle_radial_error"] = max(result["right_handle_radial_error"], abs((offset - axis * along).length - right_radius))
        if closed_lower_grip and side == "Left":
            offset = rig.matrix_world @ hand.tail - center
            along = offset.dot(axis)
            result["left_handle_axial_error"] = max(result["left_handle_axial_error"], abs(along - left_along))
            result["left_handle_radial_error"] = max(result["left_handle_radial_error"],
                                                      abs((offset - axis * along).length - left_radius))
            for name, quaternion in ready_fingers.items():
                angle = quaternion.rotation_difference(rig.pose.bones[name].rotation_quaternion).angle
                result["closed_finger_error"] = max(result["closed_finger_error"], math.degrees(min(angle, 2 * math.pi - angle)))
        if 32 <= frame <= 38 and side == "Left" and not closed_lower_grip:
            result["prep_left_elbow_outward"] = min(result["prep_left_elbow_outward"], (elbow - shoulders[side]).dot(leftward))
            palm = rig.matrix_world @ hand.head + hand_q @ Vector(scene["left_support_palm_offset"])
            contact = bpy.data.objects["Left open palm blade contact"].matrix_world.translation
            result["palm_contact_error"] = max(result["palm_contact_error"], abs((palm - contact).length - 0.035))
            for bone in rig.pose.bones:
                if bone.name.startswith("mixamorig:LeftHand") and bone != hand:
                    result["open_finger_angle"] = max(result["open_finger_angle"], math.degrees(bone.rotation_quaternion.angle))
        if side in previous:
            old_elbow, old_hand = previous[side]
            if (elbow - old_elbow).length > 0.10:
                print("ELBOW_JUMP", side, frame, (elbow - old_elbow).length)
            result["max_elbow_quarter_step"] = max(result["max_elbow_quarter_step"], (elbow - old_elbow).length)
            turn = hand_q.rotation_difference(old_hand).angle
            result["max_hand_quarter_angle"] = max(result["max_hand_quarter_angle"], math.degrees(min(turn, 2 * math.pi - turn)))
        previous[side] = elbow.copy(), hand_q.copy()
    if frame in (1, 96):
        for bone in rig.pose.bones:
            matrix = rig.matrix_world @ bone.matrix
            result["ready_endpoint_error"] = max(result["ready_endpoint_error"], (matrix.translation - ready[bone.name].translation).length)
            angle = matrix.to_quaternion().rotation_difference(ready[bone.name].to_quaternion()).angle
            result["ready_endpoint_angle"] = max(result["ready_endpoint_angle"], math.degrees(min(angle, 2 * math.pi - angle)))
    if frame == 38:
        result["preparation_left_draw_back"] = (rig.matrix_world @ rig.pose.bones["mixamorig:LeftHand"].head).y - old_left_y
        chest = (rig.matrix_world @ rig.pose.bones["mixamorig:Spine2"].matrix).to_quaternion()
        result["preparation_added_chest_turn"] = math.degrees(chest.rotation_difference(old_chest).angle)
edge_angles = []
for frame in range(55, 70):
    tip, axis, edge = blade_samples[frame]
    velocity = blade_samples[frame + 1][0] - blade_samples[frame - 1][0]
    transverse = velocity - axis * velocity.dot(axis)
    edge_angles.append(math.degrees(math.acos(max(-1, min(1, edge.dot(transverse.normalized()))))))
result["cut_edge_signed_error_range"] = [min(edge_angles), max(edge_angles)]
print("LEFT_ATTACK_AUDIT", json.dumps(result, indent=2))
if (result["socket_error"] > 0.0001 or result["right_grip_error"] > 0.002
        or result["max_wrist_bend"] > 35.3 or result["max_elbow_quarter_step"] > 0.10
        or result["max_hand_quarter_angle"] > 10 or result["ready_endpoint_error"] > 0.001
        or result["ready_endpoint_angle"] > 0.2 or result["sole_angle"] > 1
        or result["palm_contact_error"] > 0.001 or result["open_finger_angle"] > 0.2
        or result["prep_left_elbow_outward"] < 0.15
        or result["right_handle_axial_error"] > 0.001 or result["right_handle_radial_error"] > 0.001
        or max(edge_angles) > 15 or result["right_torso_clearance"] < 0.025
        or result["left_torso_clearance"] < 0.01
        or (not closed_lower_grip and result["preparation_left_draw_back"] < 0.15)
        or result["preparation_added_chest_turn"] < 20):
    raise RuntimeError("Left attack failed geometry or continuity screening")
if closed_lower_grip and (result["left_handle_axial_error"] > .001
                          or result["left_handle_radial_error"] > .001 or result["closed_finger_error"] > .2):
    raise RuntimeError("Left closed lower handle contact failed screening")
print("LEFT_ATTACK_AUDIT PASS (not a mesh collision or in-game test)")
