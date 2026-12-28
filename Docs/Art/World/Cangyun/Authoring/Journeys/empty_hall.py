"""The ruined Jiange court. Structural scars, overlapping ranges and
stone steps lead to the only intact patch of floor used for the exchange.
"""

from math import cos, pi, sin, tau
from random import Random

from craft import column, roof, screen
from dan_ruins import fallen_beam
from garden import blades, tree
from geometry import Model, light, track
from jade_search import LEVEL
from mountains import watershed, wooded_peak
from stonework import boulder, cliff_path


def distance(seed):
    rng = Random(seed)
    watershed(
        rng, base=-19, radii=(91, 159, 273), heights=(63, 117, 183), columns=297, rows=27, terrain="spires"
    )
    m = Model("Jiange | near peaks")
    for i in range(19):
        a = i * tau / 19
        x = cos(a) * rng.uniform(51, 93)
        y = sin(a) * rng.uniform(79, 121)
        summit = (x, y, rng.uniform(14, 59))
        wooded_peak(
            m,
            summit,
            (rng.uniform(8.7, 21.39), rng.uniform(9, 21), 116),
            rng.uniform(4, 8.37),
            rng,
            rng.randint(3, 11),
            resolution=19,
        )
    m.build()


def masonry(m, x, y, z, length, rng, *, gap):
    """A breach starts low. All surviving courses have a course below."""
    for j in range(length):
        rise = round(11 * (1.0 - 0.926 * max(0, 1 - abs(j - gap) / 5))) + rng.randint(0, 2)
        b = y + j * 0.831
        for k in range(rise):
            key = rng.choice(("brick", "old", "old", "moss", "grey"))
            m.box(
                key,
                (x + rng.uniform(-0.017, 0.017), b, z + 0.159 + 0.327 * k),
                (0.691, 0.827, 0.327),
                rng.uniform(-0.021, 0.021),
            )
        if rise >= 9:
            m.box("shingle", (x, b, z + 0.327 * rise), (0.87, 0.83, 0.111))
            for s in (-1, 1):
                for t in range(4):
                    d = b + (t - 1.5) * 0.204
                    h = z + 0.327 * rise
                    m.pole("tile", (x, d, h + 0.237), (x + s * 0.517, d, h + 0.063), 0.087, sides=7)
        if rise < 7:
            for _ in range(rng.randint(4, 9)):
                r = rng.uniform(0.113, 0.37)
                boulder(
                    m,
                    "rock",
                    (x + rng.uniform(-1.53, 1.73), b + rng.uniform(-0.41, 0.41), z + 0.017),
                    (r, r * 0.83, r * 0.7),
                    rng,
                    sides=7,
                )


def roofless(m, x, y, z, rng, sign):
    for k in range(3):
        a = y + 3.93 * (k - 1)
        rise = (4.417, 1.741, 0.917)[k]
        column(m, x, a, z, rise, 0.247, timber="emberwood")
        if k:
            for j in range(9):
                u = tau * j / 9
                v = x + 0.157 * cos(u)
                d = a + 0.157 * sin(u)
                m.pole(
                    "cedar",
                    (v, d, z + rise - 0.071),
                    (v + 0.097 * sign, d - 0.077, z + rise + rng.uniform(0.23, 0.731)),
                    0.059,
                    0.011,
                    sides=5,
                )
        else:
            m.box("ebony", (x, a, z + 4.31), (3.913, 0.317, 0.417))
            for s in (-1, 1):
                m.pole("cedar", (x, a, z + 3.73), (x + s * 1.571, a, z + 4.317), 0.111, sides=7)
    fallen_beam(m, (x, y + 3.93, z + 1.187), (x + sign * 1.941, y - 2.981, z + 0.13), 0.191, rng)
    for i in range(47):
        d = rng.uniform(-3.93, 3.93)
        a = x + sign * rng.uniform(-1.23, 1.331)
        m.box(
            "tile",
            (a, y + d, z + 0.037),
            (rng.uniform(0.17, 0.37), rng.uniform(0.13, 0.41), 0.079),
            rng.uniform(-pi, pi),
        )
    for i in range(26):
        blades(
            m,
            (x + rng.uniform(-1.31, 1.31), y + rng.uniform(-3.37, 3.37), z - 0.017),
            rng.uniform(0.171, 0.473),
            rng,
            stems=7,
        )


def lantern_box(m, x, y, z):
    m.lathe(
        "shingle",
        (x, y, z),
        [(0.283, 0), (0.311, 0.107), (0.171, 0.137), (0.151, 0.611), (0.217, 0.717)],
        sides=8,
    )
    m.box("ebony", (x, y, z + 0.757), (0.571, 0.571, 0.107))
    m.box("lamp", (x, y, z + 1.071), (0.337, 0.337, 0.517))
    for s in (-1, 1):
        for u in (-1, 1):
            m.pole(
                "bronze",
                (x + s * 0.21, y + u * 0.21, z + 0.73),
                (x + s * 0.21, y + u * 0.21, z + 1.441),
                0.023,
                sides=7,
            )
    m.lathe("tile", (x, y, z + 1.343), [(0.343, 0), (0.381, 0.053), (0.13, 0.213), (0.037, 0.39)], sides=8)
    light("Ember | brazier", (x, y, z + 1.131), 1.317)


def causeway(p, rng):
    distance("Jiange | two ridges")
    m = Model("Jiange | remaining paving and steps")
    for lo, hi in ((p.d[0], -25), (30, p.d[-1])):
        track(
            m,
            p,
            lo,
            hi,
            keys=("old", "shingle", "stoneWalk", "sand"),
            apron=1.717,
            columns=7,
            bed="rock",
            rng=rng,
        )
        cliff_path(m, p, lo, hi, rng, apron=1.93, depth=49, spacing=1.71)
    m.panel("stoneWalk", (0, 2.5, LEVEL - 0.417), (23.413, 55, 0.834), spacing=0.411)
    m.box("rock", (0, 2.5, LEVEL - 20.91), (22.937, 54.991, 40.279))
    for s in (-1, 1):
        # Long ceremonial ribs remain flush with the courtyard floor.
        for d in (0.0, 0.213):
            m.box("shingle", (s * (3.273 + d), 2.5, LEVEL - 0.017), (0.157, 54.97, 0.037))
        for j in range(31):
            y = -24.11 + 1.747 * j
            x = 11.217 * s
            m.box("shingle", (x, y, LEVEL + 0.093), (0.57, 1.741, 0.187))
            boulder(
                m,
                "ridge",
                (x + 1.17 * s, y, LEVEL - 14.73),
                (rng.uniform(2.37, 5.31), rng.uniform(1.93, 4.71), rng.uniform(9.17, 13.93)),
                rng,
                sides=9,
            )
    m.build()
    m = Model("Jiange | courtyard and broken lintel")
    for s in (-1, 1):
        masonry(m, s * 9.133, -23, LEVEL, 25, rng, gap=9 if s < 0 else 19)
        masonry(m, s * 9.133, 8, LEVEL, 24, rng, gap=14 if s < 0 else 7)
        roofless(m, 7.31 * s, -11.47, LEVEL, rng, s)
        roofless(m, 7.417 * s, 19.31, LEVEL, rng, s)
        for y in (-22, -3.47, 10.413, 27.137):
            lantern_box(m, 6.31 * s, y, LEVEL)
        for i, y in enumerate((-18.717, -6.917, 8.731, 16.31, 27.311)):
            tree(
                m,
                (s * 10.71, y, LEVEL - 0.317),
                rng.uniform(6.931, 11.137),
                rng,
                species="pine",
                full=i % 3 == 0,
            )
        for y in (-2.317, 9.713):
            column(m, 8.31 * s, y, LEVEL, 4.817, 0.231, timber="ebony")
            column(m, 10.81 * s, y, LEVEL, 4.817, 0.231, timber="ebony")
        for k in range(3):
            screen(m, 10.817 * s, -0.33 + 4.011 * k, LEVEL + 0.731, 3.917, 0.111, 3.71, pi / 2)
        m.box("ebony", (9.373 * s, 3.713, LEVEL + 4.737), (4.03, 13.113, 0.331))
        roof(m, (9.377 * s, 3.713, LEVEL + 4.913), 4.471, 14.171, 1.417)
    m.build()
    light(
        "Search | reflected sky",
        (2.917, 4.071, LEVEL + 2.437),
        1.971,
        color=(0.617, 0.79, 1.09),
        landmark=True,
    )
    light(
        "Search | amber edge", (5.87, 4.317, LEVEL + 2.331), 3.171, color=(1.171, 0.83, 0.619), landmark=True
    )
