"""Flip the blade into an edge-up load, then swing it in a diagonal arc."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = os.path.join(OUT, "hospitaller-connected-overhead-cut-v6.blend")
PREFIX = os.environ.get(
    "ARC_PREFIX", "hospitaller-arcing-diagonal-open-shoulder-trial")
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
target = bpy.data.objects["Right sword grip target"]
right_pole = bpy.data.objects["Right elbow flat high-guard pole"]
left_pole = bpy.data.objects["Left elbow high-guard pole"]
right_shoulder = rig.pose.bones["mixamorig:RightShoulder"]
left_shoulder = rig.pose.bones["mixamorig:LeftShoulder"]
right_arm = rig.pose.bones["mixamorig:RightArm"]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]


def sword_geometry():
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - center).length)
    return center, tip, (tip - center).normalized()


scene.frame_set(34)
held_center, _, held_axis = sword_geometry()
held_location = target.location.copy()
held_rotation = target.rotation_quaternion.copy()

# Hilt position, blade direction, and roll are one rigid weapon pose. The
# loading phase raises the tip back and up before any descending cut begins.
poses = (
    (34, (-0.817, -0.120, 3.803), (0.00, -1.00, -0.03), 0,
     (-1.00, -1.00, 3.00), (-1.00, 1.00, 3.20)),
    (37, (-0.82, -0.06, 3.82), (-0.23, -0.74, 0.63), 35,
     (-1.15, -0.90, 3.15), (-0.92, 0.95, 3.25)),
    (40, (-0.80, 0.00, 3.80), (-0.40, -0.30, 0.87), 60,
     (-1.30, -0.80, 3.30), (-0.75, 0.80, 3.25)),
    (44, (-0.65, -0.20, 3.75), (-0.20, -0.70, 0.68), 70,
     (-1.50, -0.80, 3.30), (-0.25, 0.65, 3.05)),
    (48, (-0.50, -0.65, 3.35), (0.25, -0.90, 0.35), 80,
     (-1.40, -0.70, 3.00), (0.20, 0.50, 2.80)),
    (49, (-0.55, -0.75, 3.17), (0.315, -0.895, 0.19), 82.5,
     (-1.35, -0.65, 2.93), (0.275, 0.50, 2.73)),
    (50, (-0.55, -0.85, 3.00), (0.38, -0.89, 0.03), 85,
     (-1.30, -0.60, 2.85), (0.35, 0.50, 2.65)),
    (52, (-0.25, -0.70, 2.75), (0.48, -0.82, -0.30), 90,
     (-1.20, -0.50, 2.70), (0.50, 0.50, 2.50)),
    (54, (-0.05, -0.60, 2.60), (0.515, -0.73, -0.42), 90,
     (-0.80, -0.10, 2.60), (0.50, 0.50, 2.50)),
    (56, (0.15, -0.48, 2.50), (0.55, -0.64, -0.54), 90,
     (-0.50, 0.00, 2.50), (0.50, 0.50, 2.50)),
    (58, (0.25, -0.44, 2.40), (0.565, -0.645, -0.515), 90,
     (0.00, 0.00, 2.50), (0.50, 0.50, 2.50)),
    (60, (0.30, -0.40, 2.30), (0.58, -0.65, -0.49), 90,
     (0.00, 0.00, 2.50), (0.50, 0.50, 2.50)),
    (64, (0.30, -0.40, 2.30), (0.58, -0.65, -0.49), 90,
     (0.00, 0.00, 2.50), (0.50, 0.50, 2.50)),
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
    center, axis, roll, right_guide, left_guide = pose_at(frame)
    axis.normalize()
    turn = (Quaternion(axis, math.radians(roll))
            @ held_axis.rotation_difference(axis))
    target.location = center + turn @ (held_location - held_center)
    target.rotation_quaternion = turn @ held_rotation
    target.keyframe_insert(data_path="location", frame=frame)
    target.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    right_pole.location = right_guide
    left_pole.location = left_guide
    right_pole.keyframe_insert(data_path="location", frame=frame)
    left_pole.keyframe_insert(data_path="location", frame=frame)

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

for frame in (34, 37, 40, 44, 48, 52, 56, 60):
    scene.frame_set(frame)
    center, tip, axis = sword_geometry()
    shoulder_r = rig.matrix_world @ right_shoulder.head
    shoulder_l = rig.matrix_world @ left_shoulder.head
    outward = ((rig.matrix_world @ right_arm.tail - shoulder_r)
               .dot((shoulder_r - shoulder_l).normalized()))
    print("ARC", frame, "GRIP", tuple(round(v, 2) for v in center),
          "TIP", tuple(round(v, 2) for v in tip),
          "AXIS", tuple(round(v, 2) for v in axis),
          "RIGHT_OUT", round(outward, 3))

scene.frame_set(34)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PREFIX}.blend"))
