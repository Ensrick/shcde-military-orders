"""Align the Norman sword to the original right-hand sword hold."""

import math
import os

import bpy
from mathutils import Matrix, Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-norman-170pct-trial.blend"))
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

# Measured by inspect_hospitaller_grips.py from the original sword and right hand.
source_axis_in_hand = Vector((0.9875, 0.1412, 0.0697)).normalized()
source_grip_in_hand = Vector((0.0764, 0.2582, 0.0716))
right_hand_world = rig.matrix_world @ rig.pose.bones["mixamorig:RightHand"].matrix
aligned_axis = (right_hand_world.to_3x3() @ source_axis_in_hand).normalized()
right_hold = right_hand_world @ source_grip_in_hand
current_right_hold = grip_center + axis * 0.20
turn = axis.rotation_difference(aligned_axis)
camera_direction = Vector((math.sin(0.2), -math.cos(0.2), 0.35)).normalized()
face_target = (camera_direction - aligned_axis * camera_direction.dot(aligned_axis)).normalized()
face_now = turn @ (blade.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
twist = math.atan2(aligned_axis.dot(face_now.cross(face_target)),
                   face_now.dot(face_target))
turn = Quaternion(aligned_axis, twist) @ turn
relocation = (Matrix.Translation(right_hold)
              @ turn.to_matrix().to_4x4()
              @ Matrix.Translation(-current_right_hold))
part_world = {part.name: part.matrix_world.copy() for part in parts}
for part in parts:
    part.matrix_world = relocation @ part_world[part.name]

new_grip_center = relocation @ grip_center
left_hold = new_grip_center - aligned_axis * 0.20
bpy.data.objects["Left sword grip target"].location = left_hold
bpy.context.view_layer.update()


def signed_palm_plane_error(side):
    bones = rig.pose.bones
    wrist = rig.matrix_world @ bones[f"mixamorig:{side}Hand"].head
    index = rig.matrix_world @ bones[f"mixamorig:{side}HandIndex1"].head
    pinky = rig.matrix_world @ bones[f"mixamorig:{side}HandPinky1"].head
    normal = (index - wrist).cross(pinky - wrist).normalized()
    return math.degrees(math.asin(max(-1.0, min(1.0, normal.dot(aligned_axis)))))


left_hand = rig.pose.bones["mixamorig:LeftHand"]
initial_rotation = left_hand.rotation_quaternion.copy()
initial_error = signed_palm_plane_error("Left")
left_hand.rotation_quaternion = (Quaternion((0, 1, 0), math.radians(1))
                                 @ initial_rotation)
bpy.context.view_layer.update()
one_degree_error = signed_palm_plane_error("Left")
slope = one_degree_error - initial_error
if abs(slope) < 0.1:
    raise RuntimeError("Left wrist roll does not affect grip-plane alignment")
roll_correction = max(-30.0, min(30.0, -initial_error / slope))
left_hand.rotation_quaternion = (Quaternion((0, 1, 0), math.radians(roll_correction))
                                 @ initial_rotation)
bpy.context.view_layer.update()
print("LEFT_ROLL", round(roll_correction, 2),
      "residual", round(signed_palm_plane_error("Left"), 2))

for frame in range(1, 56):
    scene.frame_set(frame)


def render(name, center, ortho_scale, angle):
    direction = Vector((math.sin(angle), -math.cos(angle), 0.35)).normalized()
    camera.location = center + direction * 18.0
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = ortho_scale
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)


prefix = "hospitaller-norman-170pct-grip-aligned"
render(f"{prefix}-front.png", Vector((0, 0, 3.25)), 8.4, 0.2)
render(f"{prefix}-side.png", Vector((0, 0, 3.25)), 8.4, 1.1)
render(f"{prefix}-detail.png", Vector((-0.15, -1.0, 2.75)), 2.2, 0.2)
render(f"{prefix}-detail-side.png", Vector((-0.15, -1.0, 2.75)), 2.2, 1.1)
render(f"{prefix}-detail-oblique.png", Vector((-0.15, -1.0, 2.75)), 2.2, -0.6)
direction = Vector((math.sin(0.2), -math.cos(0.2), 0.35)).normalized()
camera.location = Vector((0, 0, 3.25)) + direction * 18.0
camera.rotation_euler = (Vector((0, 0, 3.25)) - camera.location).to_track_quat(
    "-Z", "Y").to_euler()
camera.data.ortho_scale = 8.4
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{prefix}.blend"))

print("ALIGN", "axis_change_deg", round(math.degrees(axis.angle(aligned_axis)), 2),
      "right_hold_shift", round((right_hold - current_right_hold).length, 3))
for side in ("Right", "Left"):
    bones = rig.pose.bones
    wrist = rig.matrix_world @ bones[f"mixamorig:{side}Hand"].head
    index = rig.matrix_world @ bones[f"mixamorig:{side}HandIndex1"].head
    pinky = rig.matrix_world @ bones[f"mixamorig:{side}HandPinky1"].head
    palm = wrist.lerp((index + pinky) / 2, 0.7)
    palm_normal = (index - wrist).cross(pinky - wrist).normalized()
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    along = (palm - center).dot(aligned_axis)
    radial = palm - (center + aligned_axis * along)
    print("HAND", side, "palm_radial", round(radial.length, 3),
          "along_grip", round(along, 3),
          "axis_plane_error_deg", round(math.degrees(math.asin(
              abs(palm_normal.dot(aligned_axis)))), 2))
