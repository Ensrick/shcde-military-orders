"""Report guard controls and blade cross-section for a connected swing."""

import os

import bpy
from mathutils import Vector


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.environ.get("CONTROL_SCENE") or os.path.join(
    ROOT, "out", "hospitaller-trial", "hospitaller-raised-shoulder-guard-trial.blend")
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
rig = bpy.data.objects["Templar"]
grip = bpy.data.objects["SwordGrip_low"]
blade = bpy.data.objects["SwordBlade_low"]

print("RANGE", scene.frame_start, scene.frame_end)
print("BLADE_LOCAL_BOUNDS", [tuple(round(v, 3) for v in axis)
      for axis in zip(*[(min(vertex.co[i] for vertex in blade.data.vertices),
                        max(vertex.co[i] for vertex in blade.data.vertices))
                       for i in range(3)])])
print("BLADE_DIMENSIONS", tuple(round(v, 3) for v in blade.dimensions))
print("BLADE_PARENT", blade.parent.name if blade.parent else None,
      blade.parent_type, blade.parent_bone)
for name in ("SwordBlade_low", "SwordGuard_low", "SwordGrip_low",
             "SwordPommel_low", "Right sword grip target", "Left sword grip target"):
    object_ = bpy.data.objects[name]
    print("HIERARCHY", name, "PARENT",
          object_.parent.name if object_.parent else None,
          "CONSTRAINTS", [(c.name, c.type, c.target.name if c.target else None)
                         for c in object_.constraints])
for name in ("Left planted foot target", "Right planted foot target",
             "Left elbow high-guard pole", "Right elbow flat high-guard pole"):
    object_ = bpy.data.objects.get(name)
    print("OBJECT", name, None if object_ is None else
          tuple(round(v, 3) for v in object_.matrix_world.translation))
for frame in (12, 34, 40, 42, 48, 52, 64, 90):
    scene.frame_set(frame)
    print("FRAME", frame)
    print("ROOT", tuple(round(v, 3) for v in rig.location))
    for name in ("Hips", "Spine1", "Spine2", "RightFoot", "LeftFoot",
                 "RightHand", "LeftHand"):
        bone = rig.pose.bones[f"mixamorig:{name}"]
        head = rig.matrix_world @ bone.head
        tail = rig.matrix_world @ bone.tail
        print("BONE", name, "HEAD", tuple(round(v, 3) for v in head),
              "TAIL", tuple(round(v, 3) for v in tail),
              "CONSTRAINTS", [(item.name, item.type, item.influence)
                              for item in bone.constraints])
    for name in ("Right sword grip target", "Left sword grip target",
                 "Right planted foot target", "Left planted foot target",
                 "Left elbow high-guard pole", "Right elbow flat high-guard pole"):
        object_ = bpy.data.objects.get(name)
        if object_ is not None:
            print("TARGET", name, tuple(round(v, 3) for v in
                                        object_.matrix_world.translation))
    center = sum((grip.matrix_world @ vertex.co for vertex in grip.data.vertices),
                 Vector()) / len(grip.data.vertices)
    tip = max((blade.matrix_world @ vertex.co for vertex in blade.data.vertices),
              key=lambda point: (point - center).length)
    print("SWORD", tuple(round(v, 3) for v in center),
          tuple(round(v, 3) for v in tip),
          tuple(round(v, 3) for v in (tip - center).normalized()))
    if frame == 40:
        print("BLADE_WORLD_AXES", [tuple(round(v, 3) for v in
                                         (blade.matrix_world.to_3x3() @ Vector(axis)).normalized())
                                   for axis in ((1, 0, 0), (0, 1, 0), (0, 0, 1))])
