"""Find sword rolls that keep the two-handed cut within the rig's range."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.environ.get("SCAN_SCENE") or os.path.join(
    ROOT, "out", "hospitaller-trial", "hospitaller-windmill-diagonal-trial.blend")
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
target = bpy.data.objects["Right sword grip target"]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]
right_shoulder = rig.pose.bones["mixamorig:RightShoulder"]
left_shoulder = rig.pose.bones["mixamorig:LeftShoulder"]
right_arm = rig.pose.bones["mixamorig:RightArm"]


def swing(bone):
    relative = bone.parent.matrix.inverted() @ bone.matrix
    rest = bone.parent.bone.matrix_local.inverted() @ bone.bone.matrix_local
    rotation = (rest.inverted() @ relative).to_quaternion()
    twist = Quaternion((rotation.w, 0, rotation.y, 0)).normalized()
    return math.degrees((rotation @ twist.inverted()).angle)


for frame in (48, 50, 52, 54):
    scene.frame_set(frame)
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - center).length)
    axis = (tip - center).normalized()
    original_location = target.location.copy()
    original_rotation = target.rotation_quaternion.copy()
    rows = []
    for dx in (-0.4, -0.2, 0, 0.2, 0.4):
        for dy in (-0.3, 0, 0.3, 0.6):
            for dz in (-0.6, -0.4, -0.2, 0):
                for roll in range(-30, 91, 15):
                    turn = Quaternion(axis, math.radians(roll))
                    target.location = (center + Vector((dx, dy, dz))
                                       + turn @ (original_location - center))
                    target.rotation_quaternion = turn @ original_rotation
                    bpy.context.view_layer.update()
                    wrists = [swing(rig.pose.bones[f"mixamorig:{side}Hand"])
                              for side in ("Right", "Left")]
                    bends = []
                    for side in ("Right", "Left"):
                        upper = rig.pose.bones[f"mixamorig:{side}Arm"]
                        fore = rig.pose.bones[f"mixamorig:{side}ForeArm"]
                        bends.append(math.degrees((upper.tail - upper.head).angle(
                            fore.tail - fore.head)))
                    shoulder_r = rig.matrix_world @ right_shoulder.head
                    shoulder_l = rig.matrix_world @ left_shoulder.head
                    outward = ((rig.matrix_world @ right_arm.tail - shoulder_r)
                               .dot((shoulder_r - shoulder_l).normalized()))
                    edge_error = abs(roll)
                    score = (sum(max(0, wrist - 90) ** 2 for wrist in wrists)
                             + sum(max(0, 30 - bend) ** 2 for bend in bends)
                             + max(0, 0.12 - outward) ** 2 * 10000
                             + edge_error ** 2 * 0.3
                             + (abs(dx) + abs(dy) + abs(dz)) * 50)
                    rows.append((round(score, 1), dx, dy, dz, roll,
                                 tuple(round(v, 1) for v in wrists),
                                 tuple(round(v, 1) for v in bends),
                                 round(outward, 2)))
    target.location = original_location
    target.rotation_quaternion = original_rotation
    print("FRAME", frame)
    for row in sorted(rows)[:8]:
        print("GRIP_SCAN", row)
