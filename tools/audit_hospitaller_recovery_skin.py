"""Report evaluated forearm/torso and helmet hull bounds on new transitions."""

import json
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hospitaller_torso_proxy import TorsoProxy
from hospitaller_helmet_proxy import HelmetProxy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
with open(os.path.join(OUT, "combat-recovery-manifest.json"), encoding="utf-8") as handle:
    manifest = json.load(handle)
if os.environ.get("SKIN_PREFIX"):
    manifest = [dict(label=os.environ["SKIN_PREFIX"], output=os.environ["SKIN_PREFIX"],
                     preserved_through=int(os.environ.get("SKIN_START", "40")),
                     recovery_end=int(os.environ.get("SKIN_END", "90")))]
results = {}
for clip in manifest:
    if clip["label"] == "diagonal-left":
        continue
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, clip["output"] + ".blend"))
    body = bpy.data.objects["Body"]
    torso, helmet = TorsoProxy(body), HelmetProxy(bpy.data.objects["Helmet"])
    indices = {}
    for side in ("Left", "Right"):
        group = body.vertex_groups[f"mixamorig:{side}ForeArm"].index
        indices[side] = [v.index for v in body.data.vertices if any(g.group == group and g.weight > .65 for g in v.groups)]
    intervals = [(clip["preserved_through"], clip["recovery_end"])]
    summary = {side: {surface: dict(minimum=1000, frame=0, inside_samples=0) for surface in ("torso", "helmet")}
               for side in indices}
    for start, end in intervals:
        for tick in range(start * 4, end * 4 + 1):
            frame = tick / 4
            bpy.context.scene.frame_set(int(frame), subframe=frame % 1)
            torso.update()
            helmet.update()
            evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh = evaluated.to_mesh()
            for surface, hull in (("torso", torso), ("helmet", helmet)):
                normals = np.asarray([tuple(n) for p, n in hull.planes])
                offsets = np.asarray([p.dot(n) for p, n in hull.planes])
                for side, vertices in indices.items():
                    points = np.asarray([tuple(evaluated.matrix_world @ mesh.vertices[i].co) for i in vertices])
                    distances = np.max(points @ normals.T - offsets[None, :], axis=1)
                    result = summary[side][surface]
                    minimum = float(np.min(distances))
                    if minimum < result["minimum"]:
                        result.update(minimum=minimum, frame=frame)
                    result["inside_samples"] += int(np.sum(distances < -.001))
            evaluated.to_mesh_clear()
    results[clip["label"]] = summary
    print("RECOVERY_SKIN", clip["label"], json.dumps(summary))
target = os.environ["SKIN_PREFIX"] + "-skin-audit.json" if os.environ.get("SKIN_PREFIX") else "combat-recovery-skin-audit.json"
with open(os.path.join(OUT, target), "w", encoding="utf-8") as handle:
    json.dump(results, handle, indent=2)
print("These convex-hull screens do not certify every body part or cloth collision.")
