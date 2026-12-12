"""Report source poses and animation data for the purchased crusader model."""

import os
import math

import bpy


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "out", "source", "crusader-knights")
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
files = [
    os.path.join(SOURCE, "Templar-Pose.blend"),
    os.path.join(SOURCE, "Templar-A-Pose.blend"),
    os.path.join(OUT, "hospitaller-norman-170pct-guard-plus60.blend"),
    os.path.join(OUT, "hospitaller-norman-sword-down-idle-onehand-trial.blend"),
]
for path in files:
    bpy.ops.wm.open_mainfile(filepath=path)
    print("FILE", path)
    print("FRAME_RANGE", bpy.context.scene.frame_start, bpy.context.scene.frame_end)
    print("ACTIONS", [(action.name, tuple(action.frame_range))
                      for action in bpy.data.actions])
    rigs = [obj for obj in bpy.data.objects if obj.type == "ARMATURE"]
    for rig in rigs:
        animation = rig.animation_data
        print("RIG", rig.name, len(rig.pose.bones),
              "active_action", animation.action.name if animation and animation.action else None,
              "nla", [(track.name, len(track.strips)) for track in animation.nla_tracks]
              if animation else [])
        for side in ("Right", "Left"):
            hand = rig.pose.bones.get(f"mixamorig:{side}Hand")
            if hand:
                print("HAND", side,
                      "head", tuple(round(x, 3) for x in rig.matrix_world @ hand.head),
                      "tail", tuple(round(x, 3) for x in rig.matrix_world @ hand.tail))
                forearm = rig.pose.bones.get(f"mixamorig:{side}ForeArm")
                if forearm:
                    forearm_axis = (forearm.tail - forearm.head).normalized()
                    hand_axis = (hand.tail - hand.head).normalized()
                    print("WRIST_ANGLE", side,
                          round(math.degrees(forearm_axis.angle(hand_axis)), 2))
    print("OBJECTS", [(obj.name, obj.type) for obj in bpy.data.objects
                      if obj.type in {"ARMATURE", "EMPTY"}])
