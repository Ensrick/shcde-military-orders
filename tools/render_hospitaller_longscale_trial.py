"""Preview a scaled two-handed Norman sword without changing the fitted pose."""

import math
import os

import bpy
from mathutils import Matrix, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-norman-twohand-trial.blend"))
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
camera = scene.camera
parts = [bpy.data.objects[name] for name in (
    "SwordBlade_low", "SwordGuard_low", "SwordGrip_low", "SwordPommel_low")]
grip = bpy.data.objects["SwordGrip_low"]
grip_center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                  Vector()) / len(grip.data.vertices)
factor = float(os.environ.get("SWORD_FACTOR", "1.7"))
if factor <= 0:
    raise ValueError("SWORD_FACTOR must be positive")
label = f"{round(factor * 100)}pct"
enlarge = (Matrix.Translation(grip_center)
           @ Matrix.Scale(factor, 4)
           @ Matrix.Translation(-grip_center))
for part in parts:
    part.matrix_world = enlarge @ part.matrix_world.copy()

blade = bpy.data.objects["SwordBlade_low"]
tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
          key=lambda point: (point - grip_center).length)
axis = (tip - grip_center).normalized()
grip_points = [grip.matrix_world @ vertex.co for vertex in grip.data.vertices]
grip_length = max((point - grip_center).dot(axis) for point in grip_points) - min(
    (point - grip_center).dot(axis) for point in grip_points)
grip_radius = max(((point - grip_center) - axis * (point - grip_center).dot(axis)).length
                  for point in grip_points)


def render(name, center, ortho_scale, turn):
    direction = Vector((math.sin(turn), -math.cos(turn), 0.35)).normalized()
    camera.location = center + direction * 18.0
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = ortho_scale
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)


view_center = Vector((0, 0, 3.25))
view_scale = max(8.4, 3.0 + 2.7 * factor)
render(f"hospitaller-norman-{label}-front.png", view_center, view_scale, 0.2)
render(f"hospitaller-norman-{label}-side.png", view_center, view_scale, 1.1)
render(f"hospitaller-norman-{label}-grip.png", Vector((-0.15, -1.0, 2.75)), 3.2, 0.2)
render(f"hospitaller-norman-{label}-grip-side.png", Vector((-0.15, -1.0, 2.75)), 2.2, 1.1)
render(f"hospitaller-norman-{label}-grip-back.png", Vector((-0.15, -1.0, 2.75)), 2.2, 3.3)
direction = Vector((math.sin(0.2), -math.cos(0.2), 0.35)).normalized()
camera.location = view_center + direction * 18.0
camera.rotation_euler = (view_center - camera.location).to_track_quat(
    "-Z", "Y").to_euler()
camera.data.ortho_scale = view_scale
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"hospitaller-norman-{label}-trial.blend"))

print("SCALE_TEST", f"factor={factor}", f"grip_length={grip_length:.3f}",
      f"grip_radius={grip_radius:.3f}", f"tip_reach={(tip - grip_center).length:.3f}")
for side in ("Right", "Left"):
    bones = rig.pose.bones
    wrist = rig.matrix_world @ bones[f"mixamorig:{side}Hand"].head
    index = rig.matrix_world @ bones[f"mixamorig:{side}HandIndex1"].head
    pinky = rig.matrix_world @ bones[f"mixamorig:{side}HandPinky1"].head
    palm_normal = (index - wrist).cross(pinky - wrist).normalized()
    print("PALM", side, f"axis_deviation_deg={math.degrees(math.asin(abs(palm_normal.dot(axis)))):.1f}")
    palm = wrist.lerp((index + pinky) / 2, 0.7)
    axis_offset = (palm - grip_center).dot(axis)
    radial = palm - (grip_center + axis * axis_offset)
    print("HAND", side, "palm", tuple(round(v, 3) for v in palm),
          f"along_grip={axis_offset:.3f}", "radial", tuple(round(v, 3) for v in radial),
          f"distance={radial.length:.3f}")
