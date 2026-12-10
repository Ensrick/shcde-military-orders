"""Whole-body thrust trial with exact handle contacts and calibrated arm hinges."""

import json
import math
import os
import sys
from functools import lru_cache

import bpy
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hospitaller_torso_proxy import TorsoProxy
from hospitaller_helmet_proxy import HelmetProxy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
PREFIX = os.environ.get("THRUST_PREFIX", "hospitaller-thrust-v2")
PREP = Vector(tuple(float(v) for v in os.environ.get("THRUST_PREP", ".45,-.50,2.95").split(",")))
EXTEND = Vector(tuple(float(v) for v in os.environ.get("THRUST_EXTEND", ".12,-1.00,3.12").split(",")))
TURN = float(os.environ.get("THRUST_BODY_TURN", "40"))
BACK_STEP = float(os.environ.get("THRUST_BACK_STEP", ".48"))
LOAD_RETREAT = float(os.environ.get("THRUST_LOAD_RETREAT", ".20"))
CROUCH = float(os.environ.get("THRUST_CROUCH", ".08"))
HIP_SHARE = float(os.environ.get("THRUST_HIP_SHARE", ".50"))
LOAD_LEAN = float(os.environ.get("THRUST_LOAD_LEAN", "-3"))
GUARD_SOURCE = os.environ.get("THRUST_GUARD_SOURCE")
GUARD_FULL_MIRROR = os.environ.get("THRUST_GUARD_FULL_MIRROR", "0") == "1"
GUARD_FLOW_WEIGHT = float(os.environ.get("THRUST_GUARD_FLOW_WEIGHT", "4000"))
GUARD_MIRROR_BODY_PHASE = float(os.environ.get("THRUST_GUARD_MIRROR_BODY_PHASE", "1"))
GUARD_MIRROR_LOWER_POWER = float(os.environ.get("THRUST_GUARD_MIRROR_LOWER_POWER", "0"))
GUARD_MIRROR_PRESERVE_GRIP = os.environ.get("THRUST_GUARD_MIRROR_PRESERVE_GRIP", "0") == "1"
GUARD_MIRROR_PREP_FORWARD = float(os.environ.get("THRUST_GUARD_MIRROR_PREP_FORWARD", "0"))
GUARD_MIRROR_MIXED_GRIP = os.environ.get("THRUST_GUARD_MIRROR_MIXED_GRIP", "0") == "1"
GUARD_MIRROR_PREP_BODY_LAG = os.environ.get("THRUST_GUARD_MIRROR_PREP_BODY_LAG", "0") == "1"
GUARD_MIRROR_PREP_RIGHT_ROLL = float(os.environ.get("THRUST_GUARD_MIRROR_PREP_RIGHT_ROLL", "0"))
GUARD_FRAME = float(os.environ.get("THRUST_GUARD_FRAME", "38"))
GUARD_FORWARD_ARC = float(os.environ.get("THRUST_GUARD_FORWARD_ARC", "0"))
GUARD_SIDE_ARC = float(os.environ.get("THRUST_GUARD_SIDE_ARC", "0"))
GUARD_ROOT_LEAD = float(os.environ.get("THRUST_GUARD_ROOT_LEAD", "0"))
GUARD_ROOT_FADE = tuple(float(v) for v in os.environ.get("THRUST_GUARD_ROOT_FADE", "0,0").split(","))
GUARD_HEIGHT_ARC = float(os.environ.get("THRUST_GUARD_HEIGHT_ARC", "0"))
GUARD_LOWER_POWER = float(os.environ.get("THRUST_GUARD_LOWER_POWER", "1"))
GUARD_TIP_DIP = float(os.environ.get("THRUST_GUARD_TIP_DIP", "25"))
GUARD_BODY_POWER = float(os.environ.get("THRUST_GUARD_BODY_POWER", "2"))
GUARD_FINISH_SHIFT = Vector(tuple(float(v) for v in os.environ.get("THRUST_GUARD_FINISH_SHIFT", "-.20,0,0").split(",")))
GUARD_ROLL_STEP = float(os.environ.get("THRUST_GUARD_ROLL_STEP", "4"))
GUARD_FINISH_BODY_SHARE = float(os.environ.get("THRUST_GUARD_FINISH_BODY_SHARE", "0"))
GUARD_FINISH_ROOT_SHIFT = Vector(tuple(float(v) for v in os.environ.get("THRUST_GUARD_FINISH_ROOT_SHIFT", "0,0,0").split(",")))
GUARD_RETURN = os.environ.get("THRUST_GUARD_RETURN", "1") == "1"
GUARD_REFIT_PREP = os.environ.get("THRUST_GUARD_REFIT_PREP", "0") == "1"
GUARD_PREP_ONLY = os.environ.get("THRUST_GUARD_PREP_ONLY", "0") == "1"
GUARD_FLAT_FEET = os.environ.get("THRUST_GUARD_FLAT_FEET", "0") == "1"
GUARD_PREP_SHIFT = Vector(tuple(float(v) for v in os.environ.get("THRUST_GUARD_PREP_SHIFT", "0,0,0").split(",")))
GUARD_PREP_HAND_ROLL = tuple(float(v) for v in os.environ.get("THRUST_GUARD_PREP_HAND_ROLL", "0,0").split(","))
GUARD_FINISH_GRIP_SHARE = float(os.environ.get("THRUST_GUARD_FINISH_GRIP_SHARE", "0"))
GUARD_FINISH_ROLL_SHARE = float(os.environ.get("THRUST_GUARD_FINISH_ROLL_SHARE", "0"))
GUARD_ELBOW_WEIGHT = float(os.environ.get("THRUST_GUARD_ELBOW_WEIGHT", "50"))
GUARD_ROLL_WEIGHT = float(os.environ.get("THRUST_GUARD_ROLL_WEIGHT", ".0005"))
body_names = ("Hips", "Spine", "Spine1", "Spine2", "Neck", "Head", "RightShoulder", "LeftShoulder")
part_names = tuple("Sword" + part + "_low" for part in ("Blade", "Guard", "Grip", "Pommel"))


def capture_guard_state():
    source_rig = bpy.data.objects["Templar"]
    source_grip = bpy.data.objects["SwordGrip_low"]
    source_center = sum((source_grip.matrix_world @ v.co for v in source_grip.data.vertices), Vector()) / len(source_grip.data.vertices)
    source_blade = bpy.data.objects["SwordBlade_low"]
    source_tip = max((source_blade.matrix_world @ v.co for v in source_blade.data.vertices), key=lambda p: (p - source_center).length)
    return dict(
        root=source_rig.location.copy(), center=source_center,
        axis=(source_tip - source_center).normalized(),
        weapon=bpy.data.objects["SwordBlade_low"].matrix_world.to_quaternion(),
        bones={bone.name: (source_rig.matrix_world @ bone.matrix).to_quaternion()
               for bone in source_rig.pose.bones},
        contacts={side: source_rig.matrix_world @ source_rig.pose.bones["mixamorig:" + side + "Hand"].tail - source_center
                  for side in ("Right", "Left")},
        feet={side: Matrix.LocRotScale(
                  bpy.data.objects[side + " planted foot target"].matrix_world.translation,
                  (source_rig.matrix_world @ source_rig.pose.bones["mixamorig:" + side + "Foot"].matrix).to_quaternion(),
                  Vector((1, 1, 1)))
              for side in ("Right", "Left")},
        elbows={side: source_rig.matrix_world @ source_rig.pose.bones["mixamorig:" + side + "Arm"].tail
                for side in ("Right", "Left")})


guard_samples, thrust_finish = {}, None
mirror_samples = {}
if GUARD_SOURCE:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, GUARD_SOURCE + ".blend"))
    for sample in range(4, 38 * 4 + 1):
        frame = sample / 4
        source_frame = 1 + (frame - 1) * (GUARD_FRAME - 1) / 37
        bpy.context.scene.frame_set(int(source_frame), subframe=source_frame % 1)
        guard_samples[frame] = capture_guard_state()
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-thrust-v4.blend"))
    bpy.context.scene.frame_set(56)
    thrust_finish = capture_guard_state()
    thrust_finish["center"] += GUARD_FINISH_SHIFT
    original_weapon = thrust_finish["weapon"].copy()
    thrust_finish["weapon"] = (guard_samples[38]["axis"].rotation_difference(thrust_finish["axis"])
                                @ guard_samples[38]["weapon"]).slerp(original_weapon, GUARD_FINISH_ROLL_SHARE)
    thrust_finish["root"] += GUARD_FINISH_ROOT_SHIFT
    for name in body_names:
        name = "mixamorig:" + name
        thrust_finish["bones"][name] = thrust_finish["bones"][name].slerp(guard_samples[38]["bones"][name], GUARD_FINISH_BODY_SHARE)
    for side, advance in (("Right", .65), ("Left", .30)):
        matrix = thrust_finish["feet"][side]
        position = matrix.translation.copy()
        position.y -= advance
        matrix.translation = position
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-following-gaze-guard-trial.blend"))
scene, rig = bpy.context.scene, bpy.data.objects["Templar"]
scene.frame_set(12)
ready_root = rig.location.copy()
ready_pose = {bone.name: bone.rotation_quaternion.copy() for bone in rig.pose.bones}
ready_world = {bone.name: (rig.matrix_world @ bone.matrix).to_quaternion() for bone in rig.pose.bones}
ready_state = capture_guard_state() if GUARD_SOURCE else None
grip, blade = bpy.data.objects["SwordGrip_low"], bpy.data.objects["SwordBlade_low"]
center = sum((grip.matrix_world @ v.co for v in grip.data.vertices), Vector()) / len(grip.data.vertices)
tip = max((blade.matrix_world @ v.co for v in blade.data.vertices), key=lambda p: (p - center).length)
axis = (tip - center).normalized()
ready_parts = {name: bpy.data.objects[name].matrix_world.copy() for name in part_names}
ready_targets = {side: bpy.data.objects[side + " sword grip target"].matrix_world.copy() for side in ("Right", "Left")}
feet = {side: bpy.data.objects[side + " planted foot target"] for side in ("Right", "Left")}
foot_positions = {side: target.matrix_world.translation.copy() for side, target in feet.items()}
arms = {}
for side in feet:
    arm, fore, hand, foot = (rig.pose.bones["mixamorig:" + side + p] for p in ("Arm", "ForeArm", "Hand", "Foot"))
    upper = (rig.matrix_world.to_3x3() @ (arm.tail - arm.head)).normalized()
    lower = (rig.matrix_world.to_3x3() @ (fore.tail - fore.head)).normalized()
    hinge = upper.cross(lower).normalized()
    hinge_basis = Matrix((hinge, upper, hinge.cross(upper))).transposed()
    hand_q = ready_world[hand.name]
    arms[side] = dict(length1=(rig.matrix_world.to_3x3() @ (arm.tail - arm.head)).length,
                      length2=(rig.matrix_world.to_3x3() @ (fore.tail - fore.head)).length,
                      hand=hand_q, tail=(rig.matrix_world @ hand.tail) - center,
                      wrist=(rig.matrix_world @ hand.head) - center,
                      hinge=hinge_basis.transposed() @ ready_world[arm.name].to_matrix(),
                      fore_hand=hand_q.inverted() @ ready_world[fore.name],
                      elbow_parent=arm.parent.matrix.inverted() @ arm.tail,
                      foot=ready_world[foot.name])
    print("THRUST_READY", side, "shoulder", tuple(rig.matrix_world @ arm.head),
          "wrist", tuple(rig.matrix_world @ hand.head))
print("THRUST_READY_WEAPON", tuple(center), tuple(axis))

if GUARD_FULL_MIRROR:
    reflection = Matrix.Diagonal((-1, 1, 1))
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, GUARD_SOURCE + ".blend"))
    bpy.context.scene.frame_set(1)
    mirror_ready = capture_guard_state()
    for sample in range(4, 96 * 4 + 1):
        frame = sample / 4
        bpy.context.scene.frame_set(int(frame), subframe=frame % 1)
        state = capture_guard_state()
        reflected_axis = reflection @ state["axis"]
        edge = state["weapon"] @ Vector((1, 0, 0))
        edge = (edge - state["axis"] * edge.dot(state["axis"])).normalized()
        reflected_edge = reflection @ edge
        old_basis = Matrix((state["axis"], edge, state["axis"].cross(edge))).transposed()
        new_basis = Matrix((reflected_axis, reflected_edge, reflected_axis.cross(reflected_edge))).transposed()
        weapon = (new_basis @ old_basis.transposed()).to_quaternion() @ state["weapon"]
        if GUARD_MIRROR_PRESERVE_GRIP:
            weapon = state["axis"].rotation_difference(reflected_axis) @ state["weapon"]
        bones = {}
        for name, q in state["bones"].items():
            other = name.replace(":Right", ":Left") if ":Right" in name else name.replace(":Left", ":Right")
            if other not in state["bones"]:
                other = name
            delta = (state["bones"][other] @ mirror_ready["bones"][other].inverted()).to_matrix()
            bones[name] = (reflection @ delta @ reflection @ ready_world[name].to_matrix()).to_quaternion()
            if GUARD_MIRROR_PRESERVE_GRIP and (":RightHand" in name or (":LeftHand" in name and not GUARD_MIRROR_MIXED_GRIP)):
                bones[name] = weapon @ state["weapon"].inverted() @ state["bones"][name]
        contacts, mirrored_feet = {}, {}
        for side, reference in arms.items():
            other = "Left" if side == "Right" else "Right"
            offset = reflection @ state["contacts"][other]
            if GUARD_MIRROR_PRESERVE_GRIP and (side == "Right" or not GUARD_MIRROR_MIXED_GRIP):
                offset = weapon @ state["weapon"].inverted() @ state["contacts"][side]
            radial = (offset - reflected_axis * offset.dot(reflected_axis)).normalized()
            radius = (reference["tail"] - axis * reference["tail"].dot(axis)).length
            contacts[side] = reflected_axis * reference["tail"].dot(axis) + radial * radius
            old_q = state["feet"][other].to_quaternion()
            delta = (old_q @ mirror_ready["feet"][other].to_quaternion().inverted()).to_matrix()
            foot_q = (reflection @ delta @ reflection @ arms[side]["foot"].to_matrix()).to_quaternion()
            mirrored_feet[side] = Matrix.LocRotScale(reflection @ state["feet"][other].translation, foot_q, Vector((1, 1, 1)))
        mirrored = dict(root=reflection @ state["root"], center=reflection @ state["center"],
                        axis=reflected_axis, weapon=weapon, bones=bones, contacts=contacts, feet=mirrored_feet,
                        elbows={side: reflection @ state["elbows"]["Left" if side == "Right" else "Right"] for side in arms})
        mirror_samples[frame] = mirrored
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "hospitaller-following-gaze-guard-trial.blend"))
    scene, rig = bpy.context.scene, bpy.data.objects["Templar"]
    scene.frame_set(12)
    grip, blade = bpy.data.objects["SwordGrip_low"], bpy.data.objects["SwordBlade_low"]
    feet = {side: bpy.data.objects[side + " planted foot target"] for side in arms}

if GUARD_SOURCE:
    body = bpy.data.objects["Body"]
    evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    for side, reference in arms.items():
        reference["skin"] = {}
        for part in ("Arm", "ForeArm", "Hand"):
            bone = rig.pose.bones["mixamorig:" + side + part]
            group = body.vertex_groups[bone.name].index
            matrix = rig.matrix_world @ bone.matrix
            points = [matrix.inverted() @ (evaluated.matrix_world @ mesh.vertices[v.index].co)
                      for v in body.data.vertices if any(g.group == group and g.weight > .5 for g in v.groups)]
            import numpy as np
            reference["skin"][part] = (np.asarray([(*p, 1) for p in points]), matrix.to_scale())
    evaluated.to_mesh_clear()

for obj in bpy.data.objects:
    if obj.animation_data:
        obj.animation_data_clear()
for bone in rig.pose.bones:
    bone.rotation_mode = "QUATERNION"
    bone.rotation_quaternion = ready_pose[bone.name]
for side in feet:
    rig.pose.bones["mixamorig:" + side + "Hand"].constraints["Two-handed Norman sword grip"].mute = True
    rig.pose.bones["mixamorig:" + side + "Foot"].constraints["Attack planted foot"].use_rotation = True
for name in ("Hospitaller back cape", "Hospitaller shoulder mantle"):
    obj = bpy.data.objects.get(name)
    if obj:
        obj.hide_render = True
        obj.hide_viewport = True

pivot = bpy.data.objects.new("Thrust sword and fixed handle contacts", None)
scene.collection.objects.link(pivot)
pivot.rotation_mode = "QUATERNION"
pivot.matrix_world = Matrix.Translation(center)
for name, matrix in ready_parts.items():
    obj = bpy.data.objects[name]
    obj.parent, obj.parent_type, obj.parent_bone = pivot, "OBJECT", ""
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.matrix_world = matrix
for side, matrix in ready_targets.items():
    obj = bpy.data.objects[side + " sword grip target"]
    obj.parent, obj.parent_type, obj.parent_bone = pivot, "OBJECT", ""
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.matrix_world = matrix
torso = TorsoProxy(bpy.data.objects["Body"])
helmet = HelmetProxy(bpy.data.objects["Helmet"]) if GUARD_SOURCE else None
previous_q, previous_elbow = {}, {}
previous_roll = {side: 0.0 for side in feet}
previous_velocity = {side: Vector() for side in feet}


def ease(t):
    t = max(0, min(1, t))
    return t * t * t * (10 - 15 * t + 6 * t * t)


def set_rotation(bone, rotation):
    parent = (rig.matrix_world @ bone.parent.matrix).to_quaternion() if bone.parent else rig.matrix_world.to_quaternion()
    rest = ((bone.parent.bone.matrix_local.inverted() @ bone.bone.matrix_local)
            if bone.parent else bone.bone.matrix_local).to_quaternion()
    local = (parent @ rest).inverted() @ rotation
    if bone.name in previous_q and local.dot(previous_q[bone.name]) < 0:
        local.negate()
    bone.rotation_quaternion = local
    previous_q[bone.name] = local.copy()
    bpy.context.view_layer.update()
    bone.keyframe_insert(data_path="rotation_quaternion", frame=scene.frame_current_final)


def blend_guard_state(before, after, weight):
    return dict(
        root=before["root"].lerp(after["root"], weight),
        center=before["center"].lerp(after["center"], weight),
        weapon=before["weapon"].slerp(after["weapon"], weight),
        bones={name: q.slerp(after["bones"][name], weight) for name, q in before["bones"].items()},
        feet={side: before["feet"][side].lerp(after["feet"][side], weight) for side in feet},
        elbows={side: before["elbows"][side].lerp(after["elbows"][side], weight) for side in feet})


def grip_radial(state, side, local_axis):
    offset = state["weapon"].inverted() @ state["contacts"][side]
    return (offset - local_axis * offset.dot(local_axis)).normalized()


def turn_radial(before, after, local_axis, weight):
    angle = math.atan2(local_axis.dot(before.cross(after)), before.dot(after))
    return Quaternion(local_axis, angle * weight) @ before


def fit_arm(side, contact, hand_q, weapon_axis, goal, amount):
    reference = arms[side]
    arm, fore, hand = (rig.pose.bones["mixamorig:" + side + part] for part in ("Arm", "ForeArm", "Hand"))
    shoulder = rig.matrix_world @ arm.head
    wrist_offset = hand_q @ (reference["hand"].inverted() @ (reference["wrist"] - reference["tail"]))
    anchor = contact - (contact - pivot.location - weapon_axis * (contact - pivot.location).dot(weapon_axis))
    wrist_offset += contact - anchor
    l1, l2 = reference["length1"], reference["length2"]

    @lru_cache(maxsize=None)
    def candidate(roll):
        turn = Quaternion(weapon_axis, math.radians(roll) * amount)
        wrist = anchor + turn @ wrist_offset
        q = turn @ hand_q
        delta = wrist - shoulder
        distance = delta.length
        if not abs(l1 - l2) + .002 < distance < l1 + l2 - .01:
            return (1e9 + distance, None)
        direction = delta.normalized()
        along = (l1 * l1 - l2 * l2 + distance * distance) / (2 * distance)
        elbow_bend = math.degrees(math.acos(max(-1, min(1, (distance * distance - l1 * l1 - l2 * l2) / (2 * l1 * l2)))))
        circle = shoulder + direction * along
        radius = math.sqrt(max(0, l1 * l1 - along * along))
        hand_y = q @ Vector((0, 1, 0))
        radial = -hand_y + direction * hand_y.dot(direction)
        projected = radial.length
        if projected < .0001:
            return (1e9, None)
        radial.normalize()
        wrist_cap = 35.0002 if GUARD_SOURCE else 35
        cosine = ((l2 * math.cos(math.radians(wrist_cap)) - (distance - along) * hand_y.dot(direction))
                  / (radius * projected))
        if cosine > 1:
            return (1e8 + cosine, None)
        limit = math.acos(max(-1, min(1, cosine)))
        desired = goal - circle
        desired -= direction * desired.dot(direction)
        theta = math.atan2(direction.dot(radial.cross(desired)), radial.dot(desired))

        @lru_cache(maxsize=None)
        def elbow_score(a):
            elbow = circle + Quaternion(direction, a) @ radial * radius
            clearance = torso.arm_clearance(shoulder, elbow, wrist)
            bend = math.degrees((wrist - elbow).angle(hand_y))
            travel = (elbow - previous_elbow.get(side, elbow)).length_squared
            acceleration = (elbow - previous_elbow.get(side, elbow) - previous_velocity[side]).length_squared
            continuity = 1 - ease((scene.frame_current_final - 66) / 22)
            clearance_goal = .025 + .04 * drive if GUARD_SOURCE else .065
            score = ((elbow - goal).length_squared * (GUARD_ELBOW_WEIGHT if GUARD_SOURCE else 50) + travel * GUARD_FLOW_WEIGHT * continuity
                     + acceleration * GUARD_FLOW_WEIGHT * continuity
                     + max(0, math.sqrt(travel) - .08) ** 2 * 1000000
                     + max(0, clearance_goal - clearance) ** 2 * 500000
                     + max(0, bend - 28) ** 2 * .04)
            if helmet:
                upper, lower = (elbow - shoulder).normalized(), (wrist - elbow).normalized()
                hinge = upper.cross(lower).normalized()
                upper_q = (Matrix((hinge, upper, hinge.cross(upper))).transposed() @ reference["hinge"]).to_quaternion()
                fore_q = q @ reference["fore_hand"]
                fore_q = (fore_q @ Vector((0, 1, 0))).rotation_difference(lower) @ fore_q
                skin_clearance = math.inf
                for part, location, rotation in (("Arm", shoulder, upper_q), ("ForeArm", elbow, fore_q), ("Hand", wrist, q)):
                    points, scale = reference["skin"][part]
                    if len(points):
                        skin_clearance = min(skin_clearance, helmet.skin_clearance_bound(Matrix.LocRotScale(location, rotation, scale), points))
                ramp = ease((scene.frame_current_final - 10) / 10) if GUARD_FULL_MIRROR else ease((scene.frame_current_final - 38) / 6)
                score += max(0, .070 - skin_clearance) ** 2 * 5000000 * ramp
                score += max(0, .050 - clearance) ** 2 * 5000000 * ramp
            return score, elbow, bend, clearance

        angles = [max(-limit, min(limit, theta))] + [-limit + 2 * limit * i / 12 for i in range(13)]
        best = min(angles, key=lambda a: elbow_score(a)[0])
        low, high = max(-limit, best - limit / 6), min(limit, best + limit / 6)
        ratio = (math.sqrt(5) - 1) / 2
        for _ in range(16):
            a, b = high - ratio * (high - low), low + ratio * (high - low)
            if elbow_score(a)[0] < elbow_score(b)[0]:
                high = b
            else:
                low = a
        score, elbow, bend, clearance = elbow_score((low + high) / 2)
        score += (roll - previous_roll[side]) ** 2 * .03 + roll ** 2 * (GUARD_ROLL_WEIGHT if GUARD_SOURCE else .0005)
        if GUARD_SOURCE and GUARD_FINISH_GRIP_SHARE:
            score += max(0, elbow_bend - 143) ** 2 * 100000
            score += max(0, 18 - elbow_bend) ** 2 * 100000
        return score, (wrist, q, elbow, bend, clearance)

    if GUARD_SOURCE:
        low, high = previous_roll[side] - GUARD_ROLL_STEP, previous_roll[side] + GUARD_ROLL_STEP
        choices = [previous_roll[side] + GUARD_ROLL_STEP * i / 8 for i in range(-8, 9)]
    else:
        low, high = -160, 160
        choices = [previous_roll[side]] + list(range(-150, 151, 10))
    roll = min(choices, key=lambda r: candidate(r)[0])
    for step in (4, 2, 1, .5, .125, .03125):
        roll = min((max(low, min(high, roll + step * sign)) for sign in (-1, 0, 1)),
                   key=lambda r: candidate(r)[0])
    _, fitted = candidate(roll)
    if fitted is None:
        exploratory = min(range(-180, 181, 5), key=lambda r: candidate(r)[0])
        print("THRUST_CONTACT_DIAGNOSTIC", side, scene.frame_current_final,
              "best_roll", exploratory, "previous_roll", previous_roll[side], "score", candidate(exploratory)[0],
              "shoulder", tuple(shoulder), "contact", tuple(contact),
              "hand_y", tuple(hand_q @ Vector((0, 1, 0))), "lengths", (l1, l2))
        raise RuntimeError(f"No reachable {side} contact at {scene.frame_current_final}, center {tuple(pivot.location)}")
    wrist, q, elbow, bend, clearance = fitted
    upper, lower = (elbow - shoulder).normalized(), (wrist - elbow).normalized()
    hinge = upper.cross(lower).normalized()
    upper_q = (Matrix((hinge, upper, hinge.cross(upper))).transposed() @ reference["hinge"]).to_quaternion()
    fore_q = q @ reference["fore_hand"]
    fore_q = (fore_q @ Vector((0, 1, 0))).rotation_difference(lower) @ fore_q
    for bone, rotation in ((arm, upper_q), (fore, fore_q), (hand, q)):
        set_rotation(bone, rotation)
    previous_velocity[side] = elbow - previous_elbow.get(side, elbow)
    previous_elbow[side], previous_roll[side] = elbow.copy(), roll
    return bend, clearance, roll


identity = Quaternion((1, 0, 0, 0))
prep_rotation = axis.rotation_difference(Vector((0, -1, .035)).normalized())
if GUARD_SOURCE and os.environ.get("THRUST_GUARD_SCAN") == "1":
    from scan_hospitaller_guard_thrust_path import scan
    scan(scene, rig, guard_samples[38], thrust_finish, ready_state, arms, axis,
         body_names, blend_guard_state, ease, set_rotation, GUARD_BODY_POWER)
    sys.exit(0)
report = []
baked_guard = {}
for sample in range(4, (38 if GUARD_PREP_ONLY else 96) * 4 + 1):
    frame = sample / 4
    scene.frame_set(int(frame), subframe=frame % 1)
    load = ease((frame - 10) / 24)
    drive = ease((frame - 38) / 18)
    recover = ease((frame - 66) / 26)
    active = 1 - recover
    root_offset = Vector((0, (LOAD_RETREAT * load - (LOAD_RETREAT + .28) * drive) * active,
                          (-CROUCH * load + (CROUCH - .16) * drive) * active))
    guard_state = None
    if GUARD_SOURCE:
        if GUARD_REFIT_PREP and frame <= 38:
            guard_samples[frame]["center"] += GUARD_PREP_SHIFT * ease((frame - 20) / 18)
        if GUARD_FULL_MIRROR and frame <= 56:
            guard_state = dict(mirror_samples[frame])
            prep_shift = Vector((0, -GUARD_MIRROR_PREP_FORWARD * ease((frame - 12) / 20) * (1 - drive), 0))
            guard_state["center"] = guard_state["center"] + prep_shift
            guard_state["elbows"] = {side: point + prep_shift for side, point in guard_state["elbows"].items()}
            if frame > 38:
                guard_state = dict(guard_state, bones=dict(guard_state["bones"]))
                mapped = 38 + 18 * ((frame - 38) / 18) ** GUARD_MIRROR_BODY_PHASE
                low, high = math.floor(mapped * 4) / 4, math.ceil(mapped * 4) / 4
                body_state = blend_guard_state(mirror_samples[low], mirror_samples[high], (mapped - low) * 4)
                guard_state["root"] = body_state["root"]
                for name in body_names:
                    key = "mixamorig:" + name
                    guard_state["bones"][key] = body_state["bones"][key]
                arc = 16 * drive ** 2 * (1 - drive) ** 2
                shift = Vector((0, -GUARD_FORWARD_ARC * arc, 0))
                guard_state["center"] = guard_state["center"] + shift
                if GUARD_MIRROR_LOWER_POWER:
                    guard_state["center"].z = (mirror_samples[38]["center"].z
                        + (mirror_samples[56]["center"].z - mirror_samples[38]["center"].z)
                        * drive ** GUARD_MIRROR_LOWER_POWER)
                guard_state["elbows"] = {side: point + shift for side, point in guard_state["elbows"].items()}
            if frame < 20:
                before = blend_guard_state(ready_state, guard_state, ease((frame - 1) / 19))
                before["contacts"] = {side: ready_state["contacts"][side].lerp(guard_state["contacts"][side], ease((frame - 1) / 19)) for side in feet}
                guard_state = before
            if GUARD_MIRROR_PREP_BODY_LAG and frame <= 38:
                weight = ease((frame - 12) / 20)
                guard_state = dict(guard_state, bones=dict(guard_state["bones"]))
                guard_state["root"] = ready_root.lerp(guard_state["root"], weight)
                for name in body_names:
                    key = "mixamorig:" + name
                    guard_state["bones"][key] = ready_world[key].slerp(guard_state["bones"][key], weight)
        elif not GUARD_RETURN and frame > 56:
            guard_state = baked_guard[56]
        elif frame > 66:
            mapped = (56 - 18 * ease((frame - 66) / 15) if frame <= 81
                      else 38 - 37 * ease((frame - 81) / 11))
            low, high = math.floor(mapped * 4) / 4, math.ceil(mapped * 4) / 4
            low, high = max(1, low), max(1, high)
            guard_state = blend_guard_state(baked_guard[low], baked_guard[high], (mapped - low) * 4 if high != low else 0)
        else:
            guard_state = (guard_samples[frame] if frame <= 38 else
                           blend_guard_state(guard_samples[38], thrust_finish, drive))
        if not GUARD_FULL_MIRROR and 38 < frame <= 66 and (GUARD_RETURN or frame <= 56):
            body_weight = 1 - (1 - drive) ** GUARD_BODY_POWER
            body_state = blend_guard_state(blend_guard_state(guard_samples[38], thrust_finish, body_weight), ready_state, recover)
            for key in ("root", "bones", "feet", "elbows"):
                guard_state[key] = body_state[key]
            arc = 16 * drive ** 2 * (1 - drive) ** 2 * active
            height = guard_samples[38]["center"].z + (thrust_finish["center"].z - guard_samples[38]["center"].z) * drive ** GUARD_LOWER_POWER
            guard_state["center"].z = height * active + ready_state["center"].z * recover
            guard_state["center"].y -= GUARD_FORWARD_ARC * arc
            guard_state["center"].x += math.copysign(GUARD_SIDE_ARC * arc, guard_samples[38]["center"].x)
            guard_state["center"].z += GUARD_HEIGHT_ARC * arc
            guard_state["weapon"] = Quaternion((1, 0, 0), math.radians(GUARD_TIP_DIP) * arc) @ guard_state["weapon"]
            root_arc = arc
            if GUARD_ROOT_FADE[1] > GUARD_ROOT_FADE[0]:
                root_arc *= 1 - ease((drive - GUARD_ROOT_FADE[0]) / (GUARD_ROOT_FADE[1] - GUARD_ROOT_FADE[0]))
            guard_state["root"].y -= GUARD_ROOT_LEAD * root_arc
            for elbow in guard_state["elbows"].values():
                elbow.y -= GUARD_ROOT_LEAD * root_arc
    rig.location = guard_state["root"] if guard_state else ready_root + root_offset
    rig.keyframe_insert(data_path="location", frame=frame)
    yaw = math.radians((TURN * load - (TURN + 8) * drive) * active)
    lean = math.radians((LOAD_LEAN * load + (8 - LOAD_LEAN) * drive) * active)
    for name in body_names:
        share = {"Hips": HIP_SHARE, "Spine": .65, "Spine1": .82, "Neck": .70, "Head": .50}.get(name, 1)
        rotation = (Quaternion((0, 0, 1), yaw * share) @ Quaternion((1, 0, 0), lean * share)
                    @ ready_world["mixamorig:" + name])
        if guard_state:
            rotation = guard_state["bones"]["mixamorig:" + name]
        set_rotation(rig.pose.bones["mixamorig:" + name], rotation)
    for side, target in feet.items():
        back = BACK_STEP * load if side == "Left" else 0
        forward = .62 * drive if side == "Right" else 0
        lift = (.13 * math.sin(math.pi * load) if side == "Left"
                else .15 * math.sin(math.pi * drive))
        target.location = foot_positions[side] + Vector((0, (back - forward) * active, lift * active))
        target.rotation_mode = "QUATERNION"
        target.rotation_quaternion = arms[side]["foot"]
        if guard_state:
            target.location = guard_state["feet"][side].translation
            target.rotation_quaternion = guard_state["feet"][side].to_quaternion()
            if GUARD_FLAT_FEET:
                target.rotation_quaternion = arms[side]["foot"]
            if not GUARD_FULL_MIRROR and 38 < frame <= 66:
                target.location.z += (.12 if side == "Right" else .07) * math.sin(math.pi * drive)
        for path in ("location", "rotation_quaternion"):
            target.keyframe_insert(data_path=path, frame=frame)
    rotation = identity.slerp(prep_rotation, load * active)
    weapon_center = center.lerp(PREP, load).lerp(EXTEND, drive).lerp(center, recover) + root_offset
    if guard_state:
        rotation = guard_state["weapon"] @ ready_state["weapon"].inverted()
        weapon_center = guard_state["center"]
    pivot.location, pivot.rotation_quaternion = weapon_center, rotation
    for path in ("location", "rotation_quaternion"):
        pivot.keyframe_insert(data_path=path, frame=frame)
    bpy.context.view_layer.update()
    torso.update()
    if helmet:
        helmet.update()
    row = {"frame": frame}
    for side, reference in arms.items():
        arm = rig.pose.bones["mixamorig:" + side + "Arm"]
        base_goal = rig.matrix_world @ arm.parent.matrix @ reference["elbow_parent"]
        contact = weapon_center + rotation @ reference["tail"]
        if guard_state and ((frame <= 38 and not GUARD_REFIT_PREP and not GUARD_FULL_MIRROR) or frame > 66 or (not GUARD_RETURN and frame > 56)):
            old_elbow = previous_elbow.get(side)
            for part in ("Arm", "ForeArm", "Hand"):
                name = "mixamorig:" + side + part
                set_rotation(rig.pose.bones[name], guard_state["bones"][name])
            previous_elbow[side] = rig.matrix_world @ arm.tail
            previous_velocity[side] = (previous_elbow[side] - old_elbow if old_elbow is not None else Vector())
            previous_roll[side] = 0
        elif (frame <= 10 or frame >= 92) and not GUARD_FULL_MIRROR:
            for part in ("Arm", "ForeArm", "Hand"):
                set_rotation(rig.pose.bones["mixamorig:" + side + part], ready_world["mixamorig:" + side + part])
            previous_elbow[side] = rig.matrix_world @ arm.tail
            previous_roll[side] = 0
            previous_velocity[side] = Vector()
            if not guard_state:
                continue
        else:
            hand_q = rotation @ reference["hand"]
            if guard_state:
                # Interpolate grip roll relative to the sword, not independently in world space.
                start = baked_guard[38] if GUARD_REFIT_PREP and frame > 38 else guard_samples[38]
                name = "mixamorig:" + side + "Hand"
                start_local = start["weapon"].inverted() @ start["bones"][name]
                ready_local = ready_state["weapon"].inverted() @ ready_world[name]
                finish_local = thrust_finish["weapon"].inverted() @ thrust_finish["bones"][name]
                local_q = (ready_local if GUARD_REFIT_PREP and frame <= 38 else
                           start_local.slerp(finish_local, drive * GUARD_FINISH_GRIP_SHARE).slerp(ready_local, recover))
                hand_q = guard_state["weapon"] @ local_q
                along = reference["tail"].dot(axis)
                radius = (reference["tail"] - axis * along).length
                local_axis = ready_state["weapon"].inverted() @ axis
                radial = grip_radial(ready_state if GUARD_REFIT_PREP and frame <= 38 else start, side, local_axis)
                radial = turn_radial(radial, grip_radial(thrust_finish, side, local_axis), local_axis,
                                     drive * GUARD_FINISH_GRIP_SHARE)
                radial = turn_radial(radial, grip_radial(ready_state, side, local_axis), local_axis, recover)
                contact = weapon_center + rotation @ axis * along + guard_state["weapon"] @ radial * radius
                if GUARD_REFIT_PREP and frame <= 38:
                    turn = Quaternion(rotation @ axis, math.radians(GUARD_PREP_HAND_ROLL[0 if side == "Right" else 1])
                                      * ease((frame - 20) / 18))
                    hand_q = turn @ hand_q
                    anchor = weapon_center + rotation @ axis * along
                    contact = anchor + turn @ (contact - anchor)
                base_goal = guard_state["elbows"][side]
                if GUARD_FULL_MIRROR:
                    hand_q = guard_state["bones"][name]
                    radial = grip_radial(guard_state, side, local_axis)
                    contact = weapon_center + rotation @ axis * along + guard_state["weapon"] @ radial * radius
                    if side == "Right" and GUARD_MIRROR_PREP_RIGHT_ROLL:
                        weight = ease((frame - 12) / 10) * (1 - ease((frame - 26) / 8))
                        turn = Quaternion(rotation @ axis, math.radians(GUARD_MIRROR_PREP_RIGHT_ROLL) * weight)
                        hand_q = turn @ hand_q
                        anchor = weapon_center + rotation @ axis * along
                        contact = anchor + turn @ (contact - anchor)
            row[side] = fit_arm(side, contact, hand_q, rotation @ axis, base_goal,
                                1 if GUARD_REFIT_PREP or GUARD_FULL_MIRROR else load * active)
        target = bpy.data.objects[side + " sword grip target"]
        target.location = pivot.matrix_world.inverted() @ (rig.matrix_world @ rig.pose.bones["mixamorig:" + side + "Hand"].tail)
        target.keyframe_insert(data_path="location", frame=frame)
    report.append(row)
    if GUARD_SOURCE and frame <= 66:
        baked_guard[frame] = capture_guard_state()
    if GUARD_REFIT_PREP and frame == 38:
        previous_roll = {side: 0.0 for side in feet}

for obj in (rig, pivot, *feet.values()):
    for layer in obj.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation = "LINEAR"
scene.frame_start, scene.frame_end, scene.render.fps = 1, 38 if GUARD_PREP_ONLY else 96, 24
scene["thrust_trial"] = "Left-foot retreat, left-side chamber, whole-body forward drive; not approved"
if GUARD_SOURCE:
    scene["thrust_trial"] = "Raised diagonal guard into point-led thrust; not approved"
    scene["thrust_guard_source"] = GUARD_SOURCE
    scene["thrust_guard_frame"] = GUARD_FRAME
    scene["thrust_guard_forward_arc"] = GUARD_FORWARD_ARC
    scene["thrust_guard_side_arc"] = GUARD_SIDE_ARC
    scene["thrust_guard_root_lead"] = GUARD_ROOT_LEAD
    scene["thrust_guard_root_fade"] = GUARD_ROOT_FADE
    scene["thrust_guard_height_arc"] = GUARD_HEIGHT_ARC
    scene["thrust_guard_lower_power"] = GUARD_LOWER_POWER
    scene["thrust_guard_tip_dip"] = GUARD_TIP_DIP
    scene["thrust_guard_body_power"] = GUARD_BODY_POWER
    scene["thrust_guard_finish_shift"] = tuple(GUARD_FINISH_SHIFT)
    scene["thrust_guard_roll_step"] = GUARD_ROLL_STEP
    scene["thrust_guard_finish_body_share"] = GUARD_FINISH_BODY_SHARE
    scene["thrust_guard_finish_root_shift"] = tuple(GUARD_FINISH_ROOT_SHIFT)
    scene["thrust_guard_return"] = GUARD_RETURN
    scene["thrust_guard_refit_prep"] = GUARD_REFIT_PREP
    scene["thrust_guard_prep_only"] = GUARD_PREP_ONLY
    scene["thrust_guard_flat_feet"] = GUARD_FLAT_FEET
    scene["thrust_guard_prep_shift"] = tuple(GUARD_PREP_SHIFT)
    scene["thrust_guard_prep_hand_roll"] = GUARD_PREP_HAND_ROLL
    scene["thrust_guard_full_mirror"] = GUARD_FULL_MIRROR
    scene["thrust_guard_flow_weight"] = GUARD_FLOW_WEIGHT
    scene["thrust_guard_mirror_body_phase"] = GUARD_MIRROR_BODY_PHASE
    scene["thrust_guard_mirror_lower_power"] = GUARD_MIRROR_LOWER_POWER
    scene["thrust_guard_mirror_preserve_grip"] = GUARD_MIRROR_PRESERVE_GRIP
    scene["thrust_guard_mirror_prep_forward"] = GUARD_MIRROR_PREP_FORWARD
    scene["thrust_guard_mirror_mixed_grip"] = GUARD_MIRROR_MIXED_GRIP
    scene["thrust_guard_mirror_prep_body_lag"] = GUARD_MIRROR_PREP_BODY_LAG
    scene["thrust_guard_mirror_prep_right_roll"] = GUARD_MIRROR_PREP_RIGHT_ROLL
    scene["thrust_guard_finish_grip_share"] = GUARD_FINISH_GRIP_SHARE
    scene["thrust_guard_finish_roll_share"] = GUARD_FINISH_ROLL_SHARE
    scene["thrust_guard_elbow_weight"] = GUARD_ELBOW_WEIGHT
    scene["thrust_guard_roll_weight"] = GUARD_ROLL_WEIGHT
scene["thrust_back_step"] = BACK_STEP
scene["thrust_loading_retreat"] = LOAD_RETREAT
scene["thrust_crouch"] = CROUCH
scene["thrust_loading_turn"] = TURN
scene["thrust_hip_share"] = HIP_SHARE
scene.frame_set(34)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, PREFIX + ".blend"))
with open(os.path.join(OUT, PREFIX + "-fit.json"), "w") as handle:
    json.dump(report, handle, indent=2)
print("THRUST_SAVED", PREFIX)
