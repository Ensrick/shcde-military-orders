"""Find intermediate left-elbow guides with gradual forearm rotation."""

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
target = bpy.data.objects["Right sword grip target"]
left_pole = bpy.data.objects["Left elbow high-guard pole"]
right_pole = bpy.data.objects["Right elbow flat high-guard pole"]
constraint = rig.pose.bones["mixamorig:LeftHand"].constraints[
    "Two-handed Norman sword grip"]
scene.frame_set(12)
ready_rotation = target.rotation_quaternion.copy()
scene.frame_set(34)
held_rotation = target.rotation_quaternion.copy()


def swing_twist(bone):
    parent = bone.parent
    relative = parent.matrix.inverted() @ bone.matrix
    rest = parent.bone.matrix_local.inverted() @ bone.bone.matrix_local
    rotation = (rest.inverted() @ relative).to_quaternion()
    twist = Quaternion((rotation.w, 0.0, rotation.y, 0.0)).normalized()
    swing = rotation @ twist.inverted()
    signed_twist = math.degrees(2 * math.atan2(twist.y, twist.w))
    return math.degrees(swing.angle), (signed_twist + 180) % 360 - 180


for frame, desired_twist in ((24, 0), (26, 20), (28, 40), (30, 60)):
    scene.frame_set(frame)
    right_pole.location = Vector((-0.5, 0.0, 3.3))
    rows = []
    for pole_fraction in (0.5, 0.75, 1.0):
        left_pole.location = Vector((1, -1, 4)).lerp(
            Vector((0.2, 0.3, 3.3)), pole_fraction)
        for angle in range(-180, 181, 15):
            constraint.pole_angle = math.radians(angle)
            for blade_fraction in (0.0, 0.25, 0.5, 0.75, 1.0):
                target.rotation_quaternion = ready_rotation.slerp(
                    held_rotation, blade_fraction)
                bpy.context.view_layer.update()
                upper = rig.pose.bones["mixamorig:LeftArm"]
                fore = rig.pose.bones["mixamorig:LeftForeArm"]
                hand = rig.pose.bones["mixamorig:LeftHand"]
                shoulder = rig.matrix_world @ upper.head
                elbow = rig.matrix_world @ upper.tail
                behind = elbow.y - shoulder.y
                wrist_swing, _ = swing_twist(hand)
                _, forearm_twist = swing_twist(fore)
                bend = math.degrees((upper.tail - upper.head).angle(
                    fore.tail - fore.head))
                score = (forearm_twist - desired_twist) ** 2
                score += max(0, wrist_swing - 75) ** 2 * 3
                score += max(0, -behind) ** 2 * 2000
                score += max(0, 30 - bend) ** 2
                rows.append((round(score, 1), pole_fraction, angle,
                             blade_fraction, round(behind, 2),
                             round(wrist_swing, 1),
                             round(forearm_twist, 1), round(bend, 1)))
    print("FRAME", frame, "BEST", sorted(rows)[:10])
