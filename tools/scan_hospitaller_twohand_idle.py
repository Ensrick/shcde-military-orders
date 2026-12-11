"""Find reachable two-handed downward-stab rest poses."""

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
references = {}
for side in ("Right", "Left"):
    hand = rig.pose.bones[f"mixamorig:{side}Hand"]
    references[side] = (rig.matrix_world @ hand.tail,
                        (rig.matrix_world @ hand.matrix).to_quaternion())
    hand.constraints["Two-handed Norman sword grip"].use_rotation = True


def evaluate(side, target, roll, turn, axis):
    target.rotation_euler = (Quaternion(axis, math.radians(roll))
                             @ turn @ references[side][1]).to_euler()
    bpy.context.view_layer.update()
    forearm = rig.pose.bones[f"mixamorig:{side}ForeArm"]
    hand = rig.pose.bones[f"mixamorig:{side}Hand"]
    wrist = rig.matrix_world @ hand.head
    angle = math.degrees((forearm.tail - forearm.head).angle(hand.tail - hand.head))
    error = ((rig.matrix_world @ hand.tail) - target.location).length
    body_penalty = max(0, wrist.y + 0.75) * 100
    body_penalty += max(0, wrist.x + 0.05) * 25 if side == "Right" else max(0, 0.05 - wrist.x) * 25
    return angle + 180 * error + body_penalty, angle, error, wrist


rows = []
for x in (-0.25, 0.0, 0.25):
    for y in (-1.0, -1.2, -1.4):
        for z in (2.9, 3.1, 3.3):
            for ratio_x, ratio_y in ((-0.5, -0.2), (-0.35, -0.35),
                                     (-0.2, -0.5), (0.0, -0.5)):
                axis_z = (0.25 - z) / reach
                lateral = math.sqrt(max(0.0, 1 - axis_z ** 2))
                planar = Vector((ratio_x, ratio_y, 0)).normalized() * lateral
                axis = Vector((planar.x, planar.y, axis_z))
                center = Vector((x, y, z))
                turn = old_axis.rotation_difference(axis)
                best = {}
                for side in ("Right", "Left"):
                    target = bpy.data.objects[f"{side} sword grip target"]
                    target.location = center + turn @ (references[side][0] - old_center)
                    trials = [(evaluate(side, target, roll, turn, axis), roll)
                              for roll in range(-90, 91, 15)]
                    result, roll = min(trials, key=lambda row: row[0][0])
                    evaluate(side, target, roll, turn, axis)
                    best[side] = (result, roll)
                right, right_roll = best["Right"]
                left, left_roll = best["Left"]
                rows.append((round(right[0] + left[0], 2),
                             tuple(round(v, 2) for v in center),
                             tuple(round(v, 3) for v in axis),
                             right_roll, left_roll,
                             round(right[1], 1), round(left[1], 1),
                             round(right[2], 3), round(left[2], 3),
                             tuple(round(v, 2) for v in right[3]),
                             tuple(round(v, 2) for v in left[3])))

print("TWOHAND_IDLE (score, grip, axis, right_roll, left_roll, right_wrist, left_wrist, right_error, left_error, right_wrist_pos, left_wrist_pos)")
for row in sorted(rows)[:30]:
    print("TWOHAND_IDLE", row)
