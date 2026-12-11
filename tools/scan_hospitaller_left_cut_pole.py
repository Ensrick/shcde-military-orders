"""Find a continuous left-elbow pole at the cut finish."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.environ.get("CUT_SCENE") or os.path.join(
    ROOT, "out", "hospitaller-trial",
    "hospitaller-connected-overhead-cut-v5.blend")
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
pole = bpy.data.objects["Left elbow high-guard pole"]
upper = rig.pose.bones["mixamorig:LeftArm"]
fore = rig.pose.bones["mixamorig:LeftForeArm"]
hand = rig.pose.bones["mixamorig:LeftHand"]
for frame in (54,):
    scene.frame_set(frame)
    original = pole.location.copy()
    choices = []
    for x in (-1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0):
        for y in (-1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5):
            for z in (1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0):
                pole.location = Vector((x, y, z))
                bpy.context.view_layer.update()
                elbow_world = rig.matrix_world @ fore.head
                elbow = math.degrees((upper.tail - upper.head).angle(
                    fore.tail - fore.head))
                relative = hand.parent.matrix.inverted() @ hand.matrix
                rest = hand.parent.bone.matrix_local.inverted() @ hand.bone.matrix_local
                rotation = (rest.inverted() @ relative).to_quaternion()
                twist = Quaternion((rotation.w, 0, rotation.y, 0)).normalized()
                wrist = math.degrees((rotation @ twist.inverted()).angle)
                preferred = Vector((0.55, -0.2, 2.8))
                score = ((elbow_world - preferred).length * 5
                         + max(0, wrist - 85) * 2
                         + max(0, elbow - 125)
                         + max(0, 0.2 - elbow_world.x) * 100)
                choices.append((score, (x, y, z), elbow_world.copy(),
                                elbow, wrist))
    choices.sort(key=lambda item: item[0])
    print("FRAME", frame, "ORIGINAL", tuple(round(v, 2) for v in original))
    for score, position, elbow_world, elbow, wrist in choices[:12]:
        print("POLE", frame, round(score, 1), position,
              tuple(round(v, 2) for v in elbow_world),
              round(elbow), round(wrist))
