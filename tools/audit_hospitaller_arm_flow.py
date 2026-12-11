"""Inspect elbow acceleration and hinge-plane roll, not just socket continuity."""

import json
import math
import os

import bpy
from mathutils import Quaternion, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
PREFIX = os.environ.get("LEFT_ATTACK_PREFIX", "hospitaller-left-palm-attack-v7")
SIDE = os.environ.get("ARM_FLOW_SIDE", "Right")
if SIDE not in ("Right", "Left"):
    raise ValueError("ARM_FLOW_SIDE must be Right or Left")
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, PREFIX + ".blend"))
rig = bpy.data.objects["Templar"]
scene = bpy.context.scene
rows = []
for sample in range(4, 96 * 4 + 1):
    frame = sample / 4
    scene.frame_set(int(frame), subframe=frame % 1)
    arm, fore, hand = (rig.pose.bones["mixamorig:" + SIDE + part]
                       for part in ("Arm", "ForeArm", "Hand"))
    shoulder, elbow, wrist = (rig.matrix_world @ p for p in (arm.head, arm.tail, hand.head))
    upper, lower = (elbow - shoulder).normalized(), (wrist - elbow).normalized()
    plane = upper.cross(lower).normalized()
    q = (rig.matrix_world @ arm.matrix).to_quaternion()
    plane_local = q.inverted() @ plane
    rows.append({"frame": frame, "elbow": tuple(elbow),
                 "plane_local": tuple(plane_local),
                 "upper_q": tuple(q),
                 "fore_q": tuple((rig.matrix_world @ fore.matrix).to_quaternion()),
                 "bend": math.degrees(upper.angle(lower))})

summary = {}
for part in ("upper_q", "fore_q"):
    steps = []
    for old, new in zip(rows, rows[1:]):
        angle = Quaternion(old[part]).rotation_difference(Quaternion(new[part])).angle
        steps.append((math.degrees(min(angle, 2 * math.pi - angle)), new["frame"]))
    summary[part + "_max_step"] = max(steps)
accelerations, plane_steps, cut_accelerations = [], [], []
for a, b, c in zip(rows, rows[1:], rows[2:]):
    acceleration = Vector(c["elbow"]) - 2 * Vector(b["elbow"]) + Vector(a["elbow"])
    plane_step = math.degrees(Vector(b["plane_local"]).angle(Vector(c["plane_local"])))
    if 38 <= b["frame"] <= 74:
        accelerations.append((acceleration.length, b["frame"]))
        plane_steps.append((plane_step, c["frame"]))
    if 54 <= b["frame"] <= 70:
        cut_accelerations.append((acceleration.length, b["frame"]))
summary["swing_max_elbow_acceleration"] = max(accelerations)
summary["swing_max_local_hinge_step"] = max(plane_steps)
summary["cut_max_elbow_acceleration"] = max(cut_accelerations)
summary["swing_acceleration_peaks"] = sorted(accelerations, reverse=True)[:12]
summary["swing_hinge_peaks"] = sorted(plane_steps, reverse=True)[:12]
print("ARM_FLOW", json.dumps(summary, indent=2))
suffix = "-arm-flow.json" if SIDE == "Right" else "-left-arm-flow.json"
with open(os.path.join(OUT, PREFIX + suffix), "w", encoding="utf-8") as handle:
    json.dump({"summary": summary, "samples": rows}, handle, indent=2)
if os.environ.get("ARM_FLOW_ENFORCE") == "1":
    if (summary["swing_max_local_hinge_step"][0] > 0.1
            or summary["upper_q_max_step"][0] > 12
            or summary["cut_max_elbow_acceleration"][0] > 0.008
            or summary["swing_max_elbow_acceleration"][0] > 0.032):
        raise RuntimeError(f"{SIDE} arm failed hinge or acceleration regression screening")
    print(f"ARM_FLOW PASS {SIDE} (rig continuity screen, not anatomical certification)")
