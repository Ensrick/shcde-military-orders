"""Compare the tucked right elbow and unchanged left/blade motion to v18."""

import json
import math
import os

import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
PREFIX = os.environ["HOLD_PREFIX"]
BASE = "hospitaller-right-shared-hold-v18"


def capture(prefix):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, prefix + ".blend"))
    scene, rig = bpy.context.scene, bpy.data.objects["Templar"]
    result = {}
    for tick in range(48, 385):
        frame = tick / 4
        scene.frame_set(int(frame), subframe=frame % 1)
        shoulder = rig.matrix_world @ rig.pose.bones["mixamorig:RightArm"].head
        other = rig.matrix_world @ rig.pose.bones["mixamorig:LeftArm"].head
        elbow = rig.matrix_world @ rig.pose.bones["mixamorig:RightArm"].tail
        result[frame] = dict(height=elbow.z - shoulder.z,
            width=(elbow - shoulder).dot((shoulder - other).normalized()),
            left=[(rig.matrix_world @ rig.pose.bones["mixamorig:Left" + p].matrix).copy()
                  for p in ("Arm", "ForeArm", "Hand")],
            weapon=bpy.data.objects["Thrust sword and fixed handle contacts"].matrix_world.copy())
    return result


baseline, current = capture(BASE), capture(PREFIX)
summary = dict(left_position_drift=0, left_rotation_drift=0, weapon_position_drift=0,
               weapon_rotation_drift=0)


def angle(a, b):
    qa, qb = (np.asarray(tuple(m.to_quaternion()), dtype=np.float64) for m in (a, b))
    dot = abs(float(qa @ qb / (np.linalg.norm(qa) * np.linalg.norm(qb))))
    return math.degrees(2 * math.acos(min(1, dot)))


for frame, pose in current.items():
    old = baseline[frame]
    for a, b in zip(pose["left"], old["left"]):
        summary["left_position_drift"] = max(summary["left_position_drift"], (a.translation - b.translation).length)
        summary["left_rotation_drift"] = max(summary["left_rotation_drift"], angle(a, b))
    a, b = pose["weapon"], old["weapon"]
    summary["weapon_position_drift"] = max(summary["weapon_position_drift"], (a.translation - b.translation).length)
    summary["weapon_rotation_drift"] = max(summary["weapon_rotation_drift"], angle(a, b))
summary["old_finish"] = {k: baseline[56][k] for k in ("height", "width")}
summary["new_finish"] = {k: current[56][k] for k in ("height", "width")}
summary["thrust_samples"] = [{"frame": f, "height": current[f]["height"], "width": current[f]["width"]}
                             for f in (38, 42, 46, 49, 52, 54, 56)]
with open(os.path.join(OUT, PREFIX + "-right-elbow-audit.json"), "w", encoding="utf-8") as handle:
    json.dump(summary, handle, indent=2)
print("RIGHT_ELBOW_AUDIT", json.dumps(summary, indent=2))
if (summary["left_position_drift"] > .001 or summary["left_rotation_drift"] > .1
        or summary["weapon_position_drift"] > .001 or summary["weapon_rotation_drift"] > .1):
    raise RuntimeError("Right-arm refinement changed the left arm or weapon trajectory")
if current[56]["height"] > -.25 or current[56]["width"] > .4:
    raise RuntimeError("The finishing right elbow is still high or too far outward")
print("RIGHT_ELBOW_AUDIT PASS: down/close finish and preserved left/blade motion")
