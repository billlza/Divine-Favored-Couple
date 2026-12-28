"""The lower, forested windward shoulder of the mountain pass."""

from math import cos, sin, tau
from random import Random

import numpy as np
from geometry import Model
from mathutils.bvhtree import BVHTree
from mountains import value_noise


def fold(x, y, height, tier):
    """The upper contours follow slanting sediment beds. Cirques take
    a bite from some of the peaks, others have a gentler dipping crest.
    All fields are Cartesian, including the seam on the north radial.
    """
    table = np.random.default_rng(734 + tier).uniform(-1.0, 1.0, (71, 71))
    bed = 0.13 * x + 0.046 * y + 0.53 * height
    face = value_noise(x * 0.033, y * 0.031, table)
    seam = value_noise(0.08 * x - 0.03 * y, 0.07 * bed, table)
    channel = value_noise(0.17 * x + 0.21 * seam, 0.14 * y - 0.04 * height, table)
    slip = 0.87 * seam + 0.31 * channel
    ledge = np.sin(bed * 0.83 + 1.74 * face + np.sin(bed * 0.41))
    fold = 2.67 * face + 0.87 * ledge + 0.47 * channel
    crest = np.maximum(0.0, height - 7.0) * (0.73 + 0.17 * tier)
    z = height + fold - crest * (0.114 + 0.21 * face) + slip
    return x - 0.327 * fold - 0.462 * slip, y + 0.29 * fold - 0.551 * slip, z


def pine(m, base, height, rng):
    """Silhouette tree with a visible trunk and open, offset crowns."""
    x, y, z = base
    lean = rng.uniform(-0.14, 0.163)
    root = (x, y, z - 0.21 * height)
    top = (x + lean * height, y + 0.037 * height, z + height * 0.951)
    m.pole("bark", root, top, height * 0.031, height * 0.007, sides=5)
    angle = rng.random() * tau
    for j in range(6):
        u = 0.29 + 0.132 * j
        thickness = (0.31 - 0.167 * u) * height
        a = angle + 2.4 * j
        extent = thickness * rng.uniform(0.53, 0.91) * (1 - 0.83 * u * u)
        pos = (x + height * lean * u + extent * cos(a), y + 0.037 * height * u + extent * sin(a), z + height * u)
        m.cushion(
            rng.choice(("pine", "spruce")),
            pos,
            (thickness, thickness * 0.83, thickness * 0.71),
            yaw=a,
            sides=6,
            loops=3,
        )


def timberline(terrain):
    """Probe the up-facing shelves of the authored rock, including erosion.
    Small clumps scale down to windswept, solitary pines near the peaks.
    """
    rng = Random(16473)
    cliff = BVHTree.FromPolygons(
        [p.co for p in terrain.data.vertices], [list(f.vertices) for f in terrain.data.polygons]
    )
    forest = Model("Summit | wooded shoulders")
    for _ in range(421):
        angle = rng.uniform(0.0, tau)
        radius = rng.uniform(77, 181)
        x, y = radius * cos(angle), radius * sin(angle)
        h = rng.uniform(3.73, 8.91)
        for j in range(rng.randint(3, 10)):
            a = 2.39 * j + angle
            dx, dy = 3.07 * j**0.61 * cos(a), 3.71 * j**0.61 * sin(a)
            p, n, _, _ = cliff.ray_cast((x + dx, y + dy, 445.0), (0, 0, -1), 445.0)
            if p is None or p.z < 5 or p.z > 93 or abs(n.z) < 0.397:
                continue
            size = h * (0.89 - 0.31 * (p.z / 93)) * rng.uniform(0.71, 1.23)
            pine(forest, p, size, rng)
    forest.build()
