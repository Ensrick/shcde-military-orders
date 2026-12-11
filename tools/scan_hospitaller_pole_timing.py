"""Scan elbow-pole timing through the high-guard lift and recovery."""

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
scene.frame_set(12)
ready_rotation = target.rotation_quaternion.copy()
scene.frame_set(34)
held_rotation = target.rotation_quaternion.copy()
poles = {
    "Right": (bpy.data.objects["Right elbow flat high-guard pole"],
              Vector((0.05, 0.55, 3.95)), Vector((-0.5, 0.0, 3.3))),
    "Left": (bpy.data.objects["Left elbow high-guard pole"],
             Vector((1.0, -1.0, 4.0)), Vector((0.2, 0.3, 3.3))),
}


def swing_twist(bone):
    parent = bone.parent
    relative = parent.matrix.inverted() @ bone.matrix
    rest = parent.bone.matrix_local.inverted() @ bone.bone.matrix_local
    rotation = (rest.inverted() @ relative).to_quaternion()
    twist = Quaternion((rotation.w, 0.0, rotation.y, 0.0)).normalized()
    swing = rotation @ twist.inverted()
    signed_twist = math.degrees(2 * math.atan2(twist.y, twist.w))
    return math.degrees(swing.angle), (signed_twist + 180) % 360 - 180


def score_pose():
    score = 0.0
    metrics = []
    for side in ("Right", "Left"):
        upper = rig.pose.bones[f"mixamorig:{side}Arm"]
        fore = rig.pose.bones[f"mixamorig:{side}ForeArm"]
        hand = rig.pose.bones[f"mixamorig:{side}Hand"]
        grip = bpy.data.objects[f"{side} sword grip target"]
        elbow = math.degrees((upper.tail - upper.head).angle(
            fore.tail - fore.head))
        wrist_swing, _ = swing_twist(hand)
        _, forearm_twist = swing_twist(fore)
        error = ((rig.matrix_world @ hand.tail)
                 - grip.matrix_world.translation).length
        score += max(0, wrist_swing - 74) ** 2
        score += max(0, abs(forearm_twist) - 74) ** 2
        score += max(0, 30 - elbow) ** 2
        score += (error * 500) ** 2
        metrics.append((side, round(elbow, 1), round(wrist_swing, 1),
                        round(forearm_twist, 1), round(error, 3)))
    return round(score, 1), metrics


for frame in (20, 22, 24, 26, 28, 30, 32, 42, 44, 46):
    scene.frame_set(frame)
    rows = []
    for fraction in (0.0, 0.25, 0.5, 0.75, 1.0):
        for pole, ready, held in poles.values():
            pole.location = ready.lerp(held, fraction)
        bpy.context.view_layer.update()
        score, metrics = score_pose()
        rows.append((score, fraction, metrics))
    print("FRAME", frame, "BEST", sorted(rows)[:3])

for frame in (20, 22, 24, 26, 28, 30, 32, 42, 44, 46):
    scene.frame_set(frame)
    rows = []
    for pole_fraction in (0.0, 0.25, 0.5, 0.75, 1.0):
        for pole, ready, held in poles.values():
            pole.location = ready.lerp(held, pole_fraction)
        for blade_fraction in (0.0, 0.25, 0.5, 0.75, 1.0):
            target.rotation_quaternion = ready_rotation.slerp(
                held_rotation, blade_fraction)
            bpy.context.view_layer.update()
            score, metrics = score_pose()
            rows.append((score, pole_fraction, blade_fraction, metrics))
    print("BLADE_TIMING", frame, sorted(rows)[:5])
