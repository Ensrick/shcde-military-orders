"""Find ready and held pole locations with one left-elbow pole angle."""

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
rig = bpy.data.objects["Templar"]
pole = bpy.data.objects["Left elbow high-guard pole"]
constraint = rig.pose.bones["mixamorig:LeftHand"].constraints[
    "Two-handed Norman sword grip"]
scene.frame_set(12)
ready_elbow = rig.matrix_world @ rig.pose.bones["mixamorig:LeftArm"].tail


def swing_twist(bone):
    parent = bone.parent
    relative = parent.matrix.inverted() @ bone.matrix
    rest = parent.bone.matrix_local.inverted() @ bone.bone.matrix_local
    rotation = (rest.inverted() @ relative).to_quaternion()
    twist = Quaternion((rotation.w, 0.0, rotation.y, 0.0)).normalized()
    swing = rotation @ twist.inverted()
    signed_twist = math.degrees(2 * math.atan2(twist.y, twist.w))
    return math.degrees(swing.angle), (signed_twist + 180) % 360 - 180


for angle in (105, 120, 135, 150):
    constraint.pole_angle = math.radians(angle)
    for frame in (12, 34):
        scene.frame_set(frame)
        rows = []
        for x, y, z in itertools.product(
                (-1.0, -0.5, 0.0, 0.5, 1.0),
                (-1.0, -0.5, 0.0, 0.5, 1.0),
                (2.5, 3.0, 3.5, 4.0, 4.5)):
            pole.location = Vector((x, y, z))
            bpy.context.view_layer.update()
            upper = rig.pose.bones["mixamorig:LeftArm"]
            fore = rig.pose.bones["mixamorig:LeftForeArm"]
            hand = rig.pose.bones["mixamorig:LeftHand"]
            elbow = rig.matrix_world @ upper.tail
            shoulder = rig.matrix_world @ upper.head
            behind = elbow.y - shoulder.y
            bend = math.degrees((upper.tail - upper.head).angle(
                fore.tail - fore.head))
            wrist_swing, _ = swing_twist(hand)
            _, fore_twist = swing_twist(fore)
            if frame == 12:
                score = (elbow - ready_elbow).length ** 2 * 10000
            else:
                score = max(0, 0.15 - behind) ** 2 * 10000
                score += max(0, wrist_swing - 75) ** 2
                score += max(0, abs(fore_twist) - 75) ** 2
                score += max(0, 30 - bend) ** 2
                score += max(0, 30 - fore_twist) ** 2
            rows.append((round(score, 1), (x, y, z),
                         round(behind, 2), round(bend, 1),
                         round(wrist_swing, 1), round(fore_twist, 1)))
        print("FIXED_POLE", angle, frame, sorted(rows)[:5])
