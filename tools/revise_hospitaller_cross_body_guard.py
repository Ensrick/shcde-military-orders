"""Test a torso-led, blade-down guard without the cape obscuring the arms."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = os.path.join(OUT, "hospitaller-diagonal-right-staged-high-guard-trial.blend")
GRIP_ROLL = float(os.environ.get("GRIP_ROLL", "0"))
BLADE_PITCH = float(os.environ.get("BLADE_PITCH", "0.55"))
HELD_Z = float(os.environ.get("HELD_Z", "-0.4"))
FAST_STAGE = os.environ.get("FAST_STAGE") == "1"
PREFIX = ("hospitaller-cross-body-early-turn-trial" if FAST_STAGE else
          "hospitaller-cross-body-rolled-grip-trial" if GRIP_ROLL else
          "hospitaller-cross-body-blade-down-trial")
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
target = bpy.data.objects["Right sword grip target"]
left_pole = bpy.data.objects["Left elbow high-guard pole"]
right_pole = bpy.data.objects["Right elbow flat high-guard pole"]
left_constraint = rig.pose.bones["mixamorig:LeftHand"].constraints[
    "Two-handed Norman sword grip"]
body = {name: rig.pose.bones[f"mixamorig:{name}"]
        for name in ("Hips", "Spine1", "Spine2")}


def sword_axis():
    grip = bpy.data.objects["SwordGrip_low"]
    blade = bpy.data.objects["SwordBlade_low"]
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - center).length)
    return (tip - center).normalized()


scene.frame_set(12)
ready_location = target.location.copy()
ready_rotation = target.rotation_quaternion.copy()
ready_pole = left_pole.location.copy()
ready_right_pole = right_pole.location.copy()
ready_body = {name: bone.rotation_quaternion.copy() for name, bone in body.items()}
scene.frame_set(34)
held_location = target.location + Vector((0.2, -0.2, HELD_Z))
blade_down = Vector((0, -math.sqrt(1 - BLADE_PITCH ** 2), -BLADE_PITCH))
held_rotation = (Quaternion(blade_down, math.radians(GRIP_ROLL))
                 @ sword_axis().rotation_difference(blade_down)
                 @ target.rotation_quaternion)
held_body = {}
for name, bone in body.items():
    share = {"Hips": 0.3, "Spine1": 0.4, "Spine2": 0.3}[name]
    rest = bone.bone.matrix_local.to_quaternion()
    extra_turn = (rest.inverted() @ Quaternion((0, 0, 1),
                  math.radians(-10 * share)) @ rest)
    held_body[name] = extra_turn @ bone.rotation_quaternion

# Keep the same IK branch throughout; move the left elbow guide in front.
left_constraint.pole_angle = math.radians(135)
held_pole = Vector((-1.0, 1.0, 3.2))
held_right_pole = Vector((-0.5, 0.0, 3.5))
staging = ((1, 0.0), (12, 0.0), (20, 0.0),
           (22, 0.30 if FAST_STAGE else 0.12),
           (24, 0.60 if FAST_STAGE else 0.30),
           (26, 0.80 if FAST_STAGE else 0.50),
           (28, 0.95 if FAST_STAGE else 0.70),
           (30, 1.0 if FAST_STAGE else 0.85),
           (32, 1.0 if FAST_STAGE else 0.95),
           (34, 1.0), (40, 1.0), (42, 0.80),
           (44, 0.55), (46, 0.25), (48, 0.0), (52, 0.0), (90, 0.0))
for frame, fraction in staging:
    scene.frame_set(frame)
    target.location = ready_location.lerp(held_location, fraction)
    target.rotation_quaternion = ready_rotation.slerp(held_rotation, fraction)
    left_pole.location = ready_pole.lerp(held_pole, fraction)
    right_fraction = (0.0 if frame <= 20 or frame >= 48 else
                      0.5 if frame in (22, 46) else 1.0)
    right_pole.location = ready_right_pole.lerp(held_right_pole, right_fraction)
    target.keyframe_insert(data_path="location", frame=frame)
    target.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    left_pole.keyframe_insert(data_path="location", frame=frame)
    right_pole.keyframe_insert(data_path="location", frame=frame)
    for name, bone in body.items():
        bone.rotation_quaternion = ready_body[name].slerp(held_body[name], fraction)
        bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)

for name in ("Hospitaller back cape", "Hospitaller shoulder mantle"):
    garment = bpy.data.objects[name]
    garment.hide_render = True
    garment.hide_viewport = True

camera = scene.camera
look = Vector((0, -0.2, 3.45))
for view, angle in (("front", 0.0), ("threequarter", 0.65),
                    ("side", 1.2), ("rear-threequarter", 2.5)):
    if os.environ.get("PREVIEW_VIEW") not in (None, view):
        continue
    direction = Vector((math.sin(angle), -math.cos(angle), 0.35)).normalized()
    camera.location = look + direction * 18.0
    camera.rotation_euler = (look - camera.location).to_track_quat(
        "-Z", "Y").to_euler()
    camera.data.ortho_scale = 10.0
    for frame in range(12, 53, 2):
        scene.frame_set(frame)
        scene.render.filepath = os.path.join(OUT, f"{PREFIX}-{view}-{frame:03d}.png")
        bpy.ops.render.render(write_still=True)

scene.frame_set(34)
print("HELD_BLADE_AXIS", tuple(round(v, 3) for v in sword_axis()))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PREFIX}.blend"))
