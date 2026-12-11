"""Preview the Norman sword in a static two-handed Hospitaller stance."""

import math
import os

import bpy
from mathutils import Matrix, Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-norman-sword-trial.blend"))
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
camera = scene.camera
shield = bpy.data.objects["Shield"]
shield.hide_render = True
shield.hide_viewport = True

parts = [bpy.data.objects[name] for name in (
    "SwordBlade_low", "SwordGuard_low", "SwordGrip_low", "SwordPommel_low")]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]
old_grip = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
               Vector()) / len(grip.data.vertices)
tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
          key=lambda point: (point - old_grip).length)
old_direction = (tip - old_grip).normalized()
new_grip = Vector((-0.12, -1.00, 2.47))
new_direction = Vector((-0.28, -0.34, 0.90)).normalized()
turn = old_direction.rotation_difference(new_direction)
camera_direction = Vector((math.sin(0.2), -math.cos(0.2), 0.35)).normalized()
face_target = (camera_direction - new_direction * camera_direction.dot(new_direction)).normalized()
face_now = turn @ (blade.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
twist = math.atan2(new_direction.dot(face_now.cross(face_target)),
                   face_now.dot(face_target))
turn = Quaternion(new_direction, twist) @ turn
relocation = (Matrix.Translation(new_grip)
              @ turn.to_matrix().to_4x4()
              @ Matrix.Translation(-old_grip))
part_world = {part.name: part.matrix_world.copy() for part in parts}

for side, hand_target in (
    ("Right", new_grip + new_direction * 0.20),
    ("Left", new_grip - new_direction * 0.20),
):
    target = bpy.data.objects.new(f"{side} sword grip target", None)
    scene.collection.objects.link(target)
    target.location = hand_target
    hand_bone = rig.pose.bones[f"mixamorig:{side}Hand"]
    constraint = hand_bone.constraints.new("IK")
    constraint.name = "Two-handed Norman sword grip"
    constraint.target = target
    constraint.chain_count = 3
    constraint.iterations = 200
    constraint.use_stretch = False

bpy.context.view_layer.update()
for part in parts:
    part.matrix_world = relocation @ part_world[part.name]
# The weapon is hand-parented; hold its world pose while correcting wrist roll.
sword_world = {part.name: part.matrix_world.copy() for part in parts}
for side, degrees in (("Right", 40), ("Left", 10)):
    hand = rig.pose.bones[f"mixamorig:{side}Hand"]
    hand.rotation_quaternion = (Quaternion((0, 1, 0), math.radians(degrees))
                                @ hand.rotation_quaternion.copy())
bpy.context.view_layer.update()
for part in parts:
    part.matrix_world = sword_world[part.name]

for frame in range(1, 56):
    scene.frame_set(frame)


full_scale = camera.data.ortho_scale


def position_camera(center, turn_angle, ortho_scale):
    direction = Vector((math.sin(turn_angle), -math.cos(turn_angle), 0.35)).normalized()
    camera.location = center + direction * 11.8
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = ortho_scale


def render(name, turn_angle, center=Vector((0, 0, 2.15)), ortho_scale=full_scale):
    position_camera(center, turn_angle, ortho_scale)
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)


render("hospitaller-norman-twohand-front.png", 0.2)
render("hospitaller-norman-twohand-side.png", 1.1)
render("hospitaller-norman-twohand-threequarter.png", 0.6)
render("hospitaller-norman-twohand-detail.png", 0.2,
       center=Vector((-0.15, -1.0, 2.75)), ortho_scale=2.6)
position_camera(Vector((0, 0, 2.15)), 0.2, full_scale)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "hospitaller-norman-twohand-trial.blend"))
print("TWOHAND", [(side, tuple(rig.pose.bones[f"mixamorig:{side}Hand"].tail))
                  for side in ("Left", "Right")])
