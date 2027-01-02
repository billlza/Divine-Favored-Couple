"""Carved surface and linked fracture walls for a single sword line."""
from itertools import pairwise
from math import pi, sin


def fracture(m, bounds, level, origin, slope, rng, *, crossings=(), paving="grit"):
    a, b = bounds.left, bounds.right
    low, high = bounds.near, bounds.far
    x, d = (a + b) / 2, (low + high) / 2
    m.box("asphalt", (x, d, level - 0.199), (b - a, high - low, 0.187))
    # Carve a tapering incision in the concrete. Depress the middle and
    # expose aggregate on the broken lips, keeping the actors' feet level.
    rows = []
    for i in range(86):
        u = i / 85
        edge = a + 0.007 + (b - a - 0.014) * u
        depth = origin + slope * (edge - x) + 0.017 * sin(13 * u)
        width = (0.017 + 0.043 * sin(pi * u)) * rng.uniform(0.713, 1.137)
        root = level - 0.061 - 0.039 * sin(pi * u)
        rows.append([
            m.point((edge, v, z))
            for v, z in (
                (low + 0.005, level), (depth - width, level),
                (depth - 0.73 * width, level - rng.uniform(0.003, 0.013)),
                (depth, root),
                (depth + 0.57 * width, level - rng.uniform(0.007, 0.019)),
                (depth + width, level), (high - 0.005, level),
            )
        ])
        if i % 3:
            for side in (-1, 1):
                r = rng.uniform(0.007, 0.031)
                h = depth + side * (width + rng.uniform(0.023, 0.131))
                chip = [
                    (edge + j * r, h + k * r, level + rng.uniform(0.31, 0.97) * r)
                    for j, k in ((-0.94, -0.47), (0.31, -0.87), (0.81, 0.71), (-0.3, 0.37))
                ]
                # Keep loose chips out of the boot paths without changing
                # either the incision or the scatter elsewhere on the slab.
                if all(abs(edge - x0) > width0 + r for x0, width0 in crossings):
                    m.slab("cement" if i % 2 else "concrete", chip, level - 0.003, bevel=0.17 * r)
    for prev, row in pairwise(rows):
        for j, pigment in enumerate((paving, "concrete", "ink", "asphalt", "cement", paving)):
            m.face(pigment, prev[j], row[j], row[j + 1], prev[j + 1])
    rim = [r[0] for r in rows] + rows[-1][1:-1] + [r[-1] for r in rows[::-1]] + rows[0][-2:0:-1]
    foot = [m.point((*m.points[idx][:2], level - 0.137)) for idx in rim]
    m.join("cement", foot, rim)
