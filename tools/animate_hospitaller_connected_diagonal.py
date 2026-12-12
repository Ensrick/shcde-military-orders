"""Continue the raised guard into one edge-led diagonal strike trial."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = os.path.join(OUT, "hospitaller-raised-shoulder-guard-trial.blend")
PREFIX = "hospitaller-connected-diagonal-strike-trial"
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
scene.frame_end = 90
rig = bpy.data.objects["Templar"]
target = bpy.data.objects["Right sword grip target"]
right_foot = bpy.data.objects["Right planted foot target"]
right_pole = bpy.data.objects["Right elbow flat high-guard pole"]
left_pole = bpy.data.objects["Left elbow high-guard pole"]
body = {name: rig.pose.bones[f"mixamorig:{name}"]
        for name in ("Hips", "Spine1", "Spine2")}
neck = rig.pose.bones["mixamorig:Neck"]
head = rig.pose.bones["mixamorig:Head"]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]


def sword_geometry():
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - center).length)
    return center, tip, (tip - center).normalized()


scene.frame_set(12)
ready_head_world = (rig.matrix_world @ head.matrix).to_quaternion()
scene.frame_set(40)
held_center, _, held_axis = sword_geometry()
held_target_location = target.location.copy()
held_target_rotation = target.rotation_quaternion.copy()
held_root = rig.location.copy()
held_foot = right_foot.location.copy()
held_right_pole = right_pole.location.copy()
held_left_pole = left_pole.location.copy()
held_body = {name: bone.rotation_quaternion.copy() for name, bone in body.items()}
held_neck = neck.rotation_quaternion.copy()
held_head = head.rotation_quaternion.copy()

# Frame, grip center, blade axis, edge roll, root Y, right foot Y/Z,
# torso yaw relative to the guard, right/left elbow guides.
poses = (
    (40, (-0.537, -0.475, 3.697), (0.0, -0.999, 0.04), 0,
     0.30, 0.96, 0.02, 0, (-0.5, 0.0, 3.5), (-1.0, 1.0, 3.2)),
    (44, (-0.61, -0.39, 3.74), (-0.025, -0.995, 0.10), 25,
     0.30, 0.96, 0.02, -3, (-0.5, -0.1, 3.55), (-1.0, 1.0, 3.25)),
    (48, (-0.70, -0.30, 3.80), (-0.05, -0.987, 0.15), 60,
     0.28, 0.65, 0.24, -5, (-0.55, -0.2, 3.65), (-1.0, 0.8, 3.5)),
    (52, (-0.70, -0.60, 3.50), (0.35, -0.83, -0.43), 45,
     0.02, -0.05, 0.28, 12, (-0.4, -0.4, 3.5), (-0.6, 0.6, 3.5)),
    (56, (-0.40, -1.00, 3.30), (0.5, -0.7, -0.5), 45,
     -0.25, -0.75, 0.02, 25, (-0.2, -0.5, 3.2), (0.1, 0.4, 3.3)),
    (60, (-0.40, -1.00, 3.30), (0.5, -0.7, -0.5), 45,
     -0.25, -0.75, 0.02, 25, (-0.2, -0.5, 3.2), (0.1, 0.4, 3.3)),
    (66, (-0.40, -1.00, 3.30), (0.5, -0.7, -0.5), 45,
     -0.25, -0.75, 0.02, 25, (-0.2, -0.5, 3.2), (0.1, 0.4, 3.3)),
    (90, (-0.40, -1.00, 3.30), (0.5, -0.7, -0.5), 45,
     -0.25, -0.75, 0.02, 25, (-0.2, -0.5, 3.2), (0.1, 0.4, 3.3)),
)


def pose_at(frame):
    for before, after in zip(poses, poses[1:]):
        if before[0] <= frame <= after[0]:
            fraction = (frame - before[0]) / (after[0] - before[0])
            fraction = fraction * fraction * (3 - 2 * fraction)
            values = []
            for old, new in zip(before[1:], after[1:]):
                if isinstance(old, tuple):
                    values.append(Vector(old).lerp(Vector(new), fraction))
                else:
                    values.append(old + (new - old) * fraction)
            return values
    raise ValueError(frame)


for frame in range(40, 91):
    scene.frame_set(frame)
    (center, axis, roll, root_y, foot_y, foot_z, yaw,
     right_guide, left_guide) = pose_at(frame)
    axis.normalize()
    turn = (Quaternion(axis, math.radians(roll))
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
        share = {"Hips": 0.3, "Spine1": 0.3, "Spine2": 0.4}[name]
        rest = bone.bone.matrix_local.to_quaternion()
        extra = (rest.inverted() @ Quaternion((0, 0, 1),
                 math.radians(yaw * share)) @ rest)
        bone.rotation_quaternion = extra @ held_body[name]
        bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)

    neck.rotation_quaternion = held_neck
    head.rotation_quaternion = held_head
    bpy.context.view_layer.update()
    current_head = (rig.matrix_world @ head.matrix).to_quaternion()
    current_neck = (rig.matrix_world @ neck.matrix).to_quaternion()
    yaw_to_ready = (current_head @ ready_head_world.inverted()).to_euler("XYZ").z
    neck_turn = Quaternion((0, 0, 1), -yaw_to_ready * 0.6)
    neck.rotation_quaternion = (held_neck @ current_neck.inverted()
                                @ neck_turn @ current_neck)
    bpy.context.view_layer.update()
    current_head = (rig.matrix_world @ head.matrix).to_quaternion()
    head.rotation_quaternion = (held_head @ current_head.inverted()
                                @ ready_head_world)
    neck.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    head.keyframe_insert(data_path="rotation_quaternion", frame=frame)

camera = scene.camera
look = Vector((0, -0.25, 3.3))
for view, angle in (("front", 0.0), ("threequarter", 0.65),
                    ("side", 1.2), ("rear-threequarter", 2.5)):
    if os.environ.get("PREVIEW_VIEW") not in (None, view):
        continue
    direction = Vector((math.sin(angle), -math.cos(angle), 0.35)).normalized()
    camera.location = look + direction * 18.0
    camera.rotation_euler = (look - camera.location).to_track_quat(
        "-Z", "Y").to_euler()
    camera.data.ortho_scale = 10.0
    for frame in range(12, 67, 2):
        scene.frame_set(frame)
        scene.render.filepath = os.path.join(OUT, f"{PREFIX}-{view}-{frame:03d}.png")
        bpy.ops.render.render(write_still=True)

for frame in (40, 44, 48, 52, 56, 60, 66):
    scene.frame_set(frame)
    center, tip, axis = sword_geometry()
    edge = (blade.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
    print("SWING", frame, "GRIP", tuple(round(v, 3) for v in center),
          "TIP", tuple(round(v, 3) for v in tip),
          "AXIS", tuple(round(v, 3) for v in axis),
          "EDGE", tuple(round(v, 3) for v in edge))

scene.frame_set(40)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PREFIX}.blend"))
