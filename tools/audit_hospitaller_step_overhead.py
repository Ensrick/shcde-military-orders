"""Check the fixed grip, signed edge, stepping ankle, and overhead reach."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
PATH = os.environ.get("OVERHEAD_SCENE") or os.path.join(
    OUT, "hospitaller-step-overhead-v4.blend")
bpy.ops.wm.open_mainfile(filepath=os.path.join(
    OUT, "hospitaller-following-gaze-guard-trial.blend"))
source_rig = bpy.data.objects["Templar"]
bpy.context.scene.frame_set(12)
flat = {side: (source_rig.matrix_world @ source_rig.pose.bones[
    f"mixamorig:{side}Foot"].matrix).to_quaternion().copy()
    for side in ("Right", "Left")}
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
pivot = bpy.data.objects["Overhead sword and fixed grips"]
blade = bpy.data.objects["SwordBlade_low"]
grip = bpy.data.objects["SwordGrip_low"]
children = [bpy.data.objects[name] for name in (
    "SwordBlade_low", "SwordGuard_low", "SwordGrip_low", "SwordPommel_low",
    "Right sword grip target", "Left sword grip target")]
scene.frame_set(34)
initial_local = {obj.name: pivot.matrix_world.inverted() @ obj.matrix_world for obj in children}
initial_edge = (blade.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
edge_sign = 1 if initial_edge.z >= 0 else -1
foot_start = bpy.data.objects["Right planted foot target"].location.copy()
maximum_grip = 0
maximum_sole_angle = 0
maximum_rigid_error = 0
maximum_wrist = 0
maximum_elbow_step = 0
maximum_elbow_frame = None
minimum_outward = math.inf
minimum_outward_frame = None
minimum_helmet_clearance = math.inf
minimum_helmet_frame = None
previous_elbows = {}


def swing(bone):
    relative = bone.parent.matrix.inverted() @ bone.matrix
    rest = bone.parent.bone.matrix_local.inverted() @ bone.bone.matrix_local
    rotation = (rest.inverted() @ relative).to_quaternion()
    twist = Quaternion((rotation.w, 0, rotation.y, 0)).normalized()
    return math.degrees((rotation @ twist.inverted()).angle)


substeps = int(os.environ.get("OVERHEAD_SUBSTEPS", "1"))
end_frame = min(scene.frame_end, int(os.environ.get("OVERHEAD_AUDIT_END", "60")))
for sample in range(34 * substeps, end_frame * substeps + 1):
    frame = sample / substeps
    scene.frame_set(int(frame), subframe=frame % 1)
    for obj in children:
        local = pivot.matrix_world.inverted() @ obj.matrix_world
        error = max(abs(local[i][j] - initial_local[obj.name][i][j])
                    for i in range(4) for j in range(4))
        maximum_rigid_error = max(maximum_rigid_error, error)
    helmet = bpy.data.objects["Helmet"].evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = helmet.to_mesh()
    vertices = [helmet.matrix_world @ v.co for v in mesh.vertices]
    lo = Vector(tuple(min(v[i] for v in vertices) for i in range(3)))
    hi = Vector(tuple(max(v[i] for v in vertices) for i in range(3)))
    helmet.to_mesh_clear()
    for side in ("Right", "Left"):
        hand = rig.pose.bones[f"mixamorig:{side}Hand"]
        foot = rig.pose.bones[f"mixamorig:{side}Foot"]
        target = bpy.data.objects[f"{side} sword grip target"]
        maximum_grip = max(maximum_grip, ((rig.matrix_world @ hand.tail)
                           - target.matrix_world.translation).length)
        sole_angle = (rig.matrix_world @ foot.matrix).to_quaternion().rotation_difference(flat[side]).angle
        maximum_sole_angle = max(maximum_sole_angle, math.degrees(sole_angle))
        maximum_wrist = max(maximum_wrist, swing(hand))
        elbow = rig.matrix_world @ rig.pose.bones[f"mixamorig:{side}ForeArm"].head
        if side in previous_elbows:
            travel = (elbow - previous_elbows[side]).length * substeps
            if travel > maximum_elbow_step:
                maximum_elbow_step = travel
                maximum_elbow_frame = (frame, side)
        previous_elbows[side] = elbow.copy()
        for point in (rig.matrix_world @ hand.head, rig.matrix_world @ hand.tail):
            clearance = Vector(tuple(max(lo[i] - point[i], 0, point[i] - hi[i])
                                     for i in range(3))).length
            if clearance < minimum_helmet_clearance:
                minimum_helmet_clearance = clearance
                minimum_helmet_frame = (frame, side)
    right = rig.matrix_world @ rig.pose.bones["mixamorig:RightShoulder"].head
    left = rig.matrix_world @ rig.pose.bones["mixamorig:LeftShoulder"].head
    elbow = rig.matrix_world @ rig.pose.bones["mixamorig:RightArm"].tail
    outward = (elbow - right).dot((right - left).normalized())
    if outward < minimum_outward:
        minimum_outward = outward
        minimum_outward_frame = frame
    if os.environ.get("PREP_JOINT_DETAIL") == "1" and frame <= 50:
        print("PREP_JOINT", frame, "RIGHT_ELBOW", tuple(round(v, 3) for v in elbow),
              "OUTWARD", round(outward, 3))

scene.frame_set(35)
first_step = foot_start.y - bpy.data.objects["Right planted foot target"].location.y
scene.frame_set(46)
landed_height = bpy.data.objects["Right planted foot target"].location.z
scene.frame_set(50)
center = sum((grip.matrix_world @ v.co for v in grip.data.vertices), Vector()) / len(grip.data.vertices)
tip = max((blade.matrix_world @ v.co for v in blade.data.vertices), key=lambda p: (p - center).length)
axis = (tip - center).normalized()
signed_edge = (blade.matrix_world.to_3x3() @ Vector((edge_sign, 0, 0))).normalized()
forward_edge = signed_edge.dot(Vector((0, -1, 0)))
print("OVERHEAD_AUDIT", "MAX_GRIP_ERROR", round(maximum_grip, 5),
      "MAX_RIGID_TRANSFORM_ERROR", round(maximum_rigid_error, 5),
      "MAX_SOLE_ROTATION_DEG", round(maximum_sole_angle, 3),
      "MAX_WRIST_SWING_DEG", round(maximum_wrist, 1),
      "MAX_ELBOW_STEP", (round(maximum_elbow_step, 3), maximum_elbow_frame),
      "MIN_RIGHT_OUTWARD", (round(minimum_outward, 3), minimum_outward_frame),
      "MIN_HAND_HELMET_BOUNDS_CLEARANCE", (round(minimum_helmet_clearance, 3), minimum_helmet_frame),
      "FRAME35_STEP", round(first_step, 3), "FRAME46_FOOT_HEIGHT", round(landed_height, 3),
      "END_HILT", tuple(round(v, 3) for v in center),
      "END_BLADE_AXIS", tuple(round(v, 3) for v in axis),
      "SAME_EDGE_FORWARD_DOT", round(forward_edge, 3))
if (maximum_grip > 0.01 or maximum_rigid_error > 0.001
        or maximum_sole_angle > 1 or maximum_wrist > 90
        or maximum_elbow_step > 0.4 or minimum_outward < 0
        or minimum_helmet_clearance < 0.03 or first_step < 0.02
        or landed_height > 0.04 or axis.y < 0.5 or axis.z < 0.4
        or forward_edge < 0.5 or center.z < 4.2):
    raise RuntimeError("Step and overhead preparation failed its geometric checks")
