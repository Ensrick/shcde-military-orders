"""Fit the local Norman sword to the Hospitaller's right hand for review."""

import math
import os

import bpy
from mathutils import Matrix, Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = os.path.join(ROOT, "out", "source", "swords", "2-handed-norman-sword")
FBX = os.path.join(SOURCE, "source", "2HNorman Sword.fbx")
TEXTURES = os.path.join(SOURCE, "textures")

bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-cape-trial.blend"))
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
old_sword = bpy.data.objects["Sword"]
hand = rig.matrix_world @ rig.pose.bones["mixamorig:RightHand"].tail
grip_target = hand + Vector((0.10, 0.0, 0.04))
tip = max((old_sword.matrix_world @ vertex.co for vertex in old_sword.data.vertices),
          key=lambda point: (point - grip_target).length)
blade_direction = (tip - grip_target).normalized()

before = set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=FBX)
parts = [obj for obj in bpy.data.objects if obj not in before and obj.type == "MESH"]
if len(parts) != 4:
    raise RuntimeError(f"Expected four Norman sword parts, found {len(parts)}")

material = bpy.data.materials.new("Norman sword PBR trial")
material.use_nodes = True
nodes = material.node_tree.nodes
nodes.clear()
links = material.node_tree.links
shader = nodes.new("ShaderNodeBsdfPrincipled")
output = nodes.new("ShaderNodeOutputMaterial")
links.new(shader.outputs[0], output.inputs["Surface"])
for filename, input_name, color_space in (
    ("2HNorman Sword_baseColor.png", "Base Color", "sRGB"),
    ("2HNorman Sword_metallic.png", "Metallic", "Non-Color"),
    ("2HNorman Sword_roughness.png", "Roughness", "Non-Color"),
):
    texture = nodes.new("ShaderNodeTexImage")
    texture.image = bpy.data.images.load(os.path.join(TEXTURES, filename), check_existing=True)
    texture.image.colorspace_settings.name = color_space
    if input_name == "Metallic":
        metallic_scale = nodes.new("ShaderNodeMath")
        metallic_scale.operation = "MULTIPLY"
        metallic_scale.inputs[1].default_value = 0.4
        links.new(texture.outputs["Color"], metallic_scale.inputs[0])
        links.new(metallic_scale.outputs[0], shader.inputs[input_name])
    else:
        links.new(texture.outputs["Color"], shader.inputs[input_name])
normal_texture = nodes.new("ShaderNodeTexImage")
normal_texture.image = bpy.data.images.load(
    os.path.join(TEXTURES, "2HNorman Sword_normalOPGL.png"), check_existing=True)
normal_texture.image.colorspace_settings.name = "Non-Color"
normal = nodes.new("ShaderNodeNormalMap")
links.new(normal_texture.outputs["Color"], normal.inputs["Color"])
links.new(normal.outputs["Normal"], shader.inputs["Normal"])

scale = 3.6
rotation = Vector((0, 0, -1)).rotation_difference(blade_direction)
camera_direction = Vector((math.sin(0.2), -math.cos(0.2), 0.35)).normalized()
face_target = (camera_direction - blade_direction * camera_direction.dot(blade_direction)).normalized()
face_now = rotation @ Vector((0, -1, 0))
twist = math.atan2(blade_direction.dot(face_now.cross(face_target)),
                   face_now.dot(face_target))
rotation = Quaternion(blade_direction, twist) @ rotation
placement = (Matrix.Translation(grip_target)
             @ rotation.to_matrix().to_4x4()
             @ Matrix.Scale(scale, 4)
             @ Matrix.Translation((0, 0, -0.253)))
for part in parts:
    part.matrix_world = placement @ part.matrix_world
    part.data.materials.clear()
    part.data.materials.append(material)
    world_matrix = part.matrix_world.copy()
    part.parent = rig
    part.parent_type = "BONE"
    part.parent_bone = "mixamorig:RightHand"
    part.matrix_world = world_matrix

old_sword.hide_render = True
old_sword.hide_viewport = True

camera = scene.camera
full_center = Vector((0, 0, 2.0))
full_scale = camera.data.ortho_scale


def set_camera(center, turn, elevation, distance, ortho_scale):
    direction = Vector((math.sin(turn), -math.cos(turn), elevation)).normalized()
    camera.location = center + direction * distance
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = ortho_scale


def render(filename):
    scene.render.filepath = os.path.join(OUT, filename)
    bpy.ops.render.render(write_still=True)


set_camera(full_center, 0.2, 0.35, 11.8, full_scale)
render("hospitaller-norman-sword-equipped.png")
shield = bpy.data.objects["Shield"]
shield.hide_render = True
render("hospitaller-norman-sword-front.png")
set_camera(full_center, 1.1, 0.35, 11.8, full_scale)
render("hospitaller-norman-sword-side.png")
set_camera(Vector((-0.25, -1.25, 3.0)), 0.3, 0.25, 6.0, 3.4)
render("hospitaller-norman-sword-detail.png")
shield.hide_render = False
set_camera(full_center, 0.2, 0.35, 11.8, full_scale)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "hospitaller-norman-sword-trial.blend"))
print(f"NORMAN_SWORD scale={scale} grip={tuple(grip_target)} tip={tuple(tip)}")
