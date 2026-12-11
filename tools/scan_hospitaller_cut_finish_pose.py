"""Search reachable lower-left cut finishes without raised elbows."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "out", "hospitaller-trial",
                    "hospitaller-connected-overhead-cut-v5.blend")
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
target = bpy.data.objects["Right sword grip target"]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]


def sword_geometry():
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - center).length)
    return center, tip, (tip - center).normalized()


scene.frame_set(34)
held_center, _, held_axis = sword_geometry()
held_location = target.location.copy()
held_rotation = target.rotation_quaternion.copy()
scene.frame_set(54)
choices = []
for x in (0.3,):
    for y in (-0.5, -0.45, -0.4, -0.35, -0.3):
        for z in (2.2, 2.25, 2.3, 2.35, 2.4):
            for raw_axis in ((0.58, -0.65, -0.49),
                             (0.65, -0.60, -0.46)):
                axis = Vector(raw_axis).normalized()
                for roll in (75, 90, 105):
                    turn = (Quaternion(axis, math.radians(roll))
                            @ held_axis.rotation_difference(axis))
                    target.location = (Vector((x, y, z))
                                       + turn @ (held_location - held_center))
                    target.rotation_quaternion = turn @ held_rotation
                    bpy.context.view_layer.update()
                    center, tip, _ = sword_geometry()
                    joints = []
                    for side in ("Right", "Left"):
                        upper = rig.pose.bones[f"mixamorig:{side}Arm"]
                        fore = rig.pose.bones[f"mixamorig:{side}ForeArm"]
                        hand = rig.pose.bones[f"mixamorig:{side}Hand"]
                        elbow = rig.matrix_world @ fore.head
                        bend = math.degrees((upper.tail - upper.head).angle(
                            fore.tail - fore.head))
                        relative = hand.parent.matrix.inverted() @ hand.matrix
                        rest = (hand.parent.bone.matrix_local.inverted()
                                @ hand.bone.matrix_local)
                        rotation = (rest.inverted() @ relative).to_quaternion()
                        twist = Quaternion((rotation.w, 0, rotation.y, 0)).normalized()
                        wrist = math.degrees((rotation @ twist.inverted()).angle)
                        joints.append((elbow, bend, wrist))
                    right, left = joints
                    score = (max(0, right[0].z - 3.0) * 25
                             + max(0, left[0].z - 3.0) * 25
                             + max(0, left[0].x - 0.95) * 15
                             + max(0, 55 - right[1]) * 3
                             + max(0, 55 - left[1]) * 3
                             + max(0, right[2] - 85) * 2
                             + max(0, left[2] - 85) * 2
                             + max(0, right[1] - 125)
                             + max(0, left[1] - 125)
                             + max(0, 0.35 - tip.z) * 100
                             + abs(x - 0.5) * 2 + abs(z - 2.4) * 2)
                    choices.append((score, (x, y, z), tuple(axis), roll,
                                    tuple(right[0]), right[1:],
                                    tuple(left[0]), left[1:], tuple(tip)))

choices.sort(key=lambda item: item[0])
for item in choices[:25]:
    score, center, axis, roll, right, right_joint, left, left_joint, tip = item
    print("POSE", round(score, 1), center,
          tuple(round(v, 2) for v in axis), roll,
          "R", tuple(round(v, 2) for v in right),
          tuple(round(v) for v in right_joint),
          "L", tuple(round(v, 2) for v in left),
          tuple(round(v) for v in left_joint),
          "TIP", tuple(round(v, 2) for v in tip))
