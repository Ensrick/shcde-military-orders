"""Compare the original hand-held sword with the Norman sword trial."""

import math
import os

import bpy
from mathutils import Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")


def source_sword_pose():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-cape-trial.blend"))
    rig = bpy.data.objects["Templar"]
    sword = bpy.data.objects["Sword"]
    hand = rig.matrix_world @ rig.pose.bones["mixamorig:RightHand"].tail
    grip = hand + Vector((0.10, 0.0, 0.04))
    tip = max((sword.matrix_world @ vertex.co for vertex in sword.data.vertices),
              key=lambda point: (point - grip).length)
    hand_world = rig.matrix_world @ rig.pose.bones["mixamorig:RightHand"].matrix
    axis_local = hand_world.inverted().to_3x3() @ (tip - grip).normalized()
    grip_local = hand_world.inverted() @ grip
    print("SOURCE_AXIS_IN_RIGHT_HAND", tuple(round(x, 4) for x in axis_local))
    print("SOURCE_GRIP_IN_RIGHT_HAND", tuple(round(x, 4) for x in grip_local))
    print("SOURCE_HAND", tuple(round(x, 4) for x in hand))
    print("SOURCE_GRIP", tuple(round(x, 4) for x in grip))
    print("SOURCE_SWORD", sword.parent_type, sword.parent_bone,
          sword.parent.name if sword.parent else None,
          [modifier.type for modifier in sword.modifiers])
    print("SOURCE_SWORD_MATRIX", tuple(tuple(round(x, 3) for x in row)
                                 for row in sword.matrix_world))
    return sword.matrix_world.inverted() @ grip, sword.matrix_world.inverted() @ tip, axis_local, grip_local


local_grip, local_tip, source_axis_local, source_grip_local = source_sword_pose()
for stage in ("hospitaller-norman-sword-trial.blend",
              "hospitaller-norman-twohand-trial.blend"):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, stage))
    stage_sword = bpy.data.objects["Sword"]
    print("STAGE", stage, "location", tuple(round(x, 3) for x in stage_sword.location),
          "hidden", stage_sword.hide_viewport, stage_sword.hide_render,
          "basis", tuple(tuple(round(x, 3) for x in row)
                          for row in stage_sword.matrix_basis))
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-norman-170pct-trial.blend"))
rig = bpy.data.objects["Templar"]
old_sword = bpy.data.objects["Sword"]
print("TRIAL_SWORD", old_sword.parent_type, old_sword.parent_bone,
      old_sword.parent.name if old_sword.parent else None,
      [modifier.type for modifier in old_sword.modifiers])
print("TRIAL_SWORD_MATRIX", tuple(tuple(round(x, 3) for x in row)
                            for row in old_sword.matrix_world))
print("TRIAL_SWORD_BASIS", tuple(tuple(round(x, 3) for x in row)
                           for row in old_sword.matrix_basis))
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]
old_grip = old_sword.matrix_basis @ local_grip
old_tip = old_sword.matrix_basis @ local_tip
old_axis = (old_tip - old_grip).normalized()
new_grip = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
               Vector()) / len(grip.data.vertices)
new_tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - new_grip).length)
new_axis = (new_tip - new_grip).normalized()
print("OLD_GRIP", tuple(round(x, 4) for x in old_grip))
print("OLD_AXIS", tuple(round(x, 4) for x in old_axis))
print("NEW_GRIP", tuple(round(x, 4) for x in new_grip))
print("NEW_AXIS", tuple(round(x, 4) for x in new_axis))
print("GRIP_DELTA", tuple(round(x, 4) for x in new_grip - old_grip))
print("AXIS_ANGLE", round(math.degrees(old_axis.angle(new_axis)), 2))
right_world = rig.matrix_world @ rig.pose.bones["mixamorig:RightHand"].matrix
source_axis_current = (right_world.to_3x3() @ source_axis_local).normalized()
source_grip_current = right_world @ source_grip_local
print("SOURCE_AXIS_IN_NEW_POSE", tuple(round(x, 4) for x in source_axis_current))
print("SOURCE_GRIP_IN_NEW_POSE", tuple(round(x, 4) for x in source_grip_current))
print("POSE_AXIS_ANGLE", round(math.degrees(source_axis_current.angle(new_axis)), 2))
print("POSE_GRIP_DELTA", tuple(round(x, 4) for x in new_grip - source_grip_current))
for side in ("Right", "Left"):
    hand = rig.pose.bones[f"mixamorig:{side}Hand"]
    hand_world = rig.matrix_world @ hand.matrix
    print(side, "old_axis_in_hand", tuple(round(x, 4) for x in
          hand_world.inverted().to_3x3() @ old_axis))
    print(side, "new_axis_in_hand", tuple(round(x, 4) for x in
          hand_world.inverted().to_3x3() @ new_axis))
    print(side, "new_grip_in_hand", tuple(round(x, 4) for x in
          hand_world.inverted() @ new_grip))
