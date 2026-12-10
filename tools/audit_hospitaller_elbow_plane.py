"""Compare elbow height with the wrist-compatible reach-circle low point."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
bpy.ops.wm.open_mainfile(filepath=os.environ.get("ELBOW_SCENE") or os.path.join(
    OUT, "hospitaller-tucked-elbow-cut-v5.blend"))
rig = bpy.data.objects["Templar"]
limit_degrees = float(os.environ.get("ELBOW_WRIST_LIMIT", "25"))
for frame in range(50, 67):
    bpy.context.scene.frame_set(frame)
    for side in ("Right", "Left"):
        arm, fore, hand = (rig.pose.bones[f"mixamorig:{side}{part}"]
                           for part in ("Arm", "ForeArm", "Hand"))
        shoulder, elbow, wrist = (rig.matrix_world @ p for p in (arm.head, arm.tail, hand.head))
        axis = (wrist - shoulder).normalized()
        distance = (wrist - shoulder).length
        length1, length2 = (elbow - shoulder).length, (wrist - elbow).length
        along = (length1 ** 2 - length2 ** 2 + distance ** 2) / (2 * distance)
        center = shoulder + along * axis
        radius = math.sqrt(max(0, length1 ** 2 - along ** 2))
        hand_y = (rig.matrix_world @ hand.matrix).to_quaternion() @ Vector((0, 1, 0))
        radial = -hand_y + axis * hand_y.dot(axis)
        radial.normalize()
        lowest = None
        for degree in range(-180, 181):
            point = center + (Quaternion(axis, math.radians(degree)) @ radial) * radius
            bend = math.degrees((wrist - point).angle(hand_y))
            if bend <= limit_degrees and (lowest is None or point.z < lowest[0]):
                lowest = (point.z, degree, bend)
        print("ELBOW_PLANE", frame, side, "ACTUAL_Z", round(elbow.z, 3),
              "ABOVE_SOCKET", round(elbow.z - shoulder.z, 3),
              "WRIST_LOW_POINT", tuple(round(v, 3) for v in lowest) if lowest else None)

if os.environ.get("ELBOW_BASELINE"):
    samples = {}
    for sample in range(54 * 8, 60 * 8 + 1):
        frame = sample / 8
        bpy.context.scene.frame_set(int(frame), subframe=frame % 1)
        samples[frame] = rig.matrix_world @ rig.pose.bones["mixamorig:LeftArm"].tail
    points = list(samples.values())
    rise = max(second.z - first.z for first, second in zip(points, points[1:]))
    bpy.ops.wm.open_mainfile(filepath=os.environ["ELBOW_BASELINE"])
    rig = bpy.data.objects["Templar"]
    improvements = []
    for frame, elbow in samples.items():
        bpy.context.scene.frame_set(int(frame), subframe=frame % 1)
        baseline = rig.matrix_world @ rig.pose.bones["mixamorig:LeftArm"].tail
        improvements.append(baseline.z - elbow.z)
    print("LEFT_ELBOW_MIDCUT", "MIN_LOWER_THAN_BASELINE", round(min(improvements), 4),
          "MAX_SUBFRAME_RISE", round(rise, 5))
    if min(improvements) < 0.02 or rise > 0.001:
        raise RuntimeError("Left elbow did not remain lower and descend through the middle of the cut")
