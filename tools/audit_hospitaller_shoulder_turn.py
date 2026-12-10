"""Check shoulder timing and the resulting elbow changes against the previous cut."""

import math
import os

import bpy


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
BASELINE = os.environ.get("SHOULDER_BASELINE") or os.path.join(
    OUT, "hospitaller-left-elbow-down-v3.blend")
TRIAL = os.environ.get("SHOULDER_SCENE") or os.path.join(
    OUT, "hospitaller-shoulder-led-cut-v2.blend")


def landmarks():
    rig = bpy.data.objects["Templar"]
    shoulders = {side: rig.matrix_world @ rig.pose.bones[f"mixamorig:{side}Arm"].head
                 for side in ("Right", "Left")}
    line = shoulders["Left"] - shoulders["Right"]
    result = {"shoulder_heading": math.atan2(line.y, line.x), "elbows": {}}
    for side in shoulders:
        elbow = rig.matrix_world @ rig.pose.bones[f"mixamorig:{side}Arm"].tail
        outward = (shoulders[side] - shoulders["Left" if side == "Right" else "Right"]).normalized()
        result["elbows"][side] = (elbow.z, (elbow - shoulders[side]).dot(outward))
    result["fixed"] = {name: bpy.data.objects[name].matrix_world.copy() for name in (
        "Overhead sword and fixed grips", "Right sword grip target", "Left sword grip target",
        "Right planted foot target", "Left planted foot target")}
    result["fixed"]["Hips"] = rig.matrix_world @ rig.pose.bones["mixamorig:Hips"].matrix
    return result


baseline = {}
bpy.ops.wm.open_mainfile(filepath=BASELINE)
for sample in range(50 * 8, 66 * 8 + 1):
    frame = sample / 8
    bpy.context.scene.frame_set(int(frame), subframe=frame % 1)
    baseline[frame] = landmarks()
bpy.ops.wm.open_mainfile(filepath=TRIAL)
fixed_error = 0
middle_deltas = []
for frame, reference in baseline.items():
    bpy.context.scene.frame_set(int(frame), subframe=frame % 1)
    current = landmarks()
    fixed_error = max(fixed_error, max(abs(current["fixed"][name][row][column] - matrix[row][column])
                                     for name, matrix in reference["fixed"].items()
                                     for row in range(4) for column in range(4)))
    if 54 <= frame <= 60:
        middle_deltas.append((current["elbows"]["Right"][0] - reference["elbows"]["Right"][0],
                              current["elbows"]["Left"][1] - reference["elbows"]["Left"][1]))
    if frame in (50, 54, 56, 58, 60, 62, 66):
        delta = current["shoulder_heading"] - reference["shoulder_heading"]
        delta = math.atan2(math.sin(delta), math.cos(delta))
        print("SHOULDER_TURN", frame, "EXTRA_WORLD_HEADING_DEG", round(math.degrees(delta), 2),
              "ELBOW_HEIGHT_AND_OUTWARD_DELTA", {
                  side: tuple(round(a - b, 4) for a, b in zip(
                      current["elbows"][side], reference["elbows"][side])) for side in ("Right", "Left")})
print("SHOULDER_FIXED_WEAPON_HIPS_FEET_ERROR", round(fixed_error, 7))
if fixed_error > 0.0001:
    raise RuntimeError("Shoulder adjustment changed the weapon, hips, or planted feet")
if os.environ.get("SHOULDER_CHECK_ELBOWS", "0") == "1":
    right_height, left_outward = (max(delta[index] for delta in middle_deltas) for index in (0, 1))
    print("SHOULDER_MIDCUT_ELBOWS", "MIN_RIGHT_LOWER", round(-right_height, 4),
          "MIN_LEFT_INWARD", round(-left_outward, 4))
    if right_height > -0.02 or left_outward > -0.02:
        raise RuntimeError("Right elbow did not stay lower or left elbow did not move inward through the middle cut")
