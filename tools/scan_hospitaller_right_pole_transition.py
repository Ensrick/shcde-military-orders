"""Find right-elbow guide positions that avoid a wrist kink mid-transition."""

import itertools
import math
import os

import bpy
from mathutils import Quaternion, Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.environ.get("POLE_SCENE") or os.path.join(
    ROOT, "out", "hospitaller-trial",
    "hospitaller-cross-body-rolled-grip-trial.blend")
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
pole = bpy.data.objects["Right elbow flat high-guard pole"]
constraint = rig.pose.bones["mixamorig:RightHand"].constraints[
    "Two-handed Norman sword grip"]


def metrics():
    upper = rig.pose.bones["mixamorig:RightArm"]
    fore = rig.pose.bones["mixamorig:RightForeArm"]
    hand = rig.pose.bones["mixamorig:RightHand"]
    relative = hand.parent.matrix.inverted() @ hand.matrix
    rest = hand.parent.bone.matrix_local.inverted() @ hand.bone.matrix_local
    rotation = (rest.inverted() @ relative).to_quaternion()
    twist = Quaternion((rotation.w, 0, rotation.y, 0)).normalized()
    swing = math.degrees((rotation @ twist.inverted()).angle)
    fore_relative = fore.parent.matrix.inverted() @ fore.matrix
    fore_rest = fore.parent.bone.matrix_local.inverted() @ fore.bone.matrix_local
    fore_rotation = (fore_rest.inverted() @ fore_relative).to_quaternion()
    fore_twist = math.degrees(2 * math.atan2(fore_rotation.y, fore_rotation.w))
    fore_twist = (fore_twist + 180) % 360 - 180
    bend = math.degrees((upper.tail - upper.head).angle(fore.tail - fore.head))
    elbow = rig.matrix_world @ upper.tail
    shoulder = rig.matrix_world @ upper.head
    return (round(swing, 1), round(bend, 1),
            round(elbow.y - shoulder.y, 2), round(fore_twist, 1),
            tuple(round(v, 2) for v in elbow))


def sword_axis():
    grip = bpy.data.objects["SwordGrip_low"]
    blade = bpy.data.objects["SwordBlade_low"]
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - center).length)
    return (tip - center).normalized()


for frame in (20, 22, 24, 26, 28, 30, 32, 34, 42, 44):
    scene.frame_set(frame)
    original = pole.location.copy()
    print("ORIGINAL", frame, tuple(round(v, 2) for v in original), metrics())
    rows = []
    for x, y, z in itertools.product(
            (-1.5, -1, -0.5, 0, 0.5, 1),
            (-1, -0.5, 0, 0.5, 1),
            (2.5, 3, 3.5, 4, 4.5)):
        pole.location = Vector((x, y, z))
        bpy.context.view_layer.update()
        swing, bend, behind, twist, elbow = metrics()
        score = max(0, swing - 75) ** 2
        score += max(0, 40 - bend) ** 2
        score += max(0, -behind) ** 2 * 2500
        score += (Vector((x, y, z)) - original).length_squared * 10
        rows.append((round(score, 1), (x, y, z), swing, bend, behind,
                     twist, elbow))
    for row in sorted(rows)[:5]:
        print("RIGHT_POLE", frame, row)
    if frame in (20, 22, 24, 26, 28, 30, 32, 34, 42):
        smooth = [row for row in rows if row[5] < -20 and row[2] <= 85]
        for row in sorted(smooth)[:5]:
            print("NEGATIVE_TWIST", frame, row)
        positive = [row for row in rows if 0 <= row[5] <= 60 and row[2] <= 85]
        for row in sorted(positive)[:5]:
            print("POSITIVE_TWIST", frame, row)

scene.frame_set(28)
angle_rows = []
for x, y, z, angle in itertools.product(
        (-1, -0.5, 0, 0.5), (-0.5, 0, 0.5, 1),
        (3, 3.5, 4, 4.5), range(-180, 180, 15)):
    pole.location = Vector((x, y, z))
    constraint.pole_angle = math.radians(angle)
    bpy.context.view_layer.update()
    swing, bend, behind, twist, elbow = metrics()
    # Seek an intermediate elbow between the low and high IK solutions.
    desired_elbow = Vector((-0.13, 0.16, 3.2))
    score = (Vector(elbow) - desired_elbow).length_squared * 500
    score += max(0, swing - 85) ** 2
    score += max(0, 40 - bend) ** 2
    angle_rows.append((round(score, 1), (x, y, z, angle), swing, bend,
                       twist, elbow))
for row in sorted(angle_rows)[:30]:
    print("MID_ELBOW", row)

target = bpy.data.objects["Right sword grip target"]
constraint.pole_angle = math.radians(30)
for frame in (24, 26, 28, 30, 32):
    scene.frame_set(frame)
    pole.location = Vector((-0.5, 0.0, 3.5))
    base_rotation = target.rotation_quaternion.copy()
    axis = sword_axis().copy()
    print("GRIP_BASE", frame, metrics())
    for roll in range(-120, 121, 15):
        target.rotation_quaternion = (Quaternion(axis, math.radians(roll))
                                      @ base_rotation)
        bpy.context.view_layer.update()
        swing, bend, behind, twist, elbow = metrics()
        if frame in (24, 26):
            print("GRIP_EARLY", frame, roll, swing, twist, elbow)
        if swing <= 85 and -30 <= twist <= 45:
            print("GRIP_WAYPOINT", frame, roll, swing, twist, elbow)
