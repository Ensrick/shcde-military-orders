"""Search the flat high guard for a continuous left-forearm twist branch."""

import itertools
import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "out", "hospitaller-trial",
                      "hospitaller-diagonal-right-flat-high-guard-trial.blend")
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
scene.frame_set(34)
rig = bpy.data.objects["Templar"]
pole = bpy.data.objects["Left elbow high-guard pole"]
constraint = rig.pose.bones["mixamorig:LeftHand"].constraints[
    "Two-handed Norman sword grip"]


def swing_twist(bone):
    parent = bone.parent
    relative = parent.matrix.inverted() @ bone.matrix
    rest = parent.bone.matrix_local.inverted() @ bone.bone.matrix_local
    rotation = (rest.inverted() @ relative).to_quaternion()
    twist = Quaternion((rotation.w, 0.0, rotation.y, 0.0)).normalized()
    swing = rotation @ twist.inverted()
    signed_twist = math.degrees(2 * math.atan2(twist.y, twist.w))
    return math.degrees(swing.angle), (signed_twist + 180) % 360 - 180


rows = []
for x, y, z, angle in itertools.product(
        (0.0, 0.3, 0.6, 0.9), (0.0, 0.3, 0.6, 0.9),
        (3.0, 3.4, 3.8, 4.2), range(-180, 180, 15)):
    pole.location = Vector((x, y, z))
    constraint.pole_angle = math.radians(angle)
    bpy.context.view_layer.update()
    upper = rig.pose.bones["mixamorig:LeftArm"]
    fore = rig.pose.bones["mixamorig:LeftForeArm"]
    hand = rig.pose.bones["mixamorig:LeftHand"]
    grip = bpy.data.objects["Left sword grip target"]
    elbow = rig.matrix_world @ upper.tail
    shoulder = rig.matrix_world @ upper.head
    behind = elbow.y - shoulder.y
    bend = math.degrees((upper.tail - upper.head).angle(
        fore.tail - fore.head))
    wrist_swing, _ = swing_twist(hand)
    _, forearm_twist = swing_twist(fore)
    error = ((rig.matrix_world @ hand.tail)
             - grip.matrix_world.translation).length
    if forearm_twist > 0:
        continue
    score = max(0, 0.15 - behind) ** 2 * 10000
    score += max(0, 30 - bend) ** 2
    score += max(0, wrist_swing - 75) ** 2
    score += max(0, abs(forearm_twist) - 75) ** 2
    score += (error * 500) ** 2
    rows.append((round(score, 1), (x, y, z, angle),
                 round(behind, 2), round(bend, 1),
                 round(wrist_swing, 1), round(forearm_twist, 1),
                 round(error, 3)))

for row in sorted(rows)[:20]:
    print("BRANCH", row)
