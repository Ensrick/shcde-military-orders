"""Continue the stepped overhead guard into a fixed-grip diagonal cut."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
PREFIX = os.environ.get("FIXED_CUT_PREFIX", "hospitaller-left-hip-cut-v13")
centered = os.environ.get("CENTERED_CUT", "1") == "1"
low_elbows = os.environ.get("LOW_ELBOWS", "1") == "1"
hip_finish = os.environ.get("HIP_FINISH", "1") == "1"
fluid_cut = os.environ.get("FLUID_CUT", "0") == "1"
chest_turn_lead = float(os.environ.get("CHEST_TURN_LEAD_DEGREES", "0"))
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-step-overhead-v4.blend"))
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
pivot = bpy.data.objects["Overhead sword and fixed grips"]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]
poles = {"Right": bpy.data.objects["Right elbow flat high-guard pole"],
         "Left": bpy.data.objects["Left elbow high-guard pole"]}


def geometry():
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - center).length)
    axis = (tip - center).normalized()
    edge = (blade.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
    return center, tip, axis, (edge - axis * edge.dot(axis)).normalized()


def ease(t):
    return t * t * (3 - 2 * t)


def bezier(points, t):
    return ((1 - t) ** 3 * points[0] + 3 * (1 - t) ** 2 * t * points[1]
            + 3 * (1 - t) * t ** 2 * points[2] + t ** 3 * points[3])


scene.frame_set(34)
edge_sign = 1 if geometry()[3].z >= 0 else -1
scene.frame_set(50)
held_center, _, held_axis, held_edge = geometry()
held_edge *= edge_sign
cut_normal = held_axis.cross(held_edge).normalized()
held_rotation = pivot.rotation_quaternion.copy()
held_root = rig.location.copy()
held_body = {name: rig.pose.bones[f"mixamorig:{name}"].rotation_quaternion.copy()
             for name in ("Hips", "Spine1", "Spine2", "Neck", "Head")}
head = rig.pose.bones["mixamorig:Head"]
neck = rig.pose.bones["mixamorig:Neck"]
held_head_world = (rig.matrix_world @ head.matrix).to_quaternion()
held_poles = {side: obj.location.copy() for side, obj in poles.items()}
centers = [held_center, Vector((-0.85, -1.05, 4.60)),
           Vector((-0.30, -1.30, 2.65)), Vector((0.35, -0.55, 2.40))]
if centered:
    centers = [held_center, Vector((-0.80, -1.03, 4.50)),
               Vector((-0.28, -1.25, 2.45)), Vector((0.10, -0.87, 2.15))]
    if low_elbows:
        centers[1].z = 4.25
        centers[2].z = 1.90
    if hip_finish:
        centers = [held_center, Vector((-0.70, -1.00, 4.20)),
                   Vector((0.15, -0.90, 1.65)), Vector((0.50, -0.40, 1.75))]
        if fluid_cut:
            centers = [held_center, Vector((-0.70, -1.80, 4.35)),
                       Vector((0.10, -1.30, 2.15)), Vector((0.45, -0.75, 2.05))]
pole_middle = {"Right": Vector((-1.00, -0.50, 2.50)),
               "Left": Vector((0.30, 0.65, 3.40))}
pole_end = {"Right": Vector((-0.50, 1.00, 3.50)),
            "Left": Vector((0.65, 0.60, 2.60))}
scene.frame_end = 74

substeps = 4 if fluid_cut else 1
for sample in range(50 * substeps, 74 * substeps + 1):
    frame = sample / substeps
    scene.frame_set(int(frame), subframe=frame % 1)
    t = min(1, max(0, (frame - 50) / 16))
    phase = ease(t)
    yaw = 70 * phase
    pitch = (14 if centered else 6) * phase
    # Positive rotation presents the same edge as the blade passes overhead.
    cut = Quaternion(cut_normal, math.radians((165 if fluid_cut else 170) * phase))
    turn = Quaternion((0, 0, 1), math.radians(yaw * (0.25 if centered else 0.60))) @ cut
    pivot.location = bezier(centers, phase)
    if not fluid_cut:
        pivot.location.x -= 0.17 * math.sin(math.pi * phase) ** 4
    if hip_finish and not fluid_cut:
        swing_bump = math.sin(math.pi * phase) ** 4
        pivot.location.x += 0.20 * swing_bump
        pivot.location.y -= float(os.environ.get("HIP_SWING_FORWARD", "0.60")) * swing_bump
        pivot.location.z += 0.15 * math.sin(2 * math.pi * phase) * math.sin(math.pi * phase) ** 2
        clearance_phase = ease(min(1, max(0, (frame - 50) / 2)))
        pivot.location.y -= 0.30 * math.exp(-((frame - 55) / 1.8) ** 2) * clearance_phase
    pivot.rotation_quaternion = turn @ held_rotation
    if hip_finish and not fluid_cut:
        finish_phase = ease(min(1, max(0, (frame - 52) / 14)))
        blade_axis = turn @ held_axis
        pivot.rotation_quaternion = (
            Quaternion((1, 0, 0), math.radians(-15 * finish_phase))
            @ Quaternion(blade_axis, math.radians(30 * finish_phase - 15 * swing_bump))
            @ pivot.rotation_quaternion)
    if fluid_cut:
        blade_axis = turn @ held_axis
        pivot.rotation_quaternion = (
            Quaternion((1, 0, 0), math.radians(-12 * phase))
            @ Quaternion(blade_axis, math.radians(25 * phase ** 3))
            @ turn @ held_rotation)
    pivot.keyframe_insert(data_path="location", frame=frame)
    pivot.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    shift = Vector((-0.05, -0.23, -0.42) if centered else (-0.10, -0.16, -0.10))
    if fluid_cut:
        shift.z = -0.32
    rig.location = held_root + shift * phase
    rig.keyframe_insert(data_path="location", frame=frame)
    for name in ("Hips", "Spine1", "Spine2"):
        bone = rig.pose.bones[f"mixamorig:{name}"]
        share = {"Hips": 0.45, "Spine1": 0.55 * 3 / 7,
                 "Spine2": 0.55 * 4 / 7}[name]
        lean = {"Hips": 0.25, "Spine1": 0.30, "Spine2": 0.45}[name]
        chest_share = {"Hips": 0, "Spine1": 3 / 7, "Spine2": 4 / 7}[name]
        # Lead the hips through the cut, then converge on the same final turn.
        chest_lead = chest_turn_lead * math.sin(math.pi * phase) * chest_share
        rest = bone.bone.matrix_local.to_quaternion()
        extra = (rest.inverted()
                 @ Quaternion((0, 0, 1), math.radians(yaw * share + chest_lead))
                 @ Quaternion((1, 0, 0), math.radians(pitch * lean)) @ rest)
        bone.rotation_quaternion = extra @ held_body[name]
        bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    neck.rotation_quaternion = held_body["Neck"]
    head.rotation_quaternion = held_body["Head"]
    bpy.context.view_layer.update()
    desired_head = Quaternion((0, 0, 1), math.radians(yaw * 0.25)) @ held_head_world
    current_head = (rig.matrix_world @ head.matrix).to_quaternion()
    correction = (current_head @ desired_head.inverted()).to_euler("XYZ").z
    current_neck = (rig.matrix_world @ neck.matrix).to_quaternion()
    neck.rotation_quaternion = (held_body["Neck"] @ current_neck.inverted()
                                @ Quaternion((0, 0, 1), -correction * 0.60)
                                @ current_neck)
    bpy.context.view_layer.update()
    current_head = (rig.matrix_world @ head.matrix).to_quaternion()
    head.rotation_quaternion = held_body["Head"] @ current_head.inverted() @ desired_head
    neck.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    head.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    for side, pole in poles.items():
        # Keep the elbow guide away from the shoulder-to-hand axis during the cut.
        if phase < 0.50:
            pole.location = held_poles[side].lerp(pole_middle[side], phase * 2)
        else:
            pole.location = pole_middle[side].lerp(pole_end[side], phase * 2 - 1)
        pole.keyframe_insert(data_path="location", frame=frame)

for frame in (50, 52, 54, 56, 58, 60, 62, 64, 66):
    scene.frame_set(frame)
    center, tip, axis, edge = geometry()
    print("FIXED_CUT", frame, "HILT", tuple(round(v, 3) for v in center),
          "TIP", tuple(round(v, 3) for v in tip),
          "AXIS", tuple(round(v, 3) for v in axis),
          "SIGNED_EDGE", tuple(round(v * edge_sign, 3) for v in edge))

camera = scene.camera
look = Vector((0, -0.10, 3.45))
for view, angle in (("front", 0), ("threequarter", 0.65),
                    ("side", 1.2), ("rear-threequarter", 2.5)):
    if os.environ.get("PREVIEW_VIEW") not in (None, view):
        continue
    camera.location = look + Vector((math.sin(angle), -math.cos(angle), 0.25)).normalized() * 18
    camera.rotation_euler = (look - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = 10
    frames = (tuple(int(value) for value in os.environ["RENDER_FRAMES"].split(","))
              if os.environ.get("RENDER_FRAMES") else range(34, 75, 2))
    for frame in frames:
        scene.frame_set(frame)
        scene.render.filepath = os.path.join(OUT, f"{PREFIX}-{view}-{frame:03d}.png")
        bpy.ops.render.render(write_still=True)
scene.frame_set(50)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PREFIX}.blend"))
