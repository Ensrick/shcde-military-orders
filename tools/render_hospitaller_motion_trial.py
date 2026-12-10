"""Render a short root-sway collision check from the editable cape trial."""

import math
import os

import bpy
from mathutils import Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
FRAMES = os.path.join(OUT, "motion-frames")
os.makedirs(FRAMES, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-cape-trial.blend"))

scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
for frame, displacement in ((1, 0.0), (15, 0.12), (29, 0.0),
                            (43, -0.12), (57, 0.0), (105, 0.0)):
    rig.location.x = displacement
    rig.keyframe_insert(data_path="location", frame=frame)

for side, direction in (("Left", 1), ("Right", -1)):
    arm = rig.pose.bones[f"mixamorig:{side}Arm"]
    arm.rotation_mode = "XYZ"
    for frame, angle in ((1, 0.0), (15, 0.18), (29, 0.0),
                         (43, -0.18), (57, 0.0), (105, 0.0)):
        arm.rotation_euler.z = direction * angle
        arm.keyframe_insert(data_path="rotation_euler", frame=frame)

camera = scene.camera
center = Vector((0, 0, 2.0))
direction = Vector((math.sin(1.1), -math.cos(1.1), 0.35)).normalized()
camera.location = center + direction * 11.8
camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
for name in ("Shield", "Sword"):
    bpy.data.objects[name].hide_render = True

scene.frame_start = 1
scene.frame_end = 105
scene.render.fps = 24
scene.render.resolution_x = 480
scene.render.resolution_y = 480
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
for frame in range(scene.frame_start, scene.frame_end + 1):
    scene.frame_set(frame)
    scene.render.filepath = os.path.join(FRAMES, f"cape-motion-{frame:03d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"MOTION_FRAME {frame}", flush=True)

scene.frame_set(105)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "hospitaller-cape-motion-trial.blend"))
