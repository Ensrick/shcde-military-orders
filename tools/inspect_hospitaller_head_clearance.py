"""Measure helmet, hands, and head orientation in the guard trial."""

import math
import os

import bpy
from mathutils import Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.environ.get("HEAD_SCENE") or os.path.join(
    ROOT, "out", "hospitaller-trial",
    "hospitaller-cross-body-rolled-grip-trial.blend")
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
helmet = bpy.data.objects["Helmet"]
blade = bpy.data.objects["SwordBlade_low"]
grip = bpy.data.objects["SwordGrip_low"]
print("HEAD_BONES", [(bone.name, bone.parent.name if bone.parent else None)
                     for bone in rig.pose.bones
                     if any(part in bone.name for part in ("Head", "Neck"))])
print("HELMET_PARENT", helmet.parent.name if helmet.parent else None,
      helmet.parent_bone)
scene.frame_set(12)
ready_head_world = (rig.matrix_world @ rig.pose.bones["mixamorig:Head"].matrix).to_quaternion()

frames = (range(int(os.environ["HEAD_FRAME_START"]),
                int(os.environ["HEAD_FRAME_END"]) + 1)
          if "HEAD_FRAME_START" in os.environ and "HEAD_FRAME_END" in os.environ
          else (12, 20, 22, 24, 26, 28, 30, 32, 34, 40, 42, 44, 46, 48,
                50, 52, 54, 56, 60, 66))
for frame in frames:
    scene.frame_set(frame)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = helmet.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    vertices = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
    lo = Vector(tuple(min(vertex[axis] for vertex in vertices) for axis in range(3)))
    hi = Vector(tuple(max(vertex[axis] for vertex in vertices) for axis in range(3)))
    center = (lo + hi) / 2
    evaluated.to_mesh_clear()
    hand_points = {}
    for side in ("Right", "Left"):
        bone = rig.pose.bones[f"mixamorig:{side}Hand"]
        hand_points[side] = [rig.matrix_world @ bone.head,
                             rig.matrix_world @ bone.tail]
    hand_clearance = min(Vector(tuple(max(lo[axis] - point[axis], 0,
                                           point[axis] - hi[axis])
                                      for axis in range(3))).length
                         for points in hand_points.values() for point in points)
    head = rig.pose.bones["mixamorig:Head"]
    head_world = (rig.matrix_world @ head.matrix).to_quaternion()
    head_delta = head_world @ ready_head_world.inverted()
    grip_center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                      Vector()) / len(grip.data.vertices)
    blade_tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
                    key=lambda point: (point - grip_center).length)
    print("FRAME", frame,
          "HELMET", tuple(round(v, 2) for v in lo),
          tuple(round(v, 2) for v in hi),
          "CENTER", tuple(round(v, 2) for v in center),
          "HANDS", {side: [tuple(round(v, 2) for v in point)
                           for point in points]
                    for side, points in hand_points.items()},
          "HAND_CLEARANCE", round(hand_clearance, 3),
          "HEAD_FORWARD", tuple(round(v, 3) for v in
                                (head_world @ Vector((0, -1, 0)))),
          "HEAD_DELTA_EULER", tuple(round(math.degrees(v), 1)
                                     for v in head_delta.to_euler("XYZ")),
          "GRIP", tuple(round(v, 2) for v in grip_center),
          "TIP", tuple(round(v, 2) for v in blade_tip))
