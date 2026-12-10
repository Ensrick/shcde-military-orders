"""Fit tucked overhead arms as a continuous path, not isolated elbow poles."""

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

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out", "hospitaller-trial")
SOURCE = "hospitaller-overhead-body-led-v3"
PREFIX = os.environ.get("OVERHEAD_PLAN_PREFIX", "hospitaller-overhead-body-led-v12")
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, SOURCE + ".blend"))
rig, scene = bpy.data.objects["Templar"], bpy.context.scene
pivot = bpy.data.objects["Combat recovery rigid sword"]
grip = bpy.data.objects["SwordGrip_low"]
grip_mean = sum((v.co for v in grip.data.vertices), Vector()) / len(grip.data.vertices)
scene.frame_set(40)
start_q = pivot.matrix_world.to_quaternion()
start_center = grip.matrix_world @ grip_mean
blade = bpy.data.objects["SwordBlade_low"]
tip = max((blade.matrix_world @ v.co for v in blade.data.vertices), key=lambda p: (p - start_center).length)
local_axis = start_q.inverted() @ (tip - start_center).normalized()


def ease(t):
    t = max(0, min(1, t))
    return t ** 3 * (10 - 15 * t + 6 * t * t)


def refs():
    result = {}
    for side in ("Right", "Left"):
        arm, fore, hand = [rig.pose.bones["mixamorig:" + side + p] for p in ("Arm", "ForeArm", "Hand")]
        a, b = [rig.matrix_world.to_3x3() @ (bone.tail - bone.head) for bone in (arm, fore)]
        hinge = a.normalized().cross(b.normalized()).normalized()
        q = (rig.matrix_world @ hand.matrix).to_quaternion()
        result[side] = dict(l1=a.length, l2=b.length, q=q,
            palm=q.inverted() @ (rig.matrix_world.to_3x3() @ (hand.head - hand.tail)),
            contact=(pivot.matrix_world.to_quaternion().inverted() @ (rig.matrix_world @ hand.tail - grip.matrix_world @ grip_mean)),
            relative=pivot.matrix_world.to_quaternion().inverted() @ q,
            upper=(Matrix((hinge, a.normalized(), hinge.cross(a.normalized()))) @ (rig.matrix_world @ arm.matrix).to_3x3()).to_quaternion(),
            upper_q=(rig.matrix_world @ arm.matrix).to_quaternion(),
            elbow=rig.matrix_world @ arm.tail,
            fore_hand=q.inverted() @ (rig.matrix_world @ fore.matrix).to_quaternion())
    return result


start = refs()
scene.frame_set(90)
ready = refs()
body = bpy.data.objects["Body"]
torso, helmet = TorsoProxy(body), HelmetProxy(bpy.data.objects["Helmet"])
armature = next(m for m in body.modifiers if m.type == "ARMATURE")
if armature.use_deform_preserve_volume or body.data.shape_keys:
    raise RuntimeError("The sleeve surface predictor requires the current linear-skinning mesh")
groups = {g.index: g.name for g in body.vertex_groups}
skins, skin_indices = {}, {}
body_to_rig = rig.matrix_world.inverted() @ body.matrix_world
for side in start:
    index = body.vertex_groups["mixamorig:" + side + "ForeArm"].index
    vertices = [v for v in body.data.vertices if any(g.group == index and g.weight > .65 for g in v.groups)]
    skin_indices[side] = [v.index for v in vertices]
    entries = {}
    for row, v in enumerate(vertices):
        weights = [(groups[g.group], g.weight) for g in v.groups if groups[g.group] in rig.data.bones]
        total = sum(w for name, w in weights)
        for name, weight in weights:
            point = rig.data.bones[name].matrix_local.inverted() @ (body_to_rig @ v.co)
            entries.setdefault(name, np.zeros((len(vertices), 4)))[row] = np.array((*point, 1)) * weight / total
    skins[side] = entries


def skin_points(side, matrices):
    return sum(points @ np.asarray(matrices[name]).T for name, points in skins[side].items())[:, :3]


poses, states = {}, {side: [] for side in start}


def circle_data(shoulder, wrist, ref, q):
    delta = wrist - shoulder
    distance, direction = delta.length, delta.normalized()
    if not abs(ref["l1"] - ref["l2"]) < distance < ref["l1"] + ref["l2"]:
        return None
    along = (ref["l1"] ** 2 - ref["l2"] ** 2 + distance ** 2) / (2 * distance)
    center = shoulder + direction * along
    radius = math.sqrt(max(0, ref["l1"] ** 2 - along ** 2))
    y = q @ Vector((0, 1, 0))
    radial = -y + direction * y.dot(direction)
    if radial.length < .000001 or radius < .000001:
        return None
    cosine = (ref["l2"] * math.cos(math.radians(35)) - (distance - along) * y.dot(direction)) / (radius * radial.length)
    if cosine > 1.00001:
        return None
    return center, radius, direction, radial.normalized(), math.acos(max(-1, min(1, cosine)))


def projected_angle(data, guide):
    center, radius, direction, radial, limit = data
    desired = guide - center
    desired -= direction * desired.dot(direction)
    angle = math.atan2(direction.dot(radial.cross(desired)), radial.dot(desired))
    return max(-limit, min(limit, angle))


def node(elbow, wrist, q, shoulder, cost, roll=0):
    return dict(elbow=elbow.copy(), wrist=wrist.copy(), q=q.copy(), cost=cost, roll=roll,
                upper=(elbow - shoulder).normalized(), lower=(wrist - elbow).normalized())


for tick in range(160, 321):
    frame = tick / 4
    scene.frame_set(int(frame), subframe=frame % 1)
    poses[frame] = {s: dict(shoulder=rig.matrix_world @ rig.pose.bones["mixamorig:" + s + "Arm"].head,
                           elbow=rig.matrix_world @ rig.pose.bones["mixamorig:" + s + "Arm"].tail,
                           wrist=rig.matrix_world @ rig.pose.bones["mixamorig:" + s + "Hand"].head,
                           q=(rig.matrix_world @ rig.pose.bones["mixamorig:" + s + "Hand"].matrix).to_quaternion(),
                           upper_q=(rig.matrix_world @ rig.pose.bones["mixamorig:" + s + "Arm"].matrix).to_quaternion(),
                           fore_hand=(rig.matrix_world @ rig.pose.bones["mixamorig:" + s + "Hand"].matrix).to_quaternion().inverted() @
                                     (rig.matrix_world @ rig.pose.bones["mixamorig:" + s + "ForeArm"].matrix).to_quaternion()) for s in start}
    if 56 < frame <= 64:
        for side in start:
            states[side].append(states[side][-1])
        continue
    center, weapon_q = grip.matrix_world @ grip_mean, pivot.matrix_world.to_quaternion()
    axis = weapon_q @ local_axis
    drive, recover = ease((frame - 40) / 16), ease((frame - 64) / 26)
    torso.update()
    helmet.update()
    normals = np.array([tuple(n) for p, n in torso.planes])
    offsets = np.array([p.dot(n) for p, n in torso.planes])
    source_matrices = {b.name: (rig.matrix_world @ b.matrix).copy() for b in rig.pose.bones}
    evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    for side in start:
        actual = np.array([tuple(evaluated.matrix_world @ mesh.vertices[i].co) for i in skin_indices[side]])
        if np.max(np.linalg.norm(actual - skin_points(side, source_matrices), axis=1)) > .0001:
            raise RuntimeError(f"Sleeve linear-skinning prediction does not match Blender at {side} {frame}")
    evaluated.to_mesh_clear()
    for side, sign in (("Right", -1), ("Left", 1)):
        ref, goal, pose = start[side], ready[side], poses[frame][side]
        shoulder = pose["shoulder"]
        guide = shoulder + Vector((-sign * .10, -.60, -.45))
        if frame >= 64:
            guide = guide.lerp(goal["elbow"], recover)
        old_clear = torso.arm_clearance(shoulder, pose["elbow"], pose["wrist"])
        old_head = helmet.limb_clearance(shoulder, pose["elbow"], pose["wrist"], pose["wrist"] - pose["q"] @ ref["palm"])
        floor, head_floor = min(.02, old_clear), min(.01, old_head)
        def fore_clearance(elbow, wrist):
            return min(torso.clearance(elbow.lerp(wrist, t)) for t in (.25, .4, .6, .8, 1))
        # The shoulder's unavoidable proximity must not hide a new forearm crossing.
        fore_floor = min(.14, fore_clearance(pose["elbow"], pose["wrist"]))
        old_points = skin_points(side, source_matrices)
        skin_floor = min(.02, float(np.min(np.max(old_points @ normals.T - offsets, axis=1))))
        def sleeve_bound(elbow, wrist, q):
            upper, lower = (elbow - shoulder).normalized(), (wrist - elbow).normalized()
            uq = (pose["upper_q"] @ Vector((0, 1, 0))).rotation_difference(upper) @ pose["upper_q"]
            fq = q @ pose["fore_hand"]
            fq = (fq @ Vector((0, 1, 0))).rotation_difference(lower) @ fq
            matrices = dict(source_matrices)
            for part, point, rotation in (("Arm", shoulder, uq), ("ForeArm", elbow, fq), ("Hand", wrist, q)):
                name = "mixamorig:" + side + part
                matrices[name] = Matrix.LocRotScale(point, rotation, source_matrices[name].to_scale())
            points = skin_points(side, matrices)
            return float(np.min(np.max(points @ normals.T - offsets, axis=1)))
        def score(elbow, wrist, q, roll):
            outward = max(0, sign * (elbow.x - shoulder.x))
            cost = (elbow - guide).length_squared * 40 + outward ** 2 * 2500 + roll * roll * .002
            clear = torso.arm_clearance(shoulder, elbow, wrist)
            head_clear = helmet.limb_clearance(shoulder, elbow, wrist, wrist - q @ ref["palm"])
            return (cost + max(0, floor - clear) ** 2 * 100000
                    + max(0, fore_floor - fore_clearance(elbow, wrist)) ** 2 * 1000000
                    + max(0, skin_floor - sleeve_bound(elbow, wrist, q)) ** 2 * 10000000
                    + max(0, head_floor - head_clear) ** 2 * 100000)
        baseline = node(pose["elbow"], pose["wrist"], pose["q"], shoulder,
                        score(pose["elbow"], pose["wrist"], pose["q"], 0))
        if frame in (40, 80):
            states[side].append([baseline] if frame == 40 else [dict(baseline), baseline])
            continue
        old_contact, new_contact = ref["contact"], goal["contact"]
        along = old_contact.dot(local_axis) * (1 - recover) + new_contact.dot(local_axis) * recover
        radial_local = (old_contact - local_axis * old_contact.dot(local_axis)).lerp(new_contact - local_axis * new_contact.dot(local_axis), recover).normalized()
        radius = (old_contact - local_axis * old_contact.dot(local_axis)).length * (1 - recover) + (new_contact - local_axis * new_contact.dot(local_axis)).length * recover
        nominal = weapon_q @ ref["relative"].slerp(goal["relative"], recover)
        limit = 40 * math.sin(math.pi * (drive * .6 + recover * .4))
        candidates = []
        rolls = sorted(set([0, -limit, limit] + [float(r) for r in range(-40, 41, 2) if abs(r) < limit]))
        for roll in rolls:
            turn = Quaternion(axis, math.radians(roll))
            q = turn @ nominal
            palm = center + axis * along + turn @ (weapon_q @ radial_local) * radius
            wrist = palm + q @ ref["palm"]
            data = circle_data(shoulder, wrist, ref, q)
            if data is None:
                continue
            origin, rad, direction, radial, arc = data
            angles = list(np.linspace(-arc, arc, 17))
            for target in (guide, pose["elbow"]):
                a = projected_angle(data, target)
                angles.extend(max(-arc, min(arc, a + math.radians(offset))) for offset in (-10, -5, -2.5, 0, 2.5, 5, 10))
            cheap = []
            for a in sorted(set(angles)):
                elbow = origin + Quaternion(direction, a) @ radial * rad
                outward = max(0, sign * (elbow.x - shoulder.x))
                cheap.append(((elbow - guide).length_squared * 40 + outward ** 2 * 2500, elbow))
            chosen = sorted(cheap, key=lambda n: n[0])[:8]
            old_angle = projected_angle(data, pose["elbow"])
            for offset in (-10, -5, -2.5, 0, 2.5, 5, 10):
                elbow = origin + Quaternion(direction, max(-arc, min(arc, old_angle + math.radians(offset)))) @ radial * rad
                chosen.append((0, elbow))
            for _, elbow in chosen:
                if frame >= 74:
                    settling = 1 - ease((frame - 74) / 6)
                    if (elbow - pose["elbow"]).length > .4 * settling + .00003:
                        continue
                    if math.degrees(q.rotation_difference(pose["q"]).angle) > 30 * settling + .002:
                        continue
                candidates.append(node(elbow, wrist, q, shoulder, score(elbow, wrist, q, roll), roll))
        states[side].append(candidates + [dict(baseline), baseline])
    if tick % 16 == 0:
        print("OVERHEAD_PLAN_CANDIDATES", frame, {s: len(states[s][-1]) for s in states}, flush=True)


paths, summaries = {}, {}
for side in start:
    costs = np.array([0.0])
    histories = np.array([tuple(states[side][0][0]["elbow"])])
    parents = [np.array([-1])]
    for index in range(1, len(states[side])):
        frame = 40 + index / 4
        previous, current = states[side][index - 1], states[side][index]
        if 56 < frame <= 64:
            parents.append(np.arange(len(previous)))
            histories = np.array([tuple(n["elbow"]) for n in previous])
            continue
        p, c = (np.array([tuple(n["elbow"]) for n in group]) for group in (previous, current))
        pq, cq = (np.array([tuple(n["q"]) for n in group]) for group in (previous, current))
        pq /= np.linalg.norm(pq, axis=1)[:, None]
        cq /= np.linalg.norm(cq, axis=1)[:, None]
        hand_angle = np.degrees(2 * np.arccos(np.clip(np.abs(cq @ pq.T), 0, 1)))
        velocity = c[:, None, :] - p[None, :, :]
        acceleration = c[:, None, :] - 2 * p[None, :, :] + histories[None, :, :]
        speed2, accel2 = (np.sum(v * v, axis=2) for v in (velocity, acceleration))
        allowed = (speed2 <= .10 ** 2) & (accel2 <= .031 ** 2) & (hand_angle <= 9)
        for key in ("upper", "lower"):
            pa, ca = (np.array([tuple(n[key]) for n in group]) for group in (previous, current))
            allowed &= ca @ pa.T >= math.cos(math.radians(8))
        transition = costs[None, :] + accel2 * 2000 + speed2 * 100 + hand_angle ** 2 * .3
        transition[~allowed] = np.inf
        chosen = np.argmin(transition, axis=1)
        next_cost = transition[np.arange(len(current)), chosen] + np.array([n["cost"] for n in current])
        # Retain the already-screened baseline chain as a guaranteed alternative.
        if not np.isfinite(transition[-1, -1]):
            raise RuntimeError(f"Baseline continuity outside planner bounds at {side} {frame}")
        chosen[-1] = len(previous) - 1
        next_cost[-1] = transition[-1, -1] + current[-1]["cost"]
        if not np.any(np.isfinite(next_cost)):
            raise RuntimeError(f"No continuous arm path at {side} {frame}")
        histories = p[chosen]
        costs = next_cost
        parents.append(chosen)
    chosen = 0
    path = []
    for index in range(len(states[side]) - 1, -1, -1):
        path.append(states[side][index][chosen])
        chosen = int(parents[index][chosen])
    paths[side] = list(reversed(path))
    summaries[side] = dict(cost=float(costs[0]), baseline_frames=sum(n is group[-1] for n, group in zip(paths[side], states[side])))
    if summaries[side]["baseline_frames"] > len(states[side]) * .9:
        raise RuntimeError(f"Planner fell back to an effectively unchanged {side} arm path")
    print("OVERHEAD_PLAN_PATH", side, summaries[side], flush=True)


def rotate(bone, q):
    parent = (rig.matrix_world @ bone.parent.matrix).to_quaternion()
    rest = (bone.parent.bone.matrix_local.inverted() @ bone.bone.matrix_local).to_quaternion()
    bone.rotation_mode = "QUATERNION"
    bone.rotation_quaternion = (parent @ rest).inverted() @ q
    bpy.context.view_layer.update()


last_upper = {s: ref["upper_q"].copy() for s, ref in start.items()}
last_local = {}
for tick in range(321, 640):
    frame = tick / 8
    scene.frame_set(int(frame), subframe=frame % 1)
    lo = int((frame - 40) * 4)
    weight = (frame - 40) * 4 - lo
    recover = ease((frame - 64) / 26)
    drive = ease((frame - 40) / 16)
    for side in start:
        a, b = paths[side][lo], paths[side][lo + 1]
        q = a["q"].slerp(b["q"], weight)
        arm, fore, hand = [rig.pose.bones["mixamorig:" + side + p] for p in ("Arm", "ForeArm", "Hand")]
        shoulder = rig.matrix_world @ arm.head
        if not weight:
            elbow, wrist = a["elbow"].copy(), a["wrist"].copy()
        else:
            # Interpolate the grasp in sword-local space, then refit the exact elbow circle.
            center, wq = grip.matrix_world @ grip_mean, pivot.matrix_world.to_quaternion()
            axis = wq @ local_axis
            al = start[side]["contact"].dot(local_axis) * (1 - recover) + ready[side]["contact"].dot(local_axis) * recover
            r1 = start[side]["contact"] - local_axis * start[side]["contact"].dot(local_axis)
            r2 = ready[side]["contact"] - local_axis * ready[side]["contact"].dot(local_axis)
            nominal = wq @ start[side]["relative"].slerp(ready[side]["relative"], recover)
            turn = q @ nominal.inverted()
            palm = center + axis * al + turn @ (wq @ r1.lerp(r2, recover).normalized()) * (r1.length * (1 - recover) + r2.length * recover)
            wrist = palm + q @ start[side]["palm"]
            data = circle_data(shoulder, wrist, start[side], q)
            if data is None:
                raise RuntimeError(f"No intermediate wrist fit {side} {frame}")
            origin, radius, direction, radial, arc = data
            elbow = origin + Quaternion(direction, projected_angle(data, a["elbow"].lerp(b["elbow"], weight))) @ radial * radius
        upper, lower = (elbow - shoulder).normalized(), (wrist - elbow).normalized()
        source_a, source_b = poses[40 + lo / 4][side], poses[40 + (lo + 1) / 4][side]
        source_upper = source_a["upper_q"].slerp(source_b["upper_q"], weight)
        raw = (source_upper @ Vector((0, 1, 0))).rotation_difference(upper) @ source_upper
        previous = last_upper[side]
        transport = (previous @ Vector((0, 1, 0))).rotation_difference(upper) @ previous
        twist = transport.inverted() @ raw
        angle = (2 * math.atan2(twist.y, twist.w) + math.pi) % (2 * math.pi) - math.pi
        if 56 < frame <= 64:
            upper_q = previous.copy()
        else:
            upper_q = Quaternion(upper, max(-math.radians(1.5), min(math.radians(1.5), angle))) @ transport
        last_upper[side] = upper_q.copy()
        fore_q = q @ source_a["fore_hand"].slerp(source_b["fore_hand"], weight)
        fore_q = (fore_q @ Vector((0, 1, 0))).rotation_difference(lower) @ fore_q
        for bone, target in ((arm, upper_q), (fore, fore_q), (hand, q)):
            rotate(bone, target)
            if bone.name in last_local and bone.rotation_quaternion.dot(last_local[bone.name]) < 0:
                bone.rotation_quaternion.negate()
            last_local[bone.name] = bone.rotation_quaternion.copy()
            bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)
        if ((rig.matrix_world @ hand.head) - wrist).length > .0001:
            raise RuntimeError(f"Reconstructed hand detached at {side} {frame}")
for layer in rig.animation_data.action.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for curve in bag.fcurves:
                if any('"mixamorig:' + s + p + '"' in curve.data_path for s in start for p in ("Arm", "ForeArm", "Hand")):
                    for key in curve.keyframe_points:
                        key.interpolation = "LINEAR"
scene["overhead_compact_path_source"] = SOURCE
scene["overhead_compact_path_review"] = "Non-installed continuous-arm review"
scene.frame_set(128)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, PREFIX + ".blend"))
with open(os.path.join(OUT, PREFIX + "-plan.json"), "w", encoding="utf-8") as handle:
    json.dump(dict(summary=summaries, paths={s: [dict(frame=40+i/4, elbow=tuple(n["elbow"]), roll=n["roll"]) for i, n in enumerate(path)] for s, path in paths.items()}), handle, indent=2)
print("OVERHEAD_COMPACT_PLAN_SAVED", PREFIX, flush=True)
