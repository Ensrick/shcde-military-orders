"""Test sword-relative hand orientation on an existing attack scene."""

import math
import os

import bpy
from mathutils import Matrix, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
BASE = os.path.join(OUT, "hospitaller-140pct-overhead-strike.blend")
PREFIX = "hospitaller-overhead-grip-rotation-trial"
bpy.ops.wm.open_mainfile(filepath=BASE)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
pivot = bpy.data.objects["Norman sword attack pivot"]
camera = scene.camera
scene.frame_set(12)

for side in ("Left", "Right"):
    hand = rig.pose.bones[f"mixamorig:{side}Hand"]
    target = bpy.data.objects[f"{side} sword grip target"]
    hand_world = rig.matrix_world @ hand.matrix
    location = target.matrix_world.translation.copy()
    target.matrix_world = (Matrix.Translation(location)
                           @ hand_world.to_quaternion().to_matrix().to_4x4())
    constraint = hand.constraints["Two-handed Norman sword grip"]
    constraint.use_rotation = True
    bpy.context.view_layer.update()


def render(frame, angle, side):
    center = Vector((0, -0.2, 3.45))
    direction = Vector((math.sin(angle), -math.cos(angle), 0.35)).normalized()
    camera.location = center + direction * 18.0
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = 12.0
    scene.render.filepath = os.path.join(OUT, f"{PREFIX}-{side}-{frame:03d}.png")
    bpy.ops.render.render(write_still=True)


for frame in range(1, 91):
    scene.frame_set(frame)
    if frame in (12, 35, 45, 56):
        for side in ("Left", "Right"):
            hand = rig.pose.bones[f"mixamorig:{side}Hand"]
            target = bpy.data.objects[f"{side} sword grip target"]
            distance = ((rig.matrix_world @ hand.tail)
                        - target.matrix_world.translation).length
            angle = (target.matrix_world.to_quaternion().rotation_difference(
                (rig.matrix_world @ hand.matrix).to_quaternion()).angle)
            print("HAND", frame, side, round(distance, 4), round(math.degrees(angle), 2))
        render(frame, 0.2, "front")
        render(frame, 1.2, "side")

scene.frame_set(90)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PREFIX}.blend"))
