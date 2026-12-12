"""Check mirrored sword/root motion and preserve each hand's grip order."""

import json
import os

import bpy
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
PREFIX = os.environ["THRUST_PREFIX"]
REFLECT = Matrix.Diagonal((-1, 1, 1))


def capture():
    rig = bpy.data.objects["Templar"]
    grip = bpy.data.objects["SwordGrip_low"]
    blade = bpy.data.objects["SwordBlade_low"]
    center = sum((grip.matrix_world @ v.co for v in grip.data.vertices), Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ v.co for v in blade.data.vertices), key=lambda p: (p - center).length)
    axis = (tip - center).normalized()
    return dict(root=rig.location.copy(), center=center, tip=tip,
                axial={side: ((rig.matrix_world @ rig.pose.bones["mixamorig:" + side + "Hand"].tail)
                              - center).dot(axis) for side in ("Right", "Left")})


bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, PREFIX + ".blend"))
scene = bpy.context.scene
source = scene["thrust_guard_source"]
body_phase = scene.get("thrust_guard_mirror_body_phase", 1)
forward_arc = scene.get("thrust_guard_forward_arc", 0)
lower_power = scene.get("thrust_guard_mirror_lower_power", 0)
prep_forward = scene.get("thrust_guard_mirror_prep_forward", 0)
prep_body_lag = scene.get("thrust_guard_mirror_prep_body_lag", False)
if not scene.get("thrust_guard_full_mirror"):
    raise RuntimeError("This audit is only for reconstructed opposite-shoulder motion")
frames = tuple(range(20, 57)) + (96,)
samples = {}
for frame in (1,) + frames:
    scene.frame_set(frame)
    samples[frame] = capture()
summary = dict(mirrored_weapon_error=0, mirrored_root_error=0, hand_axial_drift=0,
               right_hand_nearer_guard=True, held_finish_error=0)
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, source + ".blend"))
heights = {}
for frame in (38, 56):
    bpy.context.scene.frame_set(frame)
    heights[frame] = capture()["center"].z
for frame in frames:
    current = min(frame, 56)
    bpy.context.scene.frame_set(current)
    expected, result = capture(), samples[frame]
    prep = max(0, min(1, (current - 12) / 20))
    prep = prep ** 3 * (10 - 15 * prep + 6 * prep * prep)
    shift = Vector((0, -prep_forward * prep, 0))
    if current > 38:
        t = (current - 38) / 18
        drive = t ** 3 * (10 - 15 * t + 6 * t * t)
        shift.y = shift.y * (1 - drive) - forward_arc * 16 * drive ** 2 * (1 - drive) ** 2
        if lower_power:
            shift.z = heights[38] + (heights[56] - heights[38]) * drive ** lower_power - expected["center"].z
        mapped = 38 + 18 * t ** body_phase
        bpy.context.scene.frame_set(int(mapped), subframe=mapped % 1)
        expected["root"] = capture()["root"]
    elif prep_body_lag:
        expected["root"] = samples[1]["root"].lerp(expected["root"], prep)
    summary["mirrored_weapon_error"] = max(summary["mirrored_weapon_error"],
        (result["center"] - (REFLECT @ expected["center"] + shift)).length,
        (result["tip"] - (REFLECT @ expected["tip"] + shift)).length)
    summary["mirrored_root_error"] = max(summary["mirrored_root_error"],
        (result["root"] - REFLECT @ expected["root"]).length)
    for side in ("Right", "Left"):
        summary["hand_axial_drift"] = max(summary["hand_axial_drift"],
            abs(result["axial"][side] - samples[1]["axial"][side]))
    summary["right_hand_nearer_guard"] &= result["axial"]["Right"] > result["axial"]["Left"]
summary["held_finish_error"] = max((samples[96][key] - samples[56][key]).length
                                     for key in ("center", "tip", "root"))
with open(os.path.join(OUT, PREFIX + "-mirror-audit.json"), "w", encoding="utf-8") as handle:
    json.dump(summary, handle, indent=2)
print("MIRRORED_THRUST_AUDIT", json.dumps(summary, indent=2))
if (any(summary[key] > .001 for key in ("mirrored_weapon_error", "mirrored_root_error",
                                      "hand_axial_drift", "held_finish_error"))
        or not summary["right_hand_nearer_guard"]):
    raise RuntimeError("Opposite-shoulder motion lost its reference or grip order")
print("MIRRORED_THRUST_AUDIT PASS (trajectory and grip order, not anatomical certification)")
