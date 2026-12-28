"""Windows and water gardens on the west flank of Yaochi.

The covered gallery and a view over the stream link the entrances. The
reception floor stands beside the path, leaving the central corridor open.
"""

from math import cos, pi, sin, tau
from random import Random

from mathutils import Vector

from cliff_pines import ledges
from craft import column, hall, lantern, roof, stone_lamp
from crossings import lotus
from garden import blades, tree, valley
from geometry import Model, light, track
from lotus_heights import high_pool, medicinal
from mountains import watershed, wooded_peak
from peach_storm import petals
from stonework import boulder

UP = Vector((0, 0, 1))


def peaks(p, rng, level):
    watershed(rng, base=-14.31, heights=(68, 151, 232), radii=(107, 179, 314), columns=409, rows=36)
    m = Model("Yaochi | ridges over the pools")
    valley(m, p, -83, 91, rng, width=71, rise=9.71, apron=21.271)
    # Lower the rough ground below both ponds, including the banks on
    # each side. Keep this operation local to the valley mesh.
    for j, (x, y, z) in enumerate(m.points):
        if -25 < x < -3.1 and -11 < y < 28 or 3.7 < x < 17 and -35 < y < -5:
            m.points[j] = (x, y, min(z, level - 1.821))
    for side in (-1, 1):
        for k in range(9):
            x = side * rng.uniform(31.71, 67.1)
            y = -69 + k * 17.1 + rng.uniform(-3, 3)
            h = rng.uniform(19.71, 57)
            width = rng.uniform(8.117, 17.43)
            if k % 3:
                wooded_peak(
                    m,
                    (x, y, h),
                    (width, width * 0.73, h + 17),
                    rng.uniform(3.417, 7.71),
                    rng,
                    7,
                    resolution=27,
                )
            else:
                ledges(m, x, y, h, width, width * 1.23, rng)
        for j in range(3):
            x = side * (20.71 + 1.43 * cos(j * 3.7))
            y = (-42.11, 13.13, 39.17)[j] + side * 2.71
            z = level + 1.417 + (0.731 + side) * j
            m.box("shale", (x, y, z - 3.41), (11.11, 11.47, 6.71))
            hall(m, (x, y, z), 9.71, 9.711, 4.917, roof_key="celadon", timber="elm", gate=j == 1, lit=True)
    m.build()


def water(m, rng, level):
    z = level - 0.757
    high_pool(m, rng, -15.317, 6.717, z)
    m.panel("pond", (-9.71, 5.717, z - 0.117), (12.317, 25.31, 0.193), spacing=0.47)
    m.panel("pond", (10.71, -20.417, z - 0.131), (11.81, 25.77, 0.179), spacing=0.441)
    for s in (-1, 1):
        for j in range(53):
            y = j * 0.471 + (-32.417 if s == 1 else -6.717)
            edge = 4.931 if s == 1 else -3.671
            x = edge + rng.uniform(-0.291, 0.291)
            boulder(
                m,
                rng.choice(("moss", "shale", "fern")),
                (x, y, z - 0.053),
                (0.817, 0.993, rng.uniform(0.421, 0.901)),
                rng,
                sides=9,
            )
            if j % 3:
                blades(m, (x + 0.617 * s, y, z + 0.214), rng.uniform(0.279, 0.847), rng)
            elif j % 2:
                lotus(m, (x + rng.uniform(1.431, 3.731) * s, y, z - 0.043), rng.uniform(0.71, 1.41), rng)
        for j in range(11):
            y = (-32.417 if s == 1 else -6.717) + j * 2.453
            x = 16.71 if s == 1 else -15.91
            boulder(m, "shale", (x, y, z - 0.117), (2.391, 2.91, 1.67), rng, lean=0.13, sides=11)
        for k, y in enumerate((-33.11, -7.81) if s == 1 else (-7.317, 18.717)):
            m.box("grey", ((10.61 if s == 1 else -9.813), y, z - 0.161), (12.19, 0.613, 1.373))
            for dx in (-3.71, 3.71):
                stone_lamp(m, (10.61 if s == 1 else -9.813) + dx, y, z + 0.521, 0.771, lit=not k)
        for j in range(6):
            y = (-28.17 if s > 0 else -4.37) + 3.917 * j
            x = (6.713 if s == 1 else -5.713) + 0.43 * sin(1.71 * j)
            for k, r in enumerate((0.174, 0.267, 0.377)):
                m.hoop(
                    "poolSpray",
                    (x, y, z - (0.039 if s == 1 else 0.018)),
                    r,
                    0.004 + 0.001 * k,
                    sides=29,
                    oval=0.77,
                )


def border(m, p, rng):
    for s in (-1, 1):
        for j in range(18):
            d = -54 + 6.417 * j
            x = p.edge(d, s) + s * 1.131
            if -34 < d < -6 and s > 0 or -7 < d < 22:
                continue
            z = p.elevation(d)
            stone_lamp(m, x, d, z - 0.033, 0.831, lit=j % 2 == 1)
            for k in range(6):
                v = d + rng.uniform(-1.17, 1.417)
                u = p.edge(v, s) + s * rng.uniform(1.417, 3.411)
                h = p.elevation(v) - 0.23
                boulder(m, "moss", (u, v, h - 0.117), (0.557, 0.814, 0.64), rng, sides=8)
                blades(m, (u, v, h + 0.081), rng.uniform(0.327, 0.841), rng)
                if k % 3 == 1:
                    medicinal(m, (u, v, h + 0.091), 0.731, rng)
            if j % 2 and not (s == 1 and -37 < d < 27):
                u = p.edge(d, s) + s * 6.711
                boulder(m, "shale", (u, d, z - 0.71), (1.817, 1.931, 1.377), rng, sides=11)
                tree(
                    m,
                    (u, d, z - 0.031),
                    rng.uniform(4.347, 7.617),
                    rng,
                    species="peach" if j % 4 == 3 else "willow",
                    full=True,
                )
    for side, x in ((-1, -3.01), (1, 8.637)):
        for j in range(6):
            y = 1.031 + j * 4.117
            h = p.elevation(y)
            if side == -1:
                m.box("shale", (x, y, h - 0.64), (1.61, 4.17, 1.279))
            column(m, x, y, h, 4.711, 0.177, timber="elm")
            if j < 5:
                head = Vector((x - 0.433 * side, y + 2.059, h + 4.391))
                m.box("cedar", head + Vector((0.431 * side, 0, 0)), (0.231, 4.393, 0.323))
                m.box("elm", head, (0.127, 4.26, 0.147))
                m.pole("bronze", head, head - UP * 0.767, 0.013)
                lantern(m, head - UP * 0.943, 0.883, "lamp", illuminated=True, fringe="teal", oval=1.317)
                if side < 0:
                    for u in (0.231, 0.337, 0.773):
                        m.box("elm", (x, y + 2.059, h + u), (0.139, 4.13, 0.109))
                    for i in range(13):
                        m.box("cedar", (x, y + 0.271 + i * 0.301, h + 0.547), (0.069, 0.041, 0.441))
    for j in range(11):
        y = 1.031 + j * 2.059
        m.box("elm", (2.81, y, p.elevation(y) + 4.677), (12.49, 0.217, 0.247))
        m.box("bronze", (2.81, y, p.elevation(y) + 4.546), (0.137, 0.237, 0.067))
    m.box("cedar", (2.81, 11.317, p.elevation(11.317) + 4.837), (12.64, 21.714, 0.111))
    roof(m, (2.81, 11.317, p.elevation(11.317) + 4.977), 15.311, 24.171, 3.371, colour="celadon")


def moonlight(m, x, y, z, radius, phase):
    """A pierced bronze roundel with two overlapping ranks of lotus petals."""
    centre = Vector((x, y, z))
    for r in (1, 0.931, 0.23, 0.171):
        m.rim(
            "gold" if r < 1 else "bronze",
            centre,
            r * radius,
            0.026 if r == 1 else 0.014,
            angle=pi / 2,
            sides=61,
        )
    for j in range(17):
        a = j * tau / 17 + phase
        axis = Vector((0, cos(a), sin(a)))
        cross = Vector((0, -sin(a), cos(a)))
        for s in (-1, 1):
            path = []
            for k in range(12):
                t = k / 11
                path.append(centre + radius * ((0.21 + 0.721 * t) * axis + s * 0.093 * sin(pi * t) * cross))
            m.cable("ormolu" if j % 2 else "bronze", path, 0.011, end_radius=0.006, sides=6)
    m.cushion("jade", centre, (0.113, 0.193, 0.193), sides=17, loops=11)


def chamber(m, level):
    # The runner's top is exactly the datum used by both actors.
    m.panel("grey", (5.821, 11.337, level - 0.361), (8.04, 23.821, 0.709), spacing=0.491)
    m.panel("plumBorder", (4.83, 13.19, level + 0.013), (4.071, 9.631, 0.044), spacing=0.221)
    m.panel("teal", (4.83, 13.19, level + 0.034), (3.71, 9.221, 0.006), spacing=0.177)
    for s in (-1, 1):
        m.box("bronze", (4.83 + s * 1.917, 13.19, level + 0.035), (0.037, 9.391, 0.003))
        for j in range(31):
            m.hoop("gold", (4.83 + s * 1.937, 8.747 + j * 0.293, level + 0.038), 0.047, 0.004, sides=11)
    for k in range(5):
        y = 3.091 + 4.117 * k
        m.panel("celadon", (8.781, y, level + 2.23), (0.137, 4.103, 4.317), spacing=0.341)
        m.box("plumBorder", (8.691, y, level + 2.537), (0.071, 3.77, 3.217))
        m.box("jade", (8.627, y, level + 2.51), (0.051, 3.59, 3.094))
        moonlight(m, 8.583, y, level + 2.473, 1.371, k * 1.2)
        for j in range(19):
            m.box("elm", (8.583, y - 1.843 + j * 0.203, level + 0.61), (0.247, 0.051, 0.713))
        for s in (-1, 1):
            m.box("gold", (8.601, y + s * 1.771, level + 2.491), (0.031, 0.033, 3.111))
            m.box("gold", (8.601, y, level + 2.491 + s * 1.537), (0.031, 3.59, 0.033))
    for y in (5.147, 18.811):
        for s in (-1, 1):
            q = Vector((5.31 + 2.23 * s, y, level))
            m.lathe(
                "celadon",
                q,
                [
                    (0.361, -0.01),
                    (0.337, 0.177),
                    (0.197, 0.267),
                    (0.121, 0.883),
                    (0.327, 1.137),
                    (0.237, 1.247),
                ],
                sides=23,
            )
            for u in (0.193, 0.823, 1.17):
                m.hoop("bronze", q + UP * u, 0.337 if u != 0.823 else 0.141, 0.017, sides=23)
            m.cushion("lamp", q + UP * 1.247, (0.107, 0.093, 0.237))
            light(f"Audience | hanging brazier {s} {y}", q + UP * 1.41, 2.671)
    light(
        "Audience | open side", (3.01, 11.371, level + 3.117), 6.27, landmark=True, color=(0.837, 0.971, 1.17)
    )
    light(
        "Audience | carved screen",
        (5.79, 13.377, level + 3.171),
        5.71,
        landmark=True,
        color=(1.21, 0.891, 0.61),
    )


def gardens(p, rng, level):
    peaks(p, Random("Yaochi west | valley"), level)
    m = Model("Yaochi | lotus pool and open arcade")
    track(
        m,
        p,
        p.d[0],
        p.d[-1],
        keys=("grey", "shingle", "pale", "quartz"),
        columns=4,
        span=0.877,
        apron=1.489,
        rng=rng,
        bed="shale",
    )
    water(m, rng, level)
    border(m, p, rng)
    chamber(m, level)
    petals(m, ((-6.1, -3.431), (-6.7, 21.717), (level + 0.317, level + 6.31)), 271, rng)
    m.build()
