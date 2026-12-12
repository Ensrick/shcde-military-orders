"""Pose the two-handed Hospitaller sword down for a relaxed idle trial."""

import math
import os

import bpy
from mathutils import Matrix, Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
bpy.ops.wm.open_mainfile(filepath=os.path.join(
    OUT, "hospitaller-norman-170pct-guard-plus60.blend"))
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
camera = scene.camera
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]
old_center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
old_tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - old_center).length)
old_axis = (old_tip - old_center).normalized()
new_center = Vector((-0.05, -1.10, 2.80))
new_axis = Vector((-0.65, -0.10, -0.75)).normalized()
turn = old_axis.rotation_difference(new_axis)
wrist_roll = math.radians(45)

for side in ("Right", "Left"):
    hand = rig.pose.bones[f"mixamorig:{side}Hand"]
    hand_world = rig.matrix_world @ hand.matrix
    current_tail = rig.matrix_world @ hand.tail
    target = bpy.data.objects[f"{side} sword grip target"]
    target.location = new_center + turn @ (current_tail - old_center)
    pose_rotation = turn @ hand_world.to_quaternion()
    if side == "Right":
        pose_rotation = Quaternion(new_axis, wrist_roll) @ pose_rotation
    target.rotation_euler = pose_rotation.to_euler()
    constraint = hand.constraints["Two-handed Norman sword grip"]
    constraint.use_rotation = True

left_target = bpy.data.objects["Left sword grip target"]
left_target.location = Vector((0.85, -0.45, 1.75))
rig.pose.bones["mixamorig:LeftHand"].constraints[
    "Two-handed Norman sword grip"].use_rotation = False

bpy.context.view_layer.update()
for frame in range(1, 56):
    scene.frame_set(frame)

# The wrist rolls into alignment while the round grip stays put. Restore the
# guard and blade roll so the approved ready-stance orientation is retained.
parts = [bpy.data.objects[name] for name in (
    "SwordBlade_low", "SwordGuard_low", "SwordGrip_low", "SwordPommel_low")]
rolled_center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                    Vector()) / len(grip.data.vertices)
counterturn = (Matrix.Translation(rolled_center)
               @ Quaternion(new_axis, -wrist_roll).to_matrix().to_4x4()
               @ Matrix.Translation(-rolled_center))
for part in parts:
    part.matrix_world = counterturn @ part.matrix_world.copy()

forearm = rig.pose.bones["mixamorig:RightForeArm"]
hand = rig.pose.bones["mixamorig:RightHand"]
wrist_angle = math.degrees((forearm.tail - forearm.head).angle(
    hand.tail - hand.head))
if wrist_angle > 20:
    raise RuntimeError(f"Idle right wrist bends {wrist_angle:.1f} degrees")


def render(name, center, ortho_scale, angle):
    direction = Vector((math.sin(angle), -math.cos(angle), 0.35)).normalized()
    camera.location = center + direction * 18.0
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = ortho_scale
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)


prefix = "hospitaller-norman-sword-down-idle-neutral-wrist-trial"
render(f"{prefix}-front.png", Vector((-0.4, 0, 2.3)), 8.6, 0.2)
render(f"{prefix}-side.png", Vector((-0.4, 0, 2.3)), 8.6, 1.1)
render(f"{prefix}-detail.png", Vector((-0.45, -0.9, 2.8)), 3.0, 0.2)
direction = Vector((math.sin(0.2), -math.cos(0.2), 0.35)).normalized()
camera.location = Vector((-0.4, 0, 2.3)) + direction * 18.0
camera.rotation_euler = (Vector((-0.4, 0, 2.3)) - camera.location).to_track_quat(
    "-Z", "Y").to_euler()
camera.data.ortho_scale = 8.6
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{prefix}.blend"))

actual_center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                    Vector()) / len(grip.data.vertices)
actual_tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
                 key=lambda point: (point - actual_center).length)
actual_axis = (actual_tip - actual_center).normalized()
print("IDLE", "grip", tuple(round(x, 3) for x in actual_center),
      "tip", tuple(round(x, 3) for x in actual_tip),
      "axis_error_deg", round(math.degrees(actual_axis.angle(new_axis)), 2))
for side in ("Right", "Left"):
    target = bpy.data.objects[f"{side} sword grip target"]
    hand = rig.pose.bones[f"mixamorig:{side}Hand"]
    print("HAND", side, "target_error", round(
        ((rig.matrix_world @ hand.tail) - target.location).length, 3))
print("RIGHT_WRIST_ANGLE", round(wrist_angle, 2))
