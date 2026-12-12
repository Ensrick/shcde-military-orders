"""Render reversible Crusader and horse material studies from local purchased sources."""

import math
import os

import bmesh
import bpy
from mathutils import Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "out", "source")
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
os.makedirs(OUT, exist_ok=True)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 720
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Studio world")
    scene.world.color = (0.68, 0.72, 0.73)
    return scene


def bounds(objects):
    points = [obj.matrix_world @ Vector(corner) for obj in objects if obj.type == "MESH"
              for corner in obj.bound_box]
    low = Vector([min(point[i] for point in points) for i in range(3)])
    high = Vector([max(point[i] for point in points) for i in range(3)])
    return low, high


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def lighting_and_camera(objects, turn=0.0, elevation=0.7):
    scene = bpy.context.scene
    low, high = bounds(objects)
    center = (low + high) / 2
    span = high - low
    unit = max(span.x, span.y, span.z)

    camera_data = bpy.data.cameras.new("Trial camera")
    camera = bpy.data.objects.new("Trial camera", camera_data)
    scene.collection.objects.link(camera)
    direction = Vector((math.sin(turn), -math.cos(turn), elevation)).normalized()
    camera.location = center + direction * unit * 2.8
    aim(camera, center)
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = unit * 1.55
    scene.camera = camera

    for name, direction, power, size in (
        ("Key", Vector((-0.9, -1.0, 1.8)), 1800, 5),
        ("Fill", Vector((1.1, 0.4, 1.2)), 1000, 5),
    ):
        light_data = bpy.data.lights.new(name, "AREA")
        light = bpy.data.objects.new(name, light_data)
        scene.collection.objects.link(light)
        light.location = center + direction * unit
        light_data.energy = power * (unit / 4.0) ** 2
        light_data.shape = "DISK"
        light_data.size = size * unit / 4.0
        aim(light, center)

    floor_mat = bpy.data.materials.new("Studio ground")
    floor_mat.diffuse_color = (0.28, 0.34, 0.36, 1)
    floor_mat.use_nodes = True
    floor_mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = floor_mat.diffuse_color
    bpy.ops.mesh.primitive_plane_add(size=200, location=(center.x, center.y, low.z - 0.015 * unit))
    bpy.context.object.name = "Studio ground"
    bpy.context.object.data.materials.append(floor_mat)


def move_camera(objects, turn, elevation=0.35):
    low, high = bounds(objects)
    center = (low + high) / 2
    unit = max((high - low).x, (high - low).y, (high - low).z)
    direction = Vector((math.sin(turn), -math.cos(turn), elevation)).normalized()
    camera = bpy.context.scene.camera
    camera.location = center + direction * unit * 2.8
    aim(camera, center)


def trial_texture(object_name, filename):
    obj = bpy.data.objects[object_name]
    material = obj.material_slots[0].material.copy()
    obj.material_slots[0].material = material
    image = bpy.data.images.load(
        os.path.join(OUT, filename),
        check_existing=True,
    )
    replaced = False
    for node in material.node_tree.nodes:
        if node.type == "TEX_IMAGE" and node.image and "Base_color" in node.image.name:
            node.image = image
            replaced = True
    if not replaced:
        raise RuntimeError(f"{object_name} base color image was not found")
    material.name = f"Hospitaller {object_name} trial texture"


def project_chest_cross():
    material = bpy.data.objects["Body"].material_slots[0].material
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    principled = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    base = principled.inputs["Base Color"]
    original = base.links[0].from_socket
    links.remove(base.links[0])

    coords = nodes.new("ShaderNodeTexCoord")
    components = nodes.new("ShaderNodeSeparateXYZ")
    links.new(coords.outputs["Object"], components.inputs[0])

    def math_node(operation, source, value):
        node = nodes.new("ShaderNodeMath")
        node.operation = operation
        links.new(source, node.inputs[0])
        node.inputs[1].default_value = value
        return node.outputs[0]

    u = math_node("MULTIPLY_ADD", components.outputs["X"], 1.0 / 0.6615)
    u.node.inputs[2].default_value = 0.5
    v = math_node("MULTIPLY_ADD", components.outputs["Z"], 1.0 / 0.6615)
    v.node.inputs[2].default_value = 0.5 - 2.92 / 0.6615
    uv = nodes.new("ShaderNodeCombineXYZ")
    links.new(u, uv.inputs["X"])
    links.new(v, uv.inputs["Y"])

    emblem = nodes.new("ShaderNodeTexImage")
    emblem.image = bpy.data.images.load(
        r"C:\Users\danjo\Downloads\Cross_of_the_Knights_Hospitaller.svg.webp",
        check_existing=True,
    )
    emblem.extension = "CLIP"
    links.new(uv.outputs[0], emblem.inputs["Vector"])
    brightness = nodes.new("ShaderNodeRGBToBW")
    links.new(emblem.outputs["Color"], brightness.inputs[0])
    front_min = math_node("GREATER_THAN", components.outputs["Y"], -0.50)
    front_max = math_node("LESS_THAN", components.outputs["Y"], -0.10)
    front_mask = nodes.new("ShaderNodeMath")
    front_mask.operation = "MULTIPLY"
    links.new(front_min, front_mask.inputs[0])
    links.new(front_max, front_mask.inputs[1])
    emblem_mask = nodes.new("ShaderNodeMath")
    emblem_mask.operation = "MULTIPLY"
    links.new(brightness.outputs[0], emblem_mask.inputs[0])
    links.new(front_mask.outputs[0], emblem_mask.inputs[1])
    mix = nodes.new("ShaderNodeMixRGB")
    links.new(emblem_mask.outputs[0], mix.inputs[0])
    links.new(original, mix.inputs[1])
    mix.inputs[2].default_value = (0.88, 0.86, 0.80, 1)
    links.new(mix.outputs[0], base)


def round_scabbard_tip():
    scabbard = bpy.data.objects["Scabbard"]
    mesh = scabbard.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bottom = [vertex for vertex in bm.verts if vertex.co.z < -2.0]
    for vertex in bottom:
        vertex.co.x *= 0.35
    bottom_edges = [edge for edge in bm.edges if all(vertex in bottom for vertex in edge.verts)]
    bmesh.ops.bevel(bm, geom=bottom_edges, offset=0.03, segments=4,
                    profile=0.5, affect="EDGES", clamp_overlap=True)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def create_scabbard_collision_proxy():
    scabbard = bpy.data.objects["Scabbard"]
    rings = ((0.16, 0.06, 0.04), (0.10, 0.19, 0.09),
             (-0.20, 0.19, 0.09), (-1.76, 0.17, 0.08),
             (-1.98, 0.12, 0.06), (-2.10, 0.02, 0.02))
    sides = 16
    vertices = []
    faces = []
    for z, x_radius, y_radius in rings:
        for side in range(sides):
            angle = 2 * math.pi * side / sides
            vertices.append((x_radius * math.cos(angle),
                             y_radius * math.sin(angle), z))
    for ring in range(len(rings) - 1):
        for side in range(sides):
            next_side = (side + 1) % sides
            faces.append((ring * sides + side, (ring + 1) * sides + side,
                          (ring + 1) * sides + next_side,
                          ring * sides + next_side))
    faces.extend((tuple(range(sides)),
                  tuple(reversed(tuple((len(rings) - 1) * sides + side
                                       for side in range(sides))))))
    mesh = bpy.data.meshes.new("Scabbard smooth cloth collider mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    proxy = bpy.data.objects.new("Scabbard smooth cloth collider", mesh)
    bpy.context.scene.collection.objects.link(proxy)
    proxy.matrix_world = scabbard.matrix_world.copy()
    world_matrix = proxy.matrix_world.copy()
    proxy.parent = scabbard
    proxy.matrix_world = world_matrix
    proxy.hide_render = True
    proxy.display_type = "WIRE"
    collision = proxy.modifiers.new("Cape sheath collision", "COLLISION")
    collision.settings.thickness_outer = 0.025
    collision.settings.cloth_friction = 0.8
    collision.settings.damping = 0.6
    return proxy


def create_cape():
    rig = bpy.data.objects["Templar"]
    scabbard = bpy.data.objects["Scabbard"]
    scabbard_world = scabbard.matrix_world.copy()
    scabbard.parent = rig
    scabbard.parent_type = "BONE"
    scabbard.parent_bone = "mixamorig:Hips"
    scabbard.matrix_world = scabbard_world
    columns = 29
    rows = 13
    vertices = []
    cloth_uvs = []
    emblem_uvs = []
    faces = []
    for row in range(rows):
        t = row / (rows - 1)
        for column in range(columns):
            u = column / (columns - 1)
            theta = (2 * u - 1) * math.radians(145)
            shoulder = abs(math.sin(theta))
            radius = (0.26 + 0.28 * t
                      + math.sqrt(t) * (1 - 0.20 * t) * shoulder ** 1.3)
            front_edge = max(0.0, min(1.0, (abs(theta) - math.radians(100))
                                      / math.radians(40)))
            radius += front_edge * (0.10 * (1 - t) ** 3 + 0.25 * t ** 3)
            z = 3.82 - 0.98 * t - 0.15 * t * shoulder
            vertices.append((radius * math.sin(theta),
                             0.04 + radius * math.cos(theta)
                             - 0.27 * t * max(0.0, -math.cos(theta)), z))
            cloth_uvs.append((0.38 + 0.20 * u, 0.12 + 0.24 * (1 - t)))
            emblem_uvs.append((u, 1 - t))
            if row < rows - 1 and column < columns - 1:
                start = row * columns + column
                faces.append((start, start + 1, start + columns + 1,
                              start + columns))

    mesh = bpy.data.meshes.new("Hospitaller shoulder mantle mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    mantle = bpy.data.objects.new("Hospitaller shoulder mantle", mesh)
    bpy.context.scene.collection.objects.link(mantle)
    uv_layer = mesh.uv_layers.new(name="Tabard cloth UV")
    for polygon in mesh.polygons:
        for loop_index in polygon.loop_indices:
            uv_layer.data[loop_index].uv = cloth_uvs[mesh.loops[loop_index].vertex_index]
    emblem_layer = mesh.uv_layers.new(name="Mantle emblem UV")
    for polygon in mesh.polygons:
        for loop_index in polygon.loop_indices:
            emblem_layer.data[loop_index].uv = emblem_uvs[mesh.loops[loop_index].vertex_index]

    material = bpy.data.objects["Body"].material_slots[0].material.copy()
    material.name = "Hospitaller tabard cloth mantle"
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    principled = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    principled.inputs["Specular IOR Level"].default_value = 0.12
    next(node for node in nodes if node.type == "NORMAL_MAP").inputs["Strength"].default_value = 0.35
    base = principled.inputs["Base Color"]
    links.remove(base.links[0])
    atlas = next(node for node in nodes if node.type == "TEX_IMAGE" and node.image and
                 "Templar_Hospitaller_trial" in node.image.name)
    cloth_uv_map = nodes.new("ShaderNodeUVMap")
    cloth_uv_map.uv_map = uv_layer.name
    for node in nodes:
        if node.type == "TEX_IMAGE" and node.image and node.image.name.startswith("Templar_"):
            links.new(cloth_uv_map.outputs["UV"], node.inputs["Vector"])
    uv_map = nodes.new("ShaderNodeUVMap")
    uv_map.uv_map = emblem_layer.name
    separate = nodes.new("ShaderNodeSeparateXYZ")
    links.new(uv_map.outputs["UV"], separate.inputs[0])

    def remap(source, center, width):
        node = nodes.new("ShaderNodeMath")
        node.operation = "MULTIPLY_ADD"
        links.new(source, node.inputs[0])
        node.inputs[1].default_value = 1 / width
        node.inputs[2].default_value = 0.5 - center / width
        return node.outputs[0]

    image_uv = nodes.new("ShaderNodeCombineXYZ")
    links.new(remap(separate.outputs["X"], 0.88, 0.15), image_uv.inputs["X"])
    links.new(remap(separate.outputs["Y"], 0.50, 0.60), image_uv.inputs["Y"])
    emblem = nodes.new("ShaderNodeTexImage")
    emblem.image = bpy.data.images.load(
        r"C:\Users\danjo\Downloads\Cross_of_the_Knights_Hospitaller.svg.webp",
        check_existing=True,
    )
    emblem.extension = "CLIP"
    links.new(image_uv.outputs[0], emblem.inputs["Vector"])
    brightness = nodes.new("ShaderNodeRGBToBW")
    links.new(emblem.outputs["Color"], brightness.inputs[0])
    colour = nodes.new("ShaderNodeMixRGB")
    links.new(brightness.outputs[0], colour.inputs[0])
    links.new(atlas.outputs["Color"], colour.inputs[1])
    colour.inputs[2].default_value = (0.89, 0.87, 0.82, 1)
    links.new(colour.outputs[0], base)
    mesh.materials.append(material)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    mantle_pins = mantle.vertex_groups.new(name="Mantle neckline and shoulder pins")
    mantle_pins.add(list(range(columns * 4)), 1.0, "REPLACE")
    for row, weight in ((4, 0.75), (5, 0.45), (6, 0.20)):
        mantle_pins.add(list(range(row * columns, (row + 1) * columns)),
                        weight, "REPLACE")
    mantle_cloth = mantle.modifiers.new("Mantle cloth physics", "CLOTH")
    mantle_cloth.settings.quality = 6
    mantle_cloth.settings.mass = 0.23
    mantle_cloth.settings.vertex_group_mass = mantle_pins.name
    mantle_cloth.settings.bending_stiffness = 1.5
    mantle_cloth.settings.bending_damping = 4.0
    mantle_cloth.settings.air_damping = 2.5
    mantle_cloth.settings.effector_weights.wind = 0.0
    mantle_cloth.collision_settings.use_collision = True
    mantle_cloth.collision_settings.collision_quality = 6
    mantle_cloth.collision_settings.distance_min = 0.02
    mantle_cloth.point_cache.frame_start = 1
    mantle_cloth.point_cache.frame_end = 120
    mantle_smooth = mantle.modifiers.new("Mantle smoothing", "SUBSURF")
    mantle_smooth.levels = 1
    mantle_smooth.render_levels = 1
    mantle_thickness = mantle.modifiers.new("Mantle thickness", "SOLIDIFY")
    mantle_thickness.thickness = 0.012

    cape_columns = 41
    cape_rows = 33
    cape_vertices = []
    cape_faces = []
    cape_uvs = []
    for row in range(cape_rows):
        t = row / (cape_rows - 1)
        # Tuck the upper back under the mantle, then flare to the full cape width.
        wide_radius = 0.45 + 1.00 * math.sqrt(t)
        under_mantle_radius = 0.32 + 1.50 * t
        emergence = max(0.0, min(1.0, (t - 0.16) / 0.30))
        emergence = emergence * emergence * (3 - 2 * emergence)
        opening_angle = math.radians(105 + 30 * t)
        for column in range(cape_columns):
            u = column / (cape_columns - 1)
            theta = (2 * u - 1) * opening_angle
            back_weight = max(0.0, math.cos(theta)) ** 6 * (1 - emergence)
            radius = ((1 - back_weight) * wide_radius
                      + back_weight * under_mantle_radius)
            sheath_side = math.exp(-0.5 * ((theta - math.radians(52))
                                            / math.radians(25)) ** 2)
            radius += 0.38 * sheath_side * t * t
            fold = 0.14 * math.sin(8 * math.pi * u) * math.sin(math.pi * t / 2)
            cape_vertices.append(((radius + fold) * math.sin(theta),
                                  0.04 + (radius + fold) * math.cos(theta),
                                  3.20 - 2.50 * t - 0.10 * sheath_side * t * t))
            cape_uvs.append((0.38 + 0.20 * u, 0.12 + 0.24 * (1 - t)))
            if row < cape_rows - 1 and column < cape_columns - 1:
                start = row * cape_columns + column
                cape_faces.append((start, start + 1, start + cape_columns + 1,
                                   start + cape_columns))
    cape_mesh = bpy.data.meshes.new("Hospitaller back cape mesh")
    cape_mesh.from_pydata(cape_vertices, [], cape_faces)
    cape_mesh.update()
    cape = bpy.data.objects.new("Hospitaller back cape", cape_mesh)
    bpy.context.scene.collection.objects.link(cape)
    cape_uv_layer = cape_mesh.uv_layers.new(name="Tabard cloth UV")
    for polygon in cape_mesh.polygons:
        for loop_index in polygon.loop_indices:
            cape_uv_layer.data[loop_index].uv = cape_uvs[cape_mesh.loops[loop_index].vertex_index]
    back_material = bpy.data.objects["Body"].material_slots[0].material.copy()
    back_material.name = "Hospitaller tabard cloth cape"
    back_principled = next(node for node in back_material.node_tree.nodes
                          if node.type == "BSDF_PRINCIPLED")
    back_principled.inputs["Specular IOR Level"].default_value = 0.12
    next(node for node in back_material.node_tree.nodes
         if node.type == "NORMAL_MAP").inputs["Strength"].default_value = 0.35
    back_links = back_material.node_tree.links
    back_base = back_principled.inputs["Base Color"]
    back_links.remove(back_base.links[0])
    back_atlas = next(node for node in back_material.node_tree.nodes
                      if node.type == "TEX_IMAGE" and node.image and
                      "Templar_Hospitaller_trial" in node.image.name)
    cape_uv_map = back_material.node_tree.nodes.new("ShaderNodeUVMap")
    cape_uv_map.uv_map = cape_uv_layer.name
    for node in back_material.node_tree.nodes:
        if node.type == "TEX_IMAGE" and node.image and node.image.name.startswith("Templar_"):
            back_links.new(cape_uv_map.outputs["UV"], node.inputs["Vector"])
    back_links.new(back_atlas.outputs["Color"], back_base)
    cape_mesh.materials.append(back_material)
    for polygon in cape_mesh.polygons:
        polygon.use_smooth = True

    pins = cape.vertex_groups.new(name="Cape neckline pins")
    pins.add(list(range(cape_columns * 8)), 1.0, "REPLACE")
    cloth = cape.modifiers.new("Cape cloth physics", "CLOTH")
    cloth.settings.quality = 6
    cloth.settings.mass = 0.30
    cloth.settings.vertex_group_mass = pins.name
    cloth.settings.bending_stiffness = 0.7
    cloth.settings.bending_damping = 3.0
    cloth.settings.air_damping = 3.0
    cloth.collision_settings.use_collision = True
    cloth.collision_settings.collision_quality = 6
    cloth.collision_settings.distance_min = 0.015
    cloth.collision_settings.use_self_collision = False
    cloth.collision_settings.self_friction = 1.0
    cloth.collision_settings.self_distance_min = 0.02
    cloth.point_cache.frame_start = 1
    cloth.point_cache.frame_end = 120
    smooth = cape.modifiers.new("Smooth cloth", "SUBSURF")
    smooth.levels = 1
    smooth.render_levels = 1
    thickness = cape.modifiers.new("Hem thickness", "SOLIDIFY")
    thickness.thickness = 0.008
    body_collision = bpy.data.objects["Body"].modifiers.new("Cape body collision", "COLLISION")
    body_collision.settings.thickness_outer = 0.025
    body_collision.settings.cloth_friction = 1.0
    body_collision.settings.damping = 0.6
    helmet_collision = bpy.data.objects["Helmet"].modifiers.new("Cape helmet collision", "COLLISION")
    helmet_collision.settings.cloth_friction = 1.0
    helmet_collision.settings.damping = 0.6
    create_scabbard_collision_proxy()
    for garment in (mantle, cape):
        garment.parent = rig
        garment.matrix_parent_inverse = rig.matrix_world.inverted()
    bpy.ops.object.effector_add(type="WIND", location=(0, -2.0, 3.0))
    wind = bpy.context.object
    wind.name = "Light breeze toward cape"
    wind.rotation_euler = (math.radians(-90), 0, 0)
    wind.field.strength = 0.03
    wind.field.noise = 0.0
    return mantle, cape


def render(path):
    bpy.context.scene.render.filepath = os.path.join(OUT, path)
    bpy.ops.render.render(write_still=True)
    print("TRIAL_RENDER " + bpy.context.scene.render.filepath, flush=True)


for name, dark, turn, show_props in (
    ("templar-original.png", False, 0.55, True),
    ("hospitaller-black-trial.png", True, 0.35, True),
    ("hospitaller-front.png", True, -0.15, True),
    ("hospitaller-chest.png", True, -0.15, False),
    ("hospitaller-scabbard-side.png", True, 1.1, False),
):
    reset()
    bpy.ops.import_scene.fbx(filepath=os.path.join(SOURCE, "crusader-knights", "Templar-Pose.fbx"))
    if not show_props:
        for prop_name in ("Shield", "Sword"):
            bpy.data.objects[prop_name].hide_render = True
    subjects = [obj for obj in bpy.context.scene.objects if obj.type == "MESH" and
                (show_props or obj.name not in ("Shield", "Sword"))]
    if dark:
        round_scabbard_tip()
        trial_texture("Body", "Templar_Hospitaller_trial.png")
        project_chest_cross()
        trial_texture("Shield", "Sword_and_Shield_Hospitaller_trial.png")
    lighting_and_camera(subjects, turn=turn, elevation=0.35)
    render(name)
    if name == "hospitaller-scabbard-side.png":
        scabbard = bpy.data.objects["Scabbard"]
        tip_points = [scabbard.matrix_world @ vertex.co for vertex in scabbard.data.vertices
                      if vertex.co.z < -2.0]
        tip = sum(tip_points, Vector()) / len(tip_points)
        camera = bpy.context.scene.camera
        direction = Vector((math.sin(turn), -math.cos(turn), 0.35)).normalized()
        camera.location = tip + direction * 3
        aim(camera, tip)
        camera.data.ortho_scale = 0.65
        render("hospitaller-scabbard-tip-closeup.png")
    if name == "hospitaller-front.png":
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "hospitaller-swordsman-trial.blend"))

reset()
bpy.ops.import_scene.fbx(filepath=os.path.join(SOURCE, "crusader-knights", "Templar-Pose.fbx"))
round_scabbard_tip()
trial_texture("Body", "Templar_Hospitaller_trial.png")
project_chest_cross()
trial_texture("Shield", "Sword_and_Shield_Hospitaller_trial.png")
mantle, cape = create_cape()
subjects = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
lighting_and_camera(subjects, turn=0.2, elevation=0.35)
render("hospitaller-cape-initial.png")
for prop_name in ("Shield", "Sword"):
    bpy.data.objects[prop_name].hide_render = True
render("hospitaller-cape-initial-unshielded.png")
move_camera(subjects, turn=1.1)
render("hospitaller-cape-side-initial.png")
for prop_name in ("Shield", "Sword"):
    bpy.data.objects[prop_name].hide_render = False
move_camera(subjects, turn=math.pi)
render("hospitaller-cape-back-initial.png")
for frame in range(2, 56):
    bpy.context.scene.frame_set(frame)
move_camera(subjects, turn=0.2)
render("hospitaller-cape-front-settled.png")
move_camera(subjects, turn=math.pi)
render("hospitaller-cape-back-settled.png")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "hospitaller-cape-trial.blend"))
for prop_name in ("Shield", "Sword"):
    bpy.data.objects[prop_name].hide_render = True
move_camera(subjects, turn=2.3)
render("hospitaller-cape-back-threequarter.png")
move_camera(subjects, turn=0.2)
render("hospitaller-cape-front-unshielded.png")
move_camera(subjects, turn=1.1)
render("hospitaller-cape-left-side.png")
for obj in bpy.context.scene.objects:
    if obj.type == "MESH" and obj not in (mantle, bpy.data.objects["Studio ground"]):
        obj.hide_render = True
move_camera(subjects, turn=0.5)
render("hospitaller-mantle-isolated-front.png")
move_camera(subjects, turn=2.4)
render("hospitaller-mantle-isolated-back.png")

for filename, name, importer in (
    (r"C:\Users\danjo\Downloads\Horse_basemesh.fbx", "horse-new-basemesh.png", "fbx"),
    (os.path.join(SOURCE, "horse-glb", "source", "horse.glb"), "horse-rigged-candidate.png", "glb"),
):
    reset()
    if importer == "fbx":
        bpy.ops.import_scene.fbx(filepath=filename)
    else:
        bpy.ops.import_scene.gltf(filepath=filename)
    subjects = [obj for obj in bpy.context.scene.objects if obj.type == "MESH" and
                len(obj.data.vertices) > 1000]
    lighting_and_camera(subjects, turn=0.55)
    render(name)

for shield_name, output_name in (
    ("Heater shield", "heater-shield-source.png"),
    ("Round shield", "round-shield-source.png"),
):
    reset()
    bpy.ops.import_scene.fbx(filepath=r"C:\Users\danjo\Downloads\Medieval+shields.fbx")
    shield = bpy.data.objects[shield_name]
    for obj in list(bpy.context.scene.objects):
        if obj.type == "MESH" and obj != shield:
            bpy.data.objects.remove(obj, do_unlink=True)
    lighting_and_camera([shield])
    render(output_name)
