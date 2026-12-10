"""Find lower-left cut finishes with manageable two-hand wrist angles."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "out", "hospitaller-trial",
                    "hospitaller-connected-overhead-cut-v2.blend")
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
target = bpy.data.objects["Right sword grip target"]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]
scene.frame_set(54)
base_location = target.location.copy()
base_rotation = target.rotation_quaternion.copy()
center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
             Vector()) / len(grip.data.vertices)
tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
          key=lambda point: (point - center).length)
axis = (tip - center).normalized()


def joint_values(side):
    upper = rig.pose.bones[f"mixamorig:{side}Arm"]
    fore = rig.pose.bones[f"mixamorig:{side}ForeArm"]
    hand = rig.pose.bones[f"mixamorig:{side}Hand"]
    elbow = math.degrees((upper.tail - upper.head).angle(fore.tail - fore.head))
    relative = hand.parent.matrix.inverted() @ hand.matrix
    rest = hand.parent.bone.matrix_local.inverted() @ hand.bone.matrix_local
    rotation = (rest.inverted() @ relative).to_quaternion()
    twist = Quaternion((rotation.w, 0, rotation.y, 0)).normalized()
    wrist = math.degrees((rotation @ twist.inverted()).angle)
    return elbow, wrist


choices = []
for dx in (-0.2, 0, 0.2):
    for dy in (-0.2, 0, 0.2):
        for dz in (-0.2, 0, 0.2):
            for roll in range(-90, 91, 15):
                turn = Quaternion(axis, math.radians(roll))
                target.location = base_location + Vector((dx, dy, dz))
                target.rotation_quaternion = turn @ base_rotation
                bpy.context.view_layer.update()
                right = joint_values("Right")
                left = joint_values("Left")
                score = (sum(max(0, wrist - 85) * 2 for _, wrist in (right, left))
                         + sum(max(0, 40 - elbow) * 2 for elbow, _ in (right, left))
                         + abs(dx) * 3 + abs(dy) * 3 + abs(dz) * 3)
                choices.append((score, (dx, dy, dz), roll, right, left))

choices.sort(key=lambda item: item[0])
for score, shift, roll, right, left in choices[:30]:
    print("FINISH", round(score, 1), shift, roll,
          tuple(round(v, 1) for v in right),
          tuple(round(v, 1) for v in left))
