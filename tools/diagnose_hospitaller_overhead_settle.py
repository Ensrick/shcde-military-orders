"""Measure quarter-frame arm motion around the overhead/recovery joins."""

import json
import os
import runpy

audit = runpy.run_path(os.path.join(os.path.dirname(__file__), "audit_hospitaller_overhead_body.py"))
poses, angle = audit["new"], audit["angle"]
rows = {}
for begin, end in ((40, 56), (56, 64), (64, 89), (89, 91), (91, 116), (116, 128)):
    sides = {}
    for side in ("Right", "Left"):
        steps = []
        acceleration = []
        for frame in poses:
            if not begin < frame <= end or frame * 4 != int(frame * 4):
                continue
            for part in ("Arm", "ForeArm", "Hand"):
                bone = "mixamorig:" + side + part
                steps.append((angle(poses[frame]["bones"][bone], poses[frame - .25]["bones"][bone]), frame, part))
            if frame + .25 in poses:
                acceleration.append(((poses[frame + .25]["elbows"][side] - 2 * poses[frame]["elbows"][side] + poses[frame - .25]["elbows"][side]).length, frame))
        sides[side] = dict(max_step=max(steps), max_acceleration=max(acceleration))
    rows[f"{begin}-{end}"] = sides
print("OVERHEAD_SETTLE_DIAGNOSIS", json.dumps(rows, indent=2))
for frame in (90, 103, 116, 128):
    pose, ready = poses[frame], poses[12]
    print("READY_DIFFERENCE", frame, "hilt", tuple(pose["center"] - ready["center"]),
          "tip", (pose["tip"] - ready["tip"]).length,
          "body", {part: (angle(pose["bones"]["mixamorig:" + part], ready["bones"]["mixamorig:" + part]),
                           (pose["bones"]["mixamorig:" + part].translation - ready["bones"]["mixamorig:" + part].translation).length)
                   for part in ("Hips", "Spine1", "Spine2", "RightShoulder", "LeftShoulder")})
