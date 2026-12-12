"""Step from the approved pointed guard into an overhead strike position."""

import math
import os

import bpy
from mathutils import Matrix, Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
PREFIX = os.environ.get("OVERHEAD_PREFIX", "hospitaller-step-overhead-v4")
bpy.ops.wm.open_mainfile(filepath=os.path.join(
    OUT, "hospitaller-following-gaze-guard-trial.blend"))
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]
parts = [bpy.data.objects[name] for name in
         ("SwordBlade_low", "SwordGuard_low", "SwordGrip_low", "SwordPommel_low")]
targets = {side: bpy.data.objects[f"{side} sword grip target"]
           for side in ("Right", "Left")}
feet = {side: bpy.data.objects[f"{side} planted foot target"]
        for side in ("Right", "Left")}
poles = {"Right": bpy.data.objects["Right elbow flat high-guard pole"],
         "Left": bpy.data.objects["Left elbow high-guard pole"]}


def geometry():
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - center).length)
    axis = (tip - center).normalized()
    edge = (blade.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
    edge = (edge - axis * edge.dot(axis)).normalized()
    return center, tip, axis, edge


def ease(t):
    return t * t * (3 - 2 * t)


def wrist_swing(bone):
    relative = bone.parent.matrix.inverted() @ bone.matrix
    rest = bone.parent.bone.matrix_local.inverted() @ bone.bone.matrix_local
    rotation = (rest.inverted() @ relative).to_quaternion()
    twist = Quaternion((rotation.w, 0, rotation.y, 0)).normalized()
    return math.degrees((rotation @ twist.inverted()).angle)


scene.frame_set(12)
flat_foot_rotation = {
    side: (rig.matrix_world @ rig.pose.bones[f"mixamorig:{side}Foot"].matrix)
    .to_quaternion() for side in feet}
scene.frame_set(34)
held_center, _, held_axis, held_edge = geometry()
edge_sign = 1 if held_edge.z >= 0 else -1
held_edge *= edge_sign
held_root = rig.location.copy()
held_body = {name: rig.pose.bones[f"mixamorig:{name}"].rotation_quaternion.copy()
             for name in ("Hips", "Spine1", "Spine2", "Neck", "Head")}
held_feet = {side: obj.location.copy() for side, obj in feet.items()}
held_poles = {side: obj.location.copy() for side, obj in poles.items()}
held_children = {obj.name: obj.matrix_world.copy()
                 for obj in parts + list(targets.values())}

# One control carries both palms and all sword parts, retaining the static grip.
pivot = bpy.data.objects.new("Overhead sword and fixed grips", None)
scene.collection.objects.link(pivot)
pivot.rotation_mode = "QUATERNION"
pivot.matrix_world = Matrix.Translation(held_center)
for obj in parts + list(targets.values()):
    obj.animation_data_clear()
    obj.parent = pivot
    obj.parent_type = "OBJECT"
    obj.parent_bone = ""
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.matrix_world = held_children[obj.name]
rig.animation_data_clear()
for obj in list(feet.values()) + list(poles.values()):
    obj.animation_data_clear()
for side, obj in feet.items():
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = flat_foot_rotation[side]
    rig.pose.bones[f"mixamorig:{side}Foot"].constraints[
        "Attack planted foot"].use_rotation = True

end_center = Vector(tuple(float(value) for value in os.environ.get(
    "OVERHEAD_CENTER", "-0.75,-0.45,4.35").split(",")))
end_axis = Vector((-0.10, 0.78, 0.62)).normalized()
forward = Vector((0, -1, 0))
end_edge = (forward - end_axis * forward.dot(end_axis)).normalized()
initial_basis = Matrix((held_axis, held_edge, held_axis.cross(held_edge))).transposed()
end_basis = Matrix((end_axis, end_edge, end_axis.cross(end_edge))).transposed()
end_rotation = (end_basis @ initial_basis.transposed()).to_quaternion()
mid_axis = Vector((-0.20, -0.10, 0.975)).normalized()
mid_edge = (forward - mid_axis * forward.dot(mid_axis)).normalized()
mid_basis = Matrix((mid_axis, mid_edge, mid_axis.cross(mid_edge))).transposed()
mid_rotation = (mid_basis @ initial_basis.transposed()).to_quaternion()
identity = Quaternion((1, 0, 0, 0))
mid_rotation.make_compatible(identity)
end_rotation.make_compatible(mid_rotation)
orientation_keys = [Vector(tuple(q)) for q in (identity, mid_rotation, end_rotation)]
mid_tangent = (orientation_keys[2] - orientation_keys[0]) * 0.5


def orientation_at(t):
    # A shared tangent carries the lift through the vertical waypoint.
    segment = 0 if t <= 0.5 else 1
    u = t * 2 - segment
    start, end = orientation_keys[segment:segment + 2]
    tangent_start = Vector((0, 0, 0, 0)) if segment == 0 else mid_tangent
    tangent_end = mid_tangent if segment == 0 else Vector((0, 0, 0, 0))
    value = ((2 * u ** 3 - 3 * u ** 2 + 1) * start
             + (u ** 3 - 2 * u ** 2 + u) * tangent_start
             + (-2 * u ** 3 + 3 * u ** 2) * end
             + (u ** 3 - u ** 2) * tangent_end)
    return Quaternion(tuple(value)).normalized()

right_end = held_feet["Right"] + Vector((-0.12, -1.72, 0))
pole_end = {"Right": Vector((-1.00, -1.00, 4.50)),
            "Left": Vector((-0.20, 0.65, 4.20))}
scene.frame_start = 34
scene.frame_end = 60
scene.render.fps = 24
for frame in range(34, 61):
    t = min(1, (frame - 34) / 16)
    lift = ease(t)
    step_t = min(1, (frame - 34) / 12)
    step = ease(step_t)
    center = held_center.lerp(end_center, lift)
    center.x -= 0.20 * math.sin(math.pi * lift)
    center.z += 0.08 * math.sin(math.pi * lift)
    pivot.location = center
    pivot.rotation_quaternion = orientation_at(t)
    pivot.keyframe_insert(data_path="location", frame=frame)
    pivot.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    rig.location = held_root + Vector((0, -0.48 * step, 0.05 * lift))
    rig.keyframe_insert(data_path="location", frame=frame)
    feet["Right"].location = held_feet["Right"].lerp(right_end, step)
    feet["Right"].location.z += 0.24 * math.sin(math.pi * step_t)
    feet["Left"].location = held_feet["Left"]
    for side, obj in feet.items():
        obj.rotation_quaternion = flat_foot_rotation[side]
        obj.keyframe_insert(data_path="location", frame=frame)
        obj.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    yaw = 8 * ease(max(0, min(1, (frame - 46) / 4)))
    for name in ("Hips", "Spine1", "Spine2"):
        bone = rig.pose.bones[f"mixamorig:{name}"]
        share = {"Hips": 0.45, "Spine1": 0.55 * 3 / 7,
                 "Spine2": 0.55 * 4 / 7}[name]
        rest = bone.bone.matrix_local.to_quaternion()
        extra = rest.inverted() @ Quaternion((0, 0, 1), math.radians(yaw * share)) @ rest
        bone.rotation_quaternion = extra @ held_body[name]
        bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    for name in ("Neck", "Head"):
        bone = rig.pose.bones[f"mixamorig:{name}"]
        bone.rotation_quaternion = held_body[name]
        bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    for side, pole in poles.items():
        pole.location = held_poles[side].lerp(pole_end[side], lift)
        pole.keyframe_insert(data_path="location", frame=frame)

print("START_SIGNED_EDGE", tuple(round(v, 3) for v in held_edge))
print("END_ROTATION_DEGREES", round(math.degrees(end_rotation.angle), 1))
for frame in (34, 36, 38, 40, 42, 46, 50):
    scene.frame_set(frame)
    center, tip, axis, edge = geometry()
    metrics = []
    for side in ("Right", "Left"):
        hand = rig.pose.bones[f"mixamorig:{side}Hand"]
        foot = rig.pose.bones[f"mixamorig:{side}Foot"]
        error = ((rig.matrix_world @ hand.tail) - targets[side].matrix_world.translation).length
        metrics.append((side, round(wrist_swing(hand), 1), round(error, 3),
                        round(math.degrees((rig.matrix_world @ foot.matrix).to_quaternion()
                                           .rotation_difference(flat_foot_rotation[side]).angle), 2)))
    print("OVERHEAD", frame, "HILT", tuple(round(v, 2) for v in center),
          "TIP", tuple(round(v, 2) for v in tip),
          "SIGNED_EDGE", tuple(round(v * edge_sign, 2) for v in edge),
          "JOINTS", metrics)

camera = scene.camera
look = Vector((0, -0.10, 3.45))
for view, angle in (("front", 0), ("threequarter", 0.65),
                    ("side", 1.2), ("rear-threequarter", 2.5)):
    if os.environ.get("PREVIEW_VIEW") not in (None, view):
        continue
    camera.location = look + Vector((math.sin(angle), -math.cos(angle), 0.25)).normalized() * 18
    camera.rotation_euler = (look - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = 10
    for frame in range(34, 61, 2):
        scene.frame_set(frame)
        scene.render.filepath = os.path.join(OUT, f"{PREFIX}-{view}-{frame:03d}.png")
        bpy.ops.render.render(write_still=True)
scene.frame_set(50)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PREFIX}.blend"))
