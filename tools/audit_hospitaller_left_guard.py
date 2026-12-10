"""Screen the static left guard before adding a new attack trajectory."""

import math
import os

import bpy
from mathutils import Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-following-gaze-guard-trial.blend"))
rig = bpy.data.objects["Templar"]
bpy.context.scene.frame_set(12)
flat = {side: (rig.matrix_world @ rig.pose.bones[f"mixamorig:{side}Foot"].matrix).to_quaternion()
        for side in ("Right", "Left")}
bpy.ops.wm.open_mainfile(filepath=os.environ.get("LEFT_GUARD_SCENE") or os.path.join(
    OUT, "hospitaller-left-shoulder-guard-v3.blend"))
scene = bpy.context.scene
scene.frame_set(1)
rig = bpy.data.objects["Templar"]
grip, blade = (bpy.data.objects[f"Sword{part}_low"] for part in ("Grip", "Blade"))
center = sum((grip.matrix_world @ v.co for v in grip.data.vertices), Vector()) / len(grip.data.vertices)
tip = max((blade.matrix_world @ v.co for v in blade.data.vertices), key=lambda p: (p - center).length)
axis = (tip - center).normalized()
edge = (blade.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
shoulders = {side: rig.matrix_world @ rig.pose.bones[f"mixamorig:{side}Arm"].head for side in flat}
leftward = (shoulders["Left"] - shoulders["Right"]).normalized()
left_hilt_offset = (center - (shoulders["Left"] + shoulders["Right"]) / 2).dot(leftward)
helmet = bpy.data.objects["Helmet"].evaluated_get(bpy.context.evaluated_depsgraph_get())
mesh = helmet.to_mesh()
vertices = [helmet.matrix_world @ v.co for v in mesh.vertices]
lo = Vector(tuple(min(p[i] for p in vertices) for i in range(3)))
hi = Vector(tuple(max(p[i] for p in vertices) for i in range(3)))
helmet.to_mesh_clear()
spine = rig.matrix_world @ rig.pose.bones["mixamorig:Spine1"].head
neck = rig.matrix_world @ rig.pose.bones["mixamorig:Neck"].head
torso_axis = neck - spine
grip_error = connection_error = sole_angle = max_bend = 0
helmet_clearance = torso_distance = math.inf
outward = {}
for side in flat:
    arm, fore, hand, foot = (rig.pose.bones[f"mixamorig:{side}{part}"]
                             for part in ("Arm", "ForeArm", "Hand", "Foot"))
    elbow = rig.matrix_world @ arm.tail
    outward[side] = (elbow - shoulders[side]).dot(leftward if side == "Left" else -leftward)
    bend = math.degrees((fore.tail - fore.head).angle(hand.tail - hand.head))
    max_bend = max(max_bend, bend)
    target = bpy.data.objects[f"{side} sword grip target"]
    grip_error = max(grip_error, ((rig.matrix_world @ hand.tail) - target.matrix_world.translation).length)
    connection_error = max(connection_error, (arm.tail - fore.head).length, (fore.tail - hand.head).length,
                           (arm.head - arm.parent.tail).length)
    sole_angle = max(sole_angle, math.degrees((rig.matrix_world @ foot.matrix).to_quaternion()
                                             .rotation_difference(flat[side]).angle))
    for bone in (fore, hand):
        for fraction in (0, 0.25, 0.5, 0.75, 1):
            point = rig.matrix_world @ bone.head.lerp(bone.tail, fraction)
            clearance = Vector(tuple(max(lo[i] - point[i], 0, point[i] - hi[i]) for i in range(3))).length
            helmet_clearance = min(helmet_clearance, clearance)
    for bone in (arm, fore):
        for fraction in (0.25, 0.5, 0.75, 1):
            point = rig.matrix_world @ bone.head.lerp(bone.tail, fraction)
            t = max(0, min(1, (point - spine).dot(torso_axis) / torso_axis.length_squared))
            torso_distance = min(torso_distance, (point - (spine + torso_axis * t)).length)
    print("LEFT_GUARD_JOINT", side, "BEND", round(bend, 2), "OUTWARD", round(outward[side], 3))
order = (bpy.data.objects["Right sword grip target"].matrix_world.translation
         - bpy.data.objects["Left sword grip target"].matrix_world.translation).dot(axis)
print("LEFT_GUARD_AUDIT", "GRIP_ERROR", round(grip_error, 7), "CONNECTION_ERROR", round(connection_error, 7),
      "SOLE_DEG", round(sole_angle, 3), "HELMET_BOUNDS_CLEARANCE", round(helmet_clearance, 3),
      "TORSO_AXIS_DISTANCE", round(torso_distance, 3), "LEFT_HILT_OFFSET", round(left_hilt_offset, 3),
      "RIGHT_HAND_NEARER_BLADE", round(order, 3), "AXIS", tuple(round(v, 3) for v in axis))
if (grip_error > 0.001 or connection_error > 0.0001 or sole_angle > 1 or max_bend > 30.2
        or helmet_clearance < 0.05 or torso_distance < 0.3 or left_hilt_offset < 0.25
        or outward["Left"] < 0.1 or order < 0.1 or axis.y > -0.99 or abs(axis.z) > 0.08 or edge.z < 0.5):
    raise RuntimeError("Left guard failed static geometry checks")
