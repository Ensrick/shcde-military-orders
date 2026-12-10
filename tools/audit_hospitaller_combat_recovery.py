"""Independently compare loop bakes, contacts, and recovery continuity."""

import json
import math
import os

import bpy
import numpy as np
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")


def angle(a, b):
    qa, qb = (np.asarray(tuple(m.to_quaternion()), dtype=np.float64) for m in (a, b))
    dot = abs(float(qa @ qb / (np.linalg.norm(qa) * np.linalg.norm(qb))))
    return math.degrees(2 * math.acos(min(1, dot)))


def capture():
    rig = bpy.data.objects["Templar"]
    grip = bpy.data.objects["SwordGrip_low"]
    blade = bpy.data.objects["SwordBlade_low"]
    center = sum((grip.matrix_world @ v.co for v in grip.data.vertices), Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ v.co for v in blade.data.vertices), key=lambda p: (p - center).length)
    axis = (tip - center).normalized()
    bones = {b.name: (rig.matrix_world @ b.matrix).copy() for b in rig.pose.bones}
    contacts, elbows, sockets, bends = {}, {}, [], []
    for side in ("Right", "Left"):
        arm, fore, hand = [rig.pose.bones["mixamorig:" + side + p] for p in ("Arm", "ForeArm", "Hand")]
        palm = rig.matrix_world @ hand.tail
        offset = palm - center
        contacts[side] = (offset.dot(axis), (offset - axis * offset.dot(axis)).length)
        elbows[side] = rig.matrix_world @ arm.tail
        sockets.extend(((arm.tail - fore.head).length, (fore.tail - hand.head).length))
        bends.append(math.degrees((fore.tail - fore.head).angle(hand.tail - hand.head)))
    return dict(root=rig.matrix_world.copy(), bones=bones, center=center, tip=tip,
                contacts=contacts, elbows=elbows, socket=max(sockets), wrist=max(bends),
                parts={"Sword" + p + "_low": bpy.data.objects["Sword" + p + "_low"].matrix_world.copy()
                       for p in ("Blade", "Guard", "Grip", "Pommel")})


def load(prefix, start, end):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, prefix + ".blend"))
    if "combat-loop" in prefix:
        for name in ("Templar", "Combat recovery rigid sword"):
            groups = {}
            for layer in bpy.data.objects[name].animation_data.action.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        for curve in bag.fcurves:
                            if curve.data_path.endswith("rotation_quaternion"):
                                groups.setdefault(curve.data_path, {})[curve.array_index] = curve
            for path, curves in groups.items():
                for i in range(1, len(curves[0].keyframe_points)):
                    if sum(curves[k].keyframe_points[i].co.y * curves[k].keyframe_points[i - 1].co.y
                           for k in range(4)) < 0:
                        raise RuntimeError(f"Quaternion sign jump in {prefix}: {name} {path} sample {i}")
    rows = {}
    for tick in range(start * 4, end * 4 + 1):
        frame = tick / 4
        bpy.context.scene.frame_set(int(frame), subframe=frame % 1)
        rows[frame] = capture()
    return rows


def compare(a, b):
    pairs = [(a["root"], b["root"])] + [(a["bones"][k], v) for k, v in b["bones"].items()]
    pairs += [(a["parts"][k], v) for k, v in b["parts"].items()]
    return dict(position=max((x.translation - y.translation).length for x, y in pairs),
                rotation=max(angle(x, y) for x, y in pairs),
                weapon=max((a[k] - b[k]).length for k in ("center", "tip")))


ready = load("hospitaller-following-gaze-guard-trial", 12, 12)[12]
with open(os.path.join(OUT, "combat-recovery-manifest.json"), encoding="utf-8") as handle:
    manifest = json.load(handle)
results = {}
for clip in manifest:
    current = load(clip["output"], 1, 128)
    original = load(clip["source"], clip["preserved_from"], clip["preserved_through"])
    prefix = {k: 0 for k in ("position", "rotation", "weapon")}
    for frame, old in original.items():
        for key, value in compare(current[frame], old).items():
            prefix[key] = max(prefix[key], value)
    closure = {k: 0 for k in prefix}
    for frame, pose in current.items():
        if frame >= clip["recovery_end"] or frame == 1:
            for key, value in compare(pose, ready).items():
                closure[key] = max(closure[key], value)
    start = clip["preserved_through"]
    intervals = [(start, clip["recovery_end"])]
    recovery = {f: p for f, p in current.items() if any(a <= f <= b for a, b in intervals)}
    flow = []
    for side in ("Right", "Left"):
        for part in ("Arm", "ForeArm", "Hand", "UpLeg", "Leg", "Foot"):
            name = "mixamorig:" + side + part
            steps = [(angle(current[f - .25]["bones"][name], p["bones"][name]), f)
                     for f, p in recovery.items() if any(a < f <= b for a, b in intervals)]
            if steps:
                value, frame = max(steps)
                flow.append(dict(bone=name, degrees=value, frame=frame))
    acceleration = []
    for side in ("Right", "Left"):
        rows = sorted(recovery)
        for i in range(1, len(rows) - 1):
            before, frame, after = rows[i - 1:i + 2]
            if after - before > .501:
                continue
            value = (current[after]["elbows"][side] - 2 * current[frame]["elbows"][side] + current[before]["elbows"][side]).length
            acceleration.append((value, frame, side))
    contact_error = max((abs(p["contacts"][s][j] - ready["contacts"][s][j])
                         for p in recovery.values() for s in ("Right", "Left") for j in (0, 1)), default=0)
    result = dict(preserved=prefix, ready_closure=closure, screened_new_intervals=intervals, recovery_joint_steps=flow,
                  recovery_elbow_acceleration=max(acceleration, default=(0, 0, "")),
                  recovery_contact_error=contact_error,
                  recovery_max_wrist=max(p["wrist"] for p in recovery.values()),
                  socket=max(p["socket"] for p in current.values()))
    if clip["label"] == "diagonal-right":
        prep = {k: 0 for k in prefix}
        for frame, old in load("hospitaller-following-gaze-guard-trial", 1, 34).items():
            a, b = dict(current[frame]), dict(old)
            for pose in (a, b):
                pose["bones"] = {k: v for k, v in pose["bones"].items()
                                 if not any(p in k for p in ("Leg", "Foot", "Toe"))}
            for key, value in compare(a, b).items():
                prep[key] = max(prep[key], value)
        result["restored_preparation_upper_body_weapon"] = prep
    results[clip["label"]] = result
    print("RECOVERY_AUDIT", clip["label"], json.dumps(result))
with open(os.path.join(OUT, "combat-recovery-audit.json"), "w", encoding="utf-8") as handle:
    json.dump(results, handle, indent=2)
if any(r["preserved"]["position"] > .001 or r["preserved"]["rotation"] > .1 or r["preserved"]["weapon"] > .001
       or r["ready_closure"]["position"] > .001 or r["ready_closure"]["rotation"] > .1
       or r["ready_closure"]["weapon"] > .001 for r in results.values()):
    raise RuntimeError("A loop changed the preserved attack or failed its common ready pose")
if any(r["recovery_contact_error"] > .001 or r["socket"] > .001
       or r["recovery_elbow_acceleration"][0] > .032
       or any(s["degrees"] > (10 if s["bone"].endswith("Hand") else 12)
              for s in r["recovery_joint_steps"]) for r in results.values()):
    raise RuntimeError("A new transition failed contact or continuity screening")
if any(r.get("restored_preparation_upper_body_weapon", {}).get("position", 0) > .001
       or r.get("restored_preparation_upper_body_weapon", {}).get("rotation", 0) > .1
       or r.get("restored_preparation_upper_body_weapon", {}).get("weapon", 0) > .001 for r in results.values()):
    raise RuntimeError("Restoring the right preparation changed its reviewed upper-body motion")
print("COMBAT_RECOVERY PASS: preserved attacks, common ready pose, new-transition contacts/continuity")
