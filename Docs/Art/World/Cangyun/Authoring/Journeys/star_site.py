"""A disused stone observatory on the same mountain, open to the sky."""

from math import cos, pi, sin, tau
from random import Random

from cliff_pines import ledges, roots
from company import attendant, gaze_at
from craft import moon_gate, stone_lamp
from geometry import Model, light, track
from hill_tracks import edges, ramble
from mathutils import Vector
from mountains import watershed, wooded_peak
from siege import cloud_floor
from star_marks import GROUND as Z
from star_marks import PLATE
from stonework import boulder, cliff_path
from summit_spurs import fold, timberline


def astrolabe(m, x, d, h, size):
    """Reading ticks on the equator and a shadow pin on a tilted axis."""
    centre = Vector((x, d, h + size * 1.417))
    m.lathe(
        "shale",
        (x, d, h),
        [
            (r * size, z * size)
            for r, z in ((1.0, -0.13), (0.99, 0.11), (0.93, 0.17), (0.82, 0.193), (0.81, 0.217), (0.71, 0.261))
        ],
        sides=18,
    )
    m.lathe(
        "bronze",
        centre,
        [
            (r * size, z * size)
            for r, z in ((0.44, -1.17), (0.413, -1.07), (0.16, -1.01), (0.16, -0.86), (0.23, -0.81))
        ],
        sides=17,
    )
    m.rim("gold", centre, size * 0.831, 0.037 * size, sides=117, angle=0.87)
    m.rim("bronze", centre, size * 0.883, 0.019 * size, sides=127, angle=0.91 + pi / 2)
    zenith = (Vector((-0.37, -0.73, 0.61))).normalized()
    east = zenith.cross(Vector((0.0, 0.0, 1.0))).normalized()
    north = zenith.cross(east)
    for r, angle in ((0.69, 0.0), (0.731, 0.417), (0.751, -0.17)):
        axis = zenith * cos(angle) + north * sin(angle)
        cross = axis.cross(east)
        curve = []
        for i in range(144):
            a = tau * i / 144
            spoke = sin(a) * cross + cos(a) * east
            v = centre + size * r * spoke
            curve.append(v)
            if i % 2 == 1:
                m.pole("gold", v, v + axis * (0.059 if i % 6 == 1 else 0.027) * size, 0.0097 * size, sides=5)
        m.cable("bronze", curve, 0.0137 * size, sides=7, closed=True)
    m.pole(
        "bronze",
        centre - zenith * (0.83 * size),
        centre + zenith * (1.031 * size),
        0.019 * size,
        0.011 * size,
        sides=9,
    )
    m.cushion("brassThread", centre, (size * 0.179,) * 3, sides=17, loops=9)
    m.cushion("lamp", centre + zenith * 1.037 * size, (0.047 * size,) * 3, sides=13)


def stage():
    # Large joints follow the cut of the stone, away from all four soles.
    floor = Model("Observatory | dais")
    floor.panel("starSlate", (4.09, 1.291, Z - 0.181), (4.163, 6.191, 0.362), spacing=0.17)
    floor.build()
    m = Model("Observatory | radial terrace")
    m.lathe(
        "ridge",
        (2.743, 0.361, Z - 0.437),
        [
            (5.87, -45.0),
            (6.11, -14.0),
            (5.14, -9.11),
            (5.713, -3.1),
            (6.31, -1.711),
            (6.711, -0.61),
            (6.871, 0.21),
        ],
        sides=53,
    )
    m.lathe(
        "rock",
        (2.743, 0.361, Z - 0.207),
        [(6.817, -0.51), (6.91, -0.297), (6.91, 0.071), (6.79, 0.183)],
        sides=121,
    )
    # Inlaid brass outside the inner stone. In plan the outer rings give
    # a stable reference while the suspended map is turning.
    for r in (4.931, 5.13, 5.84, 5.891, 6.317):
        m.hoop("bronze", (2.743, 0.361, Z - 0.019), r, 0.01, sides=217)

    def point(a, r, z):
        return (2.743 + r * cos(a), 0.361 + r * sin(a), Z + z)

    for i in range(168):
        a = tau * i / 168
        big = i % 7 == 0
        m.pole(
            "brassThread",
            point(a, 5.17, -0.019),
            point(a, 5.731 if big else 5.313, -0.019),
            0.021 if big else 0.009,
            sides=7,
        )
        if big:
            m.cushion("bronze", point(a, 6.11, -0.017), (0.073, 0.073, 0.013), sides=11)
    for i in range(41):
        a = tau * (i + 0.13) / 41
        x, d, _ = point(a, 6.49, 0)
        if -2.341 < x < 2.971 or (x > 8.0 and -1.41 < d < 2.61):
            continue
        if i % 4 == 2:
            stone_lamp(m, x, d, Z - 0.077, 0.873)
        else:
            m.pole("shale", (x, d, Z - 0.39), (x, d, Z + 0.487), 0.143, 0.103, sides=7)
            m.cushion("quartz", (x, d, Z + 0.51), (0.141, 0.141, 0.091), sides=7)
    astrolabe(m, 6.11, -3.31, Z - 0.029, 1.41)
    m.build()

    for i, (x, d, key) in enumerate(
        ((6.613, 2.431, "sandFlax"), (7.071, 0.971, "ink"), (6.713, -1.17, "deepBand"), (4.379, 4.671, "indigo"))
    ):
        observer = Vector((x, d, Z - 0.0297))
        attendant(
            f"Observatory | audience {i:02}",
            observer,
            gaze_at(x, d, PLATE),
            Random(i + 291),
            role="porter" if i != 2 else "mender",
            coat=key,
            trim="bronze",
            ranked=True,
            together=False,
        )


def causeway(p, rng):
    m = Model("Observatory | stone approach")
    for a, b in ((-57.0, -24.0), (18.0, 68.0)):
        ramble(m, p, a, b, 1.117)
        edges(p, a + 0.31, b - 0.31, sparse=True)
        cliff_path(m, p, a, b, rng, apron=1.67, depth=57.0)
    # The entire gate and the return walkway are paved to the same
    # surveyed station elevations. The inlay on the apron remains visible.
    track(
        m,
        p,
        -24,
        18,
        rng=rng,
        keys=("starSlate", "stoneSteps", "starSlate"),
        columns=5,
        span=0.791,
        apron=0.53,
        bed="coal",
    )
    for a, b in ((-24.0, -4.0), (6.1, 18.0)):
        cliff_path(m, p, a, b, rng, apron=1.373, depth=51.0)
    for a, b in ((-24.0, -18.31), (-16.81, -6.19), (7.17, 18.0)):
        for s in (-1, 1):
            for i, (u, v) in enumerate(p.bands(a, b, 2.71)):
                x = p.edge(u, s) + s * 0.279
                t = p.edge(v, s) + s * 0.279
                z = p.elevation(u)
                h = p.elevation(v)
                m.pole("coal", (x, u, z - 0.37), (x, u, z + 0.873), 0.107, 0.083, sides=8)
                m.cushion("bronze", (x, u, z + 0.91), (0.147, 0.141, 0.091), sides=13)
                for gap in (0.617, 0.31):
                    m.pole("walnut", (x, u, z + gap), (t, v, h + gap), 0.061 if gap > 0.4 else 0.037, sides=9)
                if not i % 2:
                    m.box("lamp", (x, u, z + 0.73), (0.199, 0.191, 0.133))
            # Finish the rails where the paving meets the next terrace.
            end = p.edge(b, s) + s * 0.279
            z = p.elevation(b)
            m.pole("coal", (end, b, z - 0.37), (end, b, z + 0.873), 0.107, 0.083, sides=8)
            m.cushion("bronze", (end, b, z + 0.91), (0.147, 0.141, 0.091), sides=13)
    d = -17.63
    x = p.centre(d)
    h = p.elevation(d)
    # Keep the full mouth clear even at the slanted upstream approach.
    moon_gate(m, (x, d, h), 4.137, width=12.637, frame="walnut", band="bronze", lit=True)
    for s in (-1, 1):
        m.box("ridge", (x + s * 4.57, d, h - 18.41), (4.39, 3.047, 35.317))
    m.build()


def outlook(p, rng):
    m = Model("Observatory | lantern steps")
    for s in (-1, 1):
        for j in range(35):
            d = -54.71 + j * 3.53
            if -24.93 < d < 19.371:
                continue
            x = p.edge(d, s) + s * 1.317
            z = p.elevation(d)
            if j % 4 == 1:
                stone_lamp(m, x - s * 0.61, d, z - 0.123, 0.771)
            else:
                roots(m, x, d, z, s, rng.uniform(2.13, 5.71), rng)
    for j in range(12):
        d = -24.31 + j * 3.73
        if abs(d + 17.71) < 1.61:
            continue
        s = -1 if -8.0 < d < 8.0 or j % 2 else 1
        x = p.edge(d, s) + 1.237 * s
        boulder(m, "ridge", (x, d, p.elevation(d) - 8.41), (1.1, 1.711, 8.11), rng)
        stone_lamp(m, x, d, p.elevation(d) - 0.493, 1.317)
    m.build()


def spurs():
    rng = Random("Twin spurs")
    hills = watershed(
        rng,
        base=-39.0,
        centre=(0, 3.0),
        radii=(93.0, 167.0, 261.0),
        heights=(103.1, 137.4, 206.7),
        terrain="gorge",
        columns=433,
        rows=43,
        sculpt=fold,
    )
    timberline(hills)
    m = Model("Observatory | moonlit peaks")
    for s in (-1, 1):
        for j in range(12):
            d = -57.0 + j * 11.47 + rng.uniform(-2.13, 3.11)
            x = s * rng.uniform(24.0, 53.0)
            high = rng.uniform(17.31, 46.13)
            if s > 0 and abs(d) < 17.0:
                high *= 0.43
            if j % 4 == 3:
                ledges(m, x, d, high, 7.31, 8.931, rng)
            else:
                wooded_peak(m, (x, d, high), (7.33, 8.13, high + 37.17), 3.117, rng, 13, resolution=29)
    cloud_floor(m, 0.0, 7.71)
    m.build()


def observatory(p, rng):
    causeway(p, rng)
    outlook(p, rng)
    stage()
    spurs()
    light("Observatory | screen fill", (2.831, 1.983, Z + 2.147), 1.31, color=(1.0, 0.787, 0.631), landmark=True)
    light(
        "Observatory | light from the east",
        (6.11, -2.91, Z + 2.47),
        5.131,
        color=(0.34, 0.561, 0.977),
        landmark=True,
    )
    light("Observatory | lamp", (3.193, 4.21, Z + 2.271), 3.14, color=(1.0, 0.591, 0.293), landmark=True)
