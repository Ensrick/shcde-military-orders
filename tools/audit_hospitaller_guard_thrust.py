"""Verify a raised-guard thrust retains its source preparation and target finish."""

import json
import math
import os

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
PREFIX = os.environ["THRUST_PREFIX"]


def capture():
    rig = bpy.data.objects["Templar"]
    grip, blade = bpy.data.objects["SwordGrip_low"], bpy.data.objects["SwordBlade_low"]
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices), Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices), key=lambda p: (p - center).length)
    return dict(root=rig.location.copy(), center=center, tip=tip,
                weapon=blade.matrix_world.copy(),
                bones={bone.name: (rig.matrix_world @ bone.matrix).copy() for bone in rig.pose.bones})


def angle(before, after):
    value = before.to_quaternion().rotation_difference(after.to_quaternion()).angle
    return math.degrees(min(value, 2 * math.pi - value))


bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, PREFIX + ".blend"))
scene = bpy.context.scene
source, source_frame = scene["thrust_guard_source"], scene["thrust_guard_frame"]
finish_shift = Vector(scene["thrust_guard_finish_shift"])
root_shift = Vector(scene["thrust_guard_finish_root_shift"])
body_share = scene["thrust_guard_finish_body_share"]
roll_share = scene.get("thrust_guard_finish_roll_share", 0)
has_return = scene["thrust_guard_return"]
samples = {}
for frame in (1, 12, 24, 34, 38, 56, 96):
    scene.frame_set(frame)
    samples[frame] = capture()
summary = dict(preparation_position_error=0, preparation_rotation_error=0,
               preparation_weapon_error=0, preparation_weapon_rotation_error=0,
               finish_weapon_error=0, finish_weapon_rotation_error=0,
               finish_body_rotation_error=0, finish_root_error=0)
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, source + ".blend"))
for frame, result in samples.items():
    if frame > 38:
        continue
    mapped = 1 + (frame - 1) * (source_frame - 1) / 37
    bpy.context.scene.frame_set(int(mapped), subframe=mapped % 1)
    expected = capture()
    if frame == 38:
        preparation = expected
    summary["preparation_weapon_error"] = max(summary["preparation_weapon_error"],
                                                (result["center"] - expected["center"]).length,
                                                (result["tip"] - expected["tip"]).length)
    summary["preparation_weapon_rotation_error"] = max(summary["preparation_weapon_rotation_error"],
                                                        angle(result["weapon"], expected["weapon"]))
    for name, matrix in result["bones"].items():
        summary["preparation_position_error"] = max(summary["preparation_position_error"],
                                                      (matrix.translation - expected["bones"][name].translation).length)
        summary["preparation_rotation_error"] = max(summary["preparation_rotation_error"], angle(matrix, expected["bones"][name]))
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-thrust-v4.blend"))
bpy.context.scene.frame_set(56)
expected, result = capture(), samples[56]
start_axis = (preparation["tip"] - preparation["center"]).normalized()
finish_axis = (expected["tip"] - expected["center"]).normalized()
finish_weapon = (start_axis.rotation_difference(finish_axis) @ preparation["weapon"].to_quaternion()).slerp(
    expected["weapon"].to_quaternion(), roll_share)
summary["finish_weapon_rotation_error"] = angle(result["weapon"], finish_weapon.to_matrix().to_4x4())
expected["center"] += finish_shift
expected["tip"] += finish_shift
expected["root"] += root_shift
summary["finish_weapon_error"] = max((result["center"] - expected["center"]).length,
                                       (result["tip"] - expected["tip"]).length)
summary["finish_root_error"] = (result["root"] - expected["root"]).length
for name in ("Hips", "Spine", "Spine1", "Spine2", "Neck", "Head", "RightShoulder", "LeftShoulder"):
    name = "mixamorig:" + name
    target_q = expected["bones"][name].to_quaternion().slerp(preparation["bones"][name].to_quaternion(), body_share)
    summary["finish_body_rotation_error"] = max(summary["finish_body_rotation_error"],
                                                  angle(result["bones"][name], target_q.to_matrix().to_4x4()))
if not has_return:
    summary["held_finish_weapon_error"] = max((samples[96]["center"] - samples[56]["center"]).length,
                                                (samples[96]["tip"] - samples[56]["tip"]).length)
    if summary["held_finish_weapon_error"] > .001:
        raise RuntimeError("Forward-only preview drifted during its finish hold")
with open(os.path.join(OUT, PREFIX + "-guard-audit.json"), "w", encoding="utf-8") as handle:
    json.dump(summary, handle, indent=2)
print("GUARD_THRUST_AUDIT", json.dumps(summary, indent=2))
if (summary["preparation_position_error"] > .001 or summary["preparation_rotation_error"] > .2
        or summary["preparation_weapon_error"] > .001 or summary["finish_weapon_error"] > .001
        or summary["preparation_weapon_rotation_error"] > .2 or summary["finish_weapon_rotation_error"] > .2
        or summary["finish_root_error"] > .001 or summary["finish_body_rotation_error"] > .2):
    raise RuntimeError("Raised-guard preparation or thrust finish differs from its reference")
print("GUARD_THRUST_AUDIT PASS (reference matching, not anatomical certification)")
