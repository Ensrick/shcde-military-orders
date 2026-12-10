"""Find an edge-up loading pose that preserves two-hand grip and elbow clearance."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "out", "hospitaller-trial",
                    "hospitaller-connected-overhead-cut-v6.blend")
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
target = bpy.data.objects["Right sword grip target"]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]
right_shoulder = rig.pose.bones["mixamorig:RightShoulder"]
left_shoulder = rig.pose.bones["mixamorig:LeftShoulder"]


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
scene.frame_set(40)
choices = []
for x in (-1.0, -0.8, -0.6, -0.4):
    for y in (-0.5, -0.25, 0.0, 0.25):
        for z in (3.4, 3.6, 3.8):
            for raw_axis in ((-0.4, -0.3, 0.87), (-0.3, 0.1, 0.95),
                             (0.0, -0.3, 0.95), (0.2, 0.1, 0.97)):
                axis = Vector(raw_axis).normalized()
                for roll in (-60, -30, 0, 30, 60, 90):
                    turn = (Quaternion(axis, math.radians(roll))
                            @ held_axis.rotation_difference(axis))
                    target.location = (Vector((x, y, z))
                                       + turn @ (held_location - held_center))
                    target.rotation_quaternion = turn @ held_rotation
                    bpy.context.view_layer.update()
                    shoulder_r = rig.matrix_world @ right_shoulder.head
                    shoulder_l = rig.matrix_world @ left_shoulder.head
                    right_dir = (shoulder_r - shoulder_l).normalized()
                    joints = []
                    for side in ("Right", "Left"):
                        upper = rig.pose.bones[f"mixamorig:{side}Arm"]
                        fore = rig.pose.bones[f"mixamorig:{side}ForeArm"]
                        hand = rig.pose.bones[f"mixamorig:{side}Hand"]
                        elbow_world = rig.matrix_world @ fore.head
                        bend = math.degrees((upper.tail - upper.head).angle(
                            fore.tail - fore.head))
                        relative = hand.parent.matrix.inverted() @ hand.matrix
                        rest = (hand.parent.bone.matrix_local.inverted()
                                @ hand.bone.matrix_local)
                        rotation = (rest.inverted() @ relative).to_quaternion()
                        twist = Quaternion((rotation.w, 0, rotation.y, 0)).normalized()
                        wrist = math.degrees((rotation @ twist.inverted()).angle)
                        grip_target = bpy.data.objects[f"{side} sword grip target"]
                        error = ((rig.matrix_world @ hand.tail)
                                 - grip_target.matrix_world.translation).length
                        joints.append((elbow_world, bend, wrist, error))
                    right, left = joints
                    outside = (right[0] - shoulder_r).dot(right_dir)
                    center, tip, _ = sword_geometry()
                    score = (max(0, 0.18 - outside) * 100
                             + sum(max(0, 45 - item[1]) * 2
                                   + max(0, item[1] - 130)
                                   + max(0, item[2] - 90) * 2
                                   + item[3] * 300 for item in joints)
                             + max(0, 0.7 - axis.z) * 30
                             + max(0, 3.7 - tip.z) * 10
                             + abs(x + 0.7) * 2 + abs(y) + abs(z - 3.6))
                    choices.append((score, (x, y, z), tuple(axis), roll,
                                    outside, right[1:], left[1:], tuple(tip)))

choices.sort(key=lambda item: item[0])
for score, center, axis, roll, outside, right, left, tip in choices[:35]:
    print("LOAD", round(score, 1), center,
          tuple(round(v, 2) for v in axis), roll,
          "OUT", round(outside, 2),
          "R", tuple(round(v, 1) for v in right),
          "L", tuple(round(v, 1) for v in left),
          "TIP", tuple(round(v, 2) for v in tip))
