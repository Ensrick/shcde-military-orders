"""Keep the proven right-hand grip while reducing the Norman sword to 140%."""

import math
import os

import bpy
from mathutils import Matrix, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
bpy.ops.wm.open_mainfile(filepath=os.path.join(
    OUT, "hospitaller-norman-170pct-guard-plus60.blend"))
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
camera = scene.camera
parts = [bpy.data.objects[name] for name in (
    "SwordBlade_low", "SwordGuard_low", "SwordGrip_low", "SwordPommel_low")]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]
grip_center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                  Vector()) / len(grip.data.vertices)
tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
          key=lambda point: (point - grip_center).length)
axis = (tip - grip_center).normalized()
right_hold = grip_center + axis * 0.20
factor = 140 / 170
scale = (Matrix.Translation(right_hold)
         @ Matrix.Scale(factor, 4)
         @ Matrix.Translation(-right_hold))
left_target = bpy.data.objects["Left sword grip target"]
left_target.location = scale @ left_target.location
for part in parts:
    part.matrix_world = scale @ part.matrix_world.copy()

for frame in range(1, 56):
    scene.frame_set(frame)

new_grip_center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                      Vector()) / len(grip.data.vertices)
new_tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - new_grip_center).length)
if abs((new_tip - new_grip_center).length / (tip - grip_center).length - factor) > 0.001:
    raise RuntimeError("Sword scale does not match the 140% target")


def render(name, angle):
    center = Vector((0, 0, 2.6))
    direction = Vector((math.sin(angle), -math.cos(angle), 0.35)).normalized()
    camera.location = center + direction * 18.0
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = 8.2
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)


prefix = "hospitaller-norman-140pct-guard-plus60"
render(f"{prefix}-front.png", 0.2)
render(f"{prefix}-side.png", 1.1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{prefix}.blend"))
print("READY_140", "grip", tuple(round(x, 3) for x in new_grip_center),
      "tip_reach", round((new_tip - new_grip_center).length, 3),
      "left_target", tuple(round(x, 3) for x in left_target.location))
