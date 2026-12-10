"""Preview a ceremonial sword-down idle with both hands on the pommel."""

import math
import os

import bpy
from mathutils import Matrix, Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
bpy.ops.wm.open_mainfile(filepath=os.path.join(
    OUT, "hospitaller-norman-140pct-guard-plus60.blend"))
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
camera = scene.camera
parts = [bpy.data.objects[name] for name in (
    "SwordBlade_low", "SwordGuard_low", "SwordGrip_low", "SwordPommel_low")]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]
pommel = bpy.data.objects["SwordPommel_low"]
old_grip = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
               Vector()) / len(grip.data.vertices)
old_pommel = sum((pommel.matrix_world @ vertex.co for vertex in pommel.data.vertices),
                 Vector()) / len(pommel.data.vertices)
old_tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - old_grip).length)
old_axis = (old_tip - old_grip).normalized()
new_grip = Vector((0.0, -0.90, (old_tip - old_grip).length + 0.006))
new_axis = Vector((0.0, 0.0, -1.0))


def face_blade(axis):
    turn = axis.rotation_difference(new_axis)
    view = Vector((math.sin(0.2), -math.cos(0.2), 0.35)).normalized()
    facing = (view - new_axis * view.dot(new_axis)).normalized()
    blade_face = turn @ (blade.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    blade_face = (blade_face - new_axis * blade_face.dot(new_axis)).normalized()
    roll = math.atan2(new_axis.dot(blade_face.cross(facing)),
                      blade_face.dot(facing))
    return Quaternion(new_axis, roll) @ turn


turn = face_blade(old_axis)
new_pommel = new_grip + turn @ (old_pommel - old_grip)

right_target = bpy.data.objects["Right sword grip target"]
left_target = bpy.data.objects["Left sword grip target"]
right_target.location = new_pommel + Vector((0.05, -0.05, -0.05))
left_target.location = new_pommel + Vector((-0.06, -0.06, 0.04))
hand_angles = {
    "Right": (float(os.environ.get("RIGHT_X", 30)),
              float(os.environ.get("RIGHT_Y", 60)),
              float(os.environ.get("RIGHT_Z", -30))),
    "Left": (float(os.environ.get("LEFT_X", 0)),
             float(os.environ.get("LEFT_Y", 90)),
             float(os.environ.get("LEFT_Z", -30))),
}
for side in ("Right", "Left"):
    hand = rig.pose.bones[f"mixamorig:{side}Hand"]
    hand.constraints["Two-handed Norman sword grip"].use_rotation = False
    for bone in rig.pose.bones:
        if bone.name.startswith(f"mixamorig:{side}Hand") and bone != hand:
            default_openness = 0.2 if side == "Right" else 0.85
            openness = float(os.environ.get(f"{side.upper()}_OPEN", default_openness))
            bone.rotation_quaternion = bone.rotation_quaternion.slerp(
                Quaternion((1, 0, 0, 0)), openness)
    x, y, z = hand_angles[side]
    hand.rotation_quaternion = (
        Quaternion((1, 0, 0), math.radians(x))
        @ Quaternion((0, 1, 0), math.radians(y))
        @ Quaternion((0, 0, 1), math.radians(z))
        @ hand.rotation_quaternion.copy())

bpy.context.view_layer.update()
for frame in range(1, 56):
    scene.frame_set(frame)

current_grip = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                   Vector()) / len(grip.data.vertices)
current_tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
                  key=lambda point: (point - current_grip).length)
current_axis = (current_tip - current_grip).normalized()
turn = face_blade(current_axis)
relocation = (Matrix.Translation(new_grip)
              @ turn.to_matrix().to_4x4()
              @ Matrix.Translation(-current_grip))
part_world = {part.name: part.matrix_world.copy() for part in parts}
for part in parts:
    part.matrix_world = relocation @ part_world[part.name]


def render(name, center, ortho_scale, angle):
    direction = Vector((math.sin(angle), -math.cos(angle), 0.35)).normalized()
    camera.location = center + direction * 18.0
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = ortho_scale
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)


variant = os.environ.get("HAND_VARIANT")
prefix = "hospitaller-140pct-vertical-idle-trial"
if variant:
    prefix += f"-{variant}"
render(f"{prefix}-front.png", Vector((0, 0, 2.3)), 8.6, 0.2)
render(f"{prefix}-side.png", Vector((0, 0, 2.3)), 8.6, 1.1)
render(f"{prefix}-hands.png", Vector((0, -0.9, new_pommel.z)), 2.5, 0.2)
render(f"{prefix}-hands-side.png", Vector((0, -0.9, new_pommel.z)), 2.5, 1.1)
direction = Vector((math.sin(0.2), -math.cos(0.2), 0.35)).normalized()
camera.location = Vector((0, 0, 2.3)) + direction * 18.0
camera.rotation_euler = (Vector((0, 0, 2.3)) - camera.location).to_track_quat(
    "-Z", "Y").to_euler()
camera.data.ortho_scale = 8.6
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{prefix}.blend"))

actual_tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
                 key=lambda point: (point - new_grip).length)
actual_grip = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                  Vector()) / len(grip.data.vertices)
if (actual_tip.xy - actual_grip.xy).length > 0.01 or abs(actual_tip.z) > 0.02:
    raise RuntimeError("Sword must be vertical with its tip on the floor")
actual_pommel = sum((pommel.matrix_world @ vertex.co for vertex in pommel.data.vertices),
                    Vector()) / len(pommel.data.vertices)
print("POMMEL_IDLE", "tip", tuple(round(x, 3) for x in actual_tip),
      "pommel", tuple(round(x, 3) for x in actual_pommel))
for side in ("Right", "Left"):
    hand = rig.pose.bones[f"mixamorig:{side}Hand"]
    forearm = rig.pose.bones[f"mixamorig:{side}ForeArm"]
    target = bpy.data.objects[f"{side} sword grip target"]
    angle = math.degrees((forearm.tail - forearm.head).angle(hand.tail - hand.head))
    wrist = rig.matrix_world @ hand.head
    index = rig.matrix_world @ rig.pose.bones[f"mixamorig:{side}HandIndex1"].head
    pinky = rig.matrix_world @ rig.pose.bones[f"mixamorig:{side}HandPinky1"].head
    palm = wrist.lerp((index + pinky) / 2, 0.7)
    palm_normal = (index - wrist).cross(pinky - wrist).normalized()
    print("HAND", side, "wrist_angle", round(angle, 2),
          "target_error", round(((rig.matrix_world @ hand.tail) - target.location).length, 3),
          "wrist", tuple(round(x, 3) for x in wrist),
          "palm", tuple(round(x, 3) for x in palm),
          "normal", tuple(round(x, 3) for x in palm_normal))
    upper_arm = rig.pose.bones[f"mixamorig:{side}Arm"]
    elbow = rig.matrix_world @ forearm.head
    shoulder = rig.matrix_world @ upper_arm.head
    print("ELBOW", side, "angle", round(math.degrees(
        (shoulder - elbow).angle(wrist - elbow)), 2))
