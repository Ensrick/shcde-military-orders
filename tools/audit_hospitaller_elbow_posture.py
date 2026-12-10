"""Compare visible elbow height/width across cut and late follow-through."""

import json
import os

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
PREFIX = os.environ.get("LEFT_ATTACK_PREFIX", "hospitaller-left-tucked-swing-v10")
results = {}
for prefix in ("hospitaller-left-pommel-grip-v9", PREFIX):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, prefix + ".blend"))
    scene, rig = bpy.context.scene, bpy.data.objects["Templar"]
    rows = []
    for sample in range(54 * 4, 74 * 4 + 1):
        frame = sample / 4
        scene.frame_set(int(frame), subframe=frame % 1)
        shoulders = {side: rig.matrix_world @ rig.pose.bones["mixamorig:" + side + "Arm"].head
                     for side in ("Left", "Right")}
        for side in shoulders:
            other = "Right" if side == "Left" else "Left"
            outward = (shoulders[side] - shoulders[other]).normalized()
            elbow = rig.matrix_world @ rig.pose.bones["mixamorig:" + side + "Arm"].tail
            rows.append(dict(frame=frame, side=side, height=elbow.z - shoulders[side].z,
                             width=(elbow - shoulders[side]).dot(outward)))
    summary = {}
    for side in shoulders:
        for label, start, end in (("cut", 58, 65), ("finish", 68, 74)):
            selected = [row for row in rows if row["side"] == side and start <= row["frame"] <= end]
            summary[side + "_" + label] = dict(mean_height=sum(r["height"] for r in selected) / len(selected),
                                                mean_width=sum(r["width"] for r in selected) / len(selected),
                                                max_height=max(r["height"] for r in selected))
    results[prefix] = dict(summary=summary, samples=rows)
print("ELBOW_POSTURE", json.dumps({name: data["summary"] for name, data in results.items()}, indent=2))
with open(os.path.join(OUT, PREFIX + "-posture.json"), "w") as handle:
    json.dump(results, handle, indent=2)
