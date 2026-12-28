"""The seal is already drawn when the visitor arrives. The rim climbs,
the petals turn through one another in projection, then stop in register.
"""

from math import cos, pi, sin, tau

from mathutils import Vector

from cloud_players import CHEN, END, UP
from felines import rigid
from garment import smooth
from geometry import Model, light
from movement import FPS, joint
from stonework import ring_seal

PIVOT = CHEN + UP * 0.073
PETALS = 12


def at(theta, r, h=0):
    return PIVOT + Vector((r * cos(theta), r * sin(theta), h))


def iris(m, i):
    a = tau * i / PETALS
    # Two curved edges, an inner contour, and a single vein.
    for j in (0, 1):
        for s in (-1, 1):
            path = []
            for n in range(19):
                t = n / 18
                angle = a + s * (0.247 - 0.079 * j) * sin(pi * t) ** 0.82
                radius = 1.117 + 0.223 * j + (2.137 - 0.44 * j) * t
                path.append(at(angle, radius, 0.017 * sin(t * pi)))
            m.cable("soul" if j else "silverline", path, 0.0137 if j else 0.023, end_radius=0.0087, sides=6)
    m.cable("gilt", [at(a, 1.13), at(a, 2.17, 0.063), at(a, 2.933, 0.041)], 0.017, end_radius=0.007, sides=5)
    for s in (-1, 1):
        m.cable(
            "soul",
            [at(a, 1.821, 0.043), at(a + s * 0.151, 2.311, 0.067), at(a + s * 0.117, 2.471, 0.067)],
            0.011,
            sides=4,
        )
    m.cushion("gilt", at(a, 3.337), (0.077, 0.077, 0.107))


def traces(m, i):
    a = tau * i / PETALS
    ring_seal(m, at(a, 3.91), 0.393, count=7, key="gilt", offset=a)
    for j in (-1, 1):
        curve = []
        for n in range(24):
            u = n / 23
            curve.append(
                at(
                    a + j * (0.111 + 0.147 * u),
                    3.907 + 0.291 * sin(3 * pi * u) * sin(pi * u),
                    0.103 * sin(2 * pi * u),
                )
            )
        m.cable("silverline", curve, 0.023, end_radius=0.009)
    # Split the rays into strokes rather than opaque columns so that
    # Chen remains visible against the rim at the bottom of the dolly.
    for j in range(7):
        t = a + j * 0.041
        reach = 0.371 + 0.213 * cos(1.13 * j + 0.71 * i)
        m.pole(
            "gilt" if j % 3 == 0 else "soul", at(t, 4.41, 0.017), at(t, 4.437, reach), 0.023, 0.0031, sides=6
        )


def mark():
    for k in range(3):
        m = Model(f"Seal | layer {k}")
        if k == 0:
            ring_seal(m, PIVOT, 0.923, key="gilt", count=17)
        elif k == 1:
            for j in range(PETALS):
                iris(m, j)
            m.hoop("gilt", PIVOT, 3.371, 0.013, sides=157)
        else:
            for j in range(PETALS):
                traces(m, j)
            for r in (3.461, 4.387, 4.431):
                m.hoop("soul" if r < 4.4 else "gold", PIVOT, r, 0.019 if r < 4.4 else 0.013, sides=163)
        keys = []
        for i in range(1 + END * FPS):
            t = i / FPS
            close = smooth(2.31 + k * 0.71, 11.31 + k * 0.37, t)
            a = (-1 if k == 1 else 1) * (1 - close) * (0.97 + 0.52 * k)
            h = (0.0, 0.061, 0.117)[k] + (0.0, 0.111, 0.617)[k] * smooth(4.317, 8.317, t)
            h += (0, 0.052, 0.223)[k] * sin(pi * close)
            keys.append((t, (0, 0, h), (0, 0, a)))
        bone = joint(f"Seal | register {k}", PIVOT, keys)
        rigid(m, (0, 0, 0), 0, 1, bone)
    for k in range(6):
        light(
            f"Seal | reflected {k}",
            at(k * tau / 6, 2.7, 1.37),
            3.911,
            color=(0.131, 0.71, 1.773),
            landmark=(k == 3),
        )
    light("Seal | centre", at(-1.73, 1.1, 2.11), 3.73, color=(1.417, 0.877, 0.437), landmark=True)
