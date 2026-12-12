"""Keep equivalent baked quaternion signs continuous between keyed samples."""

import json
import os

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "hospitaller-trial")
with open(os.path.join(OUT, "combat-recovery-manifest.json"), encoding="utf-8") as handle:
    manifest = json.load(handle)
if os.environ.get("NORMALIZE_PREFIX"):
    manifest = [dict(label=os.environ["NORMALIZE_PREFIX"], output=os.environ["NORMALIZE_PREFIX"])]
for clip in manifest:
    path = os.path.join(OUT, clip["output"] + ".blend")
    bpy.ops.wm.open_mainfile(filepath=path)
    changes = 0
    for name in ("Templar", "Combat recovery rigid sword"):
        obj = bpy.data.objects[name]
        groups = {}
        for layer in obj.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        if curve.data_path.endswith("rotation_quaternion"):
                            groups.setdefault(curve.data_path, {})[curve.array_index] = curve
        for curves in groups.values():
            previous = None
            for index in range(len(curves[0].keyframe_points)):
                points = [curves[k].keyframe_points[index] for k in range(4)]
                values = [p.co.y for p in points]
                if previous and sum(a * b for a, b in zip(previous, values)) < 0:
                    values = [-v for v in values]
                    for point in points:
                        point.co.y *= -1
                        point.handle_left.y *= -1
                        point.handle_right.y *= -1
                    changes += 1
                previous = values
            for curve in curves.values():
                curve.update()
    bpy.context.scene.frame_set(128)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    print("COMBAT_QUATERNION_NORMALIZED", clip["label"], changes)
