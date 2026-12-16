"""Assembly of the living coat in the shelter chapter."""

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from surface_image import glaze
from wanqing_fur import COUNTS, clumps, tufts
from wanqing_mesh import points as vertices
from wanqing_pelage import bake
from wanqing_wolves import expand
from workshop import MAT


def attached(points, triangles, hair, *, margin=0.):
    """Avoid launching fibres into the opposite ear, a fold or a neighbouring leg."""
    skin = BVHTree.FromPolygons(points.tolist(), triangles.tolist(), all_triangles=True)

    def distance(sample):
        near, normal, _, _ = skin.find_nearest(sample)
        if near is None:
            raise ValueError("No coat below guard hair")
        return (Vector(sample) - near).dot(normal)

    root = hair[:, :2].mean(axis=1)
    middle = hair[:, 2:4].mean(axis=1)
    return np.array([distance(a) < -.00017 - margin and distance(b) > .00037 + margin and distance(c) > .00047 + margin
                     for a, b, c in zip(root, middle, hair[:, 4], strict=True)])


class Coat:
    def __init__(self, mesh):
        if not mesh.uv_layers.active or len(mesh.loops) != 3 * len(mesh.polygons) or len(mesh.materials) != 1:
            raise ValueError("The mountain wolf must have one triangular chart and one coat")
        self.rest = vertices(mesh)
        normals = np.empty_like(self.rest)
        mesh.vertices.foreach_get("normal", normals.ravel())
        self.faces = np.asarray([tuple(face.vertices) for face in mesh.polygons])
        coords = np.empty((len(mesh.loops), 2), np.float32)
        mesh.uv_layers.active.uv.foreach_get("vector", coords.ravel())
        self.charts = coords.reshape(len(self.faces), 3, 2).astype(np.float64)
        color, roughness, relief = bake(self.rest, self.faces, normals, self.charts)
        name = glaze("Winter coat", color, roughness, height=relief, repeat=False)
        mesh.materials[0] = MAT[name]

    def guard(self, mesh, index):
        points = vertices(mesh)
        topology = np.asarray([tuple(face.vertices) for face in mesh.polygons])
        if not np.array_equal(topology, self.faces) or points.shape != self.rest.shape:
            raise ValueError(f"Posing wolf {index} changed the topology")
        count = COUNTS[index]
        hair, pigment = clumps(self.rest, points, self.faces, self.charts, count + count // 5, 241 + index)
        # Blender stores float32 coordinates. At a crease the nearest face can change
        # during the breath. Check the interpolated positions and leave a margin.
        hair = hair.astype(np.float32)
        chest = expand(points) - points
        sweep = expand(hair.reshape(-1, 3)).reshape(hair.shape) - hair
        valid = np.ones(len(hair), bool)
        for weight in (0., .25, .5, .75, 1.):
            valid &= attached(points + weight * chest, self.faces, hair + weight * sweep, margin=.00033)
        selected = np.flatnonzero(valid)[:count]
        if len(selected) != count:
            raise ValueError(f"Wolf {index} supports only {len(selected)} of {count} guard hairs")
        hairs, faces, uv = tufts(hair[selected], pigment[selected])
        all_points = np.concatenate((points, hairs))
        all_faces = np.concatenate((self.faces, len(points) + faces))
        all_uv = np.concatenate((self.charts, uv))
        mesh.clear_geometry()
        mesh.from_pydata(all_points.tolist(), [], all_faces.tolist(), shade_flat=False)
        layer = mesh.uv_layers.new(name="UVMap")
        layer.uv.foreach_set("vector", all_uv.astype(np.float32).ravel())
        mesh.update()
        if mesh.validate() or len(mesh.materials) != 1 or mesh.materials[0].name != "Winter coat":
            raise ValueError("Damaged the wolf's scanned surface")
        print(f"Wolf {index} has {count} tapered guard hairs across {len(self.faces)} source faces")
