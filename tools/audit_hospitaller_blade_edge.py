"""Compare the sword's edge plane with the moving tip in a trial scene."""

import math
import os

import bpy
from mathutils import Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.environ.get("EDGE_SCENE") or os.path.join(
    ROOT, "out", "hospitaller-trial",
    "hospitaller-arcing-diagonal-open-shoulder-trial.blend")
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]
print("LOCAL_BOUNDS", [(round(min(v.co[i] for v in blade.data.vertices), 3),
                        round(max(v.co[i] for v in blade.data.vertices), 3))
                       for i in range(3)])
samples = {}
for frame in range(34, 61):
    scene.frame_set(frame)
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - center).length)
    axis = (tip - center).normalized()
    edge = (blade.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
    edge = (edge - axis * edge.dot(axis)).normalized()
    normal = (blade.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    normal = (normal - axis * normal.dot(axis)).normalized()
    samples[frame] = (center, tip, axis, edge, normal)

for frame in range(35, 60):
    center, tip, axis, edge, normal = samples[frame]
    velocity = samples[frame + 1][1] - samples[frame - 1][1]
    transverse = velocity - axis * velocity.dot(axis)
    if transverse.length > 1e-5:
        angle = math.degrees(math.acos(min(1, abs(edge.dot(transverse.normalized())))))
        normal_angle = math.degrees(math.acos(min(1, abs(normal.dot(transverse.normalized())))))
    else:
        angle = float("nan")
        normal_angle = float("nan")
    if frame % 2 == 0 or frame in (35, 59):
        print("EDGE", frame, "TIP", tuple(round(v, 2) for v in tip),
              "VEL", tuple(round(v, 2) for v in velocity),
              "TRANSVERSE", tuple(round(v, 2) for v in transverse),
              "EDGE_AXIS", tuple(round(v, 2) for v in edge),
              "ERROR_DEG", round(angle, 1), "Z_ERROR_DEG", round(normal_angle, 1))
