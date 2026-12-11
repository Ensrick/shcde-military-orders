"""Search held guard positions for helmet clearance and a head-level point."""

import itertools
import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "out", "hospitaller-trial",
                      "hospitaller-cross-body-rolled-grip-trial.blend")
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
scene.frame_set(12)
rig = bpy.data.objects["Templar"]
head = rig.pose.bones["mixamorig:Head"]
neck = rig.pose.bones["mixamorig:Neck"]
ready_head_world = (rig.matrix_world @ head.matrix).to_quaternion()
scene.frame_set(34)
target = bpy.data.objects["Right sword grip target"]
helmet = bpy.data.objects["Helmet"]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]
base_location = target.location.copy()
base_rotation = target.rotation_quaternion.copy()

head_world = (rig.matrix_world @ head.matrix).to_quaternion()
yaw = (head_world @ ready_head_world.inverted()).to_euler("XYZ").z
neck_world = (rig.matrix_world @ neck.matrix).to_quaternion()
neck_turn = Quaternion((0, 0, 1), -yaw * 0.6)
neck.rotation_quaternion = (neck.rotation_quaternion
                            @ neck_world.inverted() @ neck_turn @ neck_world)
bpy.context.view_layer.update()
head_world = (rig.matrix_world @ head.matrix).to_quaternion()
head.rotation_quaternion = (head.rotation_quaternion
                            @ head_world.inverted() @ ready_head_world)
bpy.context.view_layer.update()
corrected_head = (rig.matrix_world @ head.matrix).to_quaternion()
print("HEAD_LOCK_RESIDUAL_DEG", math.degrees(
    (corrected_head @ ready_head_world.inverted()).angle))


def blade_geometry():
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - center).length)
    return center, tip, (tip - center).normalized()


def wrist_swing(side):
    hand = rig.pose.bones[f"mixamorig:{side}Hand"]
    relative = hand.parent.matrix.inverted() @ hand.matrix
    rest = hand.parent.bone.matrix_local.inverted() @ hand.bone.matrix_local
    rotation = (rest.inverted() @ relative).to_quaternion()
    twist = Quaternion((rotation.w, 0, rotation.y, 0)).normalized()
    return math.degrees((rotation @ twist.inverted()).angle)


depsgraph = bpy.context.evaluated_depsgraph_get()
evaluated = helmet.evaluated_get(depsgraph)
mesh = evaluated.to_mesh()
vertices = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
lo = Vector(tuple(min(vertex[axis] for vertex in vertices) for axis in range(3)))
hi = Vector(tuple(max(vertex[axis] for vertex in vertices) for axis in range(3)))
evaluated.to_mesh_clear()
print("CORRECTED_HELMET", tuple(round(v, 2) for v in lo),
      tuple(round(v, 2) for v in hi))


def clearance(point):
    outside = Vector(tuple(max(lo[axis] - point[axis], 0,
                               point[axis] - hi[axis]) for axis in range(3)))
    return outside.length


base_axis = blade_geometry()[2]
rows = []
for x, y, z, pitch in itertools.product(
        (-0.3, -0.25, -0.2, -0.15, -0.1),
        (0.0, -0.1, -0.15, -0.2, -0.3),
        (-0.1, -0.2, -0.3), (0.08, 0.1, 0.12, 0.2)):
    target.location = base_location + Vector((x, y, z))
    desired = Vector((0, -math.sqrt(1 - pitch ** 2), pitch))
    target.rotation_quaternion = (base_axis.rotation_difference(desired)
                                  @ base_rotation)
    bpy.context.view_layer.update()
    center, tip, axis = blade_geometry()
    hand_points = []
    for side in ("Right", "Left"):
        hand = rig.pose.bones[f"mixamorig:{side}Hand"]
        hand_points.extend((rig.matrix_world @ hand.head,
                            rig.matrix_world @ hand.tail))
    minimum = min(clearance(point) for point in hand_points)
    swings = (wrist_swing("Right"), wrist_swing("Left"))
    bends = []
    errors = []
    for side in ("Right", "Left"):
        upper = rig.pose.bones[f"mixamorig:{side}Arm"]
        fore = rig.pose.bones[f"mixamorig:{side}ForeArm"]
        hand = rig.pose.bones[f"mixamorig:{side}Hand"]
        grip_target = bpy.data.objects[f"{side} sword grip target"]
        bends.append(math.degrees((upper.tail - upper.head).angle(
            fore.tail - fore.head)))
        errors.append((rig.matrix_world @ hand.tail
                       - grip_target.matrix_world.translation).length)
    score = (tip.z - 4.0) ** 2 * 100
    score += max(0, 0.24 - minimum) ** 2 * 10000
    score += sum(max(0, swing - 85) ** 2 for swing in swings)
    score += sum(max(0, 40 - bend) ** 2 for bend in bends)
    score += sum((error * 500) ** 2 for error in errors)
    rows.append((round(score, 1), (x, y, z, pitch),
                 round(tip.z, 2), round(minimum, 2),
                 tuple(round(value, 1) for value in swings),
                 tuple(round(value, 1) for value in bends),
                 tuple(round(value, 3) for value in errors),
                 tuple(tuple(round(value, 2) for value in point)
                       for point in hand_points)))
for row in sorted(rows)[:30]:
    print("HEAD_SAFE", row)
