"""Deterministic ambient occlusion in metres for the Blender-to-Metal exports."""
import math

import numpy as np
from mathutils import Vector


def hemisphere(count):
    """Cosine-weighted Fibonacci disc, oriented along local +Z."""
    rays = []
    for i in range(count):
        area = (i + .5) / count
        angle = i * math.pi * (3 - math.sqrt(5))
        rays.append(Vector((math.sqrt(area) * math.cos(angle), math.sqrt(area) * math.sin(angle), math.sqrt(1 - area))))
    return rays


def occlusion(tree, positions, normals, *, radius, offset, count):
    """One means complete local occlusion. A smaller offset preserves very fine creases."""
    if (not 0 < offset < radius or count < 1 or positions.shape != normals.shape or not len(positions)
            or not np.isfinite(positions).all() or not np.allclose(np.linalg.norm(normals, axis=1), 1, atol=.0001)):
        raise ValueError("Invalid occlusion coordinates, directions or sampling parameters")
    samples, up = hemisphere(count), Vector((0, 0, 1))
    values = np.empty(len(normals), dtype=np.float32)
    for i, (p, n) in enumerate(zip(positions.tolist(), normals.tolist(), strict=True)):
        normal = Vector(n)
        origin = Vector(p) + normal * offset
        rotation = up.rotation_difference(normal)
        total = 0.0
        for sample in samples:
            distance = tree.ray_cast(origin, rotation @ sample, radius)[3]
            if distance is not None:
                total += (1 - distance / radius) ** 2
        values[i] = total / count
    if not np.isfinite(values).all() or np.any(values < 0) or np.any(values > 1):
        raise ValueError("Invalid ambient occlusion")
    return values
