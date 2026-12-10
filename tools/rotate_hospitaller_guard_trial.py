"""Preview an axial turn of the aligned Norman sword's crossguard."""

import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
bpy.ops.wm.open_mainfile(filepath=os.path.join(
    OUT, "hospitaller-norman-170pct-grip-aligned.blend"))
scene = bpy.context.scene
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
degrees = float(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "30")
label = f"{'plus' if degrees >= 0 else 'minus'}{abs(round(degrees))}"
turn = (Matrix.Translation(grip_center)
        @ Quaternion(axis, math.radians(degrees)).to_matrix().to_4x4()
        @ Matrix.Translation(-grip_center))
for part in parts:
    part.matrix_world = turn @ part.matrix_world.copy()


def render(name, center, ortho_scale, angle):
    direction = Vector((math.sin(angle), -math.cos(angle), 0.35)).normalized()
    camera.location = center + direction * 18.0
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = ortho_scale
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)


prefix = f"hospitaller-norman-170pct-guard-{label}"
render(f"{prefix}-front.png", Vector((0, 0, 3.25)), 8.4, 0.2)
render(f"{prefix}-grip.png", Vector((-0.15, -1.0, 2.75)), 2.2, 0.2)
render(f"{prefix}-grip-side.png", Vector((-0.15, -1.0, 2.75)), 2.2, 1.1)
direction = Vector((math.sin(0.2), -math.cos(0.2), 0.35)).normalized()
camera.location = Vector((0, 0, 3.25)) + direction * 18.0
camera.rotation_euler = (Vector((0, 0, 3.25)) - camera.location).to_track_quat(
    "-Z", "Y").to_euler()
camera.data.ortho_scale = 8.4
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{prefix}.blend"))
print("GUARD_ROLL", degrees, "axis", tuple(round(x, 3) for x in axis))
