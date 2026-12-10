"""Search hilt positions that avoid a folded shoulder and helmet contact."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.environ.get("MID_CUT_SCENE") or os.path.join(ROOT, "out", "hospitaller-trial",
                    "hospitaller-arcing-diagonal-delayed-cross-trial.blend")
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
target = bpy.data.objects["Right sword grip target"]
control = bpy.data.objects.get("Overhead sword and fixed grips") or target
grip = bpy.data.objects["SwordGrip_low"]
helmet = bpy.data.objects["Helmet"]
right_shoulder = rig.pose.bones["mixamorig:RightShoulder"]
left_shoulder = rig.pose.bones["mixamorig:LeftShoulder"]


def grip_center():
    return sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
               Vector()) / len(grip.data.vertices)


for frame in tuple(int(value) for value in os.environ.get(
        "MID_CUT_FRAMES", "48,49,50").split(",")):
    scene.frame_set(frame)
    original_center = grip_center()
    original_location = control.location.copy()
    evaluated = helmet.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    vertices = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
    lo = Vector(tuple(min(vertex[axis] for vertex in vertices)
                      for axis in range(3)))
    hi = Vector(tuple(max(vertex[axis] for vertex in vertices)
                      for axis in range(3)))
    evaluated.to_mesh_clear()
    choices = []
    for dx in (-0.3, -0.15, 0.0, 0.15):
        for dy in (-0.6, -0.45, -0.3, -0.15, 0.0):
            for dz in (-0.15, 0.0, 0.15):
                control.location = original_location + Vector((dx, dy, dz))
                bpy.context.view_layer.update()
                shoulder_r = rig.matrix_world @ right_shoulder.head
                shoulder_l = rig.matrix_world @ left_shoulder.head
                outward_dir = (shoulder_r - shoulder_l).normalized()
                values = []
                for side in ("Right", "Left"):
                    upper = rig.pose.bones[f"mixamorig:{side}Arm"]
                    fore = rig.pose.bones[f"mixamorig:{side}ForeArm"]
                    hand = rig.pose.bones[f"mixamorig:{side}Hand"]
                    elbow = rig.matrix_world @ fore.head
                    bend = math.degrees((upper.tail - upper.head).angle(
                        fore.tail - fore.head))
                    relative = hand.parent.matrix.inverted() @ hand.matrix
                    rest = hand.parent.bone.matrix_local.inverted() @ hand.bone.matrix_local
                    rotation = (rest.inverted() @ relative).to_quaternion()
                    twist = Quaternion((rotation.w, 0, rotation.y, 0)).normalized()
                    wrist = math.degrees((rotation @ twist.inverted()).angle)
                    clearance = min(Vector(tuple(max(lo[axis] - point[axis], 0,
                                                      point[axis] - hi[axis])
                                                 for axis in range(3))).length
                                    for point in (rig.matrix_world @ hand.head,
                                                  rig.matrix_world @ hand.tail))
                    values.append((elbow, bend, wrist, clearance))
                right, left = values
                outside = (right[0] - shoulder_r).dot(outward_dir)
                score = (max(0, right[1] - 125) * 3
                         + max(0, 55 - right[1]) * 3
                         + max(0, outside * -1 + 0.18) * 100
                         + max(0, 0.06 - right[3]) * 300
                         + max(0, 0.06 - left[3]) * 300
                         + max(0, right[2] - 90) * 2
                         + max(0, left[2] - 90) * 2
                         + abs(dx) * 4 + abs(dy) * 4 + abs(dz) * 4)
                choices.append((score, tuple(original_center + Vector((dx, dy, dz))),
                                outside, right[1:], left[1:]))
    choices.sort(key=lambda item: item[0])
    print("FRAME", frame,
          "ORIGINAL", tuple(round(v, 2) for v in original_center))
    for score, center, outside, right, left in choices[:12]:
        print("MID", frame, round(score, 1),
              tuple(round(v, 2) for v in center),
              "OUT", round(outside, 2),
              "R", tuple(round(v, 2) for v in right),
              "L", tuple(round(v, 2) for v in left))
