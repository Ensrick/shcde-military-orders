"""Carry the approved high guard into a continuous diagonal overhead cut."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = os.path.join(OUT, "hospitaller-following-gaze-guard-trial.blend")
PREFIX = os.environ.get("CUT_PREFIX", "hospitaller-connected-overhead-cut-v2")
ROLL_BIAS = float(os.environ.get("CUT_ROLL_BIAS", "0"))
HIP_SHARE = float(os.environ.get("CUT_HIP_SHARE", "0.30"))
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
    return center, tip, (tip - center).normalized()


def shoulder_heading():
    right = rig.matrix_world @ right_shoulder.head
    left = rig.matrix_world @ left_shoulder.head
    side = right - left
    return math.atan2(side.y, side.x)


scene.frame_set(12)
ready_head_world = (rig.matrix_world @ head.matrix).to_quaternion()
ready_shoulder_heading = shoulder_heading()
scene.frame_set(34)
held_center, _, held_axis = sword_geometry()
held_target_location = target.location.copy()
held_target_rotation = target.rotation_quaternion.copy()
held_root = rig.location.copy()
held_foot = right_foot.location.copy()
held_body = {name: bone.rotation_quaternion.copy() for name, bone in body.items()}
held_neck = neck.rotation_quaternion.copy()
held_head = head.rotation_quaternion.copy()

# Frame, grip center, blade axis, blade-face roll, root Y, right-foot Y/Z,
# additional torso yaw, and two elbow-pole positions. The grip pulls back
# across the body as the tip sweeps laterally and downward.
poses = (
    (34, (-0.817, -0.120, 3.803), (0.00, -1.000, -0.03), 0,
     0.30, 0.96, 0.02, 0, (-1.00, -1.00, 3.00), (-1.00, 1.00, 3.20)),
    (38, (-0.84, -0.12, 3.96), (0.05, -0.99, -0.13), 10,
     0.29, 0.88, 0.08, 8, (-1.15, -0.85, 3.15), (-0.85, 0.90, 3.30)),
    (42, (-0.68, -0.30, 3.81), (0.23, -0.90, -0.37), 24,
     0.20, 0.55, 0.26, 25, (-1.15, -0.65, 3.15), (-0.50, 0.70, 3.10)),
    (46, (-0.26, -0.49, 3.34), (0.42, -0.76, -0.50), 35,
     0.02, -0.05, 0.27, 47, (-0.95, -0.50, 3.00), (0.00, 0.45, 2.90)),
    (50, (0.17, -0.58, 2.86), (0.51, -0.62, -0.60), 40,
     -0.19, -0.65, 0.08, 67, (-0.65, -0.45, 2.75), (0.45, 0.50, 2.50)),
    (54, (0.25, -0.48, 2.50), (0.55, -0.64, -0.54), 40,
     -0.25, -0.78, 0.02, 73, (-0.55, -0.35, 2.60), (0.50, 0.50, 2.50)),
    (58, (0.30, -0.40, 2.30), (0.58, -0.65, -0.49), 40,
     -0.25, -0.78, 0.02, 73, (-0.55, -0.35, 2.60), (0.50, 0.50, 2.50)),
    (60, (0.30, -0.40, 2.30), (0.58, -0.65, -0.49), 40,
     -0.25, -0.78, 0.02, 73, (-0.55, -0.35, 2.60), (0.50, 0.50, 2.50)),
    (64, (0.30, -0.40, 2.30), (0.58, -0.65, -0.49), 40,
     -0.25, -0.78, 0.02, 73, (-0.55, -0.35, 2.60), (0.50, 0.50, 2.50)),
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


def roll_bias_at(frame):
    samples = ((34, 0), (38, 5), (42, 15), (46, 30),
               (50, 45), (54, 50), (64, 50))
    for before, after in zip(samples, samples[1:]):
        if before[0] <= frame <= after[0]:
            t = (frame - before[0]) / (after[0] - before[0])
            return ROLL_BIAS * (before[1] + (after[1] - before[1]) * t) / 50
    raise ValueError(frame)


for frame in range(34, 65):
    scene.frame_set(frame)
    (center, axis, roll, root_y, foot_y, foot_z, yaw,
     right_guide, left_guide) = pose_at(frame)
    axis.normalize()
    turn = (Quaternion(axis, math.radians(roll + roll_bias_at(frame)))
            @ held_axis.rotation_difference(axis))
    target.location = center + turn @ (held_target_location - held_center)
    target.rotation_quaternion = turn @ held_target_rotation
    target.keyframe_insert(data_path="location", frame=frame)
    target.keyframe_insert(data_path="rotation_quaternion", frame=frame)

    rig.location = held_root + Vector((0, root_y - 0.30, 0))
    rig.keyframe_insert(data_path="location", frame=frame)
    right_foot.location = held_foot + Vector((0, foot_y - 0.96,
                                              foot_z - 0.02))
    right_foot.keyframe_insert(data_path="location", frame=frame)
    right_pole.location = right_guide
    left_pole.location = left_guide
    right_pole.keyframe_insert(data_path="location", frame=frame)
    left_pole.keyframe_insert(data_path="location", frame=frame)
    for name, bone in body.items():
        share = {"Hips": HIP_SHARE,
                 "Spine1": (1 - HIP_SHARE) * 3 / 7,
                 "Spine2": (1 - HIP_SHARE) * 4 / 7}[name]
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

camera = scene.camera
look = Vector((0, -0.3, 3.15))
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

for frame in (34, 38, 42, 46, 50, 54, 58):
    scene.frame_set(frame)
    center, tip, axis = sword_geometry()
    edge = (blade.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
    print("CUT", frame, "GRIP", tuple(round(v, 3) for v in center),
          "TIP", tuple(round(v, 3) for v in tip),
          "AXIS", tuple(round(v, 3) for v in axis),
          "EDGE", tuple(round(v, 3) for v in edge))

scene.frame_set(34)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PREFIX}.blend"))
