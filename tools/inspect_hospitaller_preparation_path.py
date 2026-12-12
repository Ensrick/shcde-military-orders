"""Measure torso turn and elbow travel during the guard preparation."""

import math
import os

import bpy
from mathutils import Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.environ.get("PREP_SCENE") or os.path.join(
    ROOT, "out", "hospitaller-trial",
    "hospitaller-connected-diagonal-strike-trial.blend")
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
right_shoulder = rig.pose.bones["mixamorig:RightShoulder"]
left_shoulder = rig.pose.bones["mixamorig:LeftShoulder"]
right_arm = rig.pose.bones["mixamorig:RightArm"]
left_arm = rig.pose.bones["mixamorig:LeftArm"]
hips = rig.pose.bones["mixamorig:Hips"]
spine = rig.pose.bones["mixamorig:Spine2"]
scene.frame_set(12)
ready_right = (rig.matrix_world @ right_shoulder.head)
ready_left = (rig.matrix_world @ left_shoulder.head)
ready_right_dir = (ready_right - ready_left).normalized()
ready_hip = (rig.matrix_world @ hips.matrix).to_quaternion()
ready_spine = (rig.matrix_world @ spine.matrix).to_quaternion()

for frame in (12, 20, 22, 23, 24, 25, 26, 27, 28, 29, 30, 32, 34, 40, 44, 48,
              52, 56):
    scene.frame_set(frame)
    shoulder_r = rig.matrix_world @ right_shoulder.head
    shoulder_l = rig.matrix_world @ left_shoulder.head
    right_dir = (shoulder_r - shoulder_l).normalized()
    elbow_r = rig.matrix_world @ right_arm.tail
    elbow_l = rig.matrix_world @ left_arm.tail
    shoulder_yaw = math.degrees(math.atan2(right_dir.y, right_dir.x)
                                - math.atan2(ready_right_dir.y,
                                             ready_right_dir.x))
    hip_yaw = math.degrees(((rig.matrix_world @ hips.matrix).to_quaternion()
                            @ ready_hip.inverted()).to_euler("XYZ").z)
    spine_yaw = math.degrees(((rig.matrix_world @ spine.matrix).to_quaternion()
                              @ ready_spine.inverted()).to_euler("XYZ").z)
    print("FRAME", frame, "HIP_YAW", round(hip_yaw, 1),
          "SPINE_YAW", round(spine_yaw, 1),
          "SHOULDER_YAW", round(shoulder_yaw, 1),
          "RIGHT_SHOULDER", tuple(round(v, 3) for v in shoulder_r),
          "RIGHT_ELBOW", tuple(round(v, 3) for v in elbow_r),
          "RIGHT_OUT", round((elbow_r - shoulder_r).dot(right_dir), 3),
          "RIGHT_UP", round(elbow_r.z - shoulder_r.z, 3),
          "LEFT_ELBOW", tuple(round(v, 3) for v in elbow_l),
          "RIGHT_POLE", tuple(round(v, 3) for v in
                              bpy.data.objects["Right elbow flat high-guard pole"].location),
          "GRIP", tuple(round(v, 3) for v in
                        bpy.data.objects["Right sword grip target"].location))

previous_elbow = None
minimum_out = (float("inf"), None)
maximum_step = (0.0, None)
for frame in range(20, 41):
    scene.frame_set(frame)
    shoulder_r = rig.matrix_world @ right_shoulder.head
    shoulder_l = rig.matrix_world @ left_shoulder.head
    right_dir = (shoulder_r - shoulder_l).normalized()
    elbow = rig.matrix_world @ right_arm.tail
    outward = (elbow - shoulder_r).dot(right_dir)
    if outward < minimum_out[0]:
        minimum_out = (outward, frame)
    if previous_elbow is not None:
        travel = (elbow - previous_elbow).length
        if travel > maximum_step[0]:
            maximum_step = (travel, frame)
    previous_elbow = elbow.copy()
print("PREP_AUDIT MIN_RIGHT_OUT", round(minimum_out[0], 3),
      "FRAME", minimum_out[1], "MAX_ELBOW_TRAVEL_PER_FRAME",
      round(maximum_step[0], 3), "FRAME", maximum_step[1])
