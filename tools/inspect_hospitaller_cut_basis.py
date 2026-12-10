"""Report evaluated guard landmarks before shaping the connected cut."""

import os

import bpy
from mathutils import Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.environ.get("CUT_SCENE") or os.path.join(
    ROOT, "out", "hospitaller-trial",
    "hospitaller-following-gaze-guard-trial.blend")
bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]
frames = tuple(int(value) for value in os.environ.get(
    "CUT_FRAMES", "12,28,34").split(","))
for frame in frames:
    scene.frame_set(frame)
    print("FRAME", frame, "ROOT", tuple(round(x, 3) for x in rig.location))
    for name in ("Hips", "Spine", "Spine1", "Spine2", "Neck"):
        bone = rig.pose.bones.get(f"mixamorig:{name}")
        if bone:
            print("BODY", name,
                  "HEAD", tuple(round(x, 3) for x in rig.matrix_world @ bone.head),
                  "TAIL", tuple(round(x, 3) for x in rig.matrix_world @ bone.tail))
    for side in ("Right", "Left"):
        for part in ("Shoulder", "Arm", "ForeArm", "Hand"):
            bone = rig.pose.bones[f"mixamorig:{side}{part}"]
            print(side, part, "HEAD", tuple(round(x, 3) for x in rig.matrix_world @ bone.head),
                  "TAIL", tuple(round(x, 3) for x in rig.matrix_world @ bone.tail),
                  "REST_LENGTH", round(bone.bone.length, 4),
                  "POSE_LENGTH", round((bone.tail - bone.head).length, 4),
                  "SCALE", tuple(round(x, 3) for x in bone.matrix.to_scale()))
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - center).length)
    print("SWORD", tuple(round(x, 3) for x in center),
          tuple(round(x, 3) for x in tip))
    for name in ("Right sword grip target", "Left sword grip target",
                 "Right elbow flat high-guard pole", "Left elbow high-guard pole",
                 "Right planted foot target", "Left planted foot target"):
        obj = bpy.data.objects.get(name)
        if obj:
            print(name, tuple(round(x, 3) for x in obj.matrix_world.translation))
