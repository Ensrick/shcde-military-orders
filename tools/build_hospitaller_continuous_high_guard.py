"""Use one left-elbow pole orientation through the whole high-guard lift."""

import math
import os

import bpy
from mathutils import Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = os.path.join(OUT, "hospitaller-diagonal-right-flat-high-guard-trial.blend")
PREFIX = "hospitaller-diagonal-right-continuous-high-guard-trial"
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
pole = bpy.data.objects["Left elbow high-guard pole"]
constraint = rig.pose.bones["mixamorig:LeftHand"].constraints[
    "Two-handed Norman sword grip"]
constraint.pole_angle = math.radians(135)
ready = Vector((0.0, 1.0, 4.0))
held = Vector((-1.0, -1.0, 4.0))
for frame, fraction in ((1, 0.0), (12, 0.0), (22, 0.5),
                        (34, 1.0), (40, 1.0), (52, 0.0), (90, 0.0)):
    scene.frame_set(frame)
    pole.location = ready.lerp(held, fraction)
    pole.keyframe_insert(data_path="location", frame=frame)

camera = scene.camera
for frame in (12, 20, 22, 24, 26, 28, 30, 34, 40, 44, 46, 52):
    scene.frame_set(frame)
    for side in ("Right", "Left"):
        hand = rig.pose.bones[f"mixamorig:{side}Hand"]
        grip = bpy.data.objects[f"{side} sword grip target"]
        error = ((rig.matrix_world @ hand.tail)
                 - grip.matrix_world.translation).length
        print("GRIP", frame, side, round(error, 4))
    for view, angle in (("front", 0.2), ("side", 1.2)):
        look = Vector((0, -0.2, 3.45))
        direction = Vector((math.sin(angle), -math.cos(angle), 0.35)).normalized()
        camera.location = look + direction * 18.0
        camera.rotation_euler = (look - camera.location).to_track_quat(
            "-Z", "Y").to_euler()
        camera.data.ortho_scale = 10.0
        scene.render.filepath = os.path.join(OUT, f"{PREFIX}-{view}-{frame:03d}.png")
        bpy.ops.render.render(write_still=True)

scene.frame_set(34)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PREFIX}.blend"))
