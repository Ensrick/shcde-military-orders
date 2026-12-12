"""Report local arm axes and solved joint rotations in the hand-driven trial."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.environ.get("JOINT_SCENE") or os.path.join(
    ROOT, "out", "hospitaller-trial",
    "hospitaller-hand-driven-overhead-strike-trial.blend")
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]


def local_swing_twist(bone):
    parent = bone.parent
    relative = parent.matrix.inverted() @ bone.matrix if parent else bone.matrix
    rest = (parent.bone.matrix_local.inverted() @ bone.bone.matrix_local
            if parent else bone.bone.matrix_local)
    rotation = (rest.inverted() @ relative).to_quaternion()
    twist = Quaternion((rotation.w, 0.0, rotation.y, 0.0)).normalized()
    swing = rotation @ twist.inverted()
    signed_twist = math.degrees(2 * math.atan2(twist.y, twist.w))
    signed_twist = (signed_twist + 180) % 360 - 180
    return math.degrees(swing.angle), signed_twist

for side in ("Right", "Left"):
    print("SIDE", side)
    for part in ("Arm", "ForeArm", "Hand"):
        bone = rig.pose.bones[f"mixamorig:{side}{part}"]
        axes = [bone.bone.matrix_local.to_3x3() @ Vector(v) for v in
                ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
        print("REST", part, "head", tuple(round(v, 3) for v in bone.bone.head_local),
              "tail", tuple(round(v, 3) for v in bone.bone.tail_local),
              "axes", [tuple(round(v, 3) for v in axis) for axis in axes])

for frame in tuple(int(value) for value in os.environ.get(
        "JOINT_FRAMES", "12,22,34,40,44,45,47,49,54,56,64").split(",")):
    scene.frame_set(frame)
    print("FRAME", frame)
    for side in ("Right", "Left"):
        result = []
        for part in ("Arm", "ForeArm", "Hand"):
            bone = rig.pose.bones[f"mixamorig:{side}{part}"]
            parent = bone.parent
            relative = parent.matrix.inverted() @ bone.matrix if parent else bone.matrix
            rest = parent.bone.matrix_local.inverted() @ bone.bone.matrix_local if parent else bone.bone.matrix_local
            euler = (rest.inverted() @ relative).to_quaternion().to_euler("XYZ")
            result.append((part, tuple(round(math.degrees(a), 1) for a in euler)))
        upper = rig.pose.bones[f"mixamorig:{side}Arm"]
        fore = rig.pose.bones[f"mixamorig:{side}ForeArm"]
        upper_vec = (upper.tail - upper.head).normalized()
        fore_vec = (fore.tail - fore.head).normalized()
        elbow = math.degrees(upper_vec.angle(fore_vec))
        wrist_swing, _ = local_swing_twist(rig.pose.bones[f"mixamorig:{side}Hand"])
        print(side, "local xyz", result, "elbow bend", round(elbow, 1),
              "wrist swing", round(wrist_swing, 1))

for side in ("Right", "Left"):
    minimum_elbow = (math.inf, None)
    maximum_wrist_z = (0.0, None)
    maximum_wrist_swing = (0.0, None)
    maximum_forearm_twist = (0.0, None)
    maximum_grip_error = (0.0, None)
    for frame in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(frame)
        upper = rig.pose.bones[f"mixamorig:{side}Arm"]
        fore = rig.pose.bones[f"mixamorig:{side}ForeArm"]
        hand = rig.pose.bones[f"mixamorig:{side}Hand"]
        target = bpy.data.objects[f"{side} sword grip target"]
        elbow = math.degrees((upper.tail - upper.head).angle(
            fore.tail - fore.head))
        relative = hand.parent.matrix.inverted() @ hand.matrix
        rest = (hand.parent.bone.matrix_local.inverted()
                @ hand.bone.matrix_local)
        wrist_z = math.degrees((rest.inverted() @ relative)
                               .to_quaternion().to_euler("XYZ").z)
        wrist_swing, _ = local_swing_twist(hand)
        _, forearm_twist = local_swing_twist(fore)
        error = ((rig.matrix_world @ hand.tail)
                 - target.matrix_world.translation).length
        if elbow < minimum_elbow[0]:
            minimum_elbow = (elbow, frame)
        if abs(wrist_z) > maximum_wrist_z[0]:
            maximum_wrist_z = (abs(wrist_z), frame)
        if wrist_swing > maximum_wrist_swing[0]:
            maximum_wrist_swing = (wrist_swing, frame)
        if abs(forearm_twist) > maximum_forearm_twist[0]:
            maximum_forearm_twist = (abs(forearm_twist), frame)
        if error > maximum_grip_error[0]:
            maximum_grip_error = (error, frame)
    print("CLIP_AUDIT", side,
          "min_elbow_deg/frame", (round(minimum_elbow[0], 1), minimum_elbow[1]),
          "max_abs_local_wrist_z_deg/frame",
          (round(maximum_wrist_z[0], 1), maximum_wrist_z[1]),
          "max_wrist_swing_deg/frame",
          (round(maximum_wrist_swing[0], 1), maximum_wrist_swing[1]),
          "max_forearm_twist_deg/frame",
          (round(maximum_forearm_twist[0], 1), maximum_forearm_twist[1]),
          "max_grip_error_m/frame",
          (round(maximum_grip_error[0], 3), maximum_grip_error[1]))

if os.environ.get("TRANSITION") == "1":
    for frame in range(12, 53, 2):
        scene.frame_set(frame)
        values = []
        for side in ("Right", "Left"):
            upper = rig.pose.bones[f"mixamorig:{side}Arm"]
            fore = rig.pose.bones[f"mixamorig:{side}ForeArm"]
            hand = rig.pose.bones[f"mixamorig:{side}Hand"]
            elbow = math.degrees((upper.tail - upper.head).angle(
                fore.tail - fore.head))
            wrist_swing, _ = local_swing_twist(hand)
            _, forearm_twist = local_swing_twist(fore)
            values.append((side, round(elbow, 1), round(wrist_swing, 1),
                           round(forearm_twist, 1)))
        print("TRANSITION", frame, values)
