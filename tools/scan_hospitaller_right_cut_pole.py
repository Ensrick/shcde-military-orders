"""Find an outward right-elbow guide for the diagonal-cut follow-through."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "out", "hospitaller-trial",
                    "hospitaller-arcing-diagonal-trial.blend")
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
pole = bpy.data.objects["Right elbow flat high-guard pole"]
shoulder_r = rig.pose.bones["mixamorig:RightShoulder"]
shoulder_l = rig.pose.bones["mixamorig:LeftShoulder"]
upper = rig.pose.bones["mixamorig:RightArm"]
fore = rig.pose.bones["mixamorig:RightForeArm"]
hand = rig.pose.bones["mixamorig:RightHand"]
for frame in (56, 58, 60):
    scene.frame_set(frame)
    original = pole.location.copy()
    choices = []
    for x in (-2.0, -1.5, -1.0, -0.5, 0.0):
        for y in (-1.5, -1.0, -0.5, 0.0, 0.5, 1.0):
            for z in (1.5, 2.0, 2.5, 3.0, 3.5):
                pole.location = Vector((x, y, z))
                bpy.context.view_layer.update()
                shoulder = rig.matrix_world @ shoulder_r.head
                other = rig.matrix_world @ shoulder_l.head
                elbow = rig.matrix_world @ fore.head
                outside = (elbow - shoulder).dot((shoulder - other).normalized())
                bend = math.degrees((upper.tail - upper.head).angle(
                    fore.tail - fore.head))
                relative = hand.parent.matrix.inverted() @ hand.matrix
                rest = hand.parent.bone.matrix_local.inverted() @ hand.bone.matrix_local
                rotation = (rest.inverted() @ relative).to_quaternion()
                twist = Quaternion((rotation.w, 0, rotation.y, 0)).normalized()
                wrist = math.degrees((rotation @ twist.inverted()).angle)
                score = (max(0, 0.17 - outside) * 100
                         + max(0, 50 - bend) * 2
                         + max(0, wrist - 90) * 2
                         + (Vector((x, y, z)) - original).length)
                choices.append((score, (x, y, z), outside, tuple(elbow),
                                bend, wrist))
    choices.sort(key=lambda item: item[0])
    print("FRAME", frame, "ORIGINAL", tuple(round(v, 2) for v in original))
    for score, position, outside, elbow, bend, wrist in choices[:12]:
        print("POLE", frame, round(score, 1), position,
              "OUT", round(outside, 2),
              "ELBOW", tuple(round(v, 2) for v in elbow),
              round(bend), round(wrist))
