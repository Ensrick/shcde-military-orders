"""Pose the opposite diagonal preparation without swapping the sword hands."""

import math
import os

import bpy
from mathutils import Matrix, Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
PREFIX = os.environ.get("LEFT_GUARD_PREFIX", "hospitaller-left-shoulder-guard-v3")
ROLL = float(os.environ.get("LEFT_GUARD_ROLL", "90"))
WRIST_LIMIT = float(os.environ.get("LEFT_GUARD_WRIST_LIMIT", "30"))
mirror_hands = os.environ.get("LEFT_GUARD_MIRROR_HAND_POSE", "1") == "1"
reference_frame = int(os.environ.get("LEFT_GUARD_GRIP_FRAME", "34"))
right_grip_roll = float(os.environ.get("LEFT_GUARD_RIGHT_GRIP_ROLL", "-30"))
left_grip_roll = float(os.environ.get("LEFT_GUARD_LEFT_GRIP_ROLL", "75"))
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-following-gaze-guard-trial.blend"))
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
parts = [bpy.data.objects[f"Sword{part}_low"] for part in ("Blade", "Guard", "Grip", "Pommel")]
targets = {side: bpy.data.objects[f"{side} sword grip target"] for side in ("Right", "Left")}
feet = {side: bpy.data.objects[f"{side} planted foot target"] for side in targets}
reflection = Matrix.Diagonal((-1, 1, 1))
body_names = ("Hips", "Spine", "Spine1", "Spine2", "Neck", "Head",
              "RightShoulder", "LeftShoulder")


def world_rotation(bone):
    return (rig.matrix_world @ bone.matrix).to_quaternion()


def set_world_rotation(bone, rotation):
    parent = world_rotation(bone.parent) if bone.parent else rig.matrix_world.to_quaternion()
    rest = ((bone.parent.bone.matrix_local.inverted() @ bone.bone.matrix_local)
            if bone.parent else bone.bone.matrix_local).to_quaternion()
    bone.rotation_mode = "QUATERNION"
    bone.rotation_quaternion = (parent @ rest).inverted() @ rotation
    bpy.context.view_layer.update()


def reflected_rotation(rotation, old_ready, new_ready):
    delta = (rotation @ old_ready.inverted()).to_matrix()
    return (reflection @ delta @ reflection @ new_ready.to_matrix()).to_quaternion()


scene.frame_set(12)
ready = {bone.name: world_rotation(bone) for bone in rig.pose.bones}
foot_rotations = {side: world_rotation(rig.pose.bones[f"mixamorig:{side}Foot"]) for side in feet}
scene.frame_set(34)
source_body = {name: world_rotation(rig.pose.bones[f"mixamorig:{name}"]) for name in body_names}
old_elbows = {side: rig.matrix_world @ rig.pose.bones[f"mixamorig:{side}Arm"].tail for side in targets}
old_feet = {side: obj.matrix_world.translation.copy() for side, obj in feet.items()}
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]
center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices), Vector()) / len(grip.data.vertices)
tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices), key=lambda p: (p - center).length)
pose_center = Vector(tuple(float(value) for value in os.environ.get(
    "LEFT_GUARD_CENTER", "0.817,0.25,3.9").split(",")))
forward = reflection @ (tip - center).normalized()
pose_edge = reflection @ (blade.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
pose_edge = (pose_edge - forward * pose_edge.dot(forward)).normalized()
scene.frame_set(reference_frame)
center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices), Vector()) / len(grip.data.vertices)
tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices), key=lambda p: (p - center).length)
reference_axis = (tip - center).normalized()
reference_edge = (blade.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
reference_edge = (reference_edge - reference_axis * reference_edge.dot(reference_axis)).normalized()
initial_basis = Matrix((reference_axis, reference_edge, reference_axis.cross(reference_edge))).transposed()
guard_basis = Matrix((forward, pose_edge, forward.cross(pose_edge))).transposed()
guard_rotation = (guard_basis @ initial_basis.transposed()).to_quaternion()
children = {obj.name: obj.matrix_world.copy() for obj in parts + list(targets.values())}
arm_reference = {}
for side in targets:
    arm, fore, hand = (rig.pose.bones[f"mixamorig:{side}{part}"] for part in ("Arm", "ForeArm", "Hand"))
    arm_reference[side] = {
        "wrist_offset": (rig.matrix_world @ hand.head) - center,
        "hand_q": world_rotation(hand),
        "fore_hand_q": world_rotation(hand).inverted() @ world_rotation(fore),
        "arm_q": world_rotation(arm),
        "fore_q": world_rotation(fore),
        "hand_length": (rig.matrix_world.to_3x3() @ (hand.tail - hand.head)).length,
        "length1": (rig.matrix_world.to_3x3() @ (arm.tail - arm.head)).length,
        "length2": (rig.matrix_world.to_3x3() @ (fore.tail - fore.head)).length,
    }

scene.frame_set(34)
for obj in bpy.data.objects:
    if obj.animation_data:
        obj.animation_data_clear()
scene.frame_start = scene.frame_end = 1
scene.frame_set(1)
rig.location.x *= -1
bpy.context.view_layer.update()
for name in body_names:
    counterpart = ("Left" + name[5:] if name.startswith("Right") else
                   "Right" + name[4:] if name.startswith("Left") else name)
    bone = rig.pose.bones[f"mixamorig:{name}"]
    set_world_rotation(bone, reflected_rotation(source_body[counterpart],
                       ready[f"mixamorig:{counterpart}"], ready[bone.name]))
for side, obj in feet.items():
    counterpart = "Left" if side == "Right" else "Right"
    obj.matrix_world.translation = reflection @ old_feet[counterpart]
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = foot_rotations[side]
    rig.pose.bones[f"mixamorig:{side}Foot"].constraints["Attack planted foot"].use_rotation = True
bpy.context.view_layer.update()

pivot = bpy.data.objects.new("Left preparation sword and fixed grips", None)
scene.collection.objects.link(pivot)
pivot.rotation_mode = "QUATERNION"
pivot.matrix_world = Matrix.Translation(center)
for obj in parts + list(targets.values()):
    obj.parent = pivot
    obj.parent_type = "OBJECT"
    obj.parent_bone = ""
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.matrix_world = children[obj.name]
pivot.location = pose_center
pivot.rotation_quaternion = Quaternion(forward, math.radians(ROLL)) @ guard_rotation
bpy.context.view_layer.update()

for side, reference in arm_reference.items():
    arm, fore, hand = (rig.pose.bones[f"mixamorig:{side}{part}"] for part in ("Arm", "ForeArm", "Hand"))
    hand.constraints["Two-handed Norman sword grip"].mute = True
    other = "Left" if side == "Right" else "Right"
    hand_q = (reflected_rotation(arm_reference[other]["hand_q"],
                                ready[f"mixamorig:{other}Hand"], ready[hand.name])
              if mirror_hands else pivot.rotation_quaternion @ reference["hand_q"])
    original_hand_q = hand_q.copy()
    grip_roll = right_grip_roll if side == "Right" else left_grip_roll
    if grip_roll:
        turn = Quaternion(forward, math.radians(grip_roll))
        point = targets[side].matrix_world.translation
        anchor = pivot.location + forward * (point - pivot.location).dot(forward)
        target_matrix = targets[side].matrix_world.copy()
        target_matrix.translation = anchor + turn @ (point - anchor)
        targets[side].matrix_world = target_matrix
        hand_q = turn @ hand_q
        bpy.context.view_layer.update()
    wrist = targets[side].matrix_world.translation - (hand_q @ Vector((0, 1, 0))) * reference["hand_length"]
    shoulder = rig.matrix_world @ arm.head
    length1, length2 = reference["length1"], reference["length2"]
    axis = wrist - shoulder
    distance = axis.length
    if not abs(length1 - length2) < distance < length1 + length2:
        raise RuntimeError(f"Unreachable {side} wrist at this guard placement")
    axis.normalize()
    along = (length1 ** 2 - length2 ** 2 + distance ** 2) / (2 * distance)
    circle_center = shoulder + axis * along
    radius = math.sqrt(max(0, length1 ** 2 - along ** 2))
    hand_y = hand_q @ Vector((0, 1, 0))
    radial = -hand_y + axis * hand_y.dot(axis)
    radial.normalize()
    desired = reflection @ old_elbows[other]
    outward = (shoulder - (rig.matrix_world @ rig.pose.bones[f"mixamorig:{other}Arm"].head)).normalized()
    candidates = []
    for sample in range(-720, 721):
        point = circle_center + (Quaternion(axis, math.radians(sample / 4)) @ radial) * radius
        bend = math.degrees((wrist - point).angle(hand_y))
        outside = (point - shoulder).dot(outward)
        score = (point - desired).length_squared + max(0, -outside) ** 2 * 2
        candidates.append((max(0, bend - WRIST_LIMIT) * 1000 + score, point, bend))
    _, elbow, bend = min(candidates, key=lambda value: value[0])
    if bend > WRIST_LIMIT + 0.2 and os.environ.get("LEFT_GUARD_ALLOW_WIDE_WRISTS", "0") != "1":
        raise RuntimeError(f"{side} guard requires an excessive wrist bend: {bend:.1f} degrees")
    arm_q = (reflected_rotation(arm_reference[other]["arm_q"],
                               ready[f"mixamorig:{other}Arm"], ready[arm.name])
             if mirror_hands else reference["arm_q"])
    arm_q = (arm_q @ Vector((0, 1, 0))).rotation_difference((elbow - shoulder).normalized()) @ arm_q
    fore_q = (reflected_rotation(arm_reference[other]["fore_q"],
                                ready[f"mixamorig:{other}ForeArm"], ready[fore.name])
              if mirror_hands else hand_q @ reference["fore_hand_q"])
    if mirror_hands:
        fore_q = hand_q @ original_hand_q.inverted() @ fore_q
    fore_q = (fore_q @ Vector((0, 1, 0))).rotation_difference((wrist - elbow).normalized()) @ fore_q
    for bone, rotation in ((arm, arm_q), (fore, fore_q), (hand, hand_q)):
        set_world_rotation(bone, rotation)
    target_rotation = hand_q @ reference["hand_q"].inverted() @ children[targets[side].name].to_quaternion()
    targets[side].matrix_world = Matrix.LocRotScale(
        targets[side].matrix_world.translation, target_rotation, targets[side].matrix_world.to_scale())
    error = ((rig.matrix_world @ hand.tail) - targets[side].matrix_world.translation).length
    print("LEFT_GUARD_ARM", side, "WRIST_BEND", round(bend, 2), "GRIP_ERROR", round(error, 6),
          "ELBOW", tuple(round(value, 3) for value in elbow),
          "SOCKET", tuple(round(value, 3) for value in shoulder),
          "WRIST", tuple(round(value, 3) for value in wrist),
          "HAND_Y", tuple(round(value, 3) for value in hand_y))

center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices), Vector()) / len(grip.data.vertices)
tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices), key=lambda p: (p - center).length)
print("LEFT_GUARD_GEOMETRY", "HILT", tuple(round(value, 3) for value in center),
      "AXIS", tuple(round(value, 3) for value in (tip - center).normalized()), "ROLL", ROLL,
      "EDGE", tuple(round(value, 3) for value in (blade.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()))
camera = scene.camera
look = Vector((0, -0.10, 3.45))
for view, angle in (("front", 0), ("threequarter", 0.65), ("side", 1.2),
                    ("left-threequarter", -0.65), ("rear-threequarter", 2.5)):
    if os.environ.get("PREVIEW_VIEW") not in (None, view):
        continue
    camera.location = look + Vector((math.sin(angle), -math.cos(angle), 0.25)).normalized() * 18
    camera.rotation_euler = (look - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = 10
    scene.render.filepath = os.path.join(OUT, f"{PREFIX}-{view}.png")
    bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PREFIX}.blend"))
