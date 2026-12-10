"""Fit elbow guides around the fixed palms without regripping the sword."""

import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
SOURCE = os.environ.get("FOREARM_SCENE") or os.path.join(
    OUT, "hospitaller-left-hip-cut-v1.blend")
PREFIX = os.environ.get("FOREARM_PREFIX", "hospitaller-left-hip-cut-v2")
low_elbows = os.environ.get("LOW_ELBOWS", "1") == "1"
hip_finish = os.environ.get("HIP_FINISH", "1") == "1"
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
poles = {"Right": bpy.data.objects["Right elbow flat high-guard pole"],
         "Left": bpy.data.objects["Left elbow high-guard pole"]}


def measure(side):
    upper = rig.pose.bones[f"mixamorig:{side}Arm"]
    fore = rig.pose.bones[f"mixamorig:{side}ForeArm"]
    hand = rig.pose.bones[f"mixamorig:{side}Hand"]
    relative = hand.parent.matrix.inverted() @ hand.matrix
    rest = hand.parent.bone.matrix_local.inverted() @ hand.bone.matrix_local
    rotation = (rest.inverted() @ relative).to_quaternion()
    twist = Quaternion((rotation.w, 0, rotation.y, 0)).normalized()
    wrist = math.degrees((rotation @ twist.inverted()).angle)
    bend = math.degrees((upper.tail - upper.head).angle(fore.tail - fore.head))
    elbow = rig.matrix_world @ upper.tail
    shoulder = rig.matrix_world @ upper.head
    other = rig.matrix_world @ rig.pose.bones[
        f"mixamorig:{'Left' if side == 'Right' else 'Right'}Arm"].head
    outward = (elbow - shoulder).dot((shoulder - other).normalized())
    target = bpy.data.objects[f"{side} sword grip target"]
    error = ((rig.matrix_world @ hand.tail) - target.matrix_world.translation).length
    alignment = math.degrees((fore.tail - fore.head).angle(hand.tail - hand.head))
    return elbow, wrist, bend, outward, error, alignment


scene.frame_set(50)
previous_elbows = {side: measure(side)[0].copy() for side in poles}
previous_poles = {side: obj.location.copy() for side, obj in poles.items()}
held_abdomen_z = (rig.matrix_world @ rig.pose.bones["mixamorig:Spine1"].head).z
held_heights = {side: elbow.z - held_abdomen_z for side, elbow in previous_elbows.items()}
held_alignment = {side: measure(side)[5] for side in poles}
# Dense guides keep interpolation from crossing an unseen IK branch between poses.
substeps = 4
for sample in range(50 * substeps + 1, 66 * substeps + 1):
    frame = sample / substeps
    scene.frame_set(int(frame), subframe=frame % 1)
    abdomen = rig.matrix_world @ rig.pose.bones["mixamorig:Spine1"].head
    lowering = min(1, max(0, (frame - 54) / 6))
    lowering = lowering * lowering * (3 - 2 * lowering)
    for side, pole in poles.items():
        upper = rig.pose.bones[f"mixamorig:{side}Arm"]
        hand = rig.pose.bones[f"mixamorig:{side}Hand"]
        shoulder = rig.matrix_world @ upper.head
        wrist = rig.matrix_world @ hand.head
        axis = (wrist - shoulder).normalized()
        origin = shoulder.lerp(wrist, 0.5)
        radial = previous_poles[side] - origin
        radial -= axis * radial.dot(axis)
        radial.normalize()
        choices = []
        for degrees in range(-12, 13):
            candidate = origin + (Quaternion(axis, math.radians(degrees)) @ radial) * 1.5
            pole.location = candidate
            bpy.context.view_layer.update()
            elbow, swing, bend, outward, error, alignment = measure(side)
            travel = (elbow - previous_elbows[side]).length
            # Prefer reduced wrist swing while keeping an outward, compact elbow.
            score = (max(0, swing - 48) ** 2 * 0.06 + swing * 0.03
                     + max(0, outward - 0.48) ** 2 * 150
                     + max(0, 0.12 - outward) ** 2 * 1000
                     + max(0, bend - 140) ** 2 * 0.2
                     + max(0, 35 - bend) ** 2 * 0.2
                     + error * 10000 + (travel * substeps) ** 2 * 50
                     + max(0, travel * substeps - 0.35) ** 2 * 1500)
            if hip_finish:
                wrist_phase = min(1, max(0, (frame - 50) / 4))
                wrist_phase = wrist_phase * wrist_phase * (3 - 2 * wrist_phase)
                allowed = held_alignment[side] * (1 - wrist_phase) + 18 * wrist_phase
                score = (max(0, alignment - allowed) ** 2 * 1.5 + alignment * 0.1
                         + max(0, outward - 0.45) ** 2 * 100
                         + max(0, 0.06 - outward) ** 2 * 500
                         + max(0, bend - 140) ** 2 * 0.2
                         + max(0, 35 - bend) ** 2 * 0.2
                         + error * 10000 + (travel * substeps) ** 2 * 50
                         + max(0, travel * substeps - 0.35) ** 2 * 1500)
                desired_z = abdomen.z + held_heights[side] * (1 - lowering) - 0.05 * lowering
                score += (elbow.z - desired_z) ** 2 * 100 * lowering
            elif low_elbows:
                desired_z = abdomen.z + held_heights[side] * (1 - lowering) + 0.12 * lowering
                score += (elbow.z - desired_z) ** 2 * 650 * lowering
                score += max(0, outward - 0.40) ** 2 * 200 * lowering
                score += max(0, swing - 60) ** 2 * 0.25
            choices.append((score, candidate, elbow.copy(), swing, bend, outward, error, alignment))
        score, candidate, elbow, swing, bend, outward, error, alignment = min(choices, key=lambda item: item[0])
        pole.location = candidate
        pole.keyframe_insert(data_path="location", frame=frame)
        previous_poles[side] = candidate.copy()
        previous_elbows[side] = elbow.copy()
        print("FOREARM_FIT", frame, side, "WRIST", round(swing, 1),
              "ELBOW_BEND", round(bend, 1), "OUTWARD", round(outward, 3),
              "ELBOW_Z_ABOVE_ABDOMEN", round(elbow.z - abdomen.z, 3),
              "HAND_FOREARM_ANGLE", round(alignment, 1),
              "POLE", tuple(round(v, 3) for v in candidate))
    bpy.context.view_layer.update()

for frame in range(67, 75):
    for side, pole in poles.items():
        pole.location = previous_poles[side]
        pole.keyframe_insert(data_path="location", frame=frame)

camera = scene.camera
look = Vector((0, -0.10, 3.45))
for view, angle in (("front", 0), ("threequarter", 0.65),
                    ("side", 1.2), ("rear-threequarter", 2.5)):
    if os.environ.get("PREVIEW_VIEW") not in (None, view):
        continue
    camera.location = look + Vector((math.sin(angle), -math.cos(angle), 0.25)).normalized() * 18
    camera.rotation_euler = (look - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = 10
    frames = (tuple(int(value) for value in os.environ["RENDER_FRAMES"].split(","))
              if os.environ.get("RENDER_FRAMES") else range(34, 75, 2))
    for frame in frames:
        scene.frame_set(frame)
        scene.render.filepath = os.path.join(OUT, f"{PREFIX}-{view}-{frame:03d}.png")
        bpy.ops.render.render(write_still=True)
scene.frame_set(60)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PREFIX}.blend"))
