"""Check thrust contact, reach, planted feet, closure and continuous motion."""

import json
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hospitaller_torso_proxy import TorsoProxy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
PREFIX = os.environ.get("THRUST_PREFIX", "hospitaller-thrust-v2")
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-following-gaze-guard-trial.blend"))
bpy.context.scene.frame_set(12)
rig = bpy.data.objects["Templar"]
ready = {bone.name: (rig.matrix_world @ bone.matrix).copy() for bone in rig.pose.bones}


def geometry():
    grip, blade = bpy.data.objects["SwordGrip_low"], bpy.data.objects["SwordBlade_low"]
    center = sum((grip.matrix_world @ v.co for v in grip.data.vertices), Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ v.co for v in blade.data.vertices), key=lambda p: (p - center).length)
    return center, tip, (tip - center).normalized()


center, _, axis = geometry()
contacts = {}
for side in ("Right", "Left"):
    offset = rig.matrix_world @ rig.pose.bones["mixamorig:" + side + "Hand"].tail - center
    along = offset.dot(axis)
    contacts[side] = along, (offset - axis * along).length
feet = {side: bpy.data.objects[side + " planted foot target"].location.copy() for side in contacts}
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, PREFIX + ".blend"))
scene, rig = bpy.context.scene, bpy.data.objects["Templar"]
torso = TorsoProxy(bpy.data.objects["Body"])
summary = dict(socket_error=0, handle_axial_error=0, handle_radial_error=0,
               maximum_wrist_bend=0, minimum_elbow_bend=180, maximum_elbow_bend=0,
               torso_clearance=math.inf, maximum_elbow_step=0, maximum_hand_step=0,
               endpoint_error=0, endpoint_angle=0, sole_angle=0)
previous, stages = {}, {}
for sample in range(4, 96 * 4 + 1):
    frame = sample / 4
    scene.frame_set(int(frame), subframe=frame % 1)
    torso.update()
    center, tip, axis = geometry()
    if frame in (12, 34, 56, 96):
        stages[str(frame)] = dict(center=tuple(center), tip=tuple(tip), axis=tuple(axis),
                                 root=tuple(rig.location),
                                 feet={side: tuple(bpy.data.objects[side + " planted foot target"].location - feet[side]) for side in contacts})
    for side in contacts:
        arm, fore, hand, foot = (rig.pose.bones["mixamorig:" + side + p] for p in ("Arm", "ForeArm", "Hand", "Foot"))
        shoulder, elbow, wrist, tail = (rig.matrix_world @ p for p in (arm.head, arm.tail, hand.head, hand.tail))
        offset = tail - center
        along = offset.dot(axis)
        summary["handle_axial_error"] = max(summary["handle_axial_error"], abs(along - contacts[side][0]))
        summary["handle_radial_error"] = max(summary["handle_radial_error"], abs((offset - axis * along).length - contacts[side][1]))
        summary["socket_error"] = max(summary["socket_error"], (arm.tail - fore.head).length,
                                      (fore.tail - hand.head).length, (arm.head - arm.parent.tail).length)
        summary["maximum_wrist_bend"] = max(summary["maximum_wrist_bend"], math.degrees((wrist - elbow).angle(tail - wrist)))
        bend = math.degrees((elbow - shoulder).angle(wrist - elbow))
        summary["minimum_elbow_bend"] = min(summary["minimum_elbow_bend"], bend)
        summary["maximum_elbow_bend"] = max(summary["maximum_elbow_bend"], bend)
        clearance = torso.arm_clearance(shoulder, elbow, wrist)
        if clearance < summary["torso_clearance"]:
            summary["torso_clearance"] = clearance
            summary["worst_torso_frame"] = frame
            summary["worst_torso_side"] = side
        q = (rig.matrix_world @ hand.matrix).to_quaternion()
        if side in previous:
            old_elbow, old_q = previous[side]
            step = (elbow - old_elbow).length
            if step > summary["maximum_elbow_step"]:
                summary["maximum_elbow_step"] = step
                summary["worst_elbow_step_frame"] = frame
                summary["worst_elbow_step_side"] = side
            angle = q.rotation_difference(old_q).angle
            step = math.degrees(min(angle, 2 * math.pi - angle))
            if step > summary["maximum_hand_step"]:
                summary["maximum_hand_step"] = step
                summary["worst_hand_step_frame"] = frame
                summary["worst_hand_step_side"] = side
        previous[side] = elbow.copy(), q
        angle = (rig.matrix_world @ foot.matrix).to_quaternion().rotation_difference(ready[foot.name].to_quaternion()).angle
        summary["sole_angle"] = max(summary["sole_angle"], math.degrees(min(angle, 2 * math.pi - angle)))
    if frame in (1, 96):
        for bone in rig.pose.bones:
            matrix = rig.matrix_world @ bone.matrix
            summary["endpoint_error"] = max(summary["endpoint_error"], (matrix.translation - ready[bone.name].translation).length)
            angle = matrix.to_quaternion().rotation_difference(ready[bone.name].to_quaternion()).angle
            summary["endpoint_angle"] = max(summary["endpoint_angle"], math.degrees(min(angle, 2 * math.pi - angle)))
print("THRUST_AUDIT", json.dumps({"summary": summary, "stages": stages}, indent=2))
with open(os.path.join(OUT, PREFIX + "-audit.json"), "w") as handle:
    json.dump({"summary": summary, "stages": stages}, handle, indent=2)
if os.environ.get("THRUST_ENFORCE") == "1":
    if (summary["socket_error"] > .0001 or summary["handle_axial_error"] > .001
            or summary["handle_radial_error"] > .001 or summary["maximum_wrist_bend"] > 35.3
            or summary["minimum_elbow_bend"] < 15 or summary["maximum_elbow_bend"] > 145
            or summary["torso_clearance"] < .01 or summary["maximum_elbow_step"] > .10
            or summary["maximum_hand_step"] > 10 or summary["endpoint_error"] > .001
            or summary["endpoint_angle"] > .2 or summary["sole_angle"] > 1):
        raise RuntimeError("Thrust failed geometric or continuity screening")
    print("THRUST_AUDIT PASS (not anatomical, cloth, or in-game certification)")
