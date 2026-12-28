"""A gilt planisphere in three parts. The supports follow an unbroken
sole plate. The sky turns within it, below a raised openwork meridian.
"""

from math import cos, pi, sin, tau
from random import Random

from geometry import Model
from mathutils import Vector
from movement import bind, joint
from star_marks import CLOCK, PLATE, RADIUS, ZERO, centre, moon_phase

SOLE = "Orrery | flat base"
SKY = "Orrery | moving stars"
ARCH = "Orrery | meridian"


def polar(r, a, z):
    return Vector((r * cos(a), r * sin(a), z))


def brass():
    m = Model(SOLE)
    m.lathe(
        "bronze",
        ZERO,
        [
            (0.247, 0.0),
            (0.256, 0.0027),
            (0.267, 0.007),
            (0.274, 0.013),
            (0.282, 0.027),
            (0.281, 0.038),
            (0.253, 0.041),
        ],
        sides=141,
    )
    # Thin, turned rim with a braided fillet. Flat centre bearings are
    # hidden under the darker enamel of the moving star field.
    m.lathe(
        "ormolu",
        ZERO,
        [
            (0.276, 0.018),
            (0.283, 0.021),
            (RADIUS, 0.027),
            (0.285, 0.043),
            (0.281, 0.047),
            (0.277, 0.048),
            (0.271, 0.047),
            (0.269, 0.042),
            (0.197, 0.044),
            (0.191, 0.051),
            (0.185, 0.05),
            (0.183, 0.039),
            (0.24, 0.033),
        ],
        sides=157,
        closed=True,
    )
    for z, r, k, tube in (
        (0.019, 0.281, "brassThread", 0.0017),
        (0.033, 0.285, "gold", 0.0017),
        (0.049, 0.277, "gold", 0.0013),
        (0.047, 0.268, "ink", 0.0011),
        (0.042, 0.218, "bronze", 0.0019),
        (0.046, 0.197, "gold", 0.0013),
        (0.051, 0.19, "brassThread", 0.0017),
    ):
        m.hoop(k, (0.0, 0.0, z), r, tube, sides=173)
    for j in range(168):
        a = tau * j / 168
        heavy = j % 6 == 0
        m.pole(
            "ink",
            polar(0.257 - 0.011 * heavy, a, 0.044),
            polar(0.267, a, 0.044),
            0.00131 if heavy else 0.00067,
            sides=6,
        )
    for i in range(28):
        angle = i * tau / 28
        rim = []
        for j in range(37):
            t = tau * j / 37
            r = 0.228 + 0.0157 * cos(t)
            rim.append(polar(r, angle + 0.061 * sin(t) * (0.79 + 0.27 * cos(t)), 0.0447))
        m.cable("bronze", rim, 0.0017, sides=7, closed=True)
        m.cushion("ink", polar(0.228, angle, 0.0447), (0.0113, 0.0087, 0.0031), sides=13, yaw=angle)
        m.cushion(
            "jade" if i % 4 else "aether",
            polar(0.228, angle, 0.0461),
            (0.0073, 0.0057, 0.0037),
            sides=11,
            yaw=angle,
        )
    for s in (-1, 1):
        twist = [polar(0.285, i * tau / 637, 0.0381 + 0.0031 * s * sin(i * 28 * tau / 637)) for i in range(637)]
        m.cable("brassThread", twist, 0.00121, sides=5, closed=True)
    return m


def moon(m, at, r):
    # Bevel both arcs of a crescent rather than masking a white disc.
    old = []
    for i in range(41):
        u = (i + 0.17) / 40.34
        v = u * pi
        width = sin(v)
        x = 0.81 * cos(v)
        row = []
        for y, z in (
            (-0.47, 0.0),
            (-0.41, 0.21),
            (0.16, 0.34),
            (0.61, 0.17),
            (0.71, 0.0),
            (0.53, -0.13),
            (-0.31, -0.17),
        ):
            row.append(m.point(at + Vector((x, y * width, z * width)) * r))
        if old:
            m.join("moonstone", old, row)
        else:
            m.face("moonstone", *row[::-1])
        old = row
    m.face("moonstone", *old)


def heavens():
    m = Model(SKY)
    m.lathe("midnight", ZERO, [(0.181, 0.0416), (0.181, 0.047), (0.178, 0.048)], sides=127)
    for i in range(5):
        m.hoop("brassThread", (0, 0, 0.048), 0.041 + i * 0.031, 0.00061, sides=113)
    for i in range(18):
        a = i * tau / 18
        m.pole("bronze", polar(0.021, a, 0.0483), polar(0.177, a, 0.0483), 0.00037, sides=5)
    rng = Random("Meridian | disc")
    for j in range(17):
        a = tau * (j + 0.17) / 17
        r = rng.uniform(0.071, 0.117)
        route = []
        for k in range(rng.randint(3, 6)):
            at = polar(r + rng.uniform(-0.017, 0.019), a + 0.071 * k, 0.0503)
            route.append(at)
            h = rng.uniform(0.0013, 0.00307)
            m.cushion("moonstone", at, (h, h, h), sides=7, loops=4)
        m.cable("gold", route, 0.00053, sides=5)
    for i in range(171):
        t = i / 170
        u = 0.33 * cos(t * 6.39) + 0.29
        at = polar(0.167 * t**0.539, t * 11.41 + 0.31 * sin(i) + rng.uniform(-0.117, 0.157), 0.049)
        h = rng.uniform(0.00063, 0.00183)
        m.cushion("moonstone" if u > 0.11 else "aether", at, (h,) * 3, sides=6, loops=4)
    moon(m, Vector((0.0931, -0.092, 0.059)), 0.047)
    return m


def meridian():
    m = Model(ARCH)
    m.lathe(
        "gold", ZERO, [(0.021, 0.048), (0.023, 0.054), (0.017, 0.057), (0.011, 0.069), (0.014, 0.083)], sides=31
    )
    m.cushion("moonstone", (0.0, 0.0, 0.083), (0.0161, 0.0161, 0.0167), sides=25, loops=11)
    for i in range(4):
        a = i * tau / 4 + 0.27
        m.cushion("gold", polar(0.187, a, 0.053), (0.0087, 0.0091, 0.019), sides=12)
        for r in (0.188, 0.193):
            path = [
                polar(r * cos(t * pi / 2), a, 0.061 + 0.061 * sin(t * pi / 2)) for t in (k / 43 for k in range(44))
            ]
            m.cable("ormolu", path, 0.00183, sides=7)
        for j in range(12):
            t = j * pi / 24
            m.pole(
                "gold",
                polar(0.187 * cos(t), a, 0.061 + 0.061 * sin(t)),
                polar(0.19 * cos(t), a, 0.068 + 0.061 * sin(t)),
                0.00131,
                sides=5,
            )
    m.lathe("gold", (0, 0, 0.111), [(0.007, 0), (0.005, 0.013), (0.001, 0.023)], sides=13)
    return m


def inlay():
    root = joint("Orrery | lift", PLATE, [(t, centre(t) - PLATE, ZERO) for t in CLOCK])
    wheel = joint("Orrery | rotation", PLATE, [(t, ZERO, moon_phase(t).to_euler()) for t in CLOCK], parent=root)
    for obj, parent in ((brass(), root), (heavens(), wheel), (meridian(), root)):
        piece = obj.build()
        piece.location = PLATE
        bind(piece, parent)
