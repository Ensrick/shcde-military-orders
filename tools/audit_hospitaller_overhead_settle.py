"""Compare the tucked overhead against v2, including the entire ready return."""

import json
import os
import runpy

from mathutils import Vector

PREFIX = os.environ.get("OVERHEAD_SETTLE_PREFIX", "hospitaller-overhead-body-led-v12")
REFERENCE = os.environ.get("OVERHEAD_SETTLE_REFERENCE", "hospitaller-overhead-body-led-v3")
# Validate the reviewed baseline before reusing its evaluated-rig capture helper.
os.environ["OVERHEAD_BODY_PREFIX"] = "hospitaller-overhead-body-led-v2"
baseline = runpy.run_path(os.path.join(os.path.dirname(__file__), "audit_hospitaller_overhead_body.py"))
old, capture, angle = baseline["new"], baseline["capture"], baseline["angle"]
if REFERENCE != "hospitaller-overhead-body-led-v2":
    old = capture(REFERENCE)
new = capture(PREFIX)
summary = dict(preparation_position=0, preparation_rotation=0, blade_path=0,
               body_position=0, body_rotation=0, foot_anchor=0, socket=0,
               length_drift=0, grip_error=0, cut_hold_position=0, cut_hold_rotation=0,
               final_ready_position=0, final_ready_rotation=0, final_ready_weapon=0,
               preserved_tail_position=0, preserved_tail_rotation=0)
body_parts = ("Hips", "Spine", "Spine1", "Spine2", "Neck", "Head", "RightShoulder", "LeftShoulder")
for frame, pose in new.items():
    reference = old[frame]
    summary["socket"] = max(summary["socket"], pose["socket"])
    summary["length_drift"] = max(summary["length_drift"], max(abs(a - b) for a, b in zip(pose["lengths"], reference["lengths"])))
    summary["foot_anchor"] = max(summary["foot_anchor"], max((pose["feet"][s] - reference["feet"][s]).length for s in pose["feet"]))
    for part in body_parts:
        bone = "mixamorig:" + part
        summary["body_position"] = max(summary["body_position"], (pose["bones"][bone].translation - reference["bones"][bone].translation).length)
        summary["body_rotation"] = max(summary["body_rotation"], angle(pose["bones"][bone], reference["bones"][bone]))
    if frame <= 40:
        summary["preparation_position"] = max(summary["preparation_position"], max((m.translation - reference["bones"][k].translation).length for k, m in pose["bones"].items()))
        summary["preparation_rotation"] = max(summary["preparation_rotation"], max(angle(m, reference["bones"][k]) for k, m in pose["bones"].items()))
    if frame <= 64:
        summary["blade_path"] = max(summary["blade_path"], max((pose[k] - reference[k]).length for k in ("center", "tip")))
    if 40 < frame < 90:
        t = max(0, min(1, (frame - 64) / 26))
        weight = t ** 3 * (10 - 15 * t + 6 * t * t)
        for side in ("Right", "Left"):
            for j in (0, 1):
                expected = old[40]["contacts"][side][j] * (1 - weight) + old[12]["contacts"][side][j] * weight
                summary["grip_error"] = max(summary["grip_error"], abs(pose["contacts"][side][j] - expected))
    if 56 <= frame <= 64:
        summary["cut_hold_position"] = max(summary["cut_hold_position"], max((m.translation - new[56]["bones"][k].translation).length for k, m in pose["bones"].items()))
        summary["cut_hold_rotation"] = max(summary["cut_hold_rotation"], max(angle(m, new[56]["bones"][k]) for k, m in pose["bones"].items()))
    if frame >= 90:
        summary["final_ready_position"] = max(summary["final_ready_position"], max((m.translation - old[12]["bones"][k].translation).length for k, m in pose["bones"].items()))
        summary["final_ready_rotation"] = max(summary["final_ready_rotation"], max(angle(m, old[12]["bones"][k]) for k, m in pose["bones"].items()))
        summary["final_ready_weapon"] = max(summary["final_ready_weapon"], max((pose[k] - old[12][k]).length for k in ("center", "tip")))
    if frame >= 80:
        summary["preserved_tail_position"] = max(summary["preserved_tail_position"], max((m.translation - reference["bones"][k].translation).length for k, m in pose["bones"].items()))
        summary["preserved_tail_rotation"] = max(summary["preserved_tail_rotation"], max(angle(m, reference["bones"][k]) for k, m in pose["bones"].items()))

summary["wrist"] = {s: max(new[f]["wrists"][s] for f in new if 40 <= f <= 90) for s in ("Right", "Left")}
summary["flow"], summary["elbow_width"] = {}, {}
for side in ("Right", "Left"):
    steps = []
    for part in ("Arm", "ForeArm", "Hand"):
        bone = "mixamorig:" + side + part
        steps.extend((angle(new[f]["bones"][bone], new[f - .25]["bones"][bone]), f, part)
                     for f in new if 40 < f <= 128 and f * 4 == int(f * 4))
    acceleration = [((new[f + .25]["elbows"][side] - 2 * new[f]["elbows"][side] + new[f - .25]["elbows"][side]).length, f)
                    for f in new if 40 <= f < 128 and f * 4 == int(f * 4)]
    late_steps = [n for n in steps if n[1] >= 90]
    summary["flow"][side] = dict(step=max(steps), acceleration=max(acceleration), late_step=max(late_steps))
    def widths(poses):
        values = []
        for frame in range(48, 57):
            pose = poses[frame]
            chest = pose["bones"]["mixamorig:Spine2"].to_quaternion()
            shoulder = pose["bones"]["mixamorig:" + side + "Arm"].translation
            values.append(abs((chest.inverted() @ (pose["elbows"][side] - shoulder)).x))
        return dict(mean=sum(values) / len(values), peak=max(values))
    summary["elbow_width"][side] = dict(previous=widths(old), revised=widths(new))
with open(os.path.join(baseline["OUT"], PREFIX + "-settle-audit.json"), "w", encoding="utf-8") as handle:
    json.dump(summary, handle, indent=2)
print("OVERHEAD_SETTLE_AUDIT", json.dumps(summary, indent=2))
positions = ("preparation_position", "blade_path", "body_position", "foot_anchor", "socket", "length_drift", "grip_error", "cut_hold_position", "final_ready_position", "final_ready_weapon", "preserved_tail_position")
rotations = ("preparation_rotation", "body_rotation", "cut_hold_rotation", "final_ready_rotation", "preserved_tail_rotation")
if (any(summary[k] > .001 for k in positions) or any(summary[k] > .1 for k in rotations)
        or max(summary["wrist"].values()) > 35.1
        or any(v["step"][0] > 12 or v["acceleration"][0] > .032 or v["late_step"][0] > .1 for v in summary["flow"].values())
        or any(v["revised"]["mean"] > .8 * v["previous"]["mean"] for v in summary["elbow_width"].values())):
    raise RuntimeError("Tucked overhead failed preservation, grip, settling, or narrower-elbow screening")
print("OVERHEAD_SETTLE PASS: evaluated rig continuity, not all-collision certification")
