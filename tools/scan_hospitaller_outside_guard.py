"""Search a more turned guard that keeps the right elbow outside the torso."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "out", "hospitaller-trial",
                    "hospitaller-raised-shoulder-guard-trial.blend")
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
scene.frame_set(34)
rig = bpy.data.objects["Templar"]
body = {name: rig.pose.bones[f"mixamorig:{name}"]
        for name in ("Hips", "Spine1", "Spine2")}
original_body = {name: bone.rotation_quaternion.copy()
                 for name, bone in body.items()}
target = bpy.data.objects["Right sword grip target"]
original_target = target.location.copy()
pole = bpy.data.objects["Right elbow flat high-guard pole"]
right_shoulder = rig.pose.bones["mixamorig:RightShoulder"]
left_shoulder = rig.pose.bones["mixamorig:LeftShoulder"]


def measure():
    bpy.context.view_layer.update()
    shoulder_r = rig.matrix_world @ right_shoulder.head
    shoulder_l = rig.matrix_world @ left_shoulder.head
    right_dir = (shoulder_r - shoulder_l).normalized()
    right_arm = rig.pose.bones["mixamorig:RightArm"]
    elbow_r = rig.matrix_world @ right_arm.tail
    right_out = (elbow_r - shoulder_r).dot(right_dir)
    right_up = elbow_r.z - shoulder_r.z
    values = []
    for side in ("Right", "Left"):
        hand = rig.pose.bones[f"mixamorig:{side}Hand"]
        upper = rig.pose.bones[f"mixamorig:{side}Arm"]
        fore = rig.pose.bones[f"mixamorig:{side}ForeArm"]
        grip_target = bpy.data.objects[f"{side} sword grip target"]
        elbow = math.degrees((upper.tail - upper.head).angle(fore.tail - fore.head))
        error = ((rig.matrix_world @ hand.tail)
                 - grip_target.matrix_world.translation).length
        relative = hand.parent.matrix.inverted() @ hand.matrix
        rest = hand.parent.bone.matrix_local.inverted() @ hand.bone.matrix_local
        wrist = math.degrees((rest.inverted() @ relative).to_quaternion().angle)
        values.append((elbow, error, wrist))
    return right_out, right_up, values


results = []
for hip in (-8, -12, -16):
    for spine1 in (-3, -6):
        for spine2 in (-3, -6):
            for name, angle in (("Hips", hip), ("Spine1", spine1),
                                ("Spine2", spine2)):
                bone = body[name]
                rest = bone.bone.matrix_local.to_quaternion()
                turn = (rest.inverted() @ Quaternion((0, 0, 1),
                        math.radians(angle)) @ rest)
                bone.rotation_quaternion = turn @ original_body[name]
            for dx in (-0.15, -0.3, -0.45):
                for dy in (0.05, 0.2, 0.35):
                    for dz in (0.0, 0.1, 0.2):
                        target.location = original_target + Vector((dx, dy, dz))
                        right_out, right_up, (right, left) = measure()
                        score = (max(0, 0.25 - right_out) * 200
                                 + max(0, 0.15 - right_up) * 100
                                 + sum(error * 300 for _, error, _ in
                                       (right, left))
                                 + sum(max(0, 30 - elbow) * 2
                                       for elbow, _, _ in (right, left))
                                 + max(0, right[2] - 105)
                                 + max(0, left[2] - 100)
                                 + max(0, left[0] - 130))
                        results.append((score, (hip, spine1, spine2),
                                        (dx, dy, dz), right_out, right_up,
                                        right, left))

results.sort(key=lambda item: item[0])
for score, yaw, delta, right_out, right_up, right, left in results[:35]:
    print("GUARD", round(score, 1), yaw, delta,
          "OUT", round(right_out, 3), "UP", round(right_up, 3),
          "RIGHT", tuple(round(v, 2) for v in right),
          "LEFT", tuple(round(v, 2) for v in left))
