"""Track elbow continuity, wrist swing, and blade travel through a cut."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.environ.get("CUT_SCENE") or os.path.join(
    ROOT, "out", "hospitaller-trial",
    "hospitaller-connected-overhead-cut-v3.blend")
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]
helmet = bpy.data.objects["Helmet"]
right_shoulder = rig.pose.bones["mixamorig:RightShoulder"]
left_shoulder = rig.pose.bones["mixamorig:LeftShoulder"]
right_arm = rig.pose.bones["mixamorig:RightArm"]
load_frame = int(os.environ.get("CUT_LOAD_FRAME", "0"))
previous = {}
previous_tip_z = None
max_elbow_step = (0.0, None, None)
max_tip_rise = (0.0, None)
max_load_tip_drop = (0.0, None)
load_start_tip_z = None
load_tip_z = None
min_tip_height = (float("inf"), None)
min_right_out = (float("inf"), None)
max_wrist_swing = (0.0, None, None)
max_right_bend = (0.0, None)
min_hand_clearance = (float("inf"), None)
for frame in range(34, min(scene.frame_end, 60) + 1):
    scene.frame_set(frame)
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - center).length)
    if frame == 34:
        load_start_tip_z = tip.z
    if frame == load_frame:
        load_tip_z = tip.z
    if tip.z < min_tip_height[0]:
        min_tip_height = (tip.z, frame)
    if previous_tip_z is not None and load_frame and frame <= load_frame:
        drop = previous_tip_z - tip.z
        if drop > max_load_tip_drop[0]:
            max_load_tip_drop = (drop, frame)
    if previous_tip_z is not None and frame > (load_frame or 38):
        rise = tip.z - previous_tip_z
        if rise > max_tip_rise[0]:
            max_tip_rise = (rise, frame)
    previous_tip_z = tip.z
    shoulder_r = rig.matrix_world @ right_shoulder.head
    shoulder_l = rig.matrix_world @ left_shoulder.head
    elbow_r = rig.matrix_world @ right_arm.tail
    outward = (elbow_r - shoulder_r).dot(
        (shoulder_r - shoulder_l).normalized())
    if outward < min_right_out[0]:
        min_right_out = (outward, frame)
    if load_frame:
        evaluated = helmet.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = evaluated.to_mesh()
        vertices = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
        lo = Vector(tuple(min(vertex[axis] for vertex in vertices)
                          for axis in range(3)))
        hi = Vector(tuple(max(vertex[axis] for vertex in vertices)
                          for axis in range(3)))
        evaluated.to_mesh_clear()
    sides = []
    for side in ("Right", "Left"):
        upper = rig.pose.bones[f"mixamorig:{side}Arm"]
        fore = rig.pose.bones[f"mixamorig:{side}ForeArm"]
        hand = rig.pose.bones[f"mixamorig:{side}Hand"]
        elbow_world = rig.matrix_world @ fore.head
        elbow_bend = math.degrees((upper.tail - upper.head).angle(
            fore.tail - fore.head))
        if side == "Right" and elbow_bend > max_right_bend[0]:
            max_right_bend = (elbow_bend, frame)
        if load_frame:
            clearance = min(Vector(tuple(max(lo[axis] - point[axis], 0,
                                              point[axis] - hi[axis])
                                         for axis in range(3))).length
                            for point in (rig.matrix_world @ hand.head,
                                          rig.matrix_world @ hand.tail))
            if clearance < min_hand_clearance[0]:
                min_hand_clearance = (clearance, frame)
        relative = hand.parent.matrix.inverted() @ hand.matrix
        rest = hand.parent.bone.matrix_local.inverted() @ hand.bone.matrix_local
        rotation = (rest.inverted() @ relative).to_quaternion()
        twist = Quaternion((rotation.w, 0, rotation.y, 0)).normalized()
        wrist = math.degrees((rotation @ twist.inverted()).angle)
        movement = (elbow_world - previous[side]).length if side in previous else 0
        if movement > max_elbow_step[0]:
            max_elbow_step = (movement, frame, side)
        if wrist > max_wrist_swing[0]:
            max_wrist_swing = (wrist, frame, side)
        previous[side] = elbow_world.copy()
        sides.append((side, tuple(round(v, 2) for v in elbow_world),
                      round(movement, 2), round(elbow_bend), round(wrist)))
    print("PATH", frame, "GRIP", tuple(round(v, 2) for v in center),
          "TIP", tuple(round(v, 2) for v in tip), "ARMS", sides)

print("CUT_AUDIT", "MAX_ELBOW_STEP", tuple(round(v, 3) if isinstance(v, float)
                                            else v for v in max_elbow_step),
      "MAX_TIP_RISE", tuple(round(v, 3) if isinstance(v, float)
                            else v for v in max_tip_rise),
      "MAX_LOAD_TIP_DROP", tuple(round(v, 3) if isinstance(v, float)
                                 else v for v in max_load_tip_drop),
      "LOAD_RISE", round(load_tip_z - load_start_tip_z, 3)
      if load_frame else None,
      "MIN_TIP_HEIGHT", tuple(round(v, 3) if isinstance(v, float)
                              else v for v in min_tip_height),
      "MIN_RIGHT_OUT", tuple(round(v, 3) if isinstance(v, float)
                             else v for v in min_right_out),
      "MAX_RIGHT_BEND", tuple(round(v, 1) if isinstance(v, float)
                              else v for v in max_right_bend),
      "MIN_HAND_CLEARANCE", tuple(round(v, 3) if isinstance(v, float)
                                  else v for v in min_hand_clearance),
      "MAX_WRIST_SWING", tuple(round(v, 1) if isinstance(v, float)
                               else v for v in max_wrist_swing))
if (max_elbow_step[0] > 0.5 or max_tip_rise[0] > 0.03
        or max_load_tip_drop[0] > 0.03
        or min_tip_height[0] < 0.2 or max_wrist_swing[0] > 100
        or (load_frame and (min_right_out[0] < 0.12
                            or load_tip_z - load_start_tip_z < 1.0
                            or max_right_bend[0] > 140
                            or min_hand_clearance[0] < 0.04))):
    raise RuntimeError("Cut path failed the continuity sanity check")
