"""Replace wrist-steered overhead descent with a body-led sagittal cut."""

import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hospitaller_torso_proxy import TorsoProxy
from hospitaller_helmet_proxy import HelmetProxy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = "hospitaller-overhead-combat-loop-v1"
PREFIX = os.environ.get("OVERHEAD_BODY_PREFIX", "hospitaller-overhead-body-led-v3-rebuild")
CAP = float(os.environ.get("OVERHEAD_WRIST_CAP", "35"))
PITCH = float(os.environ.get("OVERHEAD_BODY_PITCH", "18"))
TUCK = float(os.environ.get("OVERHEAD_ELBOW_TUCK", "1"))
DIRECT_READY = os.environ.get("OVERHEAD_DIRECT_READY", "1") != "0"
COMPACT = os.environ.get("OVERHEAD_COMPACT_ELBOWS", "0") != "0"
FINISH = Vector(tuple(float(v) for v in os.environ.get("OVERHEAD_FINISH", "0,-0.95,2.0").split(",")))


def ease(t):
    t = max(0, min(1, t))
    return t ** 3 * (10 - 15 * t + 6 * t * t)


def geometry():
    grip, blade = bpy.data.objects["SwordGrip_low"], bpy.data.objects["SwordBlade_low"]
    center = sum((grip.matrix_world @ v.co for v in grip.data.vertices), Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ v.co for v in blade.data.vertices), key=lambda p: (p - center).length)
    return center, tip


def rotate(bone, world_q):
    parent = (rig.matrix_world @ bone.parent.matrix).to_quaternion() if bone.parent else rig.matrix_world.to_quaternion()
    rest = ((bone.parent.bone.matrix_local.inverted() @ bone.bone.matrix_local)
            if bone.parent else bone.bone.matrix_local).to_quaternion()
    bone.rotation_mode = "QUATERNION"
    bone.rotation_quaternion = (parent @ rest).inverted() @ world_q
    bpy.context.view_layer.update()


def circle(shoulder, wrist, ref, guide, hand_q=None):
    delta = wrist - shoulder
    distance = delta.length
    if not abs(ref["l1"] - ref["l2"]) + .000001 < distance < ref["l1"] + ref["l2"]:
        return None
    direction = delta.normalized()
    along = (ref["l1"] ** 2 - ref["l2"] ** 2 + distance ** 2) / (2 * distance)
    center = shoulder + direction * along
    radius = math.sqrt(max(0, ref["l1"] ** 2 - along ** 2))
    desired = guide - center
    desired -= direction * desired.dot(direction)
    if hand_q is None:
        return center + desired.normalized() * radius
    y = hand_q @ Vector((0, 1, 0))
    radial = -y + direction * y.dot(direction)
    if radial.length < .000001 or radius < .000001:
        return None
    cosine = (ref["l2"] * math.cos(math.radians(CAP)) - (distance - along) * y.dot(direction)) / (radius * radial.length)
    if cosine > 1.00001:
        return None
    radial.normalize()
    limit = math.acos(max(-1, min(1, cosine)))
    angle = math.atan2(direction.dot(radial.cross(desired)), radial.dot(desired))
    return center + Quaternion(direction, max(-limit, min(limit, angle))) @ radial * radius


def calibration(parts):
    refs = {}
    for side in ("Right", "Left"):
        upper, lower, distal = [rig.pose.bones["mixamorig:" + side + p] for p in parts]
        a, b = [rig.matrix_world.to_3x3() @ (bone.tail - bone.head) for bone in (upper, lower)]
        hinge = a.normalized().cross(b.normalized()).normalized()
        q = (rig.matrix_world @ distal.matrix).to_quaternion()
        refs[side] = dict(l1=a.length, l2=b.length,
            upper=(Matrix((hinge, a.normalized(), hinge.cross(a.normalized()))) @ (rig.matrix_world @ upper.matrix).to_3x3()).to_quaternion(),
            lower=(Matrix((hinge, b.normalized(), hinge.cross(b.normalized()))) @ (rig.matrix_world @ lower.matrix).to_3x3()).to_quaternion(),
            fore_hand=q.inverted() @ (rig.matrix_world @ lower.matrix).to_quaternion(),
            palm=q.inverted() @ (rig.matrix_world.to_3x3() @ (distal.head - distal.tail)),
            hand_q=q, contact=rig.matrix_world @ distal.tail,
            elbow=rig.matrix_world @ upper.tail,
            shoulder=rig.matrix_world @ upper.head,
            upper_q=(rig.matrix_world @ upper.matrix).to_quaternion(),
            distal_length=(rig.matrix_world.to_3x3() @ (distal.tail - distal.head)).length,
            foot=(rig.matrix_world @ distal.matrix).copy())
    return refs


def key_pose(frame):
    for obj in (rig, pivot):
        obj.rotation_mode = "QUATERNION"
        name = "object:" + obj.name
        if name in last_q and obj.rotation_quaternion.dot(last_q[name]) < 0:
            obj.rotation_quaternion.negate()
        last_q[name] = obj.rotation_quaternion.copy()
        for path in ("location", "rotation_quaternion", "scale"):
            obj.keyframe_insert(data_path=path, frame=frame)
    for bone in ordered:
        bone.rotation_mode = "QUATERNION"
        if bone.name in last_q and bone.rotation_quaternion.dot(last_q[bone.name]) < 0:
            bone.rotation_quaternion.negate()
        last_q[bone.name] = bone.rotation_quaternion.copy()
        for path in ("location", "rotation_quaternion", "scale"):
            bone.keyframe_insert(data_path=path, frame=frame)


bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, SOURCE + ".blend"))
scene, rig = bpy.context.scene, bpy.data.objects["Templar"]
pivot = bpy.data.objects["Combat recovery rigid sword"]
scene.frame_set(12)
ready_center, ready_tip = geometry()
ready_q = pivot.matrix_world.to_quaternion()
ready_arms, ready_legs = calibration(("Arm", "ForeArm", "Hand")), calibration(("UpLeg", "Leg", "Foot"))
canonical_root = rig.matrix_world.copy()
canonical_basis = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
scene.frame_set(90)
ready_legs = calibration(("UpLeg", "Leg", "Foot"))
if not DIRECT_READY:
    ready_center, ready_tip = geometry()
    ready_q = pivot.matrix_world.to_quaternion()
    ready_arms = calibration(("Arm", "ForeArm", "Hand"))
scene.frame_set(40)
start_center, start_tip = geometry()
start_q = pivot.matrix_world.to_quaternion()
start_arms, start_legs = calibration(("Arm", "ForeArm", "Hand")), calibration(("UpLeg", "Leg", "Foot"))
axis_local = start_q.inverted() @ (start_tip - start_center).normalized()
finish_axis = Vector((0, -.8, -.6))
sweep = math.atan2(finish_axis.z, finish_axis.y) - math.atan2((start_tip - start_center).z, (start_tip - start_center).y)
while sweep < 0:
    sweep += 2 * math.pi
# X-positive rotates the raised blade forward and down in one uninterrupted arc.
finish_q = Quaternion((1, 0, 0), sweep) @ start_q
ordered = sorted(rig.pose.bones, key=lambda b: len(b.parent_recursive))
data = {}
for tick in range(160, 513 if DIRECT_READY else 361):
    frame = tick / 4
    scene.frame_set(int(frame), subframe=frame % 1)
    data[frame] = dict(root=rig.matrix_world.copy(), basis={b.name: b.matrix_basis.copy() for b in ordered},
        feet={side: dict(anchor=rig.matrix_world @ rig.pose.bones["mixamorig:" + side + "Foot"].tail,
                         guide=rig.matrix_world @ rig.pose.bones["mixamorig:" + side + "UpLeg"].tail)
              for side in ("Right", "Left")})
torso, helmet = TorsoProxy(bpy.data.objects["Body"]), HelmetProxy(bpy.data.objects["Helmet"])
last_q, report = {}, []
last_upper = {side: ref["upper_q"].copy() for side, ref in start_arms.items()}
elbow_history = {side: [ref["elbow"].copy(), ref["elbow"].copy()] for side, ref in start_arms.items()}
held_fit = {}
last_roll = {side: 0 for side in start_arms}
for frame, original in data.items():
    if frame == 40 or (frame == 90 and not DIRECT_READY):
        continue
    scene.frame_set(int(frame), subframe=frame % 1)
    if frame >= 90:
        # Finish the recovery once; the inherited second hilt dip looked like a twitch.
        rig.matrix_world = canonical_root
        for bone in ordered:
            bone.matrix_basis = canonical_basis[bone.name]
        pivot.matrix_world = Matrix.LocRotScale(ready_center, ready_q, Vector((1, 1, 1)))
        key_pose(frame)
        continue
    rig.matrix_world = original["root"]
    for bone in ordered:
        bone.matrix_basis = original["basis"][bone.name]
    drive, recover = ease((frame - 40) / 16), ease((frame - 64) / 26)
    strength = drive * (1 - recover)
    launch = math.sin(math.pi * ease((frame - 40) / 8)) if frame <= 48 else 0
    rig.location += Vector((0, -.12 * strength - .10 * launch, -.05 * strength))
    bpy.context.view_layer.update()
    for part, share in (("Hips", .25), ("Spine1", .5), ("Spine2", .25)):
        bone = rig.pose.bones["mixamorig:" + part]
        rotate(bone, Quaternion((1, 0, 0), math.radians(PITCH * share * strength)) @ (rig.matrix_world @ bone.matrix).to_quaternion())
    head = rig.pose.bones["mixamorig:Head"]
    rotate(head, Quaternion((1, 0, 0), math.radians(-PITCH * .6 * strength)) @ (rig.matrix_world @ head.matrix).to_quaternion())
    if frame <= 64:
        center = start_center.lerp(FINISH, drive) + Vector((0, -.8 * math.sin(math.pi * drive) * (1 - drive) - .20 * launch, -.55 * math.sin(math.pi * drive)))
        weapon_q = Quaternion((1, 0, 0), sweep * drive) @ start_q
    else:
        center = FINISH.lerp(ready_center, recover) + Vector((0, -.30 * math.sin(math.pi * recover), .12 * math.sin(math.pi * recover)))
        weapon_q = finish_q.slerp(ready_q, recover)
    axis = weapon_q @ axis_local
    torso.update()
    helmet.update()
    for side in ("Right", "Left"):
        arm, fore, hand = [rig.pose.bones["mixamorig:" + side + p] for p in ("Arm", "ForeArm", "Hand")]
        ref, goal = start_arms[side], ready_arms[side]
        old_contact = start_q.inverted() @ (ref["contact"] - start_center)
        new_contact = ready_q.inverted() @ (goal["contact"] - ready_center)
        along = old_contact.dot(axis_local) * (1 - recover) + new_contact.dot(axis_local) * recover
        radial = (old_contact - axis_local * old_contact.dot(axis_local)).lerp(new_contact - axis_local * new_contact.dot(axis_local), recover).normalized()
        radius = (old_contact - axis_local * old_contact.dot(axis_local)).length * (1 - recover) + (new_contact - axis_local * new_contact.dot(axis_local)).length * recover
        offset = weapon_q @ (axis_local * along + radial * radius)
        nominal = weapon_q @ (start_q.inverted() @ ref["hand_q"]).slerp(ready_q.inverted() @ goal["hand_q"], recover)
        shoulder = rig.matrix_world @ arm.head
        pole = Quaternion((1, 0, 0), math.radians(80 * drive)) @ (ref["elbow"] - ref["shoulder"])
        opening = ease((frame - 40) / 4)
        tuck = TUCK * ease((drive - (.10 if COMPACT else .2)) / (.55 if COMPACT else .65))
        width = .30 * (1 - tuck) + (-.15 if COMPACT else .08) * tuck
        pole.x = pole.x * (1 - opening) + (-width if side == "Right" else width) * opening
        pole.z -= (.20 + (.50 if COMPACT else .12) * tuck) * drive
        if COMPACT:
            # Drop the elbows with the hilt rather than carrying the guard's flared pole down.
            down = Vector((.15 if side == "Right" else -.15, -.60, -.60))
            pole = pole.lerp(down, ease((frame - 40) / 6))
        guide = (shoulder + pole).lerp(goal["elbow"], recover)
        # A narrow roll search preserves the grasp instead of flicking the wrist.
        limit = (40 if COMPACT else 8) * math.sin(math.pi * (drive * .6 + recover * .4))
        solver_guide = guide
        if COMPACT:
            following = .25 + .75 * ease((frame - 84) / 6)
            solver_guide = elbow_history[side][-1].lerp(guide, following)
        def candidate(roll):
            turn = Quaternion(axis, math.radians(roll))
            q = turn @ nominal
            palm = center + axis * along + turn @ (offset - axis * along)
            wrist = palm + q @ ref["palm"]
            elbow = circle(shoulder, wrist, ref, solver_guide, q)
            if elbow is None:
                return None
            clear = torso.arm_clearance(shoulder, elbow, wrist)
            head_clear = helmet.limb_clearance(shoulder, elbow, wrist, palm)
            cost = (elbow - guide).length_squared * 50 + roll * roll * (.002 if COMPACT else .05) + max(0, .02 - clear) ** 2 * 100000 + max(0, .01 - head_clear) ** 2 * 100000
            if COMPACT:
                outward = max(0, (-1 if side == "Right" else 1) * (elbow.x - shoulder.x))
                cost += outward ** 2 * 250 + (roll - last_roll[side]) ** 2 * 3
            return cost, elbow, wrist, q, clear, head_clear, roll
        low_bound, high_bound = -limit, limit
        if COMPACT:
            low_bound = max(low_bound, last_roll[side] - 1.25)
            high_bound = min(high_bound, last_roll[side] + 1.25)
            if low_bound > high_bound:
                low_bound = high_bound = max(-limit, min(limit, last_roll[side]))
        spacing = (high_bound - low_bound) / 32
        seeds = [(low_bound + spacing * i, candidate(low_bound + spacing * i)) for i in range(33)]
        seeds = [(r, n) for r, n in seeds if n is not None]
        nodes = [n for r, n in seeds]
        if not nodes:
            raise RuntimeError(f"No {CAP}-degree wrist solution at {frame} {side}; center={tuple(center)}, shoulder={tuple(shoulder)}")
        seed = min(seeds, key=lambda pair: pair[1][0])[0]
        low, high = max(low_bound, seed - spacing), min(high_bound, seed + spacing)
        for _ in range(22):
            a, b = low + (high - low) / 3, high - (high - low) / 3
            na, nb = candidate(a), candidate(b)
            if (na[0] if na else 1e12) < (nb[0] if nb else 1e12):
                high = b
            else:
                low = a
        refined = candidate((low + high) / 2)
        if refined:
            nodes.append(refined)
        _, elbow, wrist, q, clear, head_clear, roll = min(nodes, key=lambda n: n[0])
        if COMPACT and 56 < frame <= 64:
            elbow, wrist, q, clear, head_clear, roll = held_fit[side]
        elif frame == 56:
            held_fit[side] = (elbow.copy(), wrist.copy(), q.copy(), clear, head_clear, roll)
        elbow_history[side] = [elbow_history[side][-1], elbow.copy()]
        last_roll[side] = roll
        upper, lower = (elbow - shoulder).normalized(), (wrist - elbow).normalized()
        hinge = upper.cross(lower).normalized()
        cal = ref["upper"].slerp(goal["upper"], drive * .6 + recover * .4).to_matrix()
        upper_q = (Matrix((hinge, upper, hinge.cross(upper))).transposed() @ cal).to_quaternion()
        previous = last_upper[side]
        if 56 < frame <= 64:
            upper_q = previous.copy()
        else:
            # A nearly straight elbow is a weak roll reference; transport shoulder roll smoothly.
            transport = (previous @ Vector((0, 1, 0))).rotation_difference(upper) @ previous
            twist = transport.inverted() @ upper_q
            angle = (2 * math.atan2(twist.y, twist.w) + math.pi) % (2 * math.pi) - math.pi
            step = math.radians(3)
            upper_q = Quaternion(upper, max(-step, min(step, angle))) @ transport
        last_upper[side] = upper_q.copy()
        fore_q = q @ ref["fore_hand"].slerp(goal["fore_hand"], recover)
        fore_q = (fore_q @ Vector((0, 1, 0))).rotation_difference(lower) @ fore_q
        for bone, rotation in ((arm, upper_q), (fore, fore_q), (hand, q)):
            rotate(bone, rotation)
        if ((rig.matrix_world @ hand.tail) - (wrist - q @ ref["palm"])).length > .0001:
            raise RuntimeError(f"Reconstructed palm left its handle at {frame} {side}")
        report.append(dict(frame=frame, side=side, wrist=math.degrees(lower.angle(q @ Vector((0, 1, 0)))), torso=clear, helmet=head_clear, roll=roll))
    for side in ("Right", "Left"):
        upper_bone, lower_bone, foot = [rig.pose.bones["mixamorig:" + side + p] for p in ("UpLeg", "Leg", "Foot")]
        ref, goal = start_legs[side], ready_legs[side]
        shoulder = rig.matrix_world @ upper_bone.head
        foot_q = ref["foot"].to_quaternion().slerp(goal["foot"].to_quaternion(), drive)
        wrist = original["feet"][side]["anchor"] - foot_q @ Vector((0, ref["distal_length"], 0))
        knee = circle(shoulder, wrist, ref, original["feet"][side]["guide"])
        if knee is None:
            raise RuntimeError(f"Leg cannot reach its planted foot at {frame}")
        a, b = (knee - shoulder).normalized(), (wrist - knee).normalized()
        hinge = a.cross(b).normalized()
        weight = drive * .6 + recover * .4
        for bone, direction, key in ((upper_bone, a, "upper"), (lower_bone, b, "lower")):
            q = (Matrix((hinge, direction, hinge.cross(direction))).transposed() @ ref[key].slerp(goal[key], weight).to_matrix()).to_quaternion()
            rotate(bone, q)
        # Use the world foot orientation captured at the overhead guard, then level it.
        rotate(foot, foot_q)
    pivot.matrix_world = Matrix.LocRotScale(center, weapon_q, Vector((1, 1, 1)))
    key_pose(frame)
for obj in (rig, pivot):
    for layer in obj.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation = "LINEAR"
scene["overhead_body_source"] = SOURCE
scene["overhead_body_wrist_cap"] = CAP
scene["overhead_body_pitch"] = PITCH
scene["overhead_body_review"] = "Body-led overhead trial, not installed"
scene["overhead_body_ready_hold_start"] = 90 if DIRECT_READY else 116
scene["overhead_body_elbow_tuck"] = TUCK
scene["overhead_body_compact_elbows"] = COMPACT
scene.frame_set(128)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, PREFIX + ".blend"))
with open(os.path.join(OUT, PREFIX + "-fit.json"), "w", encoding="utf-8") as handle:
    json.dump(report, handle, indent=2)
print("OVERHEAD_BODY_SAVED", PREFIX, "sweep", math.degrees(sweep))
