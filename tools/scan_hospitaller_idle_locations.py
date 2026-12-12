"""Search reachable sword-down holds with a natural right wrist."""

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
reach = (old_tip - old_center).length
right_hand = rig.pose.bones["mixamorig:RightHand"]
right_world = rig.matrix_world @ right_hand.matrix
right_tail = rig.matrix_world @ right_hand.tail
target = bpy.data.objects["Right sword grip target"]
right_hand.constraints["Two-handed Norman sword grip"].use_rotation = True
bpy.data.objects["Left sword grip target"].location = Vector((0.85, -0.45, 1.75))
rig.pose.bones["mixamorig:LeftHand"].constraints[
    "Two-handed Norman sword grip"].use_rotation = False

rows = []
for x in (-0.55, -0.75, -0.95):
    for y in (-0.70, -0.90, -1.10):
        for z in (2.25, 2.50, 2.75):
            for axis_y in (-0.10, -0.30):
                axis_z = (0.25 - z) / reach
                axis_x = -math.sqrt(max(0.0, 1.0 - axis_y ** 2 - axis_z ** 2))
                new_axis = Vector((axis_x, axis_y, axis_z))
                new_center = Vector((x, y, z))
                turn = old_axis.rotation_difference(new_axis)
                target.location = new_center + turn @ (right_tail - old_center)
                for roll in range(-60, 76, 15):
                    target.rotation_euler = (Quaternion(new_axis, math.radians(roll))
                                             @ turn @ right_world.to_quaternion()).to_euler()
                    bpy.context.view_layer.update()
                    forearm = rig.pose.bones["mixamorig:RightForeArm"]
                    hand = rig.pose.bones["mixamorig:RightHand"]
                    wrist_angle = math.degrees((forearm.tail - forearm.head).angle(
                        hand.tail - hand.head))
                    target_error = ((rig.matrix_world @ hand.tail) - target.location).length
                    wrist = rig.matrix_world @ hand.head
                    if wrist.x > -0.5 or wrist.y > -0.55:
                        continue
                    score = wrist_angle + 150 * target_error + max(0, wrist.x + 0.65) * 20
                    rows.append((round(score, 2), round(wrist_angle, 2),
                                 round(target_error, 3), (x, y, z), round(axis_y, 2),
                                 roll, tuple(round(v, 2) for v in wrist)))

print("REACHABLE_IDLE top (score, wrist_deg, target_error, grip_center, axis_y, roll, wrist_position)")
for row in sorted(rows)[:25]:
    print("REACHABLE_IDLE", row)
