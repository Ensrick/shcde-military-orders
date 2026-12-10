"""Screen guard-to-thrust paths for two-arm reach and wrist-axis feasibility."""

import itertools
import math
import os

import numpy as np
from mathutils import Quaternion, Vector


def scan(scene, rig, start, finish, ready, arms, axis, body_names, blend, ease, set_rotation, body_power):
    frames = np.arange(38.25, 56.01, .25)
    weights = np.array([ease((frame - 38) / 18) for frame in frames])
    arc = 16 * weights ** 2 * (1 - weights) ** 2
    root_arc = arc.copy()
    root_fade = tuple(float(v) for v in os.environ.get("THRUST_GUARD_ROOT_FADE", "0,0").split(","))
    if root_fade[1] > root_fade[0]:
        root_arc *= np.array([1 - ease((w - root_fade[0]) / (root_fade[1] - root_fade[0])) for w in weights])
    shoulders = {side: [] for side in arms}
    states = []
    for frame, weight in zip(frames, weights):
        scene.frame_set(int(frame), subframe=float(frame % 1))
        state = blend(start, finish, float(weight))
        body_state = blend(start, finish, float(1 - (1 - weight) ** body_power))
        rig.location = body_state["root"]
        for name in body_names:
            bone = "mixamorig:" + name
            set_rotation(rig.pose.bones[bone], body_state["bones"][bone])
        for side in arms:
            shoulders[side].append(tuple(rig.matrix_world @ rig.pose.bones["mixamorig:" + side + "Arm"].head))
        states.append(state)
    shoulders = {side: np.asarray(values) for side, values in shoulders.items()}
    roll = np.deg2rad(np.arange(-180, 181, 5))[None, :, None]
    cosine, sine = np.cos(roll), np.sin(roll)
    results, nearest = [], []
    # Reject impossible geometric paths before the temporal/clearance fitter runs.
    for dip in (0, 15, 25, 35, 45, -15):
        rotations = [(Quaternion((1, 0, 0), math.radians(dip) * float(a)) @ state["weapon"])
                     for a, state in zip(arc, states)]
        weapon_axes = np.asarray([tuple(q @ ready["weapon"].inverted() @ axis) for q in rotations])
        offsets, hand_axes, raw_offsets, raw_axes = {}, {}, {}, {}
        for side, reference in arms.items():
            name = "mixamorig:" + side + "Hand"
            local_start = start["weapon"].inverted() @ start["bones"][name]
            local_finish = finish["weapon"].inverted() @ finish["bones"][name]
            grip_share = float(os.environ.get("THRUST_GUARD_FINISH_GRIP_SHARE", "0"))
            hands = [q @ local_start.slerp(local_finish, float(w) * grip_share)
                     for q, w in zip(rotations, weights)]
            local_axis = ready["weapon"].inverted() @ axis
            local_contact = start["weapon"].inverted() @ start["contacts"][side]
            local_radial = (local_contact - local_axis * local_contact.dot(local_axis)).normalized()
            radius = (reference["tail"] - axis * reference["tail"].dot(axis)).length
            offset = reference["wrist"] - reference["tail"]
            finish_contact = finish["weapon"].inverted() @ finish["contacts"][side]
            finish_radial = (finish_contact - local_axis * finish_contact.dot(local_axis)).normalized()
            radial_angle = math.atan2(local_axis.dot(local_radial.cross(finish_radial)), local_radial.dot(finish_radial))
            raw = np.asarray([tuple((hand @ reference["hand"].inverted()) @ offset
                                    + weapon @ (Quaternion(local_axis, radial_angle * float(w) * grip_share) @ local_radial) * radius)
                              for hand, weapon, w in zip(hands, rotations, weights)])[:, None, :]
            raw_y = np.asarray([tuple(q @ Vector((0, 1, 0))) for q in hands])[:, None, :]
            ax = weapon_axes[:, None, :]

            def rotate(values):
                return values * cosine + np.cross(ax, values) * sine + ax * np.sum(ax * values, axis=-1, keepdims=True) * (1 - cosine)

            offsets[side], hand_axes[side] = rotate(raw), rotate(raw_y)
            raw_offsets[side], raw_axes[side] = raw, raw_y
        for power, height, side_arc, forward, root_lead in itertools.product(
                (.4, .7, 1, 2, 3, 5, 8), (-.4, -.2, 0, .2, .4, .6), (0, .2, .4), (0, .3, .6, 1), (0, -.15, -.45, .2)):
            centers = np.asarray([tuple(state["center"]) for state in states])
            centers[:, 0] += math.copysign(side_arc, start["center"].x) * arc
            centers[:, 1] -= forward * arc
            centers[:, 2] = start["center"].z + (finish["center"].z - start["center"].z) * weights ** power + height * arc
            feasible, worst, worst_frame, worst_side = True, 0.0, 0, ""
            for side, reference in arms.items():
                shoulder = shoulders[side].copy()
                shoulder[:, 1] -= root_lead * root_arc
                anchor = centers + weapon_axes * reference["tail"].dot(axis)
                delta = anchor[:, None, :] + offsets[side] - shoulder[:, None, :]
                distance = np.linalg.norm(delta, axis=-1)
                direction = delta / distance[..., None]
                l1, l2 = reference["length1"], reference["length2"]
                along = (l1 * l1 - l2 * l2 + distance * distance) / (2 * distance)
                radius = np.sqrt(np.maximum(0, l1 * l1 - along * along))
                projection = np.sum(direction * hand_axes[side], axis=-1)
                best_cosine = ((distance - along) * projection + radius * np.sqrt(np.maximum(0, 1 - projection ** 2))) / l2
                wrist = np.rad2deg(np.arccos(np.clip(best_cosine, -1, 1)))
                elbow = np.rad2deg(np.arccos(np.clip((distance * distance - l1 * l1 - l2 * l2) / (2 * l1 * l2), -1, 1)))
                valid = ((distance > abs(l1 - l2) + .002) & (distance < l1 + l2 - .01)
                         & (elbow < 145) & (elbow > 15))
                wrist[~valid] = 180
                minimum = np.min(wrist, axis=1)
                if np.max(minimum) < 40:
                    best_roll = np.arange(-180, 181, 5)[np.argmin(wrist, axis=1)]
                    ax = weapon_axes[:, None, :]
                    for step in (1, .2, .04):
                        degrees = best_roll[:, None] + np.arange(-5, 6)[None, :] * step
                        rad = np.deg2rad(degrees)[..., None]

                        def rotate_refined(values):
                            return values * np.cos(rad) + np.cross(ax, values) * np.sin(rad) + ax * np.sum(ax * values, axis=-1, keepdims=True) * (1 - np.cos(rad))

                        wrist_offset, hand_y = rotate_refined(raw_offsets[side]), rotate_refined(raw_axes[side])
                        delta = anchor[:, None, :] + wrist_offset - shoulder[:, None, :]
                        distance = np.linalg.norm(delta, axis=-1)
                        direction = delta / distance[..., None]
                        along = (l1 * l1 - l2 * l2 + distance * distance) / (2 * distance)
                        radius = np.sqrt(np.maximum(0, l1 * l1 - along * along))
                        projection = np.sum(direction * hand_y, axis=-1)
                        best_cosine = ((distance - along) * projection + radius * np.sqrt(np.maximum(0, 1 - projection ** 2))) / l2
                        wrist = np.rad2deg(np.arccos(np.clip(best_cosine, -1, 1)))
                        elbow = np.rad2deg(np.arccos(np.clip((distance * distance - l1 * l1 - l2 * l2) / (2 * l1 * l2), -1, 1)))
                        valid = ((distance > abs(l1 - l2) + .002) & (distance < l1 + l2 - .01)
                                 & (elbow < 145) & (elbow > 15))
                        wrist[~valid] = 180
                        best_roll = degrees[np.arange(len(frames)), np.argmin(wrist, axis=1)]
                    minimum = np.min(wrist, axis=1)
                if float(np.max(minimum)) > worst:
                    worst, worst_frame, worst_side = float(np.max(minimum)), float(frames[np.argmax(minimum)]), side
                if np.max(minimum) > 35.0002:
                    feasible = False
            nearest.append((worst, worst_frame, worst_side, dip, power, height, side_arc, forward, root_lead))
            if feasible:
                score = abs(dip) / 50 + abs(power - 1) / 8 + abs(height) * 2 + side_arc * 2 + abs(forward) + abs(root_lead)
                results.append(dict(score=score, wrist=worst, dip=dip, power=power, height=height,
                                    side=side_arc, forward=forward, root=root_lead))
    results.sort(key=lambda item: (item["score"], item["wrist"]))
    print("GUARD_PATH_CANDIDATES", results[:15], "count", len(results))
    print("GUARD_PATH_NEAREST", sorted(nearest)[:5])
    if not results:
        raise RuntimeError("No screened guard-to-thrust path found")
