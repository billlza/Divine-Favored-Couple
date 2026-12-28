"""A cracked bronze ward. The same cut bounds both neighbouring
fragments. The raised rings, lacquer and glyphs stay attached after impact.
"""

from math import cos, pi, sin, tau

from mathutils import Vector

from disc_witness import END, TABLE
from geometry import Model
from movement import FPS, bind, joint
from office_cast import UP

COUNT = 11
RIM = 0.331
BORE = 0.023
THICK = 0.034
STEP = tau / COUNT
SHOCK = 10.875
RADII = (BORE, 0.041, 0.057, 0.078, 0.093, 0.138, 0.162, 0.193, 0.227, 0.247, 0.283, 0.31, 0.321, RIM)


def edge(i, j):
    a = STEP * (i % COUNT)
    offset = 0.062 * sin(4 * a + 0.53) + 0.011 * sin(31.71 * a + 3.118 * j) + 0.023 * cos(5.117 * j + 2.17 * a)
    # Wrap the fracture pattern but keep the last sector unwrapped.
    return STEP * i + offset


def at(radius, angle, height):
    return TABLE + Vector((radius * cos(angle), radius * sin(angle), height))


def wedge(m, index):
    """Explicit top, bottom, outer edges and the exposed sides of the crack."""
    previous = None
    n = 14
    for j, r in enumerate(RADII):
        start = edge(index, j) + 0.000137 / r
        stop = edge(index + 1, j) - 0.000137 / r
        if not 0.35 < stop - start < 0.81:
            raise ValueError("An angular sector folded over")
        h = THICK - (0.004 if j in (0, len(RADII) - 1) else 0)
        rings = []
        for height in (0.00021, h):
            rings.append([m.point(at(r, start + (stop - start) * k / n, height)) for k in range(n + 1)])
        if previous:
            key = "jadePatina" if j in (6, 10) else "blackSteel" if j in (3, 9, 12) else "bronze"
            m.band(key, rings[1], previous[1])
            m.band("bronze", previous[0], rings[0])
            for k in (0, n):
                wall = [previous[0][k], rings[0][k], rings[1][k], previous[1][k]]
                m.face("coal", *(wall if k == 0 else wall[::-1]))
        if j == 0:
            m.band("gold", rings[1], rings[0])
        if j == len(RADII) - 1:
            m.band("verdigris", rings[0], rings[1])
        previous = rings
    for j, key in (
        (1, "ormolu"),
        (4, "gold"),
        (6, "verdigris"),
        (8, "ormolu"),
        (9, "bronze"),
        (11, "ormolu"),
        (12, "gold"),
    ):
        margin = 0.00691 / RADII[j]
        start = edge(index, j) + margin
        end = edge(index + 1, j) - margin
        m.cable(
            key,
            [at(RADII[j], start + (end - start) * k / 19, THICK + 0.0011) for k in range(20)],
            0.0029,
            sides=7,
        )
    mid = (index + 0.5) * STEP
    radial = Vector((cos(mid), sin(mid), 0))
    tangent = UP.cross(radial)
    for j in range(5):
        a = mid + (j - 2) * 0.067
        m.cushion(
            "jade" if (j + index) % 2 else "ormolu",
            at(0.263, a, THICK + 0.001),
            (0.008, 0.0063, 0.0061),
            sides=11,
            loops=7,
            yaw=a,
        )
        if j % 2 == 0:
            m.hoop("gold", at(0.263, a, THICK + 0.001), 0.0089, 0.0013, sides=19)
    # Rows of inset strokes wrap the inlaid hub and split at the joins.
    for k in range(15):
        a = mid + (k - 7) * 0.0227
        length = 0.016 if k % 5 else 0.031
        m.pole("ormolu", at(0.313 - length, a, THICK), at(0.313, a, THICK), 0.0014, sides=5)
    p = at(0.199, mid, THICK + 0.001)
    for s in (-1, 1):
        turns = []
        for j in range(31):
            u = j / 30
            r = 0.003 + 0.023 * u
            a = u * 1.73 * pi
            turns.append(p + radial * (r * cos(a)) + s * tangent * (0.021 + r * sin(a)))
        m.cable("ormolu", turns, 0.0023, end_radius=0.0014, sides=7)
        m.cable(
            "bronze",
            [at(0.081, mid, THICK), at(0.121, mid + s * 0.13, THICK + 0.021), at(0.153, mid, THICK)],
            0.007,
            end_radius=0.003,
            sides=7,
        )
    gem = at(0.123, mid, THICK + 0.011)
    m.cushion("porcelain", gem, (0.017, 0.011, 0.019), sides=15, loops=9, yaw=mid)
    m.hoop("bronze", gem, 0.018, 0.0031, sides=24, oval=0.951)


def jump(t, duration):
    """Two unconstrained flights with a short, inelastic second bounce."""
    if 0 < t < duration:
        return 0.5 * 9.81 * t * (duration - t)
    t -= duration
    return 0.5 * 9.81 * t * (duration * 0.27 - t) if 0 < t < duration * 0.27 else 0.0


def scatter(index):
    mid = (index + 0.5) * STEP
    centre = at(0.172, mid, 0)
    reach = 0.127 + 0.083 * cos(mid * 5) ** 2
    span = 0.187 + 0.173 * sin(4 * mid + 0.7) ** 2
    amount = 0.087 * sin(mid * 3)
    keys = []
    for j in range(1 + round(FPS * END)):
        t = j / FPS
        d = max(0, t - SHOCK)
        u = min(d / 0.671, 1.0)
        slide = 1 - (1 - u) ** 3
        lift = jump(d, span)
        slope = lift * 1.17 * sin(14 * d)
        drift = reach * slide
        keys.append(
            (
                t,
                (drift * cos(mid), drift * sin(mid), lift),
                (slope * cos(mid), slope * sin(mid), amount * slide),
            )
        )
    return joint(f"Ward | shard {index:02}", centre, keys)


def shatter():
    for index in range(COUNT):
        m = Model(f"Ward | carving {index:02}")
        wedge(m, index)
        bind(m.build(), scatter(index))
