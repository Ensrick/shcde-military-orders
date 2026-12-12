"""Bake stable two-bone arms to the weapon's fixed wrist sockets."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = os.environ.get("SOCKET_SCENE") or os.path.join(OUT, "hospitaller-left-hip-cut-v13.blend")
PREFIX = os.environ.get("SOCKET_PREFIX", "hospitaller-left-hip-cut-v14")
fluid_arms = os.environ.get("FLUID_CUT", "0") == "1"
elbow_down_blend = float(os.environ.get("ELBOW_DOWN_BLEND", "0"))
right_elbow_down_start = float(os.environ.get("RIGHT_ELBOW_DOWN_START", "52"))
right_elbow_down_end = float(os.environ.get("RIGHT_ELBOW_DOWN_END", "66"))
left_elbow_down_blend = float(os.environ.get("LEFT_ELBOW_DOWN_BLEND", str(elbow_down_blend)))
left_elbow_down_start = float(os.environ.get("LEFT_ELBOW_DOWN_START", "52"))
left_elbow_down_end = float(os.environ.get("LEFT_ELBOW_DOWN_END", "66"))
left_elbow_pole_degrees = os.environ.get("LEFT_ELBOW_POLE_DEGREES")
left_elbow_pole_degrees = (float(left_elbow_pole_degrees)
                           if left_elbow_pole_degrees is not None else None)
left_wrist_bend_limit = float(os.environ.get("LEFT_WRIST_BEND_LIMIT", "25"))
if left_elbow_down_end <= left_elbow_down_start:
    raise ValueError("Left elbow correction must have a positive transition duration")
if right_elbow_down_end <= right_elbow_down_start:
    raise ValueError("Right elbow correction must have a positive transition duration")
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
pivot = bpy.data.objects["Overhead sword and fixed grips"]
scene.frame_set(50)
held = {}
for side in ("Right", "Left"):
    arm, fore, hand = (rig.pose.bones[f"mixamorig:{side}{part}"]
                       for part in ("Arm", "ForeArm", "Hand"))
    held[side] = {
        "wrist_local": pivot.matrix_world.inverted() @ (rig.matrix_world @ hand.head),
        "hand_local_q": pivot.matrix_world.to_quaternion().inverted()
                        @ (rig.matrix_world @ hand.matrix).to_quaternion(),
        "elbow_parent": arm.parent.matrix.inverted() @ arm.tail,
        "arm_parent_q": arm.parent.matrix.to_quaternion().inverted() @ arm.matrix.to_quaternion(),
        "fore_parent_q": arm.parent.matrix.to_quaternion().inverted() @ fore.matrix.to_quaternion(),
        "fore_hand_q": hand.matrix.to_quaternion().inverted() @ fore.matrix.to_quaternion(),
        "arm_length": (rig.matrix_world.to_3x3() @ (arm.tail - arm.head)).length,
        "fore_length": (rig.matrix_world.to_3x3() @ (fore.tail - fore.head)).length,
        "rotations": {bone.name: (rig.matrix_world @ bone.matrix).to_quaternion()
                      for bone in (arm, fore, hand)},
    }


previous_quaternions = {}


def set_world_rotation(bone, quaternion):
    parent_q = (rig.matrix_world @ bone.parent.matrix).to_quaternion()
    rest_q = (bone.parent.bone.matrix_local.inverted() @ bone.bone.matrix_local).to_quaternion()
    bone.rotation_mode = "QUATERNION"
    local = (parent_q @ rest_q).inverted() @ quaternion
    if bone.name in previous_quaternions and local.dot(previous_quaternions[bone.name]) < 0:
        local.negate()
    bone.rotation_quaternion = local
    previous_quaternions[bone.name] = local.copy()
    bpy.context.view_layer.update()


preparation = {}
preparation_elbows = {}
for sample in range(scene.frame_start * 4, 50 * 4 + 1):
    frame = sample / 4
    scene.frame_set(int(frame), subframe=frame % 1)
    preparation[frame] = {
        f"mixamorig:{side}{part}": (rig.matrix_world @ rig.pose.bones[f"mixamorig:{side}{part}"].matrix).to_quaternion()
        for side in held for part in ("Arm", "ForeArm", "Hand")}
    preparation_elbows[frame] = {side: rig.matrix_world @ rig.pose.bones[f"mixamorig:{side}Arm"].tail
                               for side in held}
for side in held:
    rig.pose.bones[f"mixamorig:{side}Hand"].constraints["Two-handed Norman sword grip"].mute = True
for frame, rotations in preparation.items():
    scene.frame_set(int(frame), subframe=frame % 1)
    for name, rotation in rotations.items():
        bone = rig.pose.bones[name]
        set_world_rotation(bone, rotation)
        bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)

previous_elbows = {}
previous_plane_angles = {}
cut_start = 48 if fluid_arms else 50
if fluid_arms:
    for side in held:
        held[side]["fore_hand_q"] = (preparation[cut_start][f"mixamorig:{side}Hand"].inverted()
                                       @ preparation[cut_start][f"mixamorig:{side}ForeArm"])

# The wrist orientation is fixed to the sword; the elbow lies on the exact reach circle.
for sample in range(cut_start * 4, 74 * 4 + 1):
    frame = sample / 4
    scene.frame_set(int(frame), subframe=frame % 1)
    for side, reference in held.items():
        arm, fore, hand = (rig.pose.bones[f"mixamorig:{side}{part}"]
                           for part in ("Arm", "ForeArm", "Hand"))
        hand_q = pivot.matrix_world.to_quaternion() @ reference["hand_local_q"]
        wrist = pivot.matrix_world @ reference["wrist_local"]
        shoulder = rig.matrix_world @ arm.head
        length1, length2 = reference["arm_length"], reference["fore_length"]
        distance = (wrist - shoulder).length
        if distance >= length1 + length2 or distance <= abs(length1 - length2):
            raise RuntimeError(f"Unreachable wrist socket: {frame} {side} {distance}")
        axis = (wrist - shoulder).normalized()
        along = (length1 * length1 - length2 * length2 + distance * distance) / (2 * distance)
        center = shoulder + axis * along
        radius = math.sqrt(max(0, length1 * length1 - along * along))
        ideal = wrist - (hand_q @ Vector((0, 1, 0))) * length2
        radial = ideal - center
        radial -= axis * radial.dot(axis)
        radial.normalize()
        if fluid_arms and side == "Left" and left_elbow_pole_degrees is not None:
            hand_y = hand_q @ Vector((0, 1, 0))
            projected_hand = hand_y - axis * hand_y.dot(axis)
            cosine_limit = ((length2 * math.cos(math.radians(left_wrist_bend_limit))
                             - (distance - along) * hand_y.dot(axis))
                            / max(1e-8, radius * projected_hand.length))
            limit = math.acos(max(-1, min(1, cosine_limit)))
            desired_angle = math.radians(left_elbow_pole_degrees)
            angle = desired_angle * limit / math.hypot(limit, desired_angle) if limit else 0
            # Stay on one bend-plane branch as the blade passes over the hands.
            radial = Quaternion(axis, angle) @ radial
        original_point = rig.matrix_world @ arm.parent.matrix @ reference["elbow_parent"]
        if fluid_arms and frame <= 50:
            original_point = preparation_elbows[frame][side]
        original = original_point - center
        original -= axis * original.dot(axis)
        original.normalize()
        blend = min(1, max(0, (frame - cut_start) / (8 if fluid_arms else 4)))
        blend = blend * blend * (3 - 2 * blend)
        if fluid_arms:
            plane_angle = math.atan2(axis.dot(original.cross(radial)), original.dot(radial))
            if side in previous_plane_angles:
                plane_angle += 2 * math.pi * round((previous_plane_angles[side] - plane_angle) / (2 * math.pi))
            previous_plane_angles[side] = plane_angle
            radial = Quaternion(axis, plane_angle * blend) @ original
        else:
            radial = original.lerp(radial, blend).normalized()
        if side in previous_elbows and not fluid_arms:
            previous = previous_elbows[side] - center
            previous -= axis * previous.dot(axis)
            previous.normalize()
            turn = math.atan2(axis.dot(previous.cross(radial)), previous.dot(radial))
            radial = Quaternion(axis, max(-0.18, min(0.18, turn))) @ previous
        downward_blend = left_elbow_down_blend if side == "Left" else elbow_down_blend
        if fluid_arms and downward_blend:
            other = rig.matrix_world @ rig.pose.bones[
                f"mixamorig:{'Left' if side == 'Right' else 'Right'}Arm"].head
            down = Vector((0, 0, -1)) + (other - shoulder).normalized() * 0.35
            down -= axis * down.dot(axis)
            down.normalize()
            down_start, down_end = ((left_elbow_down_start, left_elbow_down_end)
                                   if side == "Left" else (right_elbow_down_start, right_elbow_down_end))
            tuck = min(1, max(0, (frame - down_start) / (down_end - down_start)))
            tuck = tuck * tuck * (3 - 2 * tuck) * downward_blend
            desired = radial.lerp(down, tuck).normalized()
            angle = math.atan2(axis.dot(radial.cross(desired)), radial.dot(desired))
            hand_y = hand_q @ Vector((0, 1, 0))

            direction = 1 if angle >= 0 else -1

            def wrist_angle(rotation):
                point = center + (Quaternion(axis, direction * rotation) @ radial) * radius
                return (wrist - point).angle(hand_y)

            # Softly limit the tuck so lower elbows do not force a new wrist kink.
            allowed = max(math.radians(25), wrist_angle(0))
            low, high = 0.0, math.pi
            if wrist_angle(high) > allowed:
                for _ in range(18):
                    middle = (low + high) / 2
                    if wrist_angle(middle) <= allowed:
                        low = middle
                    else:
                        high = middle
            else:
                low = high
            amount = low / math.hypot(low, angle) if low else 0
            radial = Quaternion(axis, angle * amount) @ radial
        elbow = center + radial * radius
        previous_elbows[side] = elbow.copy()
        arm_q = (rig.matrix_world @ arm.parent.matrix).to_quaternion() @ reference["arm_parent_q"]
        if fluid_arms and frame <= 50:
            arm_q = preparation[frame][arm.name]
        arm_q = (arm_q @ Vector((0, 1, 0))).rotation_difference((elbow - shoulder).normalized()) @ arm_q
        fore_q = (hand_q @ Vector((0, 1, 0))).rotation_difference((wrist - elbow).normalized()) @ hand_q
        reference_fore = (rig.matrix_world @ arm.parent.matrix).to_quaternion() @ reference["fore_parent_q"]
        reference_fore = (reference_fore @ Vector((0, 1, 0))).rotation_difference((wrist - elbow).normalized()) @ reference_fore
        if fluid_arms:
            # Carry the calibrated forearm roll with the grip, rather than re-rolling at the join.
            reference_fore = hand_q @ reference["fore_hand_q"]
            fore_q = (reference_fore @ Vector((0, 1, 0))).rotation_difference((wrist - elbow).normalized()) @ reference_fore
        else:
            fore_q = reference_fore.slerp(fore_q, blend)
        for bone, rotation in ((arm, arm_q), (fore, fore_q), (hand, hand_q)):
            if frame == 50 and not fluid_arms:
                rotation = reference["rotations"][bone.name]
            set_world_rotation(bone, rotation)
            bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)
        if frame.is_integer() and frame >= 54:
            alignment = math.degrees((fore.tail - fore.head).angle(hand.tail - hand.head))
            error = ((rig.matrix_world @ hand.tail)
                     - bpy.data.objects[f"{side} sword grip target"].matrix_world.translation).length
            print("SOCKET_BAKE", frame, side, "HAND_FOREARM", round(alignment, 1),
                  "ELBOW", tuple(round(v, 3) for v in elbow), "GRIP_ERROR", round(error, 6))

action = rig.animation_data.action
for layer in action.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for curve in bag.fcurves:
                if any(f'mixamorig:{side}{part}' in curve.data_path for side in held for part in ("Arm", "ForeArm", "Hand")):
                    for key in curve.keyframe_points:
                        key.interpolation = "LINEAR"

camera = scene.camera
look = Vector((0, -0.10, 3.45))
for view, angle in (("front", 0), ("threequarter", 0.65), ("side", 1.2), ("rear-threequarter", 2.5)):
    if os.environ.get("PREVIEW_VIEW") not in (None, view):
        continue
    camera.location = look + Vector((math.sin(angle), -math.cos(angle), 0.25)).normalized() * 18
    camera.rotation_euler = (look - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = 10
    frames = (tuple(int(value) for value in os.environ["RENDER_FRAMES"].split(","))
              if os.environ.get("RENDER_FRAMES") else range(34, 75, 1 if fluid_arms else 2))
    for frame in frames:
        scene.frame_set(frame)
        scene.render.filepath = os.path.join(OUT, f"{PREFIX}-{view}-{frame:03d}.png")
        bpy.ops.render.render(write_still=True)
scene.frame_set(60)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PREFIX}.blend"))
