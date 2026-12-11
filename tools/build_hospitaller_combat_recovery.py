"""Inspect and append combat-ready recovery without changing source attacks."""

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
READY = "hospitaller-following-gaze-guard-trial"
ATTACKS = {
    "overhead": "hospitaller-hand-driven-overhead-strike-trial",
    "diagonal-right": "hospitaller-shoulder-led-cut-v2",
    "diagonal-left": "hospitaller-left-tucked-swing-v10",
    "thrust-left": "hospitaller-left-guard-low-thrust-v10",
    "thrust-right": "hospitaller-right-smooth-elbow-v20",
}


def capture():
    rig = bpy.data.objects["Templar"]
    grip, blade = bpy.data.objects["SwordGrip_low"], bpy.data.objects["SwordBlade_low"]
    center = sum((grip.matrix_world @ v.co for v in grip.data.vertices), Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ v.co for v in blade.data.vertices), key=lambda p: (p - center).length)
    return dict(root=rig.matrix_world.copy(), center=center, tip=tip,
                bones={b.name: (rig.matrix_world @ b.matrix).copy() for b in rig.pose.bones})


def drift(a, b):
    positions = [(a["bones"][name].translation - matrix.translation).length for name, matrix in b["bones"].items()]
    rotations = []
    for name, matrix in b["bones"].items():
        angle = a["bones"][name].to_quaternion().rotation_difference(matrix.to_quaternion()).angle
        rotations.append(math.degrees(min(angle, 2 * math.pi - angle)))
    return dict(bone_position=max(positions), bone_angle=max(rotations),
                weapon=max((a[key] - b[key]).length for key in ("center", "tip")),
                root=(a["root"].translation - b["root"].translation).length)


bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, READY + ".blend"))
bpy.context.scene.frame_set(12)
ready = capture()
inspection = {}
for label, source in ATTACKS.items():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, source + ".blend"))
    scene, rig = bpy.context.scene, bpy.data.objects["Templar"]
    rows = {}
    for frame in (1, 12, 56, 64, 74, 90, 96):
        scene.frame_set(frame)
        pose = capture()
        rows[frame] = dict(drift=drift(pose, ready), center=tuple(pose["center"]), tip=tuple(pose["tip"]))
    inspection[label] = dict(source=source, frames=(scene.frame_start, scene.frame_end), samples=rows,
        pivots=[obj.name for obj in bpy.data.objects if obj.type == "EMPTY" and ("sword" in obj.name.lower() or "foot" in obj.name.lower())],
        arm_constraints={b.name: [(c.name, c.type, c.influence) for c in b.constraints]
                         for b in rig.pose.bones if b.name.endswith(("ForeArm", "Hand", "Foot"))})
with open(os.path.join(OUT, "combat-recovery-inspection.json"), "w", encoding="utf-8") as handle:
    json.dump(inspection, handle, indent=2)
print("COMBAT_RECOVERY_INSPECTION", json.dumps({k: v["samples"][96]["drift"] for k, v in inspection.items()}))
if os.environ.get("RECOVERY_BUILD") != "1":
    sys.exit(0)


def ease(t):
    t = max(0, min(1, t))
    return t ** 3 * (10 - 15 * t + 6 * t * t)


def minimum_roll(candidate, limit):
    def cost(roll):
        node = candidate(roll)
        return node[0] if node else 1e12
    seed = min((-limit + i * limit / 10 for i in range(21)), key=cost)
    low, high = max(-limit, seed - limit / 10), min(limit, seed + limit / 10)
    ratio = (math.sqrt(5) - 1) / 2
    for _ in range(24):
        left, right = high - ratio * (high - low), low + ratio * (high - low)
        if cost(left) < cost(right):
            high = right
        else:
            low = left
    return (low + high) / 2


def state():
    pose = capture()
    pose["weapon_q"] = bpy.data.objects["SwordBlade_low"].matrix_world.to_quaternion()
    pose["parts"] = {"Sword" + p + "_low": bpy.data.objects["Sword" + p + "_low"].matrix_world.copy()
                     for p in ("Blade", "Guard", "Grip", "Pommel")}
    return pose


def snapshot(prefix, frames):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, prefix + ".blend"))
    result = {}
    for frame in frames:
        bpy.context.scene.frame_set(int(frame), subframe=frame % 1)
        result[frame] = state()
    return result


def preparation_snapshot(frames):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, READY + ".blend"))
    scene, rig = bpy.context.scene, bpy.data.objects["Templar"]
    scene.frame_set(12)
    flat = {side: (rig.matrix_world @ rig.pose.bones["mixamorig:" + side + "Foot"].matrix).to_quaternion()
            for side in ("Right", "Left")}
    result = {}
    for frame in frames:
        scene.frame_set(int(frame), subframe=frame % 1)
        for side in flat:
            target = bpy.data.objects[side + " planted foot target"]
            target.rotation_mode = "QUATERNION"
            target.rotation_quaternion = flat[side]
            rig.pose.bones["mixamorig:" + side + "Foot"].constraints["Attack planted foot"].use_rotation = True
        bpy.context.view_layer.update()
        result[frame] = state()
    return result


def blend_snapshot(a, b, amount):
    result = dict(b)
    result["root"] = interpolate_matrix(a["root"], b["root"], amount)
    result["center"] = a["center"].lerp(b["center"], amount)
    result["weapon_q"] = a["weapon_q"].slerp(b["weapon_q"], amount)
    result["bones"] = {name: interpolate_matrix(a["bones"][name], matrix, amount)
                       for name, matrix in b["bones"].items()}
    return result


def interpolate_matrix(a, b, amount):
    la, qa, sa = a.decompose()
    lb, qb, sb = b.decompose()
    return Matrix.LocRotScale(la.lerp(lb, amount), qa.slerp(qb, amount), sa.lerp(sb, amount))


def apply_snapshot(pose):
    rig.matrix_world = pose["root"]
    inverse = rig.matrix_world.inverted()
    for bone in ordered:
        args = dict(matrix=inverse @ pose["bones"][bone.name], matrix_local=bone.bone.matrix_local, invert=True)
        if bone.parent:
            args.update(parent_matrix=inverse @ pose["bones"][bone.parent.name], parent_matrix_local=bone.parent.bone.matrix_local)
        bone.matrix_basis = bone.bone.convert_local_to_pose(**args)
    bpy.context.view_layer.update()


def set_world_rotation(bone, q):
    parent = (rig.matrix_world @ bone.parent.matrix).to_quaternion()
    rest = (bone.parent.bone.matrix_local.inverted() @ bone.bone.matrix_local).to_quaternion()
    bone.rotation_mode = "QUATERNION"
    bone.rotation_quaternion = (parent @ rest).inverted() @ q
    bpy.context.view_layer.update()


def solve_circle(shoulder, wrist, l1, l2, guide, hand_q=None, cap=45):
    delta = wrist - shoulder
    distance = delta.length
    if not abs(l1 - l2) + .000001 < distance < l1 + l2:
        raise RuntimeError(f"Recovery limb is unreachable at {scene.frame_current_final}: {distance} vs {l1+l2}")
    direction = delta.normalized()
    along = (l1 * l1 - l2 * l2 + distance * distance) / (2 * distance)
    circle = shoulder + direction * along
    radius = math.sqrt(max(0, l1 * l1 - along * along))
    desired = guide - circle
    desired -= direction * desired.dot(direction)
    if hand_q is None:
        return circle + desired.normalized() * radius
    hand_y = hand_q @ Vector((0, 1, 0))
    radial = -hand_y + direction * hand_y.dot(direction)
    cosine = (l2 * math.cos(math.radians(cap)) - (distance - along) * hand_y.dot(direction)) / (radius * radial.length)
    if cosine > 1.00001:
        return None
    radial.normalize()
    limit = math.acos(max(-1, min(1, cosine)))
    angle = math.atan2(direction.dot(radial.cross(desired)), radial.dot(desired))
    return circle + Quaternion(direction, max(-limit, min(limit, angle))) @ radial * radius


def align_two_bones(upper_bone, lower_bone, distal_bone, elbow, wrist, distal_q, calibration, fore_hand=None, lower_calibration=None):
    shoulder = rig.matrix_world @ upper_bone.head
    upper, lower = (elbow - shoulder).normalized(), (wrist - elbow).normalized()
    hinge = upper.cross(lower).normalized()
    upper_q = (Matrix((hinge, upper, hinge.cross(upper))).transposed() @ calibration).to_quaternion()
    if fore_hand is None:
        lower_q = (Matrix((hinge, lower, hinge.cross(lower))).transposed() @ lower_calibration).to_quaternion()
    else:
        lower_q = distal_q @ fore_hand
        lower_q = (lower_q @ Vector((0, 1, 0))).rotation_difference(lower) @ lower_q
    for bone, q in ((upper_bone, upper_q), (lower_bone, lower_q), (distal_bone, distal_q)):
        set_world_rotation(bone, q)


def key_all(frame):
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
        q = bone.rotation_quaternion
        if bone.name in last_q and q.dot(last_q[bone.name]) < 0:
            q.negate()
        last_q[bone.name] = q.copy()
        for path in ("location", "rotation_quaternion", "scale"):
            bone.keyframe_insert(data_path=path, frame=frame)


def endpoint_reference(pose):
    apply_snapshot(pose)
    basis = {b.name: b.matrix_basis.copy() for b in ordered}
    limbs = {}
    for name in limb_refs:
        upper_bone = rig.pose.bones[name]
        lower_bone = next(b for b in upper_bone.children if b.name.endswith(("ForeArm", "Leg")))
        distal = next(b for b in lower_bone.children if b.name.endswith(("Hand", "Foot")))
        upper = rig.matrix_world.to_3x3() @ (upper_bone.tail - upper_bone.head)
        lower = rig.matrix_world.to_3x3() @ (lower_bone.tail - lower_bone.head)
        hinge = upper.normalized().cross(lower.normalized()).normalized()
        limbs[name] = dict(tail=rig.matrix_world @ upper_bone.tail,
            calibration=(Matrix((hinge, upper.normalized(), hinge.cross(upper.normalized()))) @
                         (rig.matrix_world @ upper_bone.matrix).to_3x3()).to_quaternion(),
            lower_calibration=(Matrix((hinge, lower.normalized(), hinge.cross(lower.normalized()))) @
                               (rig.matrix_world @ lower_bone.matrix).to_3x3()).to_quaternion(),
            fore_hand=(rig.matrix_world @ distal.matrix).to_quaternion().inverted() @
                      (rig.matrix_world @ lower_bone.matrix).to_quaternion())
    hands = {side: dict(q=(rig.matrix_world @ rig.pose.bones["mixamorig:" + side + "Hand"].matrix).to_quaternion(),
        contact=rig.matrix_world @ rig.pose.bones["mixamorig:" + side + "Hand"].tail,
        bend=math.degrees((rig.pose.bones["mixamorig:" + side + "ForeArm"].tail - rig.pose.bones["mixamorig:" + side + "ForeArm"].head).angle(
                         rig.pose.bones["mixamorig:" + side + "Hand"].tail - rig.pose.bones["mixamorig:" + side + "Hand"].head)))
             for side in ("Right", "Left")}
    return basis, limbs, hands


ready_state = snapshot(READY, (12,))[12]
guard = preparation_snapshot([tick / 4 for tick in range(4, 137)])
manifest_path = os.path.join(OUT, "combat-recovery-manifest.json")
manifest = []
if os.environ.get("RECOVERY_CLIP") and os.path.exists(manifest_path):
    with open(manifest_path, encoding="utf-8") as handle:
        manifest = [c for c in json.load(handle) if c["label"] != os.environ["RECOVERY_CLIP"]]
for label, source in ATTACKS.items():
    if os.environ.get("RECOVERY_CLIP") not in (None, label):
        continue
    original_end = {"overhead": 90, "diagonal-right": 74, "diagonal-left": 96,
                    "thrust-left": 64, "thrust-right": 64}[label]
    prefix = "hospitaller-" + label + "-combat-loop-v1"
    poses = snapshot(source, [tick / 4 for tick in range(4, original_end * 4 + 1)])
    attack_start = 1
    if label == "diagonal-right":
        difference = drift(guard[34], poses[34])
        print("RIGHT_PREP_JOIN", difference)
        if difference["weapon"] > .001 or difference["bone_position"] > .001 or difference["bone_angle"] > .1:
            raise RuntimeError("Existing right guard does not join the reviewed cut")
        for frame in poses:
            if frame < 34:
                poses[frame] = guard[frame]
        attack_start = 34
    if label == "overhead":
        for frame in poses:
            if frame < 20:
                poses[frame] = blend_snapshot(ready_state, poses[frame], ease((frame - 12) / 8))
        attack_start = 20
    finish = poses[original_end]
    scene, rig = bpy.context.scene, bpy.data.objects["Templar"]
    ordered = sorted(rig.pose.bones, key=lambda b: len(b.parent_recursive))
    for bone in ordered:
        for constraint in bone.constraints:
            constraint.mute = True
    rig.animation_data_clear()
    for name in ("Hospitaller back cape", "Hospitaller shoulder mantle"):
        if bpy.data.objects.get(name):
            bpy.data.objects[name].hide_render = True
    apply_snapshot(ready_state)
    limb_refs = {}
    for side in ("Right", "Left"):
        for parts in (("Arm", "ForeArm", "Hand"), ("UpLeg", "Leg", "Foot")):
            upper_bone, lower_bone, distal = [rig.pose.bones["mixamorig:" + side + p] for p in parts]
            upper = rig.matrix_world.to_3x3() @ (upper_bone.tail - upper_bone.head)
            lower = rig.matrix_world.to_3x3() @ (lower_bone.tail - lower_bone.head)
            hinge = upper.normalized().cross(lower.normalized()).normalized()
            upper_basis = Matrix((hinge, upper.normalized(), hinge.cross(upper.normalized())))
            lower_basis = Matrix((hinge, lower.normalized(), hinge.cross(lower.normalized())))
            hand_q = (rig.matrix_world @ distal.matrix).to_quaternion()
            limb_refs[upper_bone.name] = dict(l1=upper.length, l2=lower.length,
                calibration=upper_basis @ (rig.matrix_world @ upper_bone.matrix).to_3x3(),
                lower_calibration=lower_basis @ (rig.matrix_world @ lower_bone.matrix).to_3x3(),
                fore_hand=hand_q.inverted() @ (rig.matrix_world @ lower_bone.matrix).to_quaternion(),
                palm_offset=hand_q.inverted() @ (rig.matrix_world @ (distal.head - distal.tail)))
    end_basis, end_limbs, end_hands = endpoint_reference(finish)
    apply_snapshot(ready_state)
    ready_basis = {b.name: b.matrix_basis.copy() for b in ordered}
    ready_hands = {side: dict(q=(rig.matrix_world @ rig.pose.bones["mixamorig:" + side + "Hand"].matrix).to_quaternion(),
                             contact=rig.matrix_world @ rig.pose.bones["mixamorig:" + side + "Hand"].tail)
                   for side in ("Right", "Left")}
    parts = [bpy.data.objects["Sword" + p + "_low"] for p in ("Blade", "Guard", "Grip", "Pommel")]
    # Source weapon parts remain one rigid assembly when detached from the old IK parenting.
    scene.frame_set(original_end)
    originals = finish["parts"]
    pivot = bpy.data.objects.new("Combat recovery rigid sword", None)
    scene.collection.objects.link(pivot)
    pivot.rotation_mode = "QUATERNION"
    pivot.matrix_world = Matrix.LocRotScale(finish["center"], finish["weapon_q"], Vector((1, 1, 1)))
    for part in parts:
        part.animation_data_clear()
        for constraint in part.constraints:
            constraint.mute = True
        part.parent = pivot
        part.parent_type = "OBJECT"
        part.parent_bone = ""
        part.matrix_parent_inverse = Matrix.Identity(4)
        part.matrix_basis = pivot.matrix_world.inverted() @ originals[part.name]
    last_q = {}
    torso, helmet = TorsoProxy(bpy.data.objects["Body"]), HelmetProxy(bpy.data.objects["Helmet"])
    rows = []
    for tick in range(4, 513):
        frame = tick / 4
        scene.frame_set(int(frame), subframe=frame % 1)
        if frame <= original_end:
            pose = poses[frame]
            apply_snapshot(pose)
            center, weapon_q = pose["center"], pose["weapon_q"]
        elif frame >= 116 or label == "diagonal-left":
            apply_snapshot(ready_state)
            center, weapon_q = ready_state["center"], ready_state["weapon_q"]
        else:
            t = (frame - original_end) / (116 - original_end)
            weight = ease(t)
            rig.matrix_world = interpolate_matrix(finish["root"], ready_state["root"], weight)
            for bone in ordered:
                bone.matrix_basis = interpolate_matrix(end_basis[bone.name], ready_basis[bone.name], weight)
            bpy.context.view_layer.update()
            center = finish["center"].lerp(ready_state["center"], weight) + Vector((0, -.30 * math.sin(math.pi * weight), .08 * math.sin(math.pi * weight)))
            weapon_q = finish["weapon_q"].slerp(ready_state["weapon_q"], weight)
            axis = weapon_q @ (ready_state["weapon_q"].inverted() @ (ready_state["tip"] - ready_state["center"]).normalized())
            torso.update()
            helmet.update()
            for side in ("Right", "Left"):
                upper_bone, lower_bone, hand = [rig.pose.bones["mixamorig:" + side + p] for p in ("Arm", "ForeArm", "Hand")]
                ref = limb_refs[upper_bone.name]
                shoulder = rig.matrix_world @ upper_bone.head
                nominal = weapon_q @ (finish["weapon_q"].inverted() @ end_hands[side]["q"]).slerp(
                    ready_state["weapon_q"].inverted() @ ready_hands[side]["q"], weight)
                old_local = finish["weapon_q"].inverted() @ (end_hands[side]["contact"] - finish["center"])
                new_local = ready_state["weapon_q"].inverted() @ (ready_hands[side]["contact"] - ready_state["center"])
                local_axis = ready_state["weapon_q"].inverted() @ (ready_state["tip"] - ready_state["center"]).normalized()
                old_along, new_along = old_local.dot(local_axis), new_local.dot(local_axis)
                radial = (old_local - local_axis * old_along).lerp(new_local - local_axis * new_along, weight).normalized()
                radius = (old_local - local_axis * old_along).length * (1 - weight) + (new_local - local_axis * new_along).length * weight
                local = local_axis * (old_along * (1 - weight) + new_along * weight) + radial * radius
                offset = weapon_q @ local
                contact = center + offset
                cap = max(45, end_hands[side]["bend"] + .001) * (1 - weight) + 45 * weight
                guide = end_limbs[upper_bone.name]["tail"].lerp(ready_state["bones"][lower_bone.name].translation, weight)
                def candidate(roll):
                    turn = Quaternion(axis, math.radians(roll))
                    q = turn @ nominal
                    along = offset.dot(axis)
                    palm = center + axis * along + turn @ (offset - axis * along)
                    wrist = palm + q @ ref["palm_offset"]
                    try:
                        elbow = solve_circle(shoulder, wrist, ref["l1"], ref["l2"], guide, q, cap)
                    except RuntimeError:
                        return None
                    if elbow is None:
                        return None
                    clearance = torso.arm_clearance(shoulder, elbow, wrist)
                    head_clear = helmet.limb_clearance(shoulder, elbow, wrist, palm, samples=6)
                    cost = (elbow - guide).length_squared * 50 + roll * roll * .05 + max(0, .02 - clearance) ** 2 * 100000 + max(0, .01 - head_clear) ** 2 * 100000
                    return cost, elbow, wrist, q, clearance, head_clear
                limit = 20 * math.sin(math.pi * weight)
                roll = minimum_roll(candidate, limit)
                nodes = [candidate(r) for r in (0, roll, -limit, limit)]
                nodes = [n for n in nodes if n is not None]
                if not nodes:
                    raise RuntimeError(f"No recovery grasp for {label} {side} at {frame}")
                _, elbow, wrist, q, clearance, head_clear = min(nodes, key=lambda n: n[0])
                upper_cal = end_limbs[upper_bone.name]["calibration"].slerp(ref["calibration"].to_quaternion(), weight).to_matrix()
                fore_hand = end_limbs[upper_bone.name]["fore_hand"].slerp(ref["fore_hand"], weight)
                align_two_bones(upper_bone, lower_bone, hand, elbow, wrist, q, upper_cal, fore_hand)
                rows.append(dict(frame=frame, side=side, torso=clearance, helmet=head_clear))
            for side in ("Right", "Left"):
                upper_bone, lower_bone, foot = [rig.pose.bones["mixamorig:" + side + p] for p in ("UpLeg", "Leg", "Foot")]
                ref = limb_refs[upper_bone.name]
                start, goal = finish["bones"][foot.name], ready_state["bones"][foot.name]
                foot_weight = ease(t / .75) if side == "Right" else ease((t - .25) / .75)
                wrist = start.translation.lerp(goal.translation, foot_weight)
                if (start.translation - goal.translation).length > .02:
                    wrist.z += .10 * math.sin(math.pi * foot_weight)
                guide = end_limbs[upper_bone.name]["tail"].lerp(ready_state["bones"][lower_bone.name].translation, weight)
                knee = solve_circle(rig.matrix_world @ upper_bone.head, wrist, ref["l1"], ref["l2"], guide)
                upper_cal = end_limbs[upper_bone.name]["calibration"].slerp(ref["calibration"].to_quaternion(), weight).to_matrix()
                lower_cal = end_limbs[upper_bone.name]["lower_calibration"].slerp(ref["lower_calibration"].to_quaternion(), weight).to_matrix()
                align_two_bones(upper_bone, lower_bone, foot, knee, wrist, start.to_quaternion().slerp(goal.to_quaternion(), foot_weight), upper_cal, lower_calibration=lower_cal)
        pivot.matrix_world = Matrix.LocRotScale(center, weapon_q, Vector((1, 1, 1)))
        key_all(frame)
    for obj in (rig, pivot):
        for layer in obj.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for key in curve.keyframe_points:
                            key.interpolation = "LINEAR"
    scene.frame_start, scene.frame_end, scene.render.fps = 1, 128, 24
    scene["combat_recovery_source"] = source
    scene["combat_recovery_label"] = label
    scene["combat_recovery_start"] = original_end
    scene["combat_recovery_end"] = 116 if label != "diagonal-left" else 96
    scene["combat_preserved_attack_start"] = attack_start
    scene["combat_ready_reference"] = READY
    scene["combat_recovery_note"] = "Recovery preview; original attack limitations retained"
    scene.frame_set(128)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, prefix + ".blend"))
    with open(os.path.join(OUT, prefix + "-recovery-fit.json"), "w", encoding="utf-8") as handle:
        json.dump(rows, handle, indent=2)
    manifest.append(dict(label=label, source=source, output=prefix, preserved_from=attack_start,
                         preserved_through=original_end, recovery_end=scene["combat_recovery_end"]))
manifest.sort(key=lambda c: list(ATTACKS).index(c["label"]))
with open(manifest_path, "w", encoding="utf-8") as handle:
    json.dump(manifest, handle, indent=2)
print("COMBAT_LOOPS_SAVED", json.dumps(manifest))
