"""Search right-elbow IK guide placements during the guard lift."""

import math
import os

import bpy
from mathutils import Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "out", "hospitaller-trial",
                    "hospitaller-outside-elbow-guard-trial.blend")
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
pole = bpy.data.objects["Right elbow flat high-guard pole"]
right_shoulder = rig.pose.bones["mixamorig:RightShoulder"]
left_shoulder = rig.pose.bones["mixamorig:LeftShoulder"]
upper = rig.pose.bones["mixamorig:RightArm"]
fore = rig.pose.bones["mixamorig:RightForeArm"]
hand = rig.pose.bones["mixamorig:RightHand"]
target = bpy.data.objects["Right sword grip target"]
constraint = next(item for item in hand.constraints if item.type == "IK")
print("CONSTRAINT", constraint.name, "POLE_ANGLE",
      round(math.degrees(constraint.pole_angle), 1),
      "CHAIN", constraint.chain_count)


def measure():
    bpy.context.view_layer.update()
    shoulder_r = rig.matrix_world @ right_shoulder.head
    shoulder_l = rig.matrix_world @ left_shoulder.head
    right_dir = (shoulder_r - shoulder_l).normalized()
    elbow_r = rig.matrix_world @ upper.tail
    right_out = (elbow_r - shoulder_r).dot(right_dir)
    right_up = elbow_r.z - shoulder_r.z
    elbow = math.degrees((upper.tail - upper.head).angle(fore.tail - fore.head))
    error = ((rig.matrix_world @ hand.tail) - target.matrix_world.translation).length
    relative = hand.parent.matrix.inverted() @ hand.matrix
    rest = hand.parent.bone.matrix_local.inverted() @ hand.bone.matrix_local
    wrist = math.degrees((rest.inverted() @ relative).to_quaternion().angle)
    return right_out, right_up, elbow, error, wrist


desired_up = {22: -0.7, 23: -0.55, 24: -0.4, 25: -0.2,
              26: 0.0, 27: 0.2, 28: 0.35}
for frame in desired_up:
    scene.frame_set(frame)
    baseline = tuple(round(value, 2) for value in measure())
    results = []
    for x in (-2.0, -1.5, -1.0, -0.5, 0.0, 0.5, 1.0):
        for y in (-1.0, -0.5, 0.0, 0.5, 1.0, 1.5):
            for z in (2.5, 3.0, 3.5, 4.0, 4.5):
                pole.location = Vector((x, y, z))
                right_out, right_up, elbow, error, wrist = measure()
                score = (max(0, 0.2 - right_out) * 200
                         + abs(right_up - desired_up[frame]) * 80
                         + max(0, 30 - elbow) * 2
                         + error * 300 + max(0, wrist - 110))
                results.append((score, (x, y, z), right_out,
                                right_up, elbow, error, wrist))
    results.sort()
    print("FRAME", frame, "BASE", baseline)
    for result in results[:5]:
        score, position, right_out, right_up, elbow, error, wrist = result
        print("POLE", frame, round(score, 1), position,
              tuple(round(value, 2) for value in
                    (right_out, right_up, elbow, error, wrist)))
