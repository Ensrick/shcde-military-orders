"""Screen an arm and its evaluated skin against the helmet hull."""

import json
import math
import os
import sys

import bpy
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hospitaller_helmet_proxy import HelmetProxy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
PREFIX = os.environ.get("LEFT_ATTACK_PREFIX", "hospitaller-left-palm-attack-v7")
SIDE = os.environ.get("HELMET_SIDE", "Right")
if SIDE not in ("Right", "Left"):
    raise ValueError("HELMET_SIDE must be Right or Left")
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, PREFIX + ".blend"))
scene, rig = bpy.context.scene, bpy.data.objects["Templar"]
body = bpy.data.objects["Body"]
groups = {g.index: g.name for g in body.vertex_groups}
names = {f"mixamorig:{SIDE}{p}" for p in ("Arm", "ForeArm", "Hand")}
indices = [v.index for v in body.data.vertices if sum(g.weight for g in v.groups
           if groups[g.group] in names) > 0.5]
selected = set(indices)
edges = [tuple(e.vertices) for e in body.data.edges if all(i in selected for i in e.vertices)]
polygons = [tuple(p.vertices) for p in body.data.polygons if all(i in selected for i in p.vertices)]
helmet = HelmetProxy(bpy.data.objects["Helmet"])
rows = []
for sample in range(4, 96 * 4 + 1):
    frame = sample / 4
    scene.frame_set(int(frame), subframe=frame % 1)
    helmet.update()
    arm, fore, hand = (rig.pose.bones[f"mixamorig:{SIDE}{p}"] for p in ("Arm", "ForeArm", "Hand"))
    shoulder, elbow, wrist, palm = (rig.matrix_world @ p for p in (arm.head, arm.tail, hand.head, hand.tail))
    evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    skin_clearance = min(helmet.clearance(evaluated.matrix_world @ mesh.vertices[i].co) for i in indices)
    skin = [evaluated.matrix_world @ v.co for v in mesh.vertices]
    arm_tree = BVHTree.FromPolygons(skin, polygons)
    edge_clearance, crossings = math.inf, 0
    for a, b in edges:
        start, end = skin[a], skin[b]
        delta = end - start
        steps = max(1, math.ceil(delta.length / 0.025))
        edge_clearance = min(edge_clearance, *(helmet.clearance(start.lerp(end, t / steps)) for t in range(steps + 1)))
        hit, _, _, distance = helmet.tree.ray_cast(start, delta.normalized(), delta.length)
        crossings += int(hit is not None and distance < delta.length - 0.000001)
    for start, end in helmet.hull_edges:
        delta = end - start
        if delta.length > 0.000001:
            hit, _, _, distance = arm_tree.ray_cast(start, delta.normalized(), delta.length)
            crossings += int(hit is not None and distance < delta.length - 0.000001)
    evaluated.to_mesh_clear()
    rows.append({"frame": frame, "capsule": helmet.limb_clearance(shoulder, elbow, wrist, palm),
                 "skin_vertex": skin_clearance, "skin_edge": edge_clearance, "crossings": crossings})
summary = {"skin_vertex_count": len(indices),
           "minimum_capsule": min((r["capsule"], r["frame"]) for r in rows),
           "minimum_skin_vertex": min((r["skin_vertex"], r["frame"]) for r in rows),
           "minimum_skin_edge": min((r["skin_edge"], r["frame"]) for r in rows),
           "surface_crossings": sum(r["crossings"] for r in rows),
           "skin_edge_count": len(edges), "skin_polygon_count": len(polygons),
           "worst_raised_frames": sorted((r["capsule"], r["frame"]) for r in rows if 38 <= r["frame"] <= 70)[:16]}
print("HELMET_AUDIT", json.dumps(summary, indent=2))
worst = summary["minimum_capsule"][1]
scene.frame_set(int(worst), subframe=worst % 1)
helmet.update()
arm, fore, hand = (rig.pose.bones[f"mixamorig:{SIDE}{p}"] for p in ("Arm", "ForeArm", "Hand"))
points = [rig.matrix_world @ p for p in (arm.head, arm.tail, hand.head, hand.tail)]
details = [(helmet.clearance(a.lerp(b, t / 12)) - radius, label, t / 12,
            tuple(a.lerp(b, t / 12)))
           for a, b, radius, label in ((points[0], points[1], .17, "upper"),
                                      (points[1], points[2], .14, "fore"),
                                      (points[2], points[3], .10, "hand")) for t in range(13)]
print("HELMET_CLOSEST_CAPSULE", worst, min(details))
suffix = "-helmet-clearance.json" if SIDE == "Right" else "-left-helmet-clearance.json"
with open(os.path.join(OUT, PREFIX + suffix), "w", encoding="utf-8") as handle:
    json.dump({"summary": summary, "samples": rows}, handle, indent=2)
if os.environ.get("HELMET_ENFORCE") == "1":
    if (summary["minimum_skin_vertex"][0] < 0.005 or summary["minimum_skin_edge"][0] < 0.005
            or summary["surface_crossings"]):
        raise RuntimeError(f"{SIDE} arm failed helmet clearance screening")
    print("HELMET_AUDIT PASS (evaluated skin/edge/hull screen, not in-game or cloth QA; capsule is diagnostic)")
