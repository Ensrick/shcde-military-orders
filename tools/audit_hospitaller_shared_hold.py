"""Screen the shared wind-up hold, lower endpoint and both forearm skins."""

import json
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hospitaller_torso_proxy import TorsoProxy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
PREFIX = os.environ["HOLD_PREFIX"]
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, PREFIX + ".blend"))
scene, rig = bpy.context.scene, bpy.data.objects["Templar"]
source = scene["shared_hold_source"]
body = bpy.data.objects["Body"]
torso = TorsoProxy(body)
indices = {}
for side in ("Left", "Right"):
    group = body.vertex_groups[f"mixamorig:{side}ForeArm"].index
    indices[side.lower()] = [v.index for v in body.data.vertices if any(g.group == group and g.weight > .65 for g in v.groups)]
scene.frame_set(34)
reference = {bone.name: (rig.matrix_world @ bone.matrix).copy() for bone in rig.pose.bones}
summary = dict(hold_position_drift=0, hold_rotation_drift=0, finish_weapon_error=0)
for side in indices:
    summary[f"{side}_forearm_skin_plane_clearance"] = float("inf")
    summary[f"{side}_forearm_inside_vertex_samples"] = 0
for tick in range(136, 153):
    frame = tick / 4
    scene.frame_set(int(frame), subframe=frame % 1)
    for bone in rig.pose.bones:
        matrix = rig.matrix_world @ bone.matrix
        summary["hold_position_drift"] = max(summary["hold_position_drift"], (matrix.translation - reference[bone.name].translation).length)
        a = np.asarray(tuple(matrix.to_quaternion()), dtype=np.float64)
        b = np.asarray(tuple(reference[bone.name].to_quaternion()), dtype=np.float64)
        dot = abs(float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b))))
        summary["hold_rotation_drift"] = max(summary["hold_rotation_drift"], 2 * np.arccos(min(1, dot)))
for tick in range(80, 225):
    frame = tick / 4
    scene.frame_set(int(frame), subframe=frame % 1)
    torso.update()
    evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    planes = np.asarray([tuple(normal) for origin, normal in torso.planes])
    offsets = np.asarray([origin.dot(normal) for origin, normal in torso.planes])
    for side, vertices in indices.items():
        points = np.asarray([tuple(evaluated.matrix_world @ mesh.vertices[i].co) for i in vertices])
        distances = np.max(points @ planes.T - offsets[None, :], axis=1)
        clearance = float(np.min(distances))
        if clearance < summary[f"{side}_forearm_skin_plane_clearance"]:
            summary[f"{side}_forearm_skin_plane_clearance"] = clearance
            summary[f"{side}_forearm_skin_worst_frame"] = frame
        summary[f"{side}_forearm_inside_vertex_samples"] += int(np.sum(distances < -.001))
    evaluated.to_mesh_clear()


def weapon():
    grip, blade = bpy.data.objects["SwordGrip_low"], bpy.data.objects["SwordBlade_low"]
    center = sum((grip.matrix_world @ v.co for v in grip.data.vertices), Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ v.co for v in blade.data.vertices), key=lambda p: (p - center).length)
    return center, tip


scene.frame_set(56)
finish = weapon()
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, source + ".blend"))
bpy.context.scene.frame_set(56)
summary["finish_weapon_error"] = max((a - b).length for a, b in zip(finish, weapon()))
with open(os.path.join(OUT, PREFIX + "-shared-hold-audit.json"), "w", encoding="utf-8") as handle:
    json.dump(summary, handle, indent=2)
print("SHARED_HOLD_AUDIT", json.dumps(summary, indent=2))
if summary["hold_position_drift"] > .001 or summary["hold_rotation_drift"] > .002 or summary["finish_weapon_error"] > .001:
    raise RuntimeError("Shared wind-up or lower endpoint drifted")
print("SHARED_HOLD_AUDIT: hold/endpoint pass; skin result is a separate convex-hull screen")
