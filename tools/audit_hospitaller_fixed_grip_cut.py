"""Check signed cutting-edge travel and the join to the accepted overhead pose."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
PATH = os.environ.get("FIXED_CUT_SCENE") or os.path.join(
    OUT, "hospitaller-left-hip-cut-v14.blend")


def landmarks():
    rig = bpy.data.objects["Templar"]
    names = ("Overhead sword and fixed grips", "Right sword grip target",
             "Left sword grip target", "Right planted foot target",
             "Left planted foot target")
    matrices = {name: bpy.data.objects[name].matrix_world.copy() for name in names}
    matrices.update({bone.name: rig.matrix_world @ bone.matrix
                     for bone in rig.pose.bones})
    return matrices


def geometry():
    grip = bpy.data.objects["SwordGrip_low"]
    blade = bpy.data.objects["SwordBlade_low"]
    center = sum((grip.matrix_world @ v.co for v in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ v.co for v in blade.data.vertices),
              key=lambda point: (point - center).length)
    axis = (tip - center).normalized()
    edge = (blade.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
    return center, tip, axis, (edge - axis * edge.dot(axis)).normalized()


def joint_profile():
    rig = bpy.data.objects["Templar"]
    result = {side: {"wrist": [], "alignment": [], "outward": [], "knee": [], "elbow_step": [],
                     "late_abdomen_offset": [], "late_shoulder_offset": []}
              for side in ("Right", "Left")}
    previous = {}
    substeps = int(os.environ.get("CUT_PROFILE_SUBSTEPS", "4"))
    for sample in range(50 * substeps, 66 * substeps + 1):
        frame = sample / substeps
        bpy.context.scene.frame_set(int(frame), subframe=frame % 1)
        for side in result:
            hand = rig.pose.bones[f"mixamorig:{side}Hand"]
            relative = hand.parent.matrix.inverted() @ hand.matrix
            rest = hand.parent.bone.matrix_local.inverted() @ hand.bone.matrix_local
            rotation = (rest.inverted() @ relative).to_quaternion()
            twist = Quaternion((rotation.w, 0, rotation.y, 0)).normalized()
            result[side]["wrist"].append(math.degrees((rotation @ twist.inverted()).angle))
            forearm = hand.parent
            alignment = math.degrees((forearm.tail - forearm.head).angle(hand.tail - hand.head))
            result[side]["alignment"].append((frame, alignment))
            if frame.is_integer() and frame >= 54:
                print("CUT_HAND_FOREARM", frame, side, round(alignment, 1))
            upper = rig.pose.bones[f"mixamorig:{side}Arm"]
            other = rig.pose.bones[f"mixamorig:{'Left' if side == 'Right' else 'Right'}Arm"]
            shoulder, opposite = (rig.matrix_world @ bone.head for bone in (upper, other))
            elbow = rig.matrix_world @ upper.tail
            if side in previous:
                travel = (elbow - previous[side]).length
                result[side]["elbow_step"].append(travel)
                if travel > 0.5 / substeps:
                    print("CUT_ELBOW_JUMP", frame, side, round(travel, 3),
                          "ELBOW", tuple(round(v, 3) for v in elbow))
            previous[side] = elbow.copy()
            result[side]["outward"].append((elbow - shoulder).dot((shoulder - opposite).normalized()))
            if frame >= 60:
                abdomen = rig.matrix_world @ rig.pose.bones["mixamorig:Spine1"].head
                result[side]["late_abdomen_offset"].append(elbow.z - abdomen.z)
                result[side]["late_shoulder_offset"].append(elbow.z - shoulder.z)
            thigh = rig.pose.bones[f"mixamorig:{side}UpLeg"]
            shin = rig.pose.bones[f"mixamorig:{side}Leg"]
            result[side]["knee"].append(math.degrees((thigh.tail - thigh.head).angle(shin.tail - shin.head)))
    for side, values in result.items():
        active_alignment = [(frame, angle) for frame, angle in values["alignment"] if frame >= 54]
        peak_alignment = max(active_alignment, key=lambda item: item[1])
        print("CUT_JOINTS", side, "MAX_WRIST_SWING", round(max(values["wrist"]), 1),
              "MAX_HAND_FOREARM_AFTER54", round(peak_alignment[1], 1),
              "PEAK_ALIGNMENT_FRAME", peak_alignment[0],
              "END_HAND_FOREARM", round(values["alignment"][-1][1], 1),
              "MEAN_WRIST_SWING", round(sum(values["wrist"]) / len(values["wrist"]), 1),
              "MAX_ELBOW_OUTWARD", round(max(values["outward"]), 3),
              "MIN_ELBOW_OUTWARD", round(min(values["outward"]), 3),
              "MEAN_ELBOW_OUTWARD", round(sum(values["outward"]) / len(values["outward"]), 3),
              "MAX_SUBFRAME_ELBOW_STEP", round(max(values["elbow_step"]), 3),
              "LATE_ELBOW_ABOVE_ABDOMEN", round(max(values["late_abdomen_offset"]), 3),
              "LATE_ELBOW_ABOVE_SHOULDER", round(max(values["late_shoulder_offset"]), 3),
              "START_KNEE", round(values["knee"][0], 1),
              "END_KNEE", round(values["knee"][-1], 1))
    if max(max(values["elbow_step"]) for values in result.values()) > 0.5 / substeps:
        raise RuntimeError("Cut elbow continuity failed between integer keyframes")
    if os.environ.get("CHECK_LOW_ELBOWS", "0") == "1":
        if (max(max(values["late_abdomen_offset"]) for values in result.values()) > 0.25
                or max(max(values["late_shoulder_offset"]) for values in result.values()) > -0.10):
            raise RuntimeError("Follow-through elbows did not descend to abdomen height")
    if os.environ.get("CUT_ALIGNMENT_LIMIT"):
        start = float(os.environ.get("CUT_ALIGNMENT_START", "54"))
        maximum = max(angle for values in result.values()
                      for frame, angle in values["alignment"] if frame >= start)
        if maximum > float(os.environ["CUT_ALIGNMENT_LIMIT"]):
            raise RuntimeError(f"Visible hand-to-forearm bend exceeds the limit: {maximum:.1f} degrees")
    return max(max(values["wrist"]) for values in result.values())


bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-step-overhead-v4.blend"))
bpy.context.scene.frame_set(50)
accepted = landmarks()
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
scene.frame_set(50)
current = landmarks()
join_items = list(accepted.items())
if os.environ.get("CUT_ALLOW_ARM_REPOSE", "0") == "1":
    join_items = [(name, matrix) for name, matrix in join_items
                  if not any(name == f"mixamorig:{side}{part}" for side in ("Right", "Left")
                             for part in ("Arm", "ForeArm", "Hand"))]
    arm_delta = max(abs(matrix[i][j] - current[name][i][j]) for name, matrix in accepted.items()
                    for i in range(4) for j in range(4))
    print("CUT_PREP_ARM_REPOSE_MAX_MATRIX_DELTA", round(arm_delta, 5))
join_error = max(abs(matrix[i][j] - current[name][i][j])
                 for name, matrix in join_items
                 for i in range(4) for j in range(4))
scene.frame_set(34)
sign = 1 if geometry()[3].z >= 0 else -1
samples = {}
for frame in range(49, 69):
    scene.frame_set(frame)
    samples[frame] = geometry()
maximum_wrist = joint_profile()

minimum_edge_dot = 1
maximum_edge_angle = 0
for frame in range(51, 66):
    center, tip, axis, edge = samples[frame]
    # Remove motion along the blade: a thrust must not masquerade as an edge cut.
    velocity = (samples[frame + 1][1] - samples[frame - 1][1]) / 2
    transverse = velocity - axis * velocity.dot(axis)
    if transverse.length < 0.025:
        continue
    dot = max(-1, min(1, (edge * sign).dot(transverse.normalized())))
    minimum_edge_dot = min(minimum_edge_dot, dot)
    angle = math.degrees(math.acos(dot))
    maximum_edge_angle = max(maximum_edge_angle, angle)
    print("CUT_EDGE", frame, "SIGNED_DOT", round(dot, 3),
          "ERROR_DEG", round(angle, 1),
          "TRANSVERSE_SPEED", round(transverse.length, 3))

peak_frame = max(range(50, 67), key=lambda frame: samples[frame][1].z)
rise_after_peak = max(samples[frame + 1][1].z - samples[frame][1].z
                      for frame in range(peak_frame, 66))
end_center, end_tip, end_axis, _ = samples[66]
minimum_tip_height = min(samples[frame][1].z for frame in range(50, 67))
print("FIXED_CUT_AUDIT", "FRAME50_JOIN_ERROR", round(join_error, 6),
      "MIN_SIGNED_EDGE_DOT", round(minimum_edge_dot, 3),
      "MAX_EDGE_ERROR_DEG", round(maximum_edge_angle, 1),
      "TIP_PEAK_FRAME", peak_frame,
      "MAX_RISE_AFTER_PEAK", round(rise_after_peak, 4),
      "MIN_TIP_HEIGHT", round(minimum_tip_height, 3),
      "END_HILT", tuple(round(value, 3) for value in end_center),
      "END_AXIS", tuple(round(value, 3) for value in end_axis))
if (join_error > 0.001 or minimum_edge_dot < 0.75
        or peak_frame > 57 or rise_after_peak > 0.001
        or minimum_tip_height < 0.25 or end_center.x < 0.05
        or end_center.z > 2.8 or end_axis.z > float(os.environ.get("CUT_END_AXIS_Z", "-0.3"))):
    raise RuntimeError("Fixed-grip diagonal cut failed its geometric checks")
if maximum_wrist > float(os.environ.get("CUT_WRIST_LIMIT", "90")):
    raise RuntimeError("Cut wrist swing exceeded the requested screening limit")
