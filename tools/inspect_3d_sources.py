"""Blender background inventory for candidate Crusader character assets."""

import json
import os
import sys

import bpy
from mathutils import Vector


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.armatures, bpy.data.meshes, bpy.data.materials,
                       bpy.data.actions, bpy.data.images):
        for block in list(datablocks):
            if block.users == 0:
                datablocks.remove(block)


def inspect(path):
    clear_scene()
    ext = os.path.splitext(path)[1].lower()
    if ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    elif ext == ".glb":
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=path)
    else:
        raise ValueError(ext)

    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    armatures = [obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE"]
    vertices = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
    bounds = None
    if vertices:
        bounds = {
            "min": [round(min(point[i] for point in vertices), 3) for i in range(3)],
            "max": [round(max(point[i] for point in vertices), 3) for i in range(3)],
        }
    return {
        "file": path,
        "objects": len(bpy.context.scene.objects),
        "meshes": [
            {
                "name": obj.name,
                "vertices": len(obj.data.vertices),
                "faces": len(obj.data.polygons),
                "parent": obj.parent.name if obj.parent else None,
                "groups": len(obj.vertex_groups),
                "materials": [slot.material.name if slot.material else None for slot in obj.material_slots],
            }
            for obj in meshes
        ],
        "armatures": [{"name": obj.name, "bones": len(obj.data.bones)} for obj in armatures],
        "actions": [{"name": action.name, "frames": [round(v, 2) for v in action.frame_range]}
                    for action in bpy.data.actions],
        "bounds": bounds,
        "image_count": len(bpy.data.images),
    }


for source in sys.argv[sys.argv.index("--") + 1:]:
    try:
        print("ASSET_INVENTORY " + json.dumps(inspect(source), ensure_ascii=True), flush=True)
    except Exception as exc:
        print("ASSET_ERROR " + json.dumps({"file": source, "error": str(exc)}), flush=True)
