"""Plan a continuous left elbow path and a shared raised-guard hold."""

import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hospitaller_torso_proxy import TorsoProxy
from hospitaller_helmet_proxy import HelmetProxy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = os.environ.get("HOLD_SOURCE", "hospitaller-right-mirrored-stab-v5")
PREFIX = os.environ.get("HOLD_PREFIX", "hospitaller-right-shared-hold-v1")
CLEARANCE = float(os.environ.get("HOLD_CLEARANCE", ".015"))
ROLL_STEP = float(os.environ.get("HOLD_ROLL_STEP", "10"))
BODY_YAW = float(os.environ.get("HOLD_BODY_YAW", "0"))
HILT_LIFT = float(os.environ.get("HOLD_HILT_LIFT", "0"))
BODY_FADE = float(os.environ.get("HOLD_BODY_FADE", "18"))
SKIN = os.environ.get("HOLD_SKIN", "0") == "1"
BODY_DRIVE = float(os.environ.get("HOLD_BODY_DRIVE", "0"))
HILT_FORWARD = float(os.environ.get("HOLD_HILT_FORWARD", "0"))
WRIST_CAP = float(os.environ.get("HOLD_WRIST_CAP", "35.0002"))
HARD_CLEAR = os.environ.get("HOLD_HARD_CLEAR", "1") == "1"
HILT_LATE_FORWARD = float(os.environ.get("HOLD_HILT_LATE_FORWARD", "0"))
HAND_FLOW_WEIGHT = float(os.environ.get("HOLD_HAND_FLOW_WEIGHT", "180"))
HEAD_CLEAR = os.environ.get("HOLD_HEAD_CLEAR", "0") == "1"
HILT_SIDE = float(os.environ.get("HOLD_HILT_SIDE", "0"))
RIGHT_ONLY = os.environ.get("HOLD_RIGHT_ONLY", "0") == "1"
RIGHT_TUCK = float(os.environ.get("HOLD_RIGHT_TUCK", "0"))
FORE_FLOW_WEIGHT = float(os.environ.get("HOLD_FORE_FLOW_WEIGHT", "0"))
RECOIL_SMOOTH = float(os.environ.get("HOLD_RECOIL_SMOOTH", "0"))


def ease(t):
    t = max(0, min(1, t))
    return t ** 3 * (10 - 15 * t + 6 * t * t)


def hilt_lift(frame):
    weight = ease((frame - 38) / 6) * (1 - ease((frame - 44) / 5))
    forward = ease((frame - 38) / 6) * (1 - ease((frame - 44) / 12))
    late = ease((frame - 45) / 3) * (1 - ease((frame - 50) / 6))
    return Vector((HILT_SIDE * weight, -HILT_FORWARD * forward - HILT_LATE_FORWARD * late, HILT_LIFT * weight))


bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-following-gaze-guard-trial.blend"))
bpy.context.scene.frame_set(12)
rig = bpy.data.objects["Templar"]
reference = {}
for side in ("Right", "Left"):
    arm, fore, hand = [rig.pose.bones["mixamorig:" + side + part] for part in ("Arm", "ForeArm", "Hand")]
    upper = (rig.matrix_world.to_3x3() @ (arm.tail - arm.head)).normalized()
    lower = (rig.matrix_world.to_3x3() @ (fore.tail - fore.head)).normalized()
    hinge = upper.cross(lower).normalized()
    basis = Matrix((hinge, upper, hinge.cross(upper))).transposed()
    q = (rig.matrix_world @ hand.matrix).to_quaternion()
    reference[side] = dict(l1=(rig.matrix_world.to_3x3() @ (arm.tail - arm.head)).length,
                           l2=(rig.matrix_world.to_3x3() @ (fore.tail - fore.head)).length,
                           hinge=basis.transposed() @ (rig.matrix_world @ arm.matrix).to_3x3(),
                           fore_hand=q.inverted() @ (rig.matrix_world @ fore.matrix).to_quaternion())
    body = bpy.data.objects["Body"]
    evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    group = body.vertex_groups[fore.name].index
    matrix = rig.matrix_world @ fore.matrix
    reference[side]["fore_skin"] = np.asarray([tuple(matrix.inverted() @ (evaluated.matrix_world @ mesh.vertices[v.index].co))
        for v in body.data.vertices if any(g.group == group and g.weight > .65 for g in v.groups)])
    reference[side]["fore_scale"] = np.asarray(tuple(matrix.to_scale()))
    evaluated.to_mesh_clear()
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, SOURCE + ".blend"))
scene, rig = bpy.context.scene, bpy.data.objects["Templar"]
torso = TorsoProxy(bpy.data.objects["Body"])
helmet = HelmetProxy(bpy.data.objects["Helmet"])
samples = {}
unclear_frames = []
for tick in range(4, 385):
    frame = tick / 4
    scene.frame_set(int(frame), subframe=frame % 1)
    grip, blade = bpy.data.objects["SwordGrip_low"], bpy.data.objects["SwordBlade_low"]
    center = sum((grip.matrix_world @ v.co for v in grip.data.vertices), Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ v.co for v in blade.data.vertices), key=lambda p: (p - center).length)
    state = dict(center=center + hilt_lift(frame), axis=(tip - center).normalized(), sides={},
        pivot=bpy.data.objects["Thrust sword and fixed handle contacts"].location.copy(),
        hips=(rig.matrix_world @ rig.pose.bones["mixamorig:Hips"].matrix).to_quaternion(),
        head=(rig.matrix_world @ rig.pose.bones["mixamorig:Head"].matrix).to_quaternion())
    for side in reference:
        arm, fore, hand = [rig.pose.bones["mixamorig:" + side + part] for part in ("Arm", "ForeArm", "Hand")]
        state["sides"][side] = dict(shoulder=rig.matrix_world @ arm.head, elbow=rig.matrix_world @ arm.tail + hilt_lift(frame),
            wrist=rig.matrix_world @ hand.head + hilt_lift(frame), contact=rig.matrix_world @ hand.tail + hilt_lift(frame),
            q=(rig.matrix_world @ hand.matrix).to_quaternion(),
            rotations=[(rig.matrix_world @ bone.matrix).to_quaternion() for bone in (arm, fore, hand)])
    samples[frame] = state


def assign_world(bone, q):
    parent = (rig.matrix_world @ bone.parent.matrix).to_quaternion() if bone.parent else rig.matrix_world.to_quaternion()
    rest = ((bone.parent.bone.matrix_local.inverted() @ bone.bone.matrix_local)
            if bone.parent else bone.bone.matrix_local).to_quaternion()
    bone.rotation_mode = "QUATERNION"
    bone.rotation_quaternion = (parent @ rest).inverted() @ q
    bpy.context.view_layer.update()


def body_turn(frame, yaw=BODY_YAW):
    weight = ease((frame - 20) / 14) * (1 - ease((frame - 38) / BODY_FADE))
    turn = yaw * weight
    if BODY_DRIVE and frame > 38:
        turn = yaw + (BODY_DRIVE - yaw) * ease((frame - 38) / 6)
        turn *= 1 - ease((frame - 44) / 12)
    assign_world(rig.pose.bones["mixamorig:Hips"], Quaternion((0, 0, 1), math.radians(turn)) @ samples[frame]["hips"])
    assign_world(rig.pose.bones["mixamorig:Head"], samples[frame]["head"])


def candidates(frame, side, nominal=None):
    state = samples[frame]
    source = nominal or state["sides"][side]
    shoulder = rig.matrix_world @ rig.pose.bones["mixamorig:" + side + "Arm"].head
    other = "Left" if side == "Right" else "Right"
    outward = (shoulder - rig.matrix_world @ rig.pose.bones["mixamorig:" + other + "Arm"].head).normalized()
    axis, center = state["axis"], state["center"]
    contact = source["contact"]
    anchor = center + axis * (contact - center).dot(axis)
    l1, l2 = reference[side]["l1"], reference[side]["l2"]
    nodes = []
    torso.update()
    planes = np.asarray([tuple(normal) for origin, normal in torso.planes])
    offsets = np.asarray([origin.dot(normal) for origin, normal in torso.planes])
    if HEAD_CLEAR:
        helmet.update()
    rolls = [0] + [float(v) for v in np.arange(-180, 180.1, ROLL_STEP) if abs(v) > .01]
    for roll in rolls:
        turn = Quaternion(axis, math.radians(roll))
        wrist = anchor + turn @ (source["wrist"] - anchor)
        q = turn @ source["q"]
        distance = (wrist - shoulder).length
        if not abs(l1 - l2) + .002 < distance < l1 + l2 - .01:
            continue
        direction = (wrist - shoulder).normalized()
        along = (l1 * l1 - l2 * l2 + distance * distance) / (2 * distance)
        circle = shoulder + direction * along
        radius = math.sqrt(max(0, l1 * l1 - along * along))
        hand_y = q @ Vector((0, 1, 0))
        radial = -hand_y + direction * hand_y.dot(direction)
        projected = radial.length
        if projected < .00001:
            continue
        radial.normalize()
        cosine = ((l2 * math.cos(math.radians(WRIST_CAP)) - (distance - along) * hand_y.dot(direction))
                  / (radius * projected))
        if cosine > 1:
            continue
        limit = math.acos(max(-1, min(1, cosine)))
        desired = source["elbow"] - circle
        desired -= direction * desired.dot(direction)
        theta = math.atan2(direction.dot(radial.cross(desired)), radial.dot(desired))
        angles = list(np.linspace(-limit, limit, 25)) + [max(-limit, min(limit, theta))]
        for angle in angles:
            elbow = circle + Quaternion(direction, float(angle)) @ radial * radius
            clearance = torso.arm_clearance(shoulder, elbow, wrist)
            bend = math.degrees((wrist - elbow).angle(hand_y))
            lower = (wrist - elbow).normalized()
            fore_q = q @ reference[side]["fore_hand"]
            fore_q = (fore_q @ Vector((0, 1, 0))).rotation_difference(lower) @ fore_q
            skin_clearance = clearance
            if SKIN:
                points = (reference[side]["fore_skin"] * reference[side]["fore_scale"])
                points = points @ np.asarray(fore_q.to_matrix()).T + np.asarray(tuple(elbow))
                skin_clearance = float(np.min(np.max(points @ planes.T - offsets[None, :], axis=1)))
            head_clearance = 1.0
            if HEAD_CLEAR:
                palm = wrist + q @ (source["q"].inverted() @ (source["contact"] - source["wrist"]))
                head_points = np.asarray([tuple(a.lerp(b, t / 12))
                    for a, b in ((shoulder, elbow), (elbow, wrist), (wrist, palm)) for t in range(13)])
                radii = np.repeat((.17, .14, .10), 13)
                bounds = np.max(head_points @ helmet.plane_normals.T - helmet.plane_offsets[None, :], axis=1)
                head_clearance = float(np.min(bounds - radii))
            guide = (elbow - source["elbow"]).length_squared
            tuck_weight = ease((frame - 38) / 18) if side == "Right" else 0
            tuck_error = (max(0, elbow.z - shoulder.z + .55) ** 2
                          + max(0, (elbow - shoulder).dot(outward) - .2) ** 2)
            cost = (guide * 3 + roll * roll * .00005 + max(0, CLEARANCE - clearance) ** 2 * 1000000
                    + max(0, .01 - skin_clearance) ** 2 * 2000000 + max(0, bend - 30) ** 2 * .5
                    + max(0, .01 - head_clearance) ** 2 * 10000000
                    + RIGHT_TUCK * tuck_weight * tuck_error)
            nodes.append(dict(elbow=elbow, wrist=wrist, q=q, roll=roll, theta=float(angle), clearance=clearance,
                              skin_clearance=skin_clearance, head_clearance=head_clearance,
                              fore_q=fore_q, bend=bend, cost=cost))
    if not nodes:
        raise RuntimeError(f"No reachable {side} candidates at {frame}")
    clear = [node for node in nodes if node["clearance"] >= CLEARANCE and (not SKIN or node["skin_clearance"] >= .01)
             and (not HEAD_CLEAR or node["head_clearance"] >= .01)]
    if not clear:
        unclear_frames.append((side, frame))
    pool = (clear or nodes) if HARD_CLEAR else nodes
    # Keep different grip rolls represented so a locally cheap elbow cannot trap the path.
    groups = {}
    for node in pool:
        groups.setdefault(node["roll"], []).append(node)
    shortlist = []
    for group in groups.values():
        selected = sorted(group, key=lambda node: node["cost"])[:3]
        for node in (min(group, key=lambda node: node["theta"]), max(group, key=lambda node: node["theta"])):
            if not any(node is kept for kept in selected):
                selected.append(node)
        shortlist.extend(selected)
    if float(frame).is_integer() or not clear:
        print("HOLD_CANDIDATES", side, frame, "clear", len(clear), "best", max(node["clearance"] for node in nodes), flush=True)
    return shortlist


def plan(side, frames, nominals=None):
    layers, costs, parents = [], [], []
    for index, frame in enumerate(frames):
        scene.frame_set(int(frame), subframe=frame % 1)
        body_turn(frame)
        nodes = candidates(frame, side, nominals.get(frame) if nominals else None)
        if index == 0:
            source = samples[frame]["sides"][side]
            upper = source["elbow"] - source["shoulder"]
            lower = source["wrist"] - source["elbow"]
            nodes = [dict(elbow=source["elbow"], wrist=source["wrist"], q=source["q"], roll=0,
                          fore_q=source["rotations"][1],
                          clearance=torso.arm_clearance(source["shoulder"], source["elbow"], source["wrist"]),
                          skin_clearance=0, bend=math.degrees(lower.angle(source["q"] @ Vector((0, 1, 0)))), cost=0)]
            scores = np.array([0.0])
            parent = np.zeros(1, dtype=int)
        else:
            previous = layers[-1]
            dt = min(.25, frame - frames[index - 1])
            step = np.array([tuple(node["elbow"]) for node in nodes])[:, None, :] - np.array([tuple(node["elbow"]) for node in previous])[None, :, :]
            travel = np.sum(step * step, axis=2)
            current_q = np.asarray([tuple(node["q"]) for node in nodes], dtype=np.float64)
            previous_qs = np.asarray([tuple(node["q"]) for node in previous], dtype=np.float64)
            current_q /= np.linalg.norm(current_q, axis=1)[:, None]
            previous_qs /= np.linalg.norm(previous_qs, axis=1)[:, None]
            hand_angle = 2 * np.arccos(np.clip(np.abs(current_q @ previous_qs.T), 0, 1))
            transition = travel * 12000 / dt + hand_angle ** 2 * HAND_FLOW_WEIGHT / dt
            if FORE_FLOW_WEIGHT:
                current_fore = np.asarray([tuple(node["fore_q"]) for node in nodes], dtype=np.float64)
                previous_fore = np.asarray([tuple(node["fore_q"]) for node in previous], dtype=np.float64)
                current_fore /= np.linalg.norm(current_fore, axis=1)[:, None]
                previous_fore /= np.linalg.norm(previous_fore, axis=1)[:, None]
                fore_angle = 2 * np.arccos(np.clip(np.abs(current_fore @ previous_fore.T), 0, 1))
                transition += fore_angle ** 2 * FORE_FLOW_WEIGHT / dt
            if index > 1 and frame - frames[index - 1] <= .25:
                old_velocity = np.asarray([tuple(old["elbow"] - layers[-2][int(parents[-1][j])]["elbow"])
                                           for j, old in enumerate(previous)])
                acceleration = step - old_velocity[None, :, :]
                transition += np.sum(acceleration * acceleration, axis=2) * 30000 / dt ** 2
            transition += np.maximum(0, np.sqrt(travel) / dt - .25) ** 2 * 1000000
            matrix = transition + costs[-1][None, :]
            parent = np.argmin(matrix, axis=1)
            scores = matrix[np.arange(len(nodes)), parent] + np.array([node["cost"] for node in nodes])
        layers.append(nodes)
        costs.append(scores)
        parents.append(parent)
    selected, index = {}, int(np.argmin(costs[-1]))
    for layer in range(len(frames) - 1, -1, -1):
        selected[frames[layer]] = layers[layer][index]
        index = int(parents[layer][index])
    return selected


if os.environ.get("HOLD_SCAN") == "1":
    for yaw in (-60, -45, -30, -15, 0):
        results = {}
        for frame in (30, 34, 40, 42, 44):
            scene.frame_set(frame)
            body_turn(frame, yaw)
            try:
                nodes = candidates(frame, "Left")
                results[frame] = max(node["clearance"] for node in nodes)
            except RuntimeError:
                results[frame] = "unreachable"
        print("BODY_TURN_SCAN", yaw, results, flush=True)
    sys.exit(0)

frames = [tick / 4 for tick in range(48, 137)] + [tick / 4 for tick in range(153, 225)]
left = {} if RIGHT_ONLY else plan("Left", frames)
if left:
    held = left[34]
    for tick in range(137, 153):
        left[tick / 4] = held
right_nominals = {}
for tick in list(range(48, 137)) + list(range(153, 225)):
    frame = tick / 4
    source, finish = samples[frame]["sides"]["Right"], samples[38]["sides"]["Right"]
    weight = ease((frame - 28) / 6) * (1 - ease((frame - 38) / 4))
    q = source["q"].slerp(finish["q"], weight)
    if RECOIL_SMOOTH and frame < 34:
        # Filter in weapon space so recoil smoothing does not detach the fist from the blade.
        pivot = bpy.data.objects["Thrust sword and fixed handle contacts"]
        scene.frame_set(int(frame), subframe=frame % 1)
        weapon_q = pivot.matrix_world.to_quaternion()
        base = weapon_q.inverted() @ q
        total = np.zeros(4, dtype=np.float64)
        for delta in range(-8, 9):
            neighbor = max(12, min(34, frame + delta / 4))
            scene.frame_set(int(neighbor), subframe=neighbor % 1)
            local = pivot.matrix_world.to_quaternion().inverted() @ samples[neighbor]["sides"]["Right"]["q"]
            if local.dot(base) < 0:
                local.negate()
            total += np.asarray(tuple(local)) * math.exp(-.5 * (delta / RECOIL_SMOOTH) ** 2)
        filtered = Quaternion(tuple(total / np.linalg.norm(total)))
        smooth_weight = ease((frame - 12) / 2) * (1 - ease((frame - 32) / 2))
        q = q.slerp(weapon_q @ filtered, smooth_weight)
    state = samples[frame]
    axis, center = state["axis"], state["center"]
    offset = source["contact"] - center
    along = offset.dot(axis)
    radial = (offset - axis * along).normalized()
    target_offset = finish["contact"] - samples[38]["center"]
    target_radial = (target_offset - samples[38]["axis"] * target_offset.dot(samples[38]["axis"])).normalized()
    angle = math.atan2(axis.dot(radial.cross(target_radial)), radial.dot(target_radial))
    contact = center + axis * along + Quaternion(axis, angle * weight) @ radial * (offset - axis * along).length
    wrist = contact + q @ (source["q"].inverted() @ (source["wrist"] - source["contact"]))
    right_nominals[frame] = dict(q=q, wrist=wrist, contact=contact, elbow=source["elbow"].lerp(finish["elbow"], weight))
right = plan("Right", list(right_nominals), right_nominals)
for tick in range(137, 153):
    right[tick / 4] = right[34]

previous_q = {}


def rotate(bone, q, frame):
    parent = (rig.matrix_world @ bone.parent.matrix).to_quaternion()
    rest = (bone.parent.bone.matrix_local.inverted() @ bone.bone.matrix_local).to_quaternion()
    local = (parent @ rest).inverted() @ q
    if bone.name in previous_q and local.dot(previous_q[bone.name]) < 0:
        local.negate()
    bone.rotation_mode = "QUATERNION"
    bone.rotation_quaternion = local
    previous_q[bone.name] = local.copy()
    bpy.context.view_layer.update()
    bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)


report = []
for tick in range(48, 385):
    frame = tick / 4
    scene.frame_set(int(frame), subframe=frame % 1)
    body_turn(frame)
    pivot = bpy.data.objects["Thrust sword and fixed handle contacts"]
    pivot.location = samples[frame]["pivot"] + hilt_lift(frame)
    pivot.keyframe_insert(data_path="location", frame=frame)
    for name in ("Hips", "Head"):
        rig.pose.bones["mixamorig:" + name].keyframe_insert(data_path="rotation_quaternion", frame=frame)
    for side, path in (("Left", left), ("Right", right)):
        if not path:
            continue
        if frame > 56:
            node = path[56]
        elif frame not in path:
            continue
        else:
            node = path[frame]
        arm, fore, hand = [rig.pose.bones["mixamorig:" + side + part] for part in ("Arm", "ForeArm", "Hand")]
        shoulder = rig.matrix_world @ arm.head
        upper, lower = (node["elbow"] - shoulder).normalized(), (node["wrist"] - node["elbow"]).normalized()
        hinge = upper.cross(lower).normalized()
        upper_q = (Matrix((hinge, upper, hinge.cross(upper))).transposed() @ reference[side]["hinge"]).to_quaternion()
        fore_q = node["q"] @ reference[side]["fore_hand"]
        fore_q = (fore_q @ Vector((0, 1, 0))).rotation_difference(lower) @ fore_q
        for bone, q in ((arm, upper_q), (fore, fore_q), (hand, node["q"])):
            rotate(bone, q, frame)
        target = bpy.data.objects[side + " sword grip target"]
        target.location = target.parent.matrix_world.inverted() @ (rig.matrix_world @ hand.tail)
        target.keyframe_insert(data_path="location", frame=frame)
        report.append(dict(frame=frame, side=side, roll=node["roll"], clearance=node["clearance"],
                           skin_clearance=node["skin_clearance"], bend=node["bend"]))
for obj in (rig, *(bpy.data.objects[side + " sword grip target"] for side in reference)):
    for layer in obj.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation = "LINEAR"
scene["shared_hold_source"] = SOURCE
scene["shared_hold_frames"] = (34, 38)
scene["shared_hold_body_yaw"] = BODY_YAW
scene["shared_hold_hilt_lift"] = HILT_LIFT
scene["shared_hold_body_fade"] = BODY_FADE
scene["shared_hold_body_drive"] = BODY_DRIVE
scene["shared_hold_hilt_forward"] = HILT_FORWARD
scene["shared_hold_wrist_cap"] = WRIST_CAP
scene["shared_hold_unclear_candidates"] = json.dumps(unclear_frames)
scene["shared_hold_hard_clear"] = HARD_CLEAR
scene["shared_hold_hilt_late_forward"] = HILT_LATE_FORWARD
scene["shared_hold_hand_flow_weight"] = HAND_FLOW_WEIGHT
scene["shared_hold_head_clear"] = HEAD_CLEAR
scene["shared_hold_hilt_side"] = HILT_SIDE
scene["shared_hold_right_only"] = RIGHT_ONLY
scene["shared_hold_right_tuck"] = RIGHT_TUCK
scene["shared_hold_fore_flow_weight"] = FORE_FLOW_WEIGHT
scene["shared_hold_recoil_smooth"] = RECOIL_SMOOTH
scene["shared_hold_note"] = "Continuous left arm and common wind-up hold; review trial, not approved"
scene.frame_set(34)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, PREFIX + ".blend"))
with open(os.path.join(OUT, PREFIX + "-hold-fit.json"), "w", encoding="utf-8") as handle:
    json.dump(report, handle, indent=2)
print("SHARED_HOLD_SAVED", PREFIX)
