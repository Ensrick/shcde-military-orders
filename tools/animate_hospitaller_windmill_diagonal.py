"""Carry the approved guard through a body-driven windmill diagonal cut."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = os.path.join(OUT, "hospitaller-following-gaze-guard-trial.blend")
PREFIX = os.environ.get("WINDMILL_PREFIX", "hospitaller-windmill-diagonal-trial")
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
scene.frame_end = 64
rig = bpy.data.objects["Templar"]
target = bpy.data.objects["Right sword grip target"]
right_foot = bpy.data.objects["Right planted foot target"]
right_pole = bpy.data.objects["Right elbow flat high-guard pole"]
left_pole = bpy.data.objects["Left elbow high-guard pole"]
body = {name: rig.pose.bones[f"mixamorig:{name}"]
        for name in ("Hips", "Spine1", "Spine2")}
neck = rig.pose.bones["mixamorig:Neck"]
head = rig.pose.bones["mixamorig:Head"]
right_shoulder = rig.pose.bones["mixamorig:RightShoulder"]
left_shoulder = rig.pose.bones["mixamorig:LeftShoulder"]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]


def sword_geometry():
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - center).length)
    axis = (tip - center).normalized()
    edge = (blade.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
    edge = (edge - axis * edge.dot(axis)).normalized()
    return center, tip, axis, edge


def shoulder_heading():
    right = rig.matrix_world @ right_shoulder.head
    left = rig.matrix_world @ left_shoulder.head
    side = right - left
    return math.atan2(side.y, side.x)


scene.frame_set(12)
ready_head_world = (rig.matrix_world @ head.matrix).to_quaternion()
ready_shoulder_heading = shoulder_heading()
scene.frame_set(34)
held_center, _, held_axis, _ = sword_geometry()
held_target_location = target.location.copy()
held_target_rotation = target.rotation_quaternion.copy()
held_root = rig.location.copy()
held_foot = right_foot.location.copy()
held_body = {name: bone.rotation_quaternion.copy() for name, bone in body.items()}
held_neck = neck.rotation_quaternion.copy()
held_head = head.rotation_quaternion.copy()

# The tip stays above the hilt as the hilt circles out from the helmet.
# Hip/shoulder unwinding, right step, and blade descent share the 46-56 beat.
# Frame, hilt, blade axis, root Y, right foot Y/Z, torso yaw, elbow guides.
poses = (
    (34, (-0.817, -0.120, 3.803), (0, -1, -0.03),
     0.30, 0.96, 0.02, 0, (-1.0, -1.0, 3.0), (-1.0, 1.0, 3.2)),
    (38, (-0.82, -0.06, 3.83), (-0.23, -0.74, 0.63),
     0.30, 0.96, 0.02, 0, (-1.15, -0.90, 3.15), (-0.92, 0.95, 3.25)),
    (42, (-0.80, 0.00, 3.82), (-0.40, -0.30, 0.87),
     0.29, 0.91, 0.07, 3, (-1.30, -0.80, 3.30), (-0.75, 0.80, 3.25)),
    (44, (-0.78, -0.06, 3.88), (-0.35, -0.17, 0.92),
     0.27, 0.85, 0.12, 7, (-1.35, -0.80, 3.40), (-0.60, 0.70, 3.35)),
    (46, (-0.72, -0.25, 3.92), (-0.13, -0.22, 0.97),
     0.22, 0.72, 0.23, 15, (-1.40, -0.75, 3.45), (-0.40, 0.60, 3.30)),
    (48, (-0.65, -0.35, 3.80), (0.25, -0.28, 0.93),
     0.10, 0.43, 0.28, 27, (-1.40, -0.70, 3.35), (-0.20, 0.55, 3.15)),
    (50, (-0.60, -0.40, 3.35), (0.52, -0.48, 0.71),
     -0.04, 0.04, 0.24, 38, (-1.30, -0.60, 3.20), (0.00, 0.50, 2.95)),
    (52, (-0.50, -0.50, 2.90), (0.65, -0.63, 0.42),
     -0.18, -0.48, 0.08, 52, (-1.20, -0.50, 3.00), (0.25, 0.50, 2.70)),
    (54, (-0.35, -0.50, 2.55), (0.65, -0.72, -0.25),
     -0.24, -0.74, 0.02, 65, (-0.90, -0.30, 2.70), (0.40, 0.50, 2.55)),
    (56, (-0.20, -0.40, 2.30), (0.58, -0.65, -0.49),
     -0.25, -0.78, 0.02, 73, (-0.50, 0.00, 2.50), (0.50, 0.50, 2.50)),
    (64, (-0.20, -0.40, 2.30), (0.58, -0.65, -0.49),
     -0.25, -0.78, 0.02, 73, (-0.50, 0.00, 2.50), (0.50, 0.50, 2.50)),
)


def pose_at(frame):
    for before, after in zip(poses, poses[1:]):
        if before[0] <= frame <= after[0]:
            t = (frame - before[0]) / (after[0] - before[0])
            values = []
            for old, new in zip(before[1:], after[1:]):
                if isinstance(old, tuple):
                    values.append(Vector(old).lerp(Vector(new), t))
                else:
                    values.append(old + (new - old) * t)
            return values
    raise ValueError(frame)


for frame in range(34, 65):
    scene.frame_set(frame)
    (center, axis, root_y, foot_y, foot_z, yaw,
     right_guide, left_guide) = pose_at(frame)
    axis.normalize()
    turn = held_axis.rotation_difference(axis)
    target.location = center + turn @ (held_target_location - held_center)
    target.rotation_quaternion = turn @ held_target_rotation
    target.keyframe_insert(data_path="location", frame=frame)
    target.keyframe_insert(data_path="rotation_quaternion", frame=frame)

    rig.location = held_root + Vector((0, root_y - 0.30, 0))
    rig.keyframe_insert(data_path="location", frame=frame)
    right_foot.location = held_foot + Vector((0, foot_y - 0.96, foot_z - 0.02))
    right_foot.keyframe_insert(data_path="location", frame=frame)
    right_pole.location = right_guide
    left_pole.location = left_guide
    right_pole.keyframe_insert(data_path="location", frame=frame)
    left_pole.keyframe_insert(data_path="location", frame=frame)
    for name, bone in body.items():
        share = {"Hips": 0.45, "Spine1": 0.55 * 3 / 7,
                 "Spine2": 0.55 * 4 / 7}[name]
        rest = bone.bone.matrix_local.to_quaternion()
        extra = (rest.inverted() @ Quaternion((0, 0, 1),
                 math.radians(yaw * share)) @ rest)
        bone.rotation_quaternion = extra @ held_body[name]
        bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)

    neck.rotation_quaternion = held_neck
    head.rotation_quaternion = held_head
    bpy.context.view_layer.update()
    shoulder_yaw = shoulder_heading() - ready_shoulder_heading
    shoulder_yaw = (shoulder_yaw + math.pi) % (2 * math.pi) - math.pi
    desired_head_world = (Quaternion((0, 0, 1), shoulder_yaw * 0.25)
                          @ ready_head_world)
    current_head = (rig.matrix_world @ head.matrix).to_quaternion()
    correction_yaw = (current_head @ desired_head_world.inverted()).to_euler("XYZ").z
    current_neck = (rig.matrix_world @ neck.matrix).to_quaternion()
    neck_turn = Quaternion((0, 0, 1), -correction_yaw * 0.6)
    neck.rotation_quaternion = (held_neck @ current_neck.inverted()
                                @ neck_turn @ current_neck)
    bpy.context.view_layer.update()
    current_head = (rig.matrix_world @ head.matrix).to_quaternion()
    head.rotation_quaternion = (held_head @ current_head.inverted()
                                @ desired_head_world)
    neck.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    head.keyframe_insert(data_path="rotation_quaternion", frame=frame)

# Local X is the blade's 2.8-unit edge-to-edge width; local Z is its
# 0.37-unit thickness. Roll the rigid sword/hands so X follows tip travel.
samples = {}
for frame in range(34, 65):
    scene.frame_set(frame)
    samples[frame] = sword_geometry()
last_roll = 0.0
for frame in range(47, 65):
    scene.frame_set(frame)
    center, tip, axis, edge = samples[frame]
    if frame <= 56:
        velocity = samples[frame + 1][1] - samples[frame - 1][1]
        transverse = velocity - axis * velocity.dot(axis)
        desired = transverse.normalized()
        correction = math.atan2(axis.dot(edge.cross(desired)), edge.dot(desired))
        # Either edge can strike; choose the smaller wrist turn.
        correction = (correction + math.pi / 2) % math.pi - math.pi / 2
        last_roll = correction
        # Keep the preparation's established grip, then present the edge.
        correction *= min(1.0, max(0.0, (frame - 47) / 2.0))
    else:
        correction = last_roll
    turn = Quaternion(axis, correction)
    target.location = center + turn @ (target.location - center)
    target.rotation_quaternion = turn @ target.rotation_quaternion
    target.keyframe_insert(data_path="location", frame=frame)
    target.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    print("WINDMILL_EDGE_ROLL", frame, round(math.degrees(correction), 1))

camera = scene.camera
look = Vector((0, -0.3, 3.35))
for view, angle in (("front", 0.0), ("threequarter", 0.65),
                    ("side", 1.2), ("rear-threequarter", 2.5)):
    if os.environ.get("PREVIEW_VIEW") not in (None, view):
        continue
    direction = Vector((math.sin(angle), -math.cos(angle), 0.35)).normalized()
    camera.location = look + direction * 18.0
    camera.rotation_euler = (look - camera.location).to_track_quat(
        "-Z", "Y").to_euler()
    camera.data.ortho_scale = 10.0
    for frame in range(12, 65, 2):
        scene.frame_set(frame)
        scene.render.filepath = os.path.join(OUT, f"{PREFIX}-{view}-{frame:03d}.png")
        bpy.ops.render.render(write_still=True)

for frame in (34, 40, 44, 46, 48, 50, 52, 54, 56):
    scene.frame_set(frame)
    center, tip, axis, edge = sword_geometry()
    print("WINDMILL", frame, "GRIP", tuple(round(v, 2) for v in center),
          "TIP", tuple(round(v, 2) for v in tip),
          "AXIS", tuple(round(v, 2) for v in axis))

scene.frame_set(34)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PREFIX}.blend"))
