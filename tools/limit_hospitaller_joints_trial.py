"""Apply rig-local IK guardrails to an isolated sword-attack trial."""

import math
import os

import bpy


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = os.environ.get("JOINT_SOURCE") or os.path.join(
    OUT, "hospitaller-hand-driven-overhead-strike-trial.blend")
MODE = os.environ.get("TRIAL_MODE", "full")
SOURCE_LABEL = "prep" if "prep" in os.path.basename(SOURCE) else "overhead"
PREFIX = f"hospitaller-joint-limits-{MODE}-{SOURCE_LABEL}-trial"
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]


def limits(bone, x, y, z):
    for axis, pair in zip("xyz", (x, y, z)):
        setattr(bone, f"use_ik_limit_{axis}", True)
        setattr(bone, f"ik_min_{axis}", math.radians(pair[0]))
        setattr(bone, f"ik_max_{axis}", math.radians(pair[1]))


for side in ("Right", "Left"):
    elbow = rig.pose.bones[f"mixamorig:{side}ForeArm"]
    elbow_z = (-135, 20) if side == "Right" else (-20, 135)
    if MODE in ("hinge-only", "wrist-soft"):
        elbow.use_ik_limit_z = True
        elbow.ik_min_z = math.radians(elbow_z[0])
        elbow.ik_max_z = math.radians(elbow_z[1])
        if MODE == "hinge-only":
            rig.pose.bones[f"mixamorig:{side}Hand"].constraints[
                "Two-handed Norman sword grip"].use_rotation = False
        else:
            limits(rig.pose.bones[f"mixamorig:{side}Hand"],
                   (-70, 70), (-60, 60), (-80, 80))
    else:
        limits(rig.pose.bones[f"mixamorig:{side}Arm"],
               (-100, 100), (-80, 80), (-160, 160))
        limits(elbow, (-25, 25), (-80, 80), elbow_z)
        limits(rig.pose.bones[f"mixamorig:{side}Hand"],
               (-65, 65), (-40, 40), (-35, 35))

frames = ((12, 22, 34, 40, 52, 90) if SOURCE_LABEL == "prep" else
          (12, 22, 34, 40, 44, 45, 47, 49, 54, 56, 64))
for frame in frames:
    scene.frame_set(frame)
    for side in ("Right", "Left"):
        hand = rig.pose.bones[f"mixamorig:{side}Hand"]
        target = bpy.data.objects[f"{side} sword grip target"]
        error = ((rig.matrix_world @ hand.tail)
                 - target.matrix_world.translation).length
        upper = rig.pose.bones[f"mixamorig:{side}Arm"]
        fore = rig.pose.bones[f"mixamorig:{side}ForeArm"]
        elbow = math.degrees((upper.tail - upper.head).angle(
            fore.tail - fore.head))
        print("JOINT", frame, side, "elbow", round(elbow, 1),
              "grip_error_m", round(error, 3))
    if frame in ((12, 22, 34, 40, 52) if SOURCE_LABEL == "prep" else
                 (12, 34, 45, 49, 56)):
        for view, angle in (("front", 0.2), ("side", 1.2)):
            camera = scene.camera
            from mathutils import Vector
            center = Vector((0, -0.2, 3.45))
            direction = Vector((math.sin(angle), -math.cos(angle), 0.35)).normalized()
            camera.location = center + direction * 18.0
            camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
            camera.data.ortho_scale = 12.0
            scene.render.filepath = os.path.join(OUT, f"{PREFIX}-{view}-{frame:03d}.png")
            bpy.ops.render.render(write_still=True)

scene.frame_set(90)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PREFIX}.blend"))
