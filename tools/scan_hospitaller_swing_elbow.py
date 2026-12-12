"""Find right-elbow guide positions that avoid the locked IK branch."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.environ.get("POLE_SCENE") or os.path.join(
    ROOT, "out", "hospitaller-trial",
    "hospitaller-connected-diagonal-strike-trial.blend")
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
pole = bpy.data.objects["Right elbow flat high-guard pole"]
hand = rig.pose.bones["mixamorig:RightHand"]
upper = rig.pose.bones["mixamorig:RightArm"]
fore = rig.pose.bones["mixamorig:RightForeArm"]
target = bpy.data.objects["Right sword grip target"]
right_shoulder = rig.pose.bones["mixamorig:RightShoulder"]
left_shoulder = rig.pose.bones["mixamorig:LeftShoulder"]


def measure():
    bpy.context.view_layer.update()
    elbow = math.degrees((upper.tail - upper.head).angle(fore.tail - fore.head))
    error = ((rig.matrix_world @ hand.tail) - target.matrix_world.translation).length
    relative = hand.parent.matrix.inverted() @ hand.matrix
    rest = hand.parent.bone.matrix_local.inverted() @ hand.bone.matrix_local
    rotation = (rest.inverted() @ relative).to_quaternion()
    twist = Quaternion((rotation.w, 0, rotation.y, 0)).normalized()
    wrist = math.degrees((rotation @ twist.inverted()).angle)
    shoulder_r = rig.matrix_world @ right_shoulder.head
    shoulder_l = rig.matrix_world @ left_shoulder.head
    outward = ((rig.matrix_world @ upper.tail - shoulder_r)
               .dot((shoulder_r - shoulder_l).normalized()))
    return elbow, error, wrist, outward


for frame in tuple(int(value) for value in os.environ.get(
        "POLE_FRAMES", "48,50,52,54,56").split(",")):
    scene.frame_set(frame)
    baseline = tuple(round(v, 3) for v in measure())
    candidates = []
    for x in (-2.0, -1.5, -1.0, -0.5, 0.0, 0.5, 1.0):
        for y in (-1.0, -0.5, 0.0, 0.5, 1.0):
            for z in (2.5, 3.0, 3.5, 4.0, 4.5):
                pole.location = Vector((x, y, z))
                elbow, error, wrist, outward = measure()
                score = (max(0, 35 - elbow) * 2 + error * 200
                         + max(0, wrist - 90)
                         + max(0, 0.12 - outward) * 200)
                candidates.append((score, (x, y, z), elbow, error, wrist,
                                   outward))
    candidates.sort()
    print("FRAME", frame, "BASE", baseline)
    for score, position, elbow, error, wrist, outward in candidates[:8]:
        print("CANDIDATE", frame, round(score, 1), position,
              round(elbow, 1), round(error, 3), round(wrist, 1),
              round(outward, 3))
