"""Shallow hollows cut into the margins of the measured road, in Blender metres."""

from dataclasses import dataclass

import numpy as np
from landscape import mesh_object, noise, smooth
from pingxi_layout import road


@dataclass(frozen=True)
class Hollow:
    x: float
    y: float
    width: float
    length: float

    def level(self, terrain):
        return float(terrain(self.x, self.y)) - .007


POOLS = (
    Hollow(-1.87, 3.66, .305, .576),
    Hollow(2.69, 3.23, .26, .529),
    Hollow(-1.136, 9.483, .179, .267),
    Hollow(4.48, 19.36, .22, .326),
)


def refine(rows, columns):
    """Retain every original station and subdivide just the strips crossing a hollow."""
    def refined(values, spans):
        centres = .5 * (values[1:] + values[:-1])
        narrow = np.logical_or.reduce([np.abs(centres - centre) < 1.41 * width for centre, width in spans])
        extra = [values[:-1][narrow] + part * np.diff(values)[narrow] for part in (1 / 3, 2 / 3)]
        return np.sort(np.concatenate((values, *extra)))

    return refined(rows, [(p.y, p.length) for p in POOLS]), refined(columns, [(p.x, p.width) for p in POOLS])


def basins(x, y, terrain):
    """A still surface stays level even though the road slopes. Its buried rim is below the bank."""
    height = terrain(x, y)
    damp = np.zeros_like(height)
    for pool in POOLS:
        distance = np.hypot((x - pool.x) / pool.width, (y - pool.y) / pool.length)
        area = distance < 1.56
        u, v, radius = x[area], y[area], distance[area]
        left, right, _ = road(v)
        if np.min(np.maximum(left - u, u - right)) <= .06:
            raise ValueError(f"Hollow extends into the walk at {pool}")
        shore = radius + .142 * noise(u, v, .105, 629) + .061 * noise(u, v, .039, 716)
        # Shape the uneven waterline first. A short level shelf encloses it
        # before the slope of the original bank takes over.
        bed = pool.level(terrain) + .013 - .032 * smooth(.829, .365, shore)
        height[area] += (bed - height[area]) * smooth(1.56, 1.061, radius)
        damp[area] = smooth(1.39, .634, shore)
    return height, damp


def fill(collection, material, terrain):
    angles = np.arange(64) * (np.pi / 32)
    for pool in POOLS:
        level = pool.level(terrain)
        centre = (pool.x, pool.y, level)
        vertices = [centre, *((pool.x + pool.width * np.cos(a), pool.y + pool.length * np.sin(a), level) for a in angles)]
        faces = [(0, i + 1, (i + 1) % len(angles) + 1) for i in range(len(angles))]
        obj = mesh_object("Water below the verge", vertices, faces, collection, material, "puddle")
        obj["water_centre"] = centre
