"""Build first-pass two-handed attack clips from the 140% ready pose."""

import math
import os

import bpy
from mathutils import Matrix, Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
READY = os.path.join(OUT, "hospitaller-norman-140pct-guard-plus60.blend")
PART_NAMES = ("SwordBlade_low", "SwordGuard_low", "SwordGrip_low", "SwordPommel_low")


def sword_geometry():
    grip = bpy.data.objects["SwordGrip_low"]
    blade = bpy.data.objects["SwordBlade_low"]
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - center).length)
    return center, (tip - center).normalized()


def soften_cloth_wrinkles():
    if os.environ.get("CLOTH_SMOOTH") == "0":
        return
    for name, pins in (("Hospitaller back cape", "Cape neckline pins"),
                       ("Hospitaller shoulder mantle", "Mantle neckline and shoulder pins")):
        garment = bpy.data.objects[name]
        pin_group = garment.vertex_groups[pins]
        group = garment.vertex_groups.new(name="Cloth wrinkle smoothing")
        for vertex in garment.data.vertices:
            try:
                weight = 1.0 - pin_group.weight(vertex.index)
            except RuntimeError:
                weight = 1.0
            if weight > 0:
                group.add([vertex.index], weight, "REPLACE")
        modifier = garment.modifiers.new("Post-cloth wrinkle smoothing", "SMOOTH")
        modifier.factor = 0.7
        modifier.iterations = 4
        modifier.vertex_group = group.name
        cloth_index = next(index for index, item in enumerate(garment.modifiers)
                           if item.type == "CLOTH")
        garment.modifiers.move(len(garment.modifiers) - 1, cloth_index + 1)


def add_foot_targets(scene, rig):
    targets = {}
    for side in ("Left", "Right"):
        foot = rig.pose.bones[f"mixamorig:{side}Foot"]
        target = bpy.data.objects.new(f"{side} planted foot target", None)
        scene.collection.objects.link(target)
        target.location = rig.matrix_world @ foot.tail
        target.empty_display_size = 0.12
        constraint = foot.constraints.new("IK")
        constraint.name = "Attack planted foot"
        constraint.target = target
        constraint.chain_count = 3
        constraint.iterations = 200
        constraint.use_stretch = False
        targets[side] = (target, target.location.copy())
    bpy.context.view_layer.update()
    return targets


def bone_world_rotation(bone, pitch, turn=0):
    rest = bone.bone.matrix_local.to_quaternion()
    world_turn = (Quaternion((0, 0, 1), math.radians(turn))
                  @ Quaternion((1, 0, 0), math.radians(pitch)))
    return rest.inverted() @ world_turn @ rest


def make_scene(label, poses):
    bpy.ops.wm.open_mainfile(filepath=READY)
    scene = bpy.context.scene
    rig = bpy.data.objects["Templar"]
    camera = scene.camera
    scene.frame_start = 1
    scene.frame_end = 90
    scene.render.fps = 24
    scene.render.image_settings.file_format = "PNG"
    ready_center, ready_axis = sword_geometry()
    ready_targets = {side: bpy.data.objects[f"{side} sword grip target"].matrix_world.copy()
                     for side in ("Right", "Left")}
    ready_hands = {side: rig.pose.bones[f"mixamorig:{side}Hand"].rotation_quaternion.copy()
                   for side in ("Right", "Left")}
    ready_grip_world = bpy.data.objects["SwordGrip_low"].matrix_world.copy()
    ready_part_world = {name: bpy.data.objects[name].matrix_world.copy()
                        for name in PART_NAMES}
    ready_root = rig.location.copy()
    body_bones = {name: rig.pose.bones[f"mixamorig:{name}"]
                  for name in ("Hips", "Spine1")}
    ready_body_rotations = {name: bone.rotation_quaternion.copy()
                            for name, bone in body_bones.items()}
    foot_targets = add_foot_targets(scene, rig)
    soften_cloth_wrinkles()

    pivot = bpy.data.objects.new("Norman sword attack pivot", None)
    scene.collection.objects.link(pivot)
    pivot.rotation_mode = "QUATERNION"
    pivot.matrix_world = ready_grip_world
    bpy.context.view_layer.update()
    for side in ("Right", "Left"):
        target = bpy.data.objects[f"{side} sword grip target"]
        target.parent = pivot
        target.matrix_parent_inverse = Matrix.Identity(4)
        target.matrix_world = ready_targets[side]
    for name in PART_NAMES:
        part = bpy.data.objects[name]
        world = part.matrix_world.copy()
        part.parent = pivot
        part.parent_type = "OBJECT"
        part.parent_bone = ""
        part.matrix_parent_inverse = Matrix.Identity(4)
        part.matrix_world = world
    bpy.context.view_layer.update()
    for name in PART_NAMES:
        error = max(abs(a - b) for row_a, row_b in zip(
            bpy.data.objects[name].matrix_world, ready_part_world[name])
                    for a, b in zip(row_a, row_b))
        if error > 0.001:
            raise RuntimeError(f"Sword reparent changed {name}: {error:.4f}")

    def key_pose(frame, center=None, axis=None):
        scene.frame_set(frame)
        body = BODY_POSES[label].get(frame, {})
        offset = Vector((0, body.get("root_y", 0), body.get("drop", 0)))
        rig.location = ready_root + offset
        rig.keyframe_insert(data_path="location", frame=frame)
        for side in ("Left", "Right"):
            target, base = foot_targets[side]
            target.location = base + Vector((
                0, body.get(f"{side.lower()}_step", 0),
                body.get(f"{side.lower()}_lift", 0)))
            target.keyframe_insert(data_path="location", frame=frame)
        pitch = body.get("pitch", 0)
        turn = body.get("turn", 0)
        for name, bone in body_bones.items():
            share = 0.35 if name == "Hips" else 0.65
            bone.rotation_quaternion = (bone_world_rotation(
                bone, pitch * share, turn * share)
                @ ready_body_rotations[name])
            bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)
        transform = Matrix.Translation(offset)
        if center is not None:
            axis = axis.normalized()
            turn = ready_axis.rotation_difference(axis)
            transform = (Matrix.Translation(center + offset)
                         @ turn.to_matrix().to_4x4()
                         @ Matrix.Translation(-ready_center))
        for side in ("Right", "Left"):
            hand = rig.pose.bones[f"mixamorig:{side}Hand"]
            hand.rotation_quaternion = ready_hands[side]
            hand.keyframe_insert(data_path="rotation_quaternion", frame=frame)
        bpy.context.view_layer.update()
        pivot.matrix_world = transform @ ready_grip_world
        for data_path in ("location", "rotation_quaternion", "scale"):
            pivot.keyframe_insert(data_path=data_path, frame=frame)
        bpy.context.view_layer.update()
        if center is not None:
            print("POSE", label, frame, "grip", tuple(round(v, 3) for v in center),
                  "axis", tuple(round(v, 3) for v in axis))

    for frame, center, axis in poses:
        key_pose(frame, center, axis)

    direction = Vector((math.sin(0.2), -math.cos(0.2), 0.35)).normalized()
    view_center = Vector((0, -0.2, 3.45))

    def camera_at(angle):
        direction = Vector((math.sin(angle), -math.cos(angle), 0.35)).normalized()
        camera.location = view_center + direction * 18.0
        camera.rotation_euler = (view_center - camera.location).to_track_quat(
            "-Z", "Y").to_euler()
        camera.data.ortho_scale = 12.0 if label == "overhead-strike" else 10.0

    prefix = f"hospitaller-140pct-{label}"
    full_preview = os.environ.get("FULL_PREVIEW") == "1"
    samples = {12, 25, 35, 45, 52, 60, 75, 90}
    if full_preview:
        samples.update(range(12, 91, 3))
    preview_angle = 0.85 if label == "thrust" else 0.2
    camera_at(preview_angle)
    for frame in range(1, 91):
        scene.frame_set(frame)
        if frame in samples:
            scene.render.filepath = os.path.join(OUT, f"{prefix}-{frame:03d}.png")
            bpy.ops.render.render(write_still=True)

    camera_at(1.2)
    for frame in (25, 35, 45, 52, 60):
        scene.frame_set(frame)
        scene.render.filepath = os.path.join(OUT, f"{prefix}-side-{frame:03d}.png")
        bpy.ops.render.render(write_still=True)

    camera_at(preview_angle)
    scene.frame_set(90)
    scene.render.filepath = os.path.join(OUT, f"{prefix}-090.png")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{prefix}.blend"))
    print("ATTACK", label, "full_preview", full_preview)


def vector(values):
    return Vector(values) if values is not None else None


ACTION_POSES = {
    "overhead-strike": (
        (1, None, None),
        (12, None, None),
        (22, (0.0, -0.78, 4.20), (0.0, 0.18, 0.98)),
        (34, (0.0, -0.62, 4.74), (0.0, 0.70, 0.71)),
        (40, (0.0, -0.62, 4.74), (0.0, 0.70, 0.71)),
        (44, (0.0, -0.78, 4.68), (0.0, 0.0, 1.0)),
        (49, (0.0, -1.15, 4.30), (0.0, -1.0, 0.0)),
        (56, (0.45, -0.78, 2.60), (0.25, -0.72, -0.65)),
        (64, (0.45, -0.78, 2.60), (0.25, -0.72, -0.65)),
        (76, (0.18, -0.90, 3.05), (0.0, -0.4, 0.92)),
        (90, None, None),
    ),
    "thrust": (
        (1, None, None),
        (12, None, None),
        (22, (-0.45, -0.65, 3.00), (0.0, -0.93, 0.37)),
        (34, (-0.72, -0.65, 3.02), (0.0, -0.97, 0.24)),
        (40, (-0.72, -0.65, 3.02), (0.0, -0.97, 0.24)),
        (47, (-0.42, -1.10, 3.05), (0.0, -0.98, 0.20)),
        (54, (-0.05, -1.58, 2.95), (0.0, -0.99, 0.12)),
        (62, (-0.05, -1.58, 2.95), (0.0, -0.99, 0.12)),
        (76, (-0.05, -1.20, 3.02), (0.0, -0.93, 0.37)),
        (90, None, None),
    ),
    "diagonal-from-right": (
        (1, None, None),
        (12, None, None),
        (22, (-0.45, -0.72, 3.55), (0.0, -0.96, 0.28)),
        (34, (-0.78, -0.48, 4.28), (0.0, -0.96, 0.28)),
        (40, (-0.78, -0.48, 4.28), (0.0, -0.96, 0.28)),
        (48, (-0.15, -0.92, 3.85), (0.48, -0.82, -0.31)),
        (54, (0.55, -0.90, 2.75), (0.50, -0.48, -0.72)),
        (62, (0.55, -0.90, 2.75), (0.50, -0.48, -0.72)),
        (76, (0.15, -0.95, 3.10), (0.20, -0.35, 0.91)),
        (90, None, None),
    ),
    "diagonal-from-left": (
        (1, None, None),
        (12, None, None),
        (22, (0.45, -0.72, 3.55), (0.0, -0.96, 0.28)),
        (34, (0.78, -0.48, 4.28), (0.0, -0.96, 0.28)),
        (40, (0.78, -0.48, 4.28), (0.0, -0.96, 0.28)),
        (48, (0.15, -0.92, 3.85), (-0.48, -0.82, -0.31)),
        (54, (-0.55, -0.90, 2.75), (-0.50, -0.48, -0.72)),
        (62, (-0.55, -0.90, 2.75), (-0.50, -0.48, -0.72)),
        (76, (-0.15, -0.95, 3.10), (-0.20, -0.35, 0.91)),
        (90, None, None),
    ),
}

BODY_POSES = {
    "overhead-strike": {
        22: dict(root_y=0.12, right_step=0.20, right_lift=0.16,
                 drop=-0.08, pitch=-5),
        34: dict(root_y=0.32, right_step=0.45, drop=-0.14, pitch=-10),
        40: dict(root_y=0.32, right_step=0.45, drop=-0.14, pitch=-10),
        44: dict(root_y=0.23, right_step=0.43, drop=-0.13, pitch=-5),
        49: dict(root_y=-0.05, right_step=0.32, left_step=-0.25,
                 left_lift=0.18, drop=-0.17, pitch=6),
        56: dict(root_y=-0.30, right_step=0.20, left_step=-0.65,
                 drop=-0.28, pitch=16),
        64: dict(root_y=-0.30, right_step=0.20, left_step=-0.65,
                 drop=-0.28, pitch=16),
        76: dict(root_y=-0.10, right_step=0.10, left_step=-0.35,
                 left_lift=0.14, drop=-0.12, pitch=5),
    },
    "thrust": {
        22: dict(root_y=0.12, right_step=0.20, right_lift=0.16,
                 drop=-0.08, pitch=-4),
        34: dict(root_y=0.32, right_step=0.45, drop=-0.14,
                 pitch=-8, turn=-6),
        40: dict(root_y=0.32, right_step=0.45, drop=-0.14,
                 pitch=-8, turn=-6),
        47: dict(root_y=-0.05, right_step=0.32, left_step=-0.25,
                 left_lift=0.18, drop=-0.18, pitch=7),
        54: dict(root_y=-0.30, right_step=0.20, left_step=-0.65,
                 drop=-0.28, pitch=15, turn=4),
        62: dict(root_y=-0.30, right_step=0.20, left_step=-0.65,
                 drop=-0.28, pitch=15, turn=4),
        76: dict(root_y=-0.10, right_step=0.10, left_step=-0.35,
                 left_lift=0.14, drop=-0.12, pitch=4),
    },
    "diagonal-from-right": {
        22: dict(root_y=0.12, right_step=0.20, right_lift=0.16,
                 drop=-0.08, pitch=-4, turn=-6),
        34: dict(root_y=0.30, right_step=0.45, drop=-0.14,
                 pitch=-7, turn=-16),
        40: dict(root_y=0.30, right_step=0.45, drop=-0.14,
                 pitch=-7, turn=-16),
        48: dict(root_y=-0.05, right_step=0.32, left_step=-0.25,
                 left_lift=0.18, drop=-0.18, pitch=7, turn=0),
        54: dict(root_y=-0.30, right_step=0.20, left_step=-0.65,
                 drop=-0.28, pitch=15, turn=16),
        62: dict(root_y=-0.30, right_step=0.20, left_step=-0.65,
                 drop=-0.28, pitch=15, turn=16),
        76: dict(root_y=-0.10, right_step=0.10, left_step=-0.35,
                 left_lift=0.14, drop=-0.12, pitch=4, turn=5),
    },
    "diagonal-from-left": {
        22: dict(root_y=0.12, left_step=0.18, left_lift=0.16,
                 drop=-0.08, pitch=-4, turn=6),
        34: dict(root_y=0.30, left_step=0.35, drop=-0.14,
                 pitch=-7, turn=16),
        40: dict(root_y=0.30, left_step=0.35, drop=-0.14,
                 pitch=-7, turn=16),
        48: dict(root_y=-0.05, left_step=0.30, right_step=-0.35,
                 right_lift=0.18, drop=-0.18, pitch=7, turn=0),
        54: dict(root_y=-0.30, left_step=0.20, right_step=-0.90,
                 drop=-0.28, pitch=15, turn=-16),
        62: dict(root_y=-0.30, left_step=0.20, right_step=-0.90,
                 drop=-0.28, pitch=15, turn=-16),
        76: dict(root_y=-0.10, left_step=0.10, right_step=-0.45,
                 right_lift=0.14, drop=-0.12, pitch=4, turn=-5),
    },
}

if __name__ == "__main__":
    selection = os.environ.get("ATTACK", "overhead-strike")
    if selection not in ACTION_POSES:
        raise ValueError(f"Unknown ATTACK: {selection}")
    make_scene(selection, [(frame, vector(center), vector(axis))
                           for frame, center, axis in ACTION_POSES[selection]])
