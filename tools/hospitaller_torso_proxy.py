"""Torso-only convex screening hull from the evaluated character mesh."""

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


class TorsoProxy:
    def __init__(self, body):
        self.body = body
        groups = {g.index: g.name for g in body.vertex_groups}
        names = {f"mixamorig:{p}" for p in ("Spine", "Spine1", "Spine2", "Neck")}
        self.indices = [v.index for v in body.data.vertices if sum(g.weight for g in v.groups
                        if groups[g.group] in names) > 0.8]

    def update(self):
        evaluated = self.body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = evaluated.to_mesh()
        points = [evaluated.matrix_world @ mesh.vertices[i].co for i in self.indices]
        evaluated.to_mesh_clear()
        self.centroid = sum(points, Vector()) / len(points)
        self.lower = Vector(tuple(min(p[i] for p in points) for i in range(3)))
        self.upper = Vector(tuple(max(p[i] for p in points) for i in range(3)))
        bm = bmesh.new()
        for point in points:
            bm.verts.new(point)
        bmesh.ops.convex_hull(bm, input=list(bm.verts), use_existing_faces=False)
        bm.normal_update()
        bm.verts.ensure_lookup_table()
        bm.verts.index_update()
        self.planes = []
        for face in bm.faces:
            normal = face.normal.copy()
            point = face.calc_center_median()
            if normal.dot(point - self.centroid) < 0:
                normal.negate()
            self.planes.append((point, normal))
        self.hull_edges = [(e.verts[0].co.copy(), e.verts[1].co.copy())
                           for e in bm.edges if e.link_faces]
        self.tree = BVHTree.FromPolygons([v.co for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])
        bm.free()

    def clearance(self, point):
        _, _, _, distance = self.tree.find_nearest(point)
        outside = any(point[i] < self.lower[i] or point[i] > self.upper[i] for i in range(3))
        if not outside:
            outside = any(normal.dot(point - origin) > 0.000001 for origin, normal in self.planes)
        return distance if outside else -distance

    def arm_clearance(self, shoulder, elbow, wrist):
        return min(self.clearance(a.lerp(b, t)) for a, b in ((shoulder, elbow), (elbow, wrist))
                   for t in (0.25, 0.4, 0.6, 0.8, 1.0))
