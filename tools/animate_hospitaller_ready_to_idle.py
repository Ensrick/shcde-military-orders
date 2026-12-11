"""Key a ready-to-pommel-rest transition and render inspection frames."""

import math
import os

import bpy
from mathutils import Matrix, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
READY = os.path.join(OUT, "hospitaller-norman-140pct-guard-plus60.blend")
IDLE = os.path.join(OUT, "hospitaller-140pct-vertical-idle-trial.blend")
PREFIX = "hospitaller-ready-to-140pct-vertical-idle"
PART_NAMES = ("SwordBlade_low", "SwordGuard_low", "SwordGrip_low", "SwordPommel_low")


def capture(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    rig = bpy.data.objects["Templar"]
    finger_names = [bone.name for bone in rig.pose.bones
                    if (bone.name.startswith("mixamorig:RightHand")
                        or bone.name.startswith("mixamorig:LeftHand"))
                    and bone.name not in {"mixamorig:RightHand", "mixamorig:LeftHand"}
                    and not bone.name.endswith("_end")]
    return {
        "target": {side: bpy.data.objects[f"{side} sword grip target"].location.copy()
                   for side in ("Right", "Left")},
        "hand": {side: rig.pose.bones[f"mixamorig:{side}Hand"].rotation_quaternion.copy()
                 for side in ("Right", "Left")},
        "finger": {name: rig.pose.bones[name].rotation_quaternion.copy()
                   for name in finger_names},
        "grip_world": bpy.data.objects["SwordGrip_low"].matrix_world.copy(),
        "part_world": {name: bpy.data.objects[name].matrix_world.copy()
                       for name in PART_NAMES},
    }


ready = capture(READY)
idle = capture(IDLE)
bpy.ops.wm.open_mainfile(filepath=READY)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
camera = scene.camera
scene.frame_start = 1
scene.frame_end = 105
scene.render.fps = 24

pivot = bpy.data.objects.new("Norman sword animation pivot", None)
scene.collection.objects.link(pivot)
pivot.rotation_mode = "QUATERNION"
pivot.parent = rig
pivot.parent_type = "BONE"
pivot.parent_bone = "mixamorig:RightHand"
pivot.matrix_world = ready["grip_world"]
bpy.context.view_layer.update()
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
        bpy.data.objects[name].matrix_world, ready["part_world"][name])
                for a, b in zip(row_a, row_b))
    if error > 0.001:
        raise RuntimeError(f"Sword reparent changed {name}: {error:.4f}")


def key_pose(state, frame):
    scene.frame_set(frame)
    for side in ("Right", "Left"):
        target = bpy.data.objects[f"{side} sword grip target"]
        target.location = state["target"][side]
        target.keyframe_insert(data_path="location", frame=frame)
        hand = rig.pose.bones[f"mixamorig:{side}Hand"]
        hand.rotation_quaternion = state["hand"][side]
        hand.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    for name, rotation in state["finger"].items():
        finger = rig.pose.bones[name]
        finger.rotation_quaternion = rotation
        finger.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    bpy.context.view_layer.update()
    pivot.matrix_world = state["grip_world"]
    pivot.keyframe_insert(data_path="location", frame=frame)
    pivot.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    pivot.keyframe_insert(data_path="scale", frame=frame)
    bpy.context.view_layer.update()


key_pose(ready, 1)
key_pose(ready, 55)
key_pose(idle, 95)
key_pose(idle, 105)

for name in PART_NAMES:
    error = max(abs(a - b) for row_a, row_b in zip(
        bpy.data.objects[name].matrix_world, idle["part_world"][name])
                for a, b in zip(row_a, row_b))
    if error > 0.001:
        raise RuntimeError(f"Idle sword endpoint differs for {name}: {error:.4f}")

scene.frame_set(75)
for side in ("Right", "Left"):
    target = bpy.data.objects[f"{side} sword grip target"]
    target.location.y -= 0.25
    target.keyframe_insert(data_path="location", frame=75)

direction = Vector((math.sin(0.2), -math.cos(0.2), 0.35)).normalized()
center = Vector((0, 0, 2.3))
camera.location = center + direction * 18.0
camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
front_location = camera.location.copy()
front_rotation = camera.rotation_euler.copy()
camera.data.ortho_scale = 8.6
scene.render.image_settings.file_format = "PNG"
scene.frame_set(1)
sample_frames = {55, 65, 75, 85, 95, 105}
full_preview = os.environ.get("FULL_PREVIEW") == "1"
if full_preview:
    sample_frames.update(range(55, 106, 2))


for frame in range(1, 106):
    scene.frame_set(frame)
    if frame in sample_frames:
        scene.render.filepath = os.path.join(OUT, f"{PREFIX}-{frame:03d}.png")
        bpy.ops.render.render(write_still=True)
        blade = bpy.data.objects["SwordBlade_low"]
        grip = bpy.data.objects["SwordGrip_low"]
        grip_center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                          Vector()) / len(grip.data.vertices)
        tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
                  key=lambda point: (point - grip_center).length)
        print("FRAME", frame, "sword_tip", tuple(round(v, 3) for v in tip))

side_direction = Vector((math.sin(1.2), -math.cos(1.2), 0.35)).normalized()
camera.location = center + side_direction * 18.0
camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
for frame in (60, 65, 70, 75, 80, 85, 90, 95, 105):
    scene.frame_set(frame)
    scene.render.filepath = os.path.join(OUT, f"{PREFIX}-side-{frame:03d}.png")
    bpy.ops.render.render(write_still=True)

camera.location = front_location
camera.rotation_euler = front_rotation
scene.frame_set(105)
scene.render.filepath = os.path.join(OUT, f"{PREFIX}-105.png")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PREFIX}.blend"))
print("ANIMATION", "ready_frame=55", "idle_frame=95", f"full_preview={full_preview}")
