"""Fit each planted pose to the trail. Keep the face and paws fixed during respiration."""

import numpy as np
from mathutils import Vector
from wanqing_pelage import smooth


def paw_centres(root):
    """Local centres of the weight-bearing part of the four pads, after planting."""
    body, = (child for child in root.children if child.name.startswith("Black-backed wolf"))
    points = np.empty((len(body.data.vertices), 3), np.float32)
    body.data.vertices.foreach_get("co", points.ravel())
    x, y, z = points.T
    for side in (-1, 1):
        for pair in (-1, 1):
            leg = points[(x * side > 0) & (y * pair > 0) & (z < .083)]
            if len(leg) < 6:
                raise ValueError(f"Missing paw on {root.name}")
            yield Vector(leg[leg[:, 2] < leg[:, 2].min() + .032].mean(axis=0))


def planted(points, transform, terrain):
    """Keep the horizontal spacing from the scan, take the weight on all four paws while watching."""
    x, y, z = points.T
    delta = np.zeros_like(z)
    for side in (-1, 1):
        for pair in (-1, 1):
            leg = (x * side > 0) & (y * pair > 0) & (z < .31)
            pad = points[leg & (z < .083)]
            if len(pad) < 6:
                raise ValueError("Missing toe contact in the mountain wolf")
            distance = []
            for vertex in pad:
                p = transform @ Vector(vertex)
                hit = terrain.ray_cast((p.x, p.y, 1), (0, 0, -1), 2)[0]
                if hit is None:
                    raise ValueError("Paw extends beyond the trail")
                distance.append(p.z - hit.z)
            drift = (min(distance) + .0008) / transform.to_scale().z
            if abs(drift) > .065:
                raise ValueError(f"Stride cannot be planted without stretching the leg: {drift:.4f}")
            delta[leg] = drift * (1 - smooth(.083, .31, z[leg]))
    points[:, 2] -= delta


def expand(points):
    # The source's full alert shape lifts the head, shifts the eyes and waves the tail.
    # Only allow the rib cage and the loose fur over the shoulders to expand in this pose.
    x, y, z = points.T
    ribs = smooth(-.37, -.17, y) * (1 - smooth(.047, .335, y)) * smooth(.315, .52, z)
    inhale = points.copy()
    inhale[:, 0] += ribs * .0094 * np.tanh(9.7 * x)
    inhale[:, 2] += ribs * (.013 * smooth(.43, .76, z) - .003)
    return inhale


def breathing(obj, terrain):
    points = np.empty((len(obj.data.vertices), 3), np.float32)
    obj.data.vertices.foreach_get("co", points.ravel())
    planted(points, obj.matrix_world, terrain)
    obj.data.vertices.foreach_set("co", points.ravel())
    obj.data.update()
    inhale = expand(points)
    if not .006 < np.linalg.norm(inhale - points, axis=1).max() < .017:
        raise ValueError("Unexpected range of motion in the shoulder")
    obj.shape_key_add(name="Basis", from_mix=False).value = 0.
    key = obj.shape_key_add(name="Inhale", from_mix=False)
    key.data.foreach_set("co", inhale.ravel())
    key.value = 0.
