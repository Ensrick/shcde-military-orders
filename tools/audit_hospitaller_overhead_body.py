"""Compare overhead descent, fixed grip, joint flow, and ready recovery."""

import json
import math
import os

import bpy
import numpy as np
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = "hospitaller-overhead-combat-loop-v1"
PREFIX = os.environ.get("OVERHEAD_BODY_PREFIX", "hospitaller-overhead-body-led-v2")


def angle(a, b):
    qa, qb = (np.asarray(tuple(m.to_quaternion()), dtype=np.float64) for m in (a, b))
    dot = abs(float(qa @ qb / (np.linalg.norm(qa) * np.linalg.norm(qb))))
    return math.degrees(2 * math.acos(min(1, dot)))


def capture(prefix):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, prefix + ".blend"))
    rig = bpy.data.objects["Templar"]
    for name in ("Hospitaller back cape", "Hospitaller shoulder mantle"):
        if bpy.data.objects.get(name):
            bpy.data.objects[name].hide_viewport = True
    bpy.context.scene.frame_set(1)
    grip, blade = bpy.data.objects["SwordGrip_low"], bpy.data.objects["SwordBlade_low"]
    grip_mean = sum((v.co for v in grip.data.vertices), Vector()) / len(grip.data.vertices)
    initial_center = grip.matrix_world @ grip_mean
    tip_local = max(blade.data.vertices, key=lambda v: (blade.matrix_world @ v.co - initial_center).length).co.copy()
    blade_relative = grip.matrix_world.inverted() @ blade.matrix_world
    result = {}
    for tick in range(8, 1025):
        frame = tick / 8
        bpy.context.scene.frame_set(int(frame), subframe=frame % 1)
        relative = grip.matrix_world.inverted() @ blade.matrix_world
        if max(abs(relative[i][j] - blade_relative[i][j]) for i in range(4) for j in range(4)) > .001:
            raise RuntimeError("Sword parts no longer form a rigid assembly")
        center, tip = grip.matrix_world @ grip_mean, blade.matrix_world @ tip_local
        axis = (tip - center).normalized()
        bones = {b.name: (rig.matrix_world @ b.matrix).copy() for b in rig.pose.bones}
        wrists, contacts, elbows, sockets, lengths = {}, {}, {}, [], []
        for side in ("Right", "Left"):
            arm, fore, hand = [rig.pose.bones["mixamorig:" + side + p] for p in ("Arm", "ForeArm", "Hand")]
            wrists[side] = math.degrees((fore.tail - fore.head).angle(hand.tail - hand.head))
            offset = rig.matrix_world @ hand.tail - center
            contacts[side] = (offset.dot(axis), (offset - axis * offset.dot(axis)).length)
            elbows[side] = rig.matrix_world @ arm.tail
            sockets.extend(((arm.tail - fore.head).length, (fore.tail - hand.head).length))
            lengths.extend(((rig.matrix_world.to_3x3() @ (arm.tail - arm.head)).length,
                            (rig.matrix_world.to_3x3() @ (fore.tail - fore.head)).length))
        result[frame] = dict(bones=bones, center=center, tip=tip, axis=axis, wrists=wrists,
            contacts=contacts, elbows=elbows, socket=max(sockets), lengths=lengths,
            feet={s: rig.matrix_world @ rig.pose.bones["mixamorig:" + s + "Foot"].tail for s in ("Right", "Left")})
    return result


old, new = capture(SOURCE), capture(PREFIX)
summary = dict(unchanged_position=0, unchanged_rotation=0, unchanged_weapon=0,
               socket=0, length_drift=0, grip_error=0, held_position=0, held_rotation=0,
               cut_axis_lateral=0, minimum_tip_height=1000, foot_anchor_error=0)
for frame, pose in new.items():
    summary["socket"] = max(summary["socket"], pose["socket"])
    summary["length_drift"] = max(summary["length_drift"], max(abs(a - b) for a, b in zip(pose["lengths"], old[frame]["lengths"])))
    summary["foot_anchor_error"] = max(summary["foot_anchor_error"], max((pose["feet"][s] - old[frame]["feet"][s]).length for s in pose["feet"]))
    if frame <= 40 or frame >= 90:
        summary["unchanged_position"] = max(summary["unchanged_position"], max((m.translation - old[frame]["bones"][k].translation).length for k, m in pose["bones"].items()))
        summary["unchanged_rotation"] = max(summary["unchanged_rotation"], max(angle(m, old[frame]["bones"][k]) for k, m in pose["bones"].items()))
        summary["unchanged_weapon"] = max(summary["unchanged_weapon"], max((pose[k] - old[frame][k]).length for k in ("center", "tip")))
    if 40 < frame < 90:
        t = max(0, min(1, (frame - 64) / 26))
        weight = t ** 3 * (10 - 15 * t + 6 * t * t)
        for side in ("Right", "Left"):
            for j in (0, 1):
                expected = old[40]["contacts"][side][j] * (1 - weight) + old[90]["contacts"][side][j] * weight
                summary["grip_error"] = max(summary["grip_error"], abs(pose["contacts"][side][j] - expected))
    if 56 <= frame <= 64:
        summary["held_position"] = max(summary["held_position"], max((m.translation - new[56]["bones"][k].translation).length for k, m in pose["bones"].items()))
        summary["held_rotation"] = max(summary["held_rotation"], max(angle(m, new[56]["bones"][k]) for k, m in pose["bones"].items()))
    if 40 <= frame <= 56:
        summary["cut_axis_lateral"] = max(summary["cut_axis_lateral"], abs(pose["axis"].x))
        summary["minimum_tip_height"] = min(summary["minimum_tip_height"], pose["tip"].z)
summary["old_cut_wrist"] = {s: max(old[f]["wrists"][s] for f in old if 40 <= f <= 56) for s in ("Right", "Left")}
summary["new_cut_wrist"] = {s: max(new[f]["wrists"][s] for f in new if 40 <= f <= 90) for s in ("Right", "Left")}
summary["flow"] = {}
for side in ("Right", "Left"):
    steps = []
    for part in ("Arm", "ForeArm", "Hand"):
        bone = "mixamorig:" + side + part
        steps.extend((angle(new[f]["bones"][bone], new[f - .25]["bones"][bone]), f, part)
                     for f in new if 40 < f <= 90 and f * 4 == int(f * 4))
    accelerations = [((new[f + .25]["elbows"][side] - 2 * new[f]["elbows"][side] + new[f - .25]["elbows"][side]).length, f)
                     for f in new if 40 <= f <= 90 and f * 4 == int(f * 4)]
    summary["flow"][side] = dict(step=max(steps), acceleration=max(accelerations))
with open(os.path.join(OUT, PREFIX + "-audit.json"), "w", encoding="utf-8") as handle:
    json.dump(summary, handle, indent=2)
print("OVERHEAD_BODY_AUDIT", json.dumps(summary, indent=2))
if (summary["unchanged_position"] > .001 or summary["unchanged_rotation"] > .1 or summary["unchanged_weapon"] > .001
        or summary["socket"] > .001 or summary["length_drift"] > .001 or summary["grip_error"] > .001 or summary["foot_anchor_error"] > .001
        or summary["held_position"] > .001 or summary["held_rotation"] > .1
        or summary["cut_axis_lateral"] > .01 or summary["minimum_tip_height"] < 0
        or max(summary["new_cut_wrist"].values()) > 35.1
        or any(v["step"][0] > 12 or v["acceleration"][0] > .032 for v in summary["flow"].values())):
    raise RuntimeError("Body-led overhead failed independent preservation/grip/flow screening")
print("OVERHEAD_BODY PASS: continuity screen, not anatomical or all-collision certification")
