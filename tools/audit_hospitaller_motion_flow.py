"""Report angular changes, elbow acceleration, and chest-distance screens."""

import math
import os

import bpy
from mathutils import Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
bpy.ops.wm.open_mainfile(filepath=os.environ.get("FLOW_SCENE") or os.path.join(
    OUT, "hospitaller-fluid-cut-v2.blend"))
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
previous, velocities, accelerations = {}, {}, {}
chest_clearance = (math.inf, None)
step = 1 / 8


def angular_step(first, second):
    delta = second @ first.inverted()
    if delta.w < 0:
        delta.negate()
    return delta.to_exponential_map() / step


for sample in range(50 * 8, 66 * 8 + 1):
    frame = sample / 8
    scene.frame_set(int(frame), subframe=frame % 1)
    values = {"Blade": bpy.data.objects["Overhead sword and fixed grips"].matrix_world.to_quaternion()}
    for side in ("Right", "Left"):
        arm, fore, hand = (rig.pose.bones[f"mixamorig:{side}{part}"] for part in ("Arm", "ForeArm", "Hand"))
        values[f"{side} wrist"] = (fore.matrix.inverted() @ hand.matrix).to_quaternion()
        values[f"{side} upper arm"] = (rig.matrix_world @ arm.matrix).to_quaternion()
        values[f"{side} elbow"] = rig.matrix_world @ arm.tail
    for name, current in values.items():
        if name in previous:
            velocity = ((current - previous[name]) / step if name.endswith("elbow")
                        else angular_step(previous[name], current))
            velocities.setdefault(name, []).append((frame, velocity.copy()))
            if len(velocities[name]) > 1:
                acceleration = (velocity - velocities[name][-2][1]) / step
                accelerations.setdefault(name, []).append((frame, acceleration.copy()))
        previous[name] = current.copy()
    spine = rig.matrix_world @ rig.pose.bones["mixamorig:Spine1"].head
    neck = rig.matrix_world @ rig.pose.bones["mixamorig:Neck"].head
    torso_axis = neck - spine
    arm = rig.pose.bones["mixamorig:RightArm"]
    shoulder, elbow = (rig.matrix_world @ point for point in (arm.head, arm.tail))
    if frame >= 60:
        for fraction in (0.25, 0.50, 0.75, 1):
            point = shoulder.lerp(elbow, fraction)
            t = max(0, min(1, (point - spine).dot(torso_axis) / torso_axis.length_squared))
            distance = (point - (spine + torso_axis * t)).length
            if distance < chest_clearance[0]:
                chest_clearance = (distance, frame)
for name, samples in velocities.items():
    convert = 1 if name.endswith("elbow") else 180 / math.pi
    speed = max(samples, key=lambda item: item[1].length)
    acceleration = max(accelerations[name], key=lambda item: item[1].length)
    mean_acceleration = sum(v.length for _, v in accelerations[name]) / len(accelerations[name])
    print("FLOW", name, "PEAK_SPEED", round(speed[1].length * convert, 3), "FRAME", speed[0],
          "PEAK_ACCEL", round(acceleration[1].length * convert, 3), "FRAME", acceleration[0],
          "MEAN_ACCEL", round(mean_acceleration * convert, 3))
print("FLOW_RIGHT_UPPER_ARM_TO_TORSO_AXIS_AFTER60", round(chest_clearance[0], 3), chest_clearance[1])
