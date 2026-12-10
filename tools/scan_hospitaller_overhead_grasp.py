"""Find feasible tucked elbows while retaining the overhead sword contacts."""

import json
import math
import os
import sys

import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hospitaller_torso_proxy import TorsoProxy
from hospitaller_helmet_proxy import HelmetProxy

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out", "hospitaller-trial")
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-overhead-body-led-v4.blend"))
rig, scene = bpy.data.objects["Templar"], bpy.context.scene
pivot, grip, blade = [bpy.data.objects[n] for n in ("Combat recovery rigid sword", "SwordGrip_low", "SwordBlade_low")]
scene.frame_set(40)
center = sum((grip.matrix_world @ v.co for v in grip.data.vertices), Vector()) / len(grip.data.vertices)
tip = max((blade.matrix_world @ v.co for v in blade.data.vertices), key=lambda p: (p - center).length)
start_q = pivot.matrix_world.to_quaternion()
axis_local = start_q.inverted() @ (tip - center).normalized()
refs = {}
for side in ("Right", "Left"):
    arm, fore, hand = [rig.pose.bones["mixamorig:" + side + p] for p in ("Arm", "ForeArm", "Hand")]
    q = (rig.matrix_world @ hand.matrix).to_quaternion()
    refs[side] = dict(l1=(rig.matrix_world.to_3x3() @ (arm.tail - arm.head)).length,
                      l2=(rig.matrix_world.to_3x3() @ (fore.tail - fore.head)).length,
                      palm=q.inverted() @ (rig.matrix_world.to_3x3() @ (hand.head - hand.tail)),
                      contact=start_q.inverted() @ (rig.matrix_world @ hand.tail - center),
                      hand=start_q.inverted() @ q)
torso, helmet = TorsoProxy(bpy.data.objects["Body"]), HelmetProxy(bpy.data.objects["Helmet"])
rows = []
for frame in (44, 46, 48, 50, 52, 56):
    scene.frame_set(frame)
    torso.update()
    helmet.update()
    center, weapon_q = pivot.matrix_world.translation.copy(), pivot.matrix_world.to_quaternion()
    axis = weapon_q @ axis_local
    for side, sign in (("Right", -1), ("Left", 1)):
        arm = rig.pose.bones["mixamorig:" + side + "Arm"]
        shoulder, ref = rig.matrix_world @ arm.head, refs[side]
        guide = shoulder + Vector((-sign * .15, -.6, -.6))
        choices = []
        for roll in range(-100, 101, 2):
            turn = Quaternion(axis, math.radians(roll))
            q = turn @ weapon_q @ ref["hand"]
            contact = center + turn @ (weapon_q @ ref["contact"])
            wrist = contact + q @ ref["palm"]
            delta = wrist - shoulder
            distance, direction = delta.length, delta.normalized()
            if not abs(ref["l1"] - ref["l2"]) < distance < ref["l1"] + ref["l2"]:
                continue
            along = (ref["l1"] ** 2 - ref["l2"] ** 2 + distance ** 2) / (2 * distance)
            origin = shoulder + direction * along
            radius = math.sqrt(max(0, ref["l1"] ** 2 - along ** 2))
            radial = direction.cross(Vector((0, 0, 1))).normalized() * radius
            for sweep in range(0, 360, 4):
                elbow = origin + Quaternion(direction, math.radians(sweep)) @ radial
                bend = math.degrees((wrist - elbow).angle(q @ Vector((0, 1, 0))))
                if bend > 35.01:
                    continue
                outward = max(0, sign * (elbow.x - shoulder.x))
                score = (elbow - guide).length_squared * 50 + outward ** 2 * 250 + roll * roll * .002
                choices.append((score, roll, elbow, wrist, q, contact, bend))
        choices.sort(key=lambda n: n[0])
        valid = []
        for score, roll, elbow, wrist, q, contact, bend in choices:
            clear = torso.arm_clearance(shoulder, elbow, wrist)
            head_clear = helmet.limb_clearance(shoulder, elbow, wrist, contact)
            cost = score + max(0, .02 - clear) ** 2 * 100000 + max(0, .01 - head_clear) ** 2 * 100000
            valid.append((cost, roll, tuple(elbow - shoulder), bend, clear, head_clear))
            if len(valid) >= 150:
                break
        best = sorted(valid)[:3]
        row = dict(frame=frame, side=side, shoulder=tuple(shoulder), current=tuple(rig.matrix_world @ arm.tail - shoulder), best=best)
        rows.append(row)
        print("OVERHEAD_GRASP_SCAN", json.dumps(row))
with open(os.path.join(OUT, "overhead-compact-grasp-scan.json"), "w", encoding="utf-8") as handle:
    json.dump(rows, handle, indent=2)
