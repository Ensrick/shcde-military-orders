"""Find an anatomical hand roll for the sword-down idle target."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
bpy.ops.wm.open_mainfile(filepath=os.path.join(
    OUT, "hospitaller-norman-170pct-guard-plus60.blend"))
rig = bpy.data.objects["Templar"]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]
old_center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
old_tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - old_center).length)
old_axis = (old_tip - old_center).normalized()
new_center = Vector((-0.90, -1.25, 2.20))
new_axis = Vector((-0.82, -0.10, -0.56)).normalized()
turn = old_axis.rotation_difference(new_axis)
right_hand = rig.pose.bones["mixamorig:RightHand"]
right_world = rig.matrix_world @ right_hand.matrix
right_tail = rig.matrix_world @ right_hand.tail
target = bpy.data.objects["Right sword grip target"]
target.location = new_center + turn @ (right_tail - old_center)
right_hand.constraints["Two-handed Norman sword grip"].use_rotation = True
left_target = bpy.data.objects["Left sword grip target"]
left_target.location = Vector((0.85, -0.45, 1.75))
rig.pose.bones["mixamorig:LeftHand"].constraints[
    "Two-handed Norman sword grip"].use_rotation = False

rows = []
for degrees in range(-180, 181, 15):
    target.rotation_euler = (Quaternion(new_axis, math.radians(degrees))
                             @ turn @ right_world.to_quaternion()).to_euler()
    bpy.context.view_layer.update()
    forearm = rig.pose.bones["mixamorig:RightForeArm"]
    hand = rig.pose.bones["mixamorig:RightHand"]
    wrist_angle = math.degrees((forearm.tail - forearm.head).angle(
        hand.tail - hand.head))
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - center).length)
    blade_axis = (tip - center).normalized()
    rows.append((round(wrist_angle, 2), degrees,
                 round((rig.matrix_world @ hand.tail - target.location).length, 3),
                 round(math.degrees(blade_axis.angle(new_axis)), 2),
                 round(tip.z, 3),
                 tuple(round(x, 2) for x in rig.matrix_world @ hand.head)))

print("WRIST_SCAN best_first (wrist_angle, roll_deg, hand_target_error, axis_error, tip_z, wrist_position)")
for row in sorted(rows)[:12]:
    print("WRIST_SCAN", row)
