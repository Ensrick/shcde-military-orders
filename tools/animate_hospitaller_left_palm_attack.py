"""Experimental body/arm fitting; use the raised-head driver for the v7 preview."""

import math
import os
import sys
from functools import lru_cache

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hospitaller_torso_proxy import TorsoProxy
from hospitaller_helmet_proxy import HelmetProxy


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
PREFIX = os.environ.get("LEFT_ATTACK_PREFIX", "hospitaller-left-meshfit-experiment")
REUSE_BAKE = os.environ.get("LEFT_ATTACK_REUSE_BAKE")
LIFT_FORWARD = float(os.environ.get("LEFT_ATTACK_LIFT_FORWARD", "0.95"))
LIFT_HEIGHT = float(os.environ.get("LEFT_ATTACK_LIFT_HEIGHT", "0"))
LIFT_INWARD = float(os.environ.get("LEFT_ATTACK_LIFT_INWARD", "0.20"))
LIFT_LEAN = float(os.environ.get("LEFT_ATTACK_LIFT_LEAN", "-16"))
LIFT_UNWIND = float(os.environ.get("LEFT_ATTACK_LIFT_UNWIND", "50"))
BODY_TURN = float(os.environ.get("LEFT_ATTACK_BODY_TURN", "32"))
HAND_DRAW_BACK = float(os.environ.get("LEFT_ATTACK_DRAW_BACK", "0.22"))
CHEST_AVOIDANCE = float(os.environ.get("LEFT_ATTACK_CHEST_AVOIDANCE", "20000"))
RIGHT_SHOULDER_LEAD = float(os.environ.get("LEFT_ATTACK_SHOULDER_LEAD", "36"))
EDGE_SIGN = float(os.environ.get("LEFT_ATTACK_EDGE_SIGN", "1"))
PREP_ROLL = float(os.environ.get("LEFT_ATTACK_PREP_ROLL", "-60"))
LEFT_REGRIP_ROLL = float(os.environ.get("LEFT_ATTACK_REGRIP_ROLL", "45"))
RIGHT_REGRIP_ROLL = float(os.environ.get("LEFT_ATTACK_RIGHT_ROLL", "0"))
PREP_CENTER = Vector(tuple(float(v) for v in os.environ.get(
    "LEFT_ATTACK_PREP_CENTER", "0.70,0.60,3.95").split(",")))
reflection = Matrix.Diagonal((-1, 1, 1))
body_names = ("Hips", "Spine", "Spine1", "Spine2", "Neck", "Head", "RightShoulder", "LeftShoulder")
part_names = tuple(f"Sword{part}_low" for part in ("Blade", "Guard", "Grip", "Pommel"))


def ease(t):
    t = max(0, min(1, t))
    return t * t * (3 - 2 * t)


def bezier(points, t):
    return (points[0] * (1 - t) ** 3 + points[1] * 3 * (1 - t) ** 2 * t
            + points[2] * 3 * (1 - t) * t ** 2 + points[3] * t ** 3)


def geometry():
    grip, blade = (bpy.data.objects[name] for name in ("SwordGrip_low", "SwordBlade_low"))
    center = sum((grip.matrix_world @ v.co for v in grip.data.vertices), Vector()) / len(grip.data.vertices)
    vertices = [blade.matrix_world @ v.co for v in blade.data.vertices]
    tip = max(vertices, key=lambda p: (p - center).length)
    axis = (tip - center).normalized()
    edge = (blade.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
    return center, axis, (edge - axis * edge.dot(axis)).normalized(), vertices


def basis(axis, edge):
    return Matrix((axis, edge, axis.cross(edge))).transposed()


def capture():
    rig = bpy.data.objects["Templar"]
    return {
        "body": {name: (rig.matrix_world @ rig.pose.bones[f"mixamorig:{name}"].matrix).to_quaternion()
                 for name in body_names},
        "root": rig.location.copy(),
        "feet": {side: bpy.data.objects[f"{side} planted foot target"].matrix_world.translation.copy()
                 for side in ("Right", "Left")},
    }


bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-following-gaze-guard-trial.blend"))
bpy.context.scene.frame_set(12)
rig = bpy.data.objects["Templar"]
ready = capture()
ready_center, ready_axis, ready_edge, ready_vertices = geometry()
ready_basis = basis(ready_axis, ready_edge)
ready_bones = {bone.name: (rig.matrix_world @ bone.matrix).to_quaternion() for bone in rig.pose.bones}
ready_pose = {bone.name: bone.rotation_quaternion.copy() for bone in rig.pose.bones}
ready_parts = {name: bpy.data.objects[name].matrix_world.copy() for name in part_names}
ready_targets = {side: bpy.data.objects[f"{side} sword grip target"].matrix_world.copy() for side in ready["feet"]}
ready_arms = {}
ready_body = bpy.data.objects["Body"]
ready_evaluated = ready_body.evaluated_get(bpy.context.evaluated_depsgraph_get())
ready_mesh = ready_evaluated.to_mesh()
for side in ready["feet"]:
    arm, fore, hand, foot = (rig.pose.bones[f"mixamorig:{side}{part}"]
                            for part in ("Arm", "ForeArm", "Hand", "Foot"))
    hand_q = (rig.matrix_world @ hand.matrix).to_quaternion()
    ready_arms[side] = {
        "hand": hand_q, "fore_hand": hand_q.inverted() @ ready_bones[fore.name],
        "arm": ready_bones[arm.name], "arm_parent": ready_bones[arm.parent.name].inverted() @ ready_bones[arm.name],
        "elbow_parent": arm.parent.matrix.inverted() @ arm.tail,
        "wrist": (rig.matrix_world @ hand.head) - ready_center,
        "tail": (rig.matrix_world @ hand.tail) - ready_center,
        "hand_length": (rig.matrix_world.to_3x3() @ (hand.tail - hand.head)).length,
        "length1": (rig.matrix_world.to_3x3() @ (arm.tail - arm.head)).length,
        "length2": (rig.matrix_world.to_3x3() @ (fore.tail - fore.head)).length,
        "foot": (rig.matrix_world @ foot.matrix).to_quaternion(),
    }
    upper = (rig.matrix_world.to_3x3() @ (arm.tail - arm.head)).normalized()
    lower = (rig.matrix_world.to_3x3() @ (fore.tail - fore.head)).normalized()
    hinge = upper.cross(lower).normalized()
    hinge_basis = Matrix((hinge, upper, hinge.cross(upper))).transposed()
    ready_arms[side]["hinge_arm_local"] = hinge_basis.transposed() @ ready_bones[arm.name].to_matrix()
    group = ready_body.vertex_groups[f"mixamorig:{side}Arm"].index
    arm_world = rig.matrix_world @ arm.matrix
    ready_arms[side]["upper_scale"] = arm_world.to_scale()
    skin_indices = {v.index for v in ready_body.data.vertices
                    if any(g.group == group and g.weight > 0.5 for g in v.groups)}
    local_skin = {i: arm_world.inverted() @ (ready_evaluated.matrix_world @ ready_mesh.vertices[i].co)
                  for i in skin_indices}
    ready_arms[side]["upper_skin"] = list(local_skin.values())
    for edge in ready_body.data.edges:
        a, b = edge.vertices
        if a in skin_indices and b in skin_indices:
            ready_arms[side]["upper_skin"].extend(local_skin[a].lerp(local_skin[b], t)
                                                  for t in (0.25, 0.5, 0.75))
    ready_arms[side]["upper_skin"] = np.asarray([(*p, 1) for p in ready_arms[side]["upper_skin"]])
    print("LEFT_READY_BEND", side, math.degrees((fore.tail - fore.head).angle(hand.tail - hand.head)))
ready_evaluated.to_mesh_clear()

# Calibrate the actual open palm from the finger roots, not the old fist target.
for bone in rig.pose.bones:
    if bone.name.startswith("mixamorig:LeftHand") and bone.name != "mixamorig:LeftHand":
        bone.rotation_mode = "QUATERNION"
        bone.rotation_quaternion = Quaternion((1, 0, 0, 0))
bpy.context.view_layer.update()
hand = rig.pose.bones["mixamorig:LeftHand"]
wrist = rig.matrix_world @ hand.head
index = rig.matrix_world @ rig.pose.bones["mixamorig:LeftHandIndex1"].head
pinky = rig.matrix_world @ rig.pose.bones["mixamorig:LeftHandPinky1"].head
hand_q = ready_arms["Left"]["hand"]
palm_offset = hand_q.inverted() @ (wrist.lerp((index + pinky) / 2, 0.7) - wrist)
palm_normal = hand_q.inverted() @ (index - wrist).cross(pinky - wrist).normalized()
palm_forward = palm_offset.normalized()
palm_basis = Matrix((palm_forward.cross(palm_normal), palm_forward, palm_normal)).transposed()
support_along = min((p - ready_center).dot(ready_axis) for p in ready_vertices) + 0.12

bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-left-shoulder-guard-v3.blend"))
guard = capture()
guard_rig = bpy.data.objects["Templar"]
guard_right_q = (guard_rig.matrix_world @ guard_rig.pose.bones["mixamorig:RightHand"].matrix).to_quaternion()
guard_center, guard_axis, _, _ = geometry()
guard_right_radial = guard_rig.matrix_world @ guard_rig.pose.bones["mixamorig:RightHand"].tail - guard_center
guard_right_radial -= guard_axis * guard_right_radial.dot(guard_axis)
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-shoulder-led-cut-v2.blend"))
cut = {}
for sample in range(50 * 4, 74 * 4 + 1):
    frame = sample / 4
    bpy.context.scene.frame_set(int(frame), subframe=frame % 1)
    state = capture()
    state["root"].x *= -1
    state["feet"] = {side: reflection @ state["feet"]["Left" if side == "Right" else "Right"]
                     for side in ready["feet"]}
    source_body = state["body"].copy()
    for name in body_names:
        other = ("Left" + name[5:] if name.startswith("Right") else
                 "Right" + name[4:] if name.startswith("Left") else name)
        delta = (source_body[other] @ ready["body"][other].inverted()).to_matrix()
        state["body"][name] = (reflection @ delta @ reflection @ ready["body"][name].to_matrix()).to_quaternion()
    center, axis, edge, _ = geometry()
    state["center"] = reflection @ center
    state["rotation"] = (basis(reflection @ axis, reflection @ edge * EDGE_SIGN)
                          @ ready_basis.transposed()).to_quaternion()
    cut[frame] = state

bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-following-gaze-guard-trial.blend"))
scene = bpy.context.scene
scene.frame_set(12)
rig = bpy.data.objects["Templar"]
for obj in bpy.data.objects:
    if obj.animation_data:
        obj.animation_data_clear()
for bone in rig.pose.bones:
    bone.rotation_mode = "QUATERNION"
    bone.rotation_quaternion = ready_pose[bone.name]
for side in ready["feet"]:
    rig.pose.bones[f"mixamorig:{side}Hand"].constraints["Two-handed Norman sword grip"].mute = True
    rig.pose.bones[f"mixamorig:{side}Foot"].constraints["Attack planted foot"].use_rotation = True
scene.frame_start, scene.frame_end, scene.render.fps = 1, 96, 24
pivot = bpy.data.objects.new("Left attack sword and right grip", None)
scene.collection.objects.link(pivot)
pivot.rotation_mode = "QUATERNION"
pivot.matrix_world = Matrix.Translation(ready_center)
for name, matrix in ready_parts.items():
    obj = bpy.data.objects[name]
    obj.parent, obj.parent_type, obj.parent_bone = pivot, "OBJECT", ""
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.matrix_world = matrix
right_target = bpy.data.objects["Right sword grip target"]
right_target.parent, right_target.parent_type, right_target.parent_bone = pivot, "OBJECT", ""
right_target.matrix_parent_inverse = Matrix.Identity(4)
right_target.matrix_world = ready_targets["Right"]
left_target = bpy.data.objects["Left sword grip target"]
left_target.parent = None
support_target = bpy.data.objects.new("Left open palm blade contact", None)
scene.collection.objects.link(support_target)
support_target.empty_display_size = 0.06
feet = {side: bpy.data.objects[f"{side} planted foot target"] for side in ready["feet"]}
prep_axis = Vector((0, -math.sqrt(1 - 0.03 ** 2), -0.03))
prep_edge = Vector((0, 0, 1))
prep_edge = (prep_edge - prep_axis * prep_edge.dot(prep_axis)).normalized()
prep_rotation = Quaternion(prep_axis, math.radians(PREP_ROLL)) @ (
    basis(prep_axis, prep_edge * EDGE_SIGN) @ ready_basis.transposed()).to_quaternion()
calibrated_right_local = prep_rotation.inverted() @ (
    Quaternion(Vector((0, 0, 1)), math.radians(BODY_TURN)) @ guard_right_q)
prep_tail = prep_rotation @ ready_arms["Right"]["tail"]
prep_radial = prep_tail - prep_axis * prep_tail.dot(prep_axis)
calibrated_right_roll = math.atan2(prep_axis.dot(prep_radial.cross(guard_right_radial)),
                                  prep_radial.dot(guard_right_radial))
prep_face = prep_rotation @ ready_axis.cross(ready_edge)
face_sign = 1 if prep_face.z >= 0 else -1
identity = Quaternion((1, 0, 0, 0))
previous_quaternions = {}
previous_elbows = {}
previous_elbow_velocities = {}
previous_rolls = {"Right": 0.0, "Left": 0.0}
flow_weight = 4000
torso = TorsoProxy(bpy.data.objects["Body"])
helmet = HelmetProxy(bpy.data.objects["Helmet"])


def set_world_rotation(bone, rotation):
    parent = (rig.matrix_world @ bone.parent.matrix).to_quaternion() if bone.parent else rig.matrix_world.to_quaternion()
    rest = ((bone.parent.bone.matrix_local.inverted() @ bone.bone.matrix_local)
            if bone.parent else bone.bone.matrix_local).to_quaternion()
    local = (parent @ rest).inverted() @ rotation
    if bone.name in previous_quaternions and local.dot(previous_quaternions[bone.name]) < 0:
        local.negate()
    bone.rotation_quaternion = local
    previous_quaternions[bone.name] = local.copy()
    bpy.context.view_layer.update()


def blend_body(a, b, t):
    return {"body": {name: a["body"][name].slerp(b["body"][name], t) for name in body_names},
            "root": a["root"].lerp(b["root"], t),
            "feet": {side: a["feet"][side].lerp(b["feet"][side], t) for side in feet}}


def upper_orientation(side, shoulder, elbow, wrist):
    reference = ready_arms[side]
    if side == "Right":
        upper, lower = (elbow - shoulder).normalized(), (wrist - elbow).normalized()
        hinge = upper.cross(lower).normalized()
        return (Matrix((hinge, upper, hinge.cross(upper))).transposed()
                @ reference["hinge_arm_local"]).to_quaternion()
    arm = rig.pose.bones[f"mixamorig:{side}Arm"]
    q = (rig.matrix_world @ arm.parent.matrix).to_quaternion() @ reference["arm_parent"]
    return (q @ Vector((0, 1, 0))).rotation_difference((elbow - shoulder).normalized()) @ q


def head_clearance(side, shoulder, elbow, wrist, hand_q):
    reference = ready_arms[side]
    q = upper_orientation(side, shoulder, elbow, wrist)
    matrix = (Matrix.Translation(shoulder) @ q.to_matrix().to_4x4()
              @ Matrix.Diagonal((*reference["upper_scale"], 1)))
    upper = helmet.skin_clearance_bound(matrix, reference["upper_skin"])
    palm = wrist + hand_q @ Vector((0, reference["hand_length"], 0))
    shafts = min(helmet.clearance(a.lerp(b, t / 8)) - radius
                 for a, b, radius in ((elbow, wrist, .14), (wrist, palm, .10)) for t in range(9))
    return min(upper, shafts)


def contact_elbow(side, wrist, hand_q, goal):
    shoulder = rig.matrix_world @ rig.pose.bones[f"mixamorig:{side}Arm"].head
    reference = ready_arms[side]
    length1, length2 = reference["length1"], reference["length2"]
    delta = wrist - shoulder
    distance = delta.length
    if not abs(length1 - length2) < distance < length1 + length2:
        return None
    direction = delta.normalized()
    along = (length1 ** 2 - length2 ** 2 + distance ** 2) / (2 * distance)
    circle = shoulder + direction * along
    radius = math.sqrt(max(0, length1 ** 2 - along ** 2))
    hand_y = hand_q @ Vector((0, 1, 0))
    radial = -hand_y + direction * hand_y.dot(direction)
    if radial.length < 0.001:
        radial = goal - circle
        radial -= direction * radial.dot(direction)
    radial.normalize()
    desired = goal - circle
    desired -= direction * desired.dot(direction)
    angle = math.atan2(direction.dot(radial.cross(desired)), radial.dot(desired))
    projected = (hand_y - direction * hand_y.dot(direction)).length
    cosine = ((length2 * math.cos(math.radians(35)) - (distance - along) * hand_y.dot(direction))
              / max(1e-8, radius * projected))
    limit = math.acos(max(-1, min(1, cosine)))

    @lru_cache(maxsize=None)
    def candidate(theta):
        point = circle + (Quaternion(direction, theta) @ radial) * radius
        clearance = torso.arm_clearance(shoulder, point, wrist)
        head_room = head_clearance(side, shoulder, point, wrist, hand_q)
        travel = (point - previous_elbows.get(side, point)).length_squared
        acceleration = (point - previous_elbows.get(side, point)
                        - previous_elbow_velocities.get(side, Vector())).length_squared
        score = ((point - goal).length_squared * 200 + travel * 400
                 + acceleration * (flow_weight if side == "Right" else 0)
                 + max(0, 0.08 - clearance) ** 2 * CHEST_AVOIDANCE
                 + max(0, 0.045 - head_room) ** 2 * 30000)
        return score, point

    angles = [max(-limit, min(limit, angle))] + [-limit + 2 * limit * i / 12 for i in range(13)]
    best = min(angles, key=lambda theta: candidate(theta)[0])
    # Refine the selected basin continuously; coarse elbow-angle bins chatter.
    lower, upper = max(-limit, best - limit / 6), min(limit, best + limit / 6)
    ratio = (math.sqrt(5) - 1) / 2
    for iteration in range(22):
        a, b = upper - ratio * (upper - lower), lower + ratio * (upper - lower)
        if candidate(a)[0] < candidate(b)[0]:
            upper = b
        else:
            lower = a
    best = min((best, lower, (lower + upper) / 2, upper), key=lambda theta: candidate(theta)[0])
    return candidate(best)[1]


def fit_contact_roll(side, wrist, hand_q, contact, turn_axis, goal, amount):
    """Swivel a grasp around its handle, or an open palm within the blade plane."""
    shoulder = rig.matrix_world @ rig.pose.bones[f"mixamorig:{side}Arm"].head
    reference = ready_arms[side]
    length1, length2 = reference["length1"], reference["length2"]
    previous = previous_rolls[side]
    if side in previous_elbows:
        goal = goal.lerp(previous_elbows[side], 0.85 * (1 - recovery))

    @lru_cache(maxsize=None)
    def candidate(degrees):
        turn = Quaternion(turn_axis, math.radians(degrees) * amount)
        point = contact + turn @ (wrist - contact)
        q = turn @ hand_q
        delta = point - shoulder
        distance = delta.length
        if distance >= length1 + length2 or distance <= abs(length1 - length2):
            return 1e8 + distance, point, q
        elbow = contact_elbow(side, point, q, goal)
        bend = math.degrees((point - elbow).angle(q @ Vector((0, 1, 0))))
        travel = (elbow - previous_elbows.get(side, elbow)).length_squared
        clearance = torso.arm_clearance(shoulder, elbow, point)
        head_room = head_clearance(side, shoulder, elbow, point, q)
        acceleration = (elbow - previous_elbows.get(side, elbow)
                        - previous_elbow_velocities.get(side, Vector())).length_squared
        score = (max(0, bend - 28) ** 2 * 2 + travel * 400
                 + acceleration * (flow_weight if side == "Right" else 0)
                 + (degrees - previous) ** 2 * 0.015 + degrees ** 2 * 0.0005
                 + max(0, 0.08 - clearance) ** 2 * CHEST_AVOIDANCE
                 + max(0, 0.045 - head_room) ** 2 * 30000)
        return score, point, q

    angle = previous
    lower, upper = max(-85, previous - 4), min(85, previous + 4)
    for step in (16, 8, 4, 2, 1, 0.5, 0.125, 0.03125):
        for iteration in range(3):
            angle = min((max(lower, min(upper, angle + direction * step)) for direction in (-1, 0, 1)),
                        key=lambda a: candidate(a)[0])
    previous_rolls[side] = angle
    _, point, q = candidate(angle)
    return point, q


def solve_arm(side, wrist, hand_q, goal, smooth_goal=False):
    reference = ready_arms[side]
    arm, fore, hand = (rig.pose.bones[f"mixamorig:{side}{part}"] for part in ("Arm", "ForeArm", "Hand"))
    shoulder = rig.matrix_world @ arm.head
    hand_y = hand_q @ Vector((0, 1, 0))
    if side in previous_elbows and not smooth_goal:
        goal = goal.lerp(previous_elbows[side], 0.85 * (1 - recovery))
    elbow = contact_elbow(side, wrist, hand_q, goal)
    if elbow is None:
        raise RuntimeError(f"Unreachable {side} wrist at frame {scene.frame_current_final:.2f}")
    arm_q = upper_orientation(side, shoulder, elbow, wrist)
    fore_q = hand_q @ reference["fore_hand"]
    fore_q = (fore_q @ Vector((0, 1, 0))).rotation_difference((wrist - elbow).normalized()) @ fore_q
    for bone, rotation in ((arm, arm_q), (fore, fore_q), (hand, hand_q)):
        set_world_rotation(bone, rotation)
        bone.keyframe_insert(data_path="rotation_quaternion", frame=scene.frame_current_final)
    previous_elbow_velocities[side] = elbow - previous_elbows.get(side, elbow)
    previous_elbows[side] = elbow.copy()
    return math.degrees((wrist - elbow).angle(hand_y)), elbow


for sample in (() if REUSE_BAKE else range(4, 96 * 4 + 1)):
    frame = sample / 4
    scene.frame_set(int(frame), subframe=frame % 1)
    prep = ease((frame - 8) / 26)
    wind = ease((frame - 38) / 16)
    recovery = ease((frame - 74) / 18)
    body_prep = ease((frame - 8) / 22)
    if frame <= 38:
        state = blend_body(ready, guard, body_prep)
        center = bezier((ready_center, ready_center + Vector((0, -0.40, 0.3)),
                         PREP_CENTER + Vector((0, -0.40, 0.15)), PREP_CENTER), prep)
        rotation = identity.slerp(prep_rotation, prep)
    elif frame <= 54:
        state = blend_body(guard, cut[50], wind)
        center = bezier((PREP_CENTER, PREP_CENTER + Vector((0.05, -0.25, 0.45)),
                         cut[50]["center"] + Vector((0.1, 0.20, 0.25)), cut[50]["center"]), wind)
        rotation = prep_rotation.slerp(cut[50]["rotation"], wind)
        for side in feet:
            state["feet"][side].z += (0.22 if side == "Left" else 0.06) * math.sin(math.pi * wind)
    elif frame <= 74:
        source_frame = min(74, frame - 4)
        state = cut[source_frame]
        center, rotation = state["center"], state["rotation"]
    else:
        state = blend_body(cut[70], ready, recovery)
        center = bezier((cut[70]["center"], cut[70]["center"] + Vector((0, -0.35, 0.2)),
                         ready_center + Vector((0, -0.35, 0.1)), ready_center), recovery)
        rotation = cut[70]["rotation"].slerp(identity, recovery)
        for side in feet:
            state["feet"][side].z += 0.18 * math.sin(math.pi * recovery)
    load = body_prep * (1 - ease((frame - 54) / 14))
    shares = {"Hips": 0.33, "Spine": 0.42, "Spine1": 0.67, "Spine2": 1.0,
              "Neck": 0.58, "Head": 0.42, "RightShoulder": 1.0, "LeftShoulder": 1.0}
    state = {**state, "body": {name: Quaternion(Vector((0, 0, 1)), math.radians(BODY_TURN) * load * shares[name])
                              @ state["body"][name] for name in body_names}}
    state["body"]["RightShoulder"] = Quaternion(Vector((0, 0, 1)), math.radians(RIGHT_SHOULDER_LEAD) * load) @ state["body"]["RightShoulder"]
    lift_clearance = ease((frame - 38) / 12) * (1 - ease((frame - 56) / 10))
    chest_side = (state["body"]["Spine2"] @ ready["body"]["Spine2"].inverted()) @ Vector((1, 0, 0))
    chest_side.z = 0
    chest_side.normalize()
    for name, share in (("Hips", 0.33), ("Spine", 0.45), ("Spine1", 0.70), ("Spine2", 1),
                        ("RightShoulder", 1), ("LeftShoulder", 1), ("Neck", 0.8), ("Head", 0.65)):
        state["body"][name] = (Quaternion(chest_side, math.radians(LIFT_LEAN) * lift_clearance * share)
                               @ Quaternion(Vector((0, 0, 1)), -math.radians(LIFT_UNWIND) * lift_clearance * share)
                               @ state["body"][name])
    center = center + Vector((0, HAND_DRAW_BACK * prep * (1 - ease((frame - 42) / 12)), 0))
    center += Vector((-LIFT_INWARD, -LIFT_FORWARD, LIFT_HEIGHT)) * lift_clearance
    prep_clearance = ease((frame - 14) / 8) * (1 - ease((frame - 24) / 8))
    center += Vector((0.40, -0.15, -0.08)) * prep_clearance
    rig.location = state["root"]
    rig.keyframe_insert(data_path="location", frame=frame)
    for name in body_names:
        bone = rig.pose.bones[f"mixamorig:{name}"]
        set_world_rotation(bone, state["body"][name])
        bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    for side, obj in feet.items():
        obj.location = state["feet"][side]
        obj.rotation_mode = "QUATERNION"
        obj.rotation_quaternion = ready_arms[side]["foot"]
        obj.keyframe_insert(data_path="location", frame=frame)
        obj.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    opening = ease((frame - 8) / 8) * (1 - wind) * (1 - recovery)
    supporting = ease((frame - 12) / 20) * (1 - wind) * (1 - recovery)
    axis = rotation @ ready_axis
    normal = rotation @ ready_axis.cross(ready_edge) * face_sign
    support_q = (Matrix((axis.cross(normal), axis, normal)).transposed() @ palm_basis.transposed()).to_quaternion()
    support_offset = axis * support_along - normal * 0.035 - support_q @ palm_offset
    offsets = {"Right": rotation @ ready_arms["Right"]["wrist"],
               "Left": (rotation @ ready_arms["Left"]["wrist"]).lerp(support_offset, supporting)}
    reference_amount = prep * (1 - wind)
    right_q = rotation @ ready_arms["Right"]["hand"].slerp(calibrated_right_local, reference_amount)
    native_tail = rotation @ ready_arms["Right"]["tail"]
    along = native_tail.dot(axis)
    native_radial = native_tail - axis * along
    tail_radial = Quaternion(axis, calibrated_right_roll * reference_amount) @ native_radial
    offsets["Right"] = axis * along + tail_radial - right_q @ Vector((0, ready_arms["Right"]["hand_length"], 0))
    grip_turn = Quaternion(axis, math.radians(LEFT_REGRIP_ROLL) * prep * (1 - recovery))
    left_offset = rotation @ ready_arms["Left"]["wrist"]
    left_anchor = axis * left_offset.dot(axis)
    offsets["Left"] = (left_anchor + grip_turn @ (left_offset - left_anchor)).lerp(support_offset, supporting)
    right_turn = Quaternion(axis, math.radians(RIGHT_REGRIP_ROLL) * prep * (1 - wind) * (1 - recovery))
    right_offset = offsets["Right"]
    right_anchor = axis * right_offset.dot(axis)
    offsets["Right"] = right_anchor + right_turn @ (right_offset - right_anchor)
    # Translate the shared weapon, never stretch either arm to reach an authored waypoint.
    for iteration in range(8):
        for side, offset in offsets.items():
            shoulder = rig.matrix_world @ rig.pose.bones[f"mixamorig:{side}Arm"].head
            reach = ready_arms[side]["length1"] + ready_arms[side]["length2"]
            delta = center + offset - shoulder
            threshold, width = reach * 0.94, reach * 0.04
            if iteration == 0 and delta.length > threshold:
                distance = threshold + width * math.tanh((delta.length - threshold) / width)
                center -= delta.normalized() * (delta.length - distance)
            elif delta.length > reach * 0.985:
                center -= delta.normalized() * (delta.length - reach * 0.985)
    pivot.location, pivot.rotation_quaternion = center, rotation
    pivot.keyframe_insert(data_path="location", frame=frame)
    pivot.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    bpy.context.view_layer.update()
    axis, edge = rotation @ ready_axis, rotation @ ready_edge
    normal = rotation @ ready_axis.cross(ready_edge) * face_sign
    support_q = (Matrix((axis.cross(normal), axis, normal)).transposed() @ palm_basis.transposed()).to_quaternion()
    contact = center + axis * support_along
    left_grip_q = grip_turn @ rotation @ ready_arms["Left"]["hand"]
    left_q = left_grip_q.slerp(support_q, supporting)
    left_wrist = center + offsets["Left"]
    support_target.location = contact
    support_target.keyframe_insert(data_path="location", frame=frame)
    for bone in rig.pose.bones:
        if bone.name.startswith("mixamorig:LeftHand") and bone.name != "mixamorig:LeftHand":
            bone.rotation_quaternion = ready_pose[bone.name].slerp(identity, opening)
            bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    leftward = (state["body"]["Spine2"] @ ready["body"]["Spine2"].inverted()) @ Vector((1, 0, 0))
    leftward.z = 0
    leftward.normalize()
    forward = Vector((leftward.y, -leftward.x, 0)).normalized()
    torso.update()
    helmet.update()
    values = []
    for side in feet:
        arm = rig.pose.bones[f"mixamorig:{side}Arm"]
        shoulder = rig.matrix_world @ arm.head
        outward = leftward if side == "Left" else -leftward
        if side == "Left":
            goal = shoulder + outward * (0.65 * opening + 0.20 * (1 - opening)) + forward * 0.25
            goal.z += 0.15 * opening - 0.40 * (1 - opening)
            wrist, hand_q = left_wrist, left_q
        else:
            goal = shoulder + forward * (0.65 + 0.30 * lift_clearance) + outward * 0.15 - Vector((0, 0, 0.15))
            wrist, hand_q = center + offsets[side], right_turn @ right_q
        weight = ease((frame - 8) / 10) * (1 - recovery)
        carried_elbow = rig.matrix_world @ arm.parent.matrix @ ready_arms[side]["elbow_parent"]
        goal = carried_elbow.lerp(goal, weight)
        if side == "Right":
            contact_anchor = center + axis * (wrist - center).dot(axis)
            wrist, hand_q = fit_contact_roll(side, wrist, hand_q, contact_anchor, axis, goal,
                                             ease((frame - 8) / 6) * (1 - recovery))
        elif frame > 8:
            closed_anchor = center + axis * (wrist - center).dot(axis)
            anchor = closed_anchor.lerp(contact - normal * 0.035, supporting)
            swivel_axis = axis.lerp(normal, supporting).normalized()
            wrist, hand_q = fit_contact_roll(side, wrist, hand_q, anchor, swivel_axis, goal,
                                             ease((frame - 8) / 8) * (1 - recovery))
        if frame <= 8 or frame == 96:
            for part in ("Arm", "ForeArm", "Hand"):
                bone = rig.pose.bones[f"mixamorig:{side}{part}"]
                set_world_rotation(bone, ready_bones[bone.name])
                bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)
            elbow = rig.matrix_world @ arm.tail
            bend = 0
            previous_elbows[side] = elbow.copy()
            previous_elbow_velocities[side] = Vector()
        else:
            bend, elbow = solve_arm(side, wrist, hand_q, goal)
        if side == "Left":
            hand = rig.pose.bones["mixamorig:LeftHand"]
            left_target.location = rig.matrix_world @ hand.tail
            left_target.keyframe_insert(data_path="location", frame=frame)
        else:
            hand = rig.pose.bones["mixamorig:RightHand"]
            right_target.location = pivot.matrix_world.inverted() @ (rig.matrix_world @ hand.tail)
            right_target.keyframe_insert(data_path="location", frame=frame)
        values.append((side, round(bend, 1), tuple(round(v, 3) for v in elbow)))
    if frame in (1, 16, 24, 32, 38, 42, 46, 50, 54, 58, 62, 66, 70, 74, 86, 96):
        print("LEFT_ATTACK", frame, "OPEN", round(opening, 3), "CENTER", tuple(round(v, 3) for v in center),
              "AXIS", tuple(round(v, 3) for v in axis), "ARMS", values, flush=True)

# Regularize the contact roll and elbow guide in their moving reference frames.
# Reconstruct the wrist from the exact handle contact, then resolve bone lengths;
# smoothing world-space bone transforms directly would loosen the grasp.
if REUSE_BAKE:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, REUSE_BAKE + ".blend"))
    scene, rig = bpy.context.scene, bpy.data.objects["Templar"]
    pivot = bpy.data.objects["Left attack sword and right grip"]
    right_target = bpy.data.objects["Right sword grip target"]
    left_target = bpy.data.objects["Left sword grip target"]
    support_target = bpy.data.objects["Left open palm blade contact"]
    feet = {side: bpy.data.objects[f"{side} planted foot target"] for side in ready["feet"]}
    torso, helmet = TorsoProxy(bpy.data.objects["Body"]), HelmetProxy(bpy.data.objects["Helmet"])
    previous_elbows.clear()
    previous_elbow_velocities.clear()
    previous_quaternions.clear()
right_samples = []
for sample in range(4, 96 * 4 + 1):
    frame = sample / 4
    scene.frame_set(int(frame), subframe=frame % 1)
    arm, hand = (rig.pose.bones[f"mixamorig:Right{part}"] for part in ("Arm", "Hand"))
    chest = rig.matrix_world @ rig.pose.bones["mixamorig:Spine2"].matrix
    weapon_q = pivot.matrix_world.to_quaternion()
    local_q = weapon_q.inverted() @ (rig.matrix_world @ hand.matrix).to_quaternion()
    if right_samples and local_q.dot(right_samples[-1]["hand"]) < 0:
        local_q.negate()
    right_samples.append({"frame": frame, "hand": local_q,
                          "tail": pivot.matrix_world.inverted() @ (rig.matrix_world @ hand.tail),
                          "elbow": chest.inverted() @ (rig.matrix_world @ arm.tail)})
previous_elbows.pop("Right", None)
previous_elbow_velocities.pop("Right", None)
previous_rolls["Right"] = 0
flow_weight = float(os.environ.get("LEFT_ATTACK_POST_FLOW_WEIGHT", "100000"))
for i, sample in enumerate(right_samples):
    frame = sample["frame"]
    scene.frame_set(int(frame), subframe=frame % 1)
    amount = ease((frame - 38) / 4) * (1 - ease((frame - 70) / 18))
    if not amount:
        current_elbow = rig.matrix_world @ rig.pose.bones["mixamorig:RightArm"].tail
        previous_elbow_velocities["Right"] = current_elbow - previous_elbows.get("Right", current_elbow)
        previous_elbows["Right"] = current_elbow
        continue
    weights = [(j, math.exp(-0.5 * ((j - i) / 10) ** 2))
               for j in range(max(0, i - 30), min(len(right_samples), i + 31))]
    total = sum(w for j, w in weights)
    tail = sum((right_samples[j]["tail"] * w for j, w in weights), Vector()) / total
    goal = sum((right_samples[j]["elbow"] * w for j, w in weights), Vector()) / total
    components = [sum(right_samples[j]["hand"][k] * w for j, w in weights) / total for k in range(4)]
    local_q = sample["hand"].slerp(Quaternion(components).normalized(), amount)
    tail = sample["tail"].lerp(tail, amount)
    along = sample["tail"].dot(ready_axis)
    radius = (sample["tail"] - ready_axis * along).length
    radial = tail - ready_axis * tail.dot(ready_axis)
    tail = ready_axis * along + radial.normalized() * radius
    contact = pivot.matrix_world @ tail
    hand_q = pivot.matrix_world.to_quaternion() @ local_q
    wrist = contact - hand_q @ Vector((0, ready_arms["Right"]["hand_length"], 0))
    chest = rig.matrix_world @ rig.pose.bones["mixamorig:Spine2"].matrix
    goal = chest @ sample["elbow"].lerp(goal, amount)
    torso.update()
    helmet.update()
    recovery = ease((frame - 74) / 18)
    axis = pivot.matrix_world.to_quaternion() @ ready_axis
    anchor = pivot.matrix_world.translation + axis * (wrist - pivot.matrix_world.translation).dot(axis)
    wrist, hand_q = fit_contact_roll("Right", wrist, hand_q, anchor, axis, goal, amount)
    bend, elbow = solve_arm("Right", wrist, hand_q, goal, smooth_goal=True)
    right_target.location = pivot.matrix_world.inverted() @ (rig.matrix_world @ rig.pose.bones["mixamorig:RightHand"].tail)
    right_target.keyframe_insert(data_path="location", frame=frame)

for obj in (rig, pivot, right_target, left_target, support_target, *feet.values()):
    if obj.animation_data and obj.animation_data.action:
        for layer in obj.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for key in curve.keyframe_points:
                            key.interpolation = "LINEAR"
scene["left_support_palm_offset"] = tuple(palm_offset)
scene["left_support_palm_normal"] = tuple(palm_normal)
scene["left_support_face_sign"] = face_sign
scene["left_attack_edge_sign"] = EDGE_SIGN
scene["left_attack_support_along"] = support_along
scene["left_attack_regrip_roll"] = LEFT_REGRIP_ROLL
scene["left_attack_wrist_axis_cap"] = 35.0
scene["left_attack_additional_chest_turn"] = BODY_TURN
scene["left_attack_draw_back"] = HAND_DRAW_BACK
scene["right_arm_alignment"] = "ready-calibrated elbow hinge plane (no shortest-arc shoulder singularity)"
scene["raised_sword_forward_clearance"] = LIFT_FORWARD
scene["raised_sword_body_lean"] = LIFT_LEAN
scene["raised_sword_body_unwind"] = LIFT_UNWIND
scene.frame_set(32)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PREFIX}.blend"))
camera = scene.camera
look = Vector((0, -0.10, 3.45))
frames = (tuple(int(v) for v in os.environ["RENDER_FRAMES"].split(","))
          if os.environ.get("RENDER_FRAMES") else range(1, 97))
for view, angle in (("front", 0), ("threequarter", 0.65), ("side", 1.2),
                    ("left-threequarter", -0.65), ("rear-threequarter", 2.5)):
    if os.environ.get("PREVIEW_VIEW") not in (None, view):
        continue
    camera.location = look + Vector((math.sin(angle), -math.cos(angle), 0.25)).normalized() * 18
    camera.rotation_euler = (look - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = 8
    for frame in frames:
        scene.frame_set(frame)
        scene.render.filepath = os.path.join(OUT, f"{PREFIX}-{view}-{frame:03d}.png")
        bpy.ops.render.render(write_still=True)
