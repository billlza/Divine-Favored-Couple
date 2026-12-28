"""Shared rock shelves and rutted ground for the high passes.

Keep the authored route a single walkable surface. Moss and exposed grit
follow the same world-space bends on either side of the footpath.
"""

from math import cos, sin, tau
from random import Random

from geometry import Model
from stonework import boulder
from summit_range import grass


def wear(x, d, margin):
    band = 0.37 * sin(d * 0.51 + x * 1.73) + 0.27 * cos(x * 4.1 + d * 1.16)
    spots = 0.11 * sin(x * 8.7 - d * 4.73) + 0.13 * cos(11.21 * x + d * 8)
    green = min(1.0, max(0.0, margin + band + spots))
    shade = 0.834 + 0.163 * sin(d * 1.37 + x * 0.93) + 0.073 * cos(6.21 * x + d * 7.19)
    dirt = (0.277 - 0.181 * green, 0.204 - 0.04 * green, 0.127 - 0.083 * green)
    return (*(v * shade for v in dirt), 0.081 + 0.373 * green)


def ramble(m, p, near, far, apron):
    rng = Random(f"ruts:{near}")
    last = None
    for y in [a for a, _ in p.bands(near, far, 0.253)] + [far]:
        x0 = p.centre(y)
        height = p.elevation(y)
        row = []
        for i in range(43):
            u = (i - 21) / 21
            t = abs(u)
            edge = p.edge(y, 1 if u > 0 else -1) - x0
            x = x0 + t * (edge + apron * (1 if u > 0 else -1))
            lip = max(0.0, t - 0.67)
            z = (
                height
                + rng.uniform(-0.007, 0.007)
                + 0.009 * sin(x * 4 + 0.917 * sin(y * 0.631) + y * 1.7)
                + 0.471 * lip * lip * sin(y * 2.13 + x)
            )
            point = m.point((x, y, z))
            row.append(point)
            m.paint[point] = wear(x, y, 1.683 * t - 0.46)
        if last:
            m.band("earth", last, row, smooth=True)
        last = row


def edges(p, near, far, *, signs=(-1, 1), sparse=False):
    m = Model(f"Trail | gravel and weeds {near}")
    rng = Random(f"shoulders:{near}")
    total = round((far - near) * (5 if sparse else 9))
    for side in signs:
        for i in range(total):
            d = rng.uniform(near, far)
            edge = p.edge(d, side)
            z = p.elevation(d)
            x = edge + side * rng.uniform(0.117, 0.879)
            h = (0.651 + 0.234 * sin(0.817 * d)) * (1 - 0.24 * cos(i))
            grass(m, x, d, z - 0.049, h, rng, 10, leaf="reed")
            if i % 4 == 0:
                size = rng.uniform(0.073, 0.237)
                boulder(
                    m,
                    rng.choice(("ridge", "shale", "moss")),
                    (x, d, z - 0.061),
                    (size, 1.23 * size, 0.731 * size),
                    rng,
                    sides=6,
                )
            if i % 3 == 0:
                centre = p.centre(d)
                x = centre + (edge - centre) * rng.uniform(0.24, 0.91)
                for j in range(3):
                    size = rng.uniform(0.009, 0.041)
                    m.cushion(
                        "shale" if j else "quartz",
                        (x + 0.043 * j, d + 0.047 * sin(11.71 * j), z),
                        (size, 0.743 * size, 0.371 * size),
                        sides=6,
                        loops=3,
                        yaw=x * 2.3 + j,
                    )
    m.build()


def spur(m, where, radius, rng, *, top="rock"):
    """A walkable cap above a fractured column. The central disc must
    remain broad and flat while the bedding breaks up below the rim.
    """
    x, d, z = where
    n = 37
    phase = rng.random() * tau
    core = m.point((x, d, z))
    m.paint[core] = wear(x, d, 0.1)
    prior = None
    for k, (size, drop) in enumerate(
        (
            (0.61, 0.0),
            (1.0, 0.0),
            (1.139, -0.181),
            (1.21, -0.73),
            (1.08, -1.379),
            (1.17, -3.13),
            (1.04, -4.7),
            (1.21, -9.37),
            (1.37, -18.1),
            (1.861, -39.91),
        )
    ):
        rim = []
        for i in range(n):
            a = tau * i / n
            lobes = 0.137 * sin(5 * a + phase) + 0.074 * cos(9 * a - 0.137 * k)
            r = radius * size * (1.0 + lobes + rng.uniform(-0.047, 0.049))
            t = 0.0 if k < 2 else (rng.uniform(-0.067, 0.067) + 0.173 * drop * sin(2 * a + phase))
            v = m.point((x + cos(a) * r, d + sin(a) * r, z + drop + t))
            if k < 3:
                m.paint[v] = wear(x + r * cos(a), d + r * sin(a), 0.11 + 0.29 * k)
            rim.append(v)
        for i in range(n):
            if prior:
                key = {1: top, 2: "moss", 3: "rock", 6: "shale"}.get(k, "ridge")
                m.face(key, prior[i - 1], rim[i - 1], rim[i], prior[i])
            else:
                m.face(top, core, rim[i - 1], rim[i])
        prior = rim
    for i in range(41):
        a = i * 2.399
        h = rng.uniform(1.311, 9.137)
        r = radius * (1.01 + 0.083 * sin(3.711 * a))
        scale = rng.uniform(0.217, 0.79)
        boulder(
            m,
            rng.choice(("shale", "ridge", "ridge", "moss")),
            (x + r * cos(a), d + r * sin(a), z - h),
            (scale, scale * 0.91, min(h - 0.34, scale * 3.19)),
            rng,
            sides=8,
        )
