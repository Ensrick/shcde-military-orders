"""Evaluated helmet hull and conservative arm-thickness clearance screen."""

from hospitaller_torso_proxy import TorsoProxy
import numpy as np


class HelmetProxy(TorsoProxy):
    def __init__(self, helmet):
        self.body = helmet
        self.indices = [v.index for v in helmet.data.vertices]

    def update(self):
        super().update()
        self.plane_normals = np.asarray([tuple(n) for p, n in self.planes])
        self.plane_offsets = np.asarray([p.dot(n) for p, n in self.planes])

    def skin_clearance_bound(self, matrix, local_points):
        world = local_points @ np.asarray(matrix).T
        planes = world[:, :3] @ self.plane_normals.T - self.plane_offsets
        return float(np.min(np.max(planes, axis=1)))

    def limb_clearance(self, shoulder, elbow, wrist, palm, samples=12):
        segments = ((shoulder, elbow, 0.17), (elbow, wrist, 0.14), (wrist, palm, 0.10))
        return min(self.clearance(a.lerp(b, t / samples)) - radius
                   for a, b, radius in segments for t in range(samples + 1))
