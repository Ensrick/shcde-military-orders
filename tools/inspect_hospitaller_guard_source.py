"""Report weapon and arm landmarks before reusing an attack preparation."""

import json
import math
import os

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
PREFIX = os.environ.get("GUARD_INSPECT_SOURCE", "hospitaller-shoulder-led-cut-v2")
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, PREFIX + ".blend"))
rig = bpy.data.objects["Templar"]
frames = tuple(int(v) for v in os.environ.get("GUARD_INSPECT_FRAMES", "1,12,24,30,34,38,42,46,48,50").split(","))
for frame in frames:
    bpy.context.scene.frame_set(frame)
    grip, blade = bpy.data.objects["SwordGrip_low"], bpy.data.objects["SwordBlade_low"]
    center = sum((grip.matrix_world @ v.co for v in grip.data.vertices), Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ v.co for v in blade.data.vertices), key=lambda p: (p - center).length)
    result = dict(frame=frame, center=tuple(center), axis=tuple((tip - center).normalized()), arms={})
    for side in ("Right", "Left"):
        arm, fore, hand = (rig.pose.bones["mixamorig:" + side + p] for p in ("Arm", "ForeArm", "Hand"))
        shoulder, elbow, wrist, palm = (rig.matrix_world @ p for p in (arm.head, arm.tail, hand.head, hand.tail))
        result["arms"][side] = dict(wrist=math.degrees((wrist - elbow).angle(palm - wrist)),
                                    elbow=math.degrees((elbow - shoulder).angle(wrist - elbow)),
                                    hand_axis=tuple((palm - wrist).normalized()),
                                    elbow_position=tuple(elbow))
    print("GUARD_SOURCE", json.dumps(result))
