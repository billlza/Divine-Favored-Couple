"""Fit nail plates on the *rest* finger, carrying the same triangle and weights into the playing pose.

A nearest-point transfer through the whole curled hand can jump to an adjacent finger.
Evaluate both poses through the same subdivision modifier and triangle indices.
"""

import bpy
import numpy as np
from hand_topology import nail_axes, nail_limits, nail_section
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from workshop import mesh

WIDTH, LENGTH = 18, 21


def chart(chain, finger, scale):
    """Rounded rectangular footprint. Work inside the last phalanx and never beyond the fingertip."""
    along, across, dorsal = nail_axes(chain, finger)
    u, t = np.meshgrid(np.linspace(-1, 1, WIDTH + 1), np.linspace(0, 1, LENGTH + 1))
    u, t = u.ravel(), t.ravel()
    lo, hi = nail_limits(finger, u)
    v = (1 - t) * lo + t * hi
    centre, radius = nail_section(finger, t)
    w = radius * u + centre
    p = chain[-1] + scale * .001 * (v[:, None] * along + w[:, None] * across)
    return p, dorsal, np.column_stack((.5 + u * .497, .004 + .992 * t))


class Fingers:
    def __init__(self, obj, rest):
        surface = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        self.posed = np.empty((len(surface.vertices), 3), np.float32)
        self.normal = np.empty_like(self.posed)
        surface.vertices.foreach_get("co", self.posed.ravel())
        surface.vertices.foreach_get("normal", self.normal.ravel())
        surface.calc_loop_triangles()
        self.triangles = np.array([tri.vertices[:] for tri in surface.loop_triangles])
        current = np.empty(rest.shape, np.float32)
        obj.data.vertices.foreach_get("co", current.ravel())
        try:
            obj.data.vertices.foreach_set("co", rest.astype(np.float32).ravel())
            obj.data.update()
            reference = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
            self.rest = np.empty_like(self.posed)
            reference.vertices.foreach_get("co", self.rest.ravel())
            self.skin = BVHTree.FromPolygons(self.rest.tolist(), self.triangles.tolist(), all_triangles=True)
        finally:
            obj.data.vertices.foreach_set("co", current.ravel())
            obj.data.update()

    def bake(self, obj, subdivision, press):
        """Resolve the hand *before* rigging. USD skips smoothing after an armature.

        Both the nail transfer and the skin weights need the same subdivided point IDs.
        A contact sculpt changes the posed surface only, never the rest-space UV pattern.
        """
        with bpy.context.temp_override(object=obj, active_object=obj):
            result = bpy.ops.object.modifier_apply(modifier=subdivision.name)
        if result != {"FINISHED"} or len(obj.data.vertices) != len(self.rest):
            raise ValueError(f"Unresolved skin on {obj.name}")
        actual = np.empty_like(self.posed)
        obj.data.vertices.foreach_get("co", actual.ravel())
        if not np.allclose(actual, self.posed, atol=2.e-6, rtol=0):
            raise ValueError(f"Subdivision changed point order on {obj.name}")
        if press is not None:
            contact = press(actual.astype(np.float64))
            if contact.shape != actual.shape or not np.isfinite(contact).all():
                raise ValueError(f"Invalid finger contact on {obj.name}")
            self.posed[:] = contact
            obj.data.vertices.foreach_set("co", self.posed.ravel())
            obj.data.update()
            obj.data.vertices.foreach_get("normal", self.normal.ravel())

    def plate(self, obj, parent, chain, index, prefix, scale, flip):
        points, dorsal, uv = chart(chain, index, scale)
        hit = [self.skin.ray_cast(Vector(p + .013 * scale * dorsal), Vector(-dorsal), .018 * scale) for p in points]
        if any(sample[0] is None for sample in hit):
            raise ValueError(f"Nail chart left {obj.name}, finger {index}")
        rows = self.triangles[[sample[2] for sample in hit]]
        a, b, c = np.asarray(self.rest[rows], dtype=np.float64).transpose(1, 0, 2)
        frame = np.stack((b - a, c - a, np.cross(b - a, c - a)), axis=2)
        target = np.array([tuple(sample[0]) for sample in hit]) - a
        coeff = np.linalg.solve(frame, target[:, :, None])[:, :2, 0]
        weights = np.column_stack((1 - coeff.sum(axis=1), coeff))
        if weights.min() < -.002 or weights.max() > 1.002:
            raise ValueError(f"Nail chart left its supporting triangle on {obj.name}")
        posed = np.einsum("ij,ijk->ik", weights, self.posed[rows])
        axis = np.einsum("ij,ijk->ik", weights, self.normal[rows])
        axis /= np.linalg.norm(axis, axis=1, keepdims=True)
        thickness = .00023 + .00021 * np.sin(np.pi * uv[:, 0]) * np.sin(np.pi * uv[:, 1])
        posed += axis * thickness[:, None]
        first = np.arange(len(uv)).reshape(LENGTH + 1, WIDTH + 1)[:-1, :-1].ravel()
        quads = first[:, None] + [0, 1, WIDTH + 2, WIDTH + 1]
        if flip:
            quads = quads[:, ::-1]
        name = f"{obj.name} nail {index}"
        plate = mesh(name, posed.tolist(), quads.tolist(), prefix + " nail", parent, smooth=True)
        coords = uv[quads.ravel()].astype(np.float32)
        plate.data.uv_layers.new(name="Keratin").uv.foreach_set("vector", coords.ravel())
        return plate
