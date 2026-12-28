"""The stone spine below Luoxia. Both explanatory scenes stay on the
same uninterrupted path. Mountains and architecture are visible from behind.
"""

from math import cos, sin
from random import Random

from mathutils import Vector

from cliff_pines import ledges
from craft import hall, stone_lamp
from garden import blades, tree
from geometry import Model, light, track
from mountains import watershed
from notch_works import rail, spurs
from rosy_cliff import pavilion_foot
from stonework import boulder, cliff_path
from voyage import field


def skyline(rng):
    watershed(rng, base=-46, radii=(91, 171, 283), heights=(71, 141, 221), terrain="spires", window=124)
    peaks = Model("Wind notch | the opposite bank")
    field(peaks, "cloudSea", 283, 281, 119, 107, -8.31)
    spurs(peaks, rng)
    for j, (x, y, h, a, b) in enumerate(
        (
            (-17.7, -25.91, 12.74, 7.31, 6.74),
            (15.3, -37.37, 19.81, 5.77, 6.19),
            (17.33, 4.11, 6.97, 5.77, 4.88),
            (-17.71, 15.71, 16.81, 8.3, 9.41),
            (-14.7, 48.717, 23.73, 6.191, 7.31),
            (19.1, 51.12, 16.71, 9.317, 7.71),
            (-1.14, 82.3, 14.43, 11.3, 7.13),
        )
    ):
        ledges(peaks, x, y, h, a, b, rng)
        if j in (1, 3, 6):
            pavilion_foot(peaks, x, y, h + 0.131, 6.71, 5.33, rng)
            peaks.box("grey", (x, y, h - 0.373), (7.34, 6.47, 1.17))
            hall(peaks, (x, y, h + 0.212), 6.71, 5.33, 3.723, roof_key="celadon", gate=j == 3, lit=True)
    peaks.build()


def junipers(m, p, rng):
    for i in range(19):
        y = -53.1 + 6.17 * i + rng.uniform(-1.1, 1.1)
        sign = -1 if -17 < y < 1 or 16 < y < 32 else (-1) ** i
        x = p.edge(y, sign) + sign * 2.727
        h = p.elevation(y)
        start = len(m.points)
        boulder(m, "shale", (x, y, h - 1.53), (1.614, 1.767, 1.931), rng, sides=14, lean=0.093)
        crown = len(m.points)
        tree(
            m,
            (x, y, h - 0.71),
            rng.uniform(3.91, 6.377),
            rng,
            species="pine" if i % 5 else "maple",
            full=i % 3 == 0,
            fine=i % 3 == 1,
        )
        # The outside of a bend can turn under a low bough. Fit the tree
        # and its rock together, including branches below head height.
        gap = min(sign * (u - p.edge(v, sign)) for u, v, z in m.points[crown:] if z <= p.elevation(v) + 2.43)
        shift = max(0.0, 0.57 - gap)
        if shift > 0:
            m.points[start:] = [(u + sign * shift, v, z) for u, v, z in m.points[start:]]
            # Key the outer shelf into the wall behind the root ball.
            brace = Random(f"Wind notch | rock {i}")
            boulder(
                m,
                "ridge",
                (x + sign * (shift / 2 - 0.7), y, h - 4.47),
                (1.73 + shift / 2, 1.547, 3.717),
                brace,
                lean=0.043,
            )
    for sign in (-1, 1):
        for a, b in p.bands(p.d[0], p.d[-1], 0.51):
            y = rng.uniform(a, b)
            x = p.edge(y, sign)
            z = p.elevation(y)
            if sign > 0 and (-15.7 < y < -1 or 17.74 < y < 27.2):
                continue
            for _ in range(3):
                d = x + sign * rng.uniform(0.34, 0.89)
                r = rng.uniform(0.04, 0.21)
                boulder(
                    m,
                    rng.choice(("moss", "grey", "shale")),
                    (d, y, z - 0.671 * r),
                    (r, 0.831 * r, 0.913 * r),
                    rng,
                    sides=6,
                )
            if rng.random() < 0.55:
                blades(m, (x + 0.461 * sign, y, z - 0.147), rng.uniform(0.24, 0.68), rng, stems=13)
    for i, y in enumerate(
        (-48.5, -37.1, -29.4, -19.7, -14.71, -2.7, 3.1, 10.71, 19.14, 24.71, 36.72, 47.65, 55.3)
    ):
        side = -1 if -15 < y < 26 else (-1) ** i
        x, z = p.edge(y, side) + side * 0.577, p.elevation(y)
        stone_lamp(m, x, y, z - 0.084, 0.79, lit=True)
        light(f"Along the split | lamp {i:02}", (x - 0.119 * side, y, z + 0.873), 2.31)


def overlook(m, y, z, rng):
    """The stone shelves key into the ridge, below the walking slabs."""
    corners = [
        (1.83, y - 4.51),
        (6.1, y - 4.4),
        (7.783, y - 2.89),
        (8.431, y + 0.531),
        (7.417, y + 3.327),
        (5.316, y + 4.14),
        (1.83, y + 4.31),
    ]
    m.slab("shale", [(x, d, z - 0.037) for x, d in corners], -12.13, bevel=0.143)
    for i in range(27):
        a = (i / 26 - 0.5) * 2.873
        x = 4.417 + 3.23 * cos(a)
        d = y + 3.413 * sin(a)
        r = rng.uniform(0.827, 1.913)
        boulder(m, "ridge", (x, d, z - 11.17), (r, 0.871 * r, rng.uniform(9.1, 11.31)), rng, lean=0.093)
    for i in range(4):
        for j in range(6):
            x = 2.913 + i * 1.057
            d = y + (j - 2.5) * 0.983
            m.slab(
                rng.choice(("quartz", "shingle", "pale")),
                [(x + s * 0.521, d + u * 0.487, z) for s, u in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
                z - 0.317,
                bevel=0.017,
            )
    points = []
    for i in range(9):
        a = (i / 8 - 0.5) * 2.657
        x = 4.347 + 3.034 * cos(a)
        d = y + 3.23 * sin(a)
        points.append(Vector((x, d, z - 0.067)))
    rail(m, points)


def spine(p, rng):
    skyline(Random("Luoxia | crossing"))
    cliff = Model("Wind notch | fissured rock and skirting pines")
    cliff_path(cliff, p, p.d[0], p.d[-1], rng, apron=1.91, depth=29.741, key="ridge")
    track(
        cliff,
        p,
        p.d[0],
        p.d[-1],
        keys=("grey", "rock", "quartz", "pale"),
        span=0.913,
        columns=4,
        bed="shale",
        apron=0.757,
        rng=rng,
    )
    overlook(cliff, -6.77, 10.751, rng)
    overlook(cliff, 22.271, 10.251, rng)
    junipers(cliff, p, rng)
    cliff.build()
