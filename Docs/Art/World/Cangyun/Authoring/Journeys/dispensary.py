"""Separate dispensary and sick-room floors. The path remains stone.
A beam scale and bundles of leaves frame the shelves from below.
"""

from math import cos, sin, tau
from random import Random

from geometry import Model
from medicine_chests import Z
from yaochi_brazier import bench, jars


def floor(m):
    left, right = -10.6655, 10.6655
    a, b = 2.763, 9.173

    def stone(l, r, lo, hi):
        m.panel("grey", ((l + r) * 0.5, (lo + hi) * 0.5, Z - 0.173), (r - l, hi - lo, 0.346), spacing=0.37)

    stone(left, a, -24, 48)
    stone(b, right, -24, 48)
    d = -24
    for y in (6.113, 31.713):
        lo, hi = y - 7.31, y + 7.31
        stone(a, b, d, lo)
        d = hi
        m.panel("ebony", ((a + b) * 0.5, y, Z - 0.177), (b - a, hi - lo, 0.337), spacing=0.231)
        for i in range(37):
            width = (hi - lo) / 37
            v = lo + width * (i + 0.5)
            for l, r, key in (
                (a, a + 0.21, "ebony"),
                (a + 0.21, b - 0.21, "walnut"),
                (b - 0.21, b, "ebony"),
            ):
                m.panel(key, ((l + r) / 2, v, Z - 0.029), (r - l, width - 0.003, 0.058), spacing=0.079)
            for x in (a + 0.297, b - 0.297):
                m.cushion("bronze", (x, v, Z - 0.0013), (0.013, 0.013, 0.0027), loops=4, sides=8)
    stone(a, b, d, 48)


def scales(m, x, y, z):
    m.lathe(
        "bronze",
        (x, y, z),
        [(0.019, 0), (0.193, 0.007), (0.197, 0.027), (0.041, 0.063), (0.017, 0.107), (0.013, 0.703)],
        sides=23,
    )
    m.pole("old", (x, y - 0.53, z + 0.643), (x, y + 0.53, z + 0.643), 0.017, sides=13)
    m.cushion("gold", (x, y, z + 0.643), (0.047, 0.047, 0.043), loops=9, sides=17)
    for sign in (-1, 1):
        v = y + 0.477 * sign
        m.lathe(
            "brassThread",
            (x, v, z + 0.153),
            [
                (0.013, 0),
                (0.103, 0.015),
                (0.16, 0.047),
                (0.166, 0.063),
                (0.147, 0.061),
                (0.079, 0.023),
                (0.007, 0.011),
            ],
            sides=33,
        )
        for j in range(3):
            a = tau * j / 3
            m.cable(
                "bronze",
                [(x + 0.151 * cos(a), v + 0.151 * sin(a), z + 0.213), (x, v, z + 0.641)],
                0.0031,
                sides=5,
            )
        for j in range(3):
            m.cushion(
                "coal" if sign > 0 else "plumStem",
                (x + 0.041 * (j - 1), v, z + 0.193),
                (0.029, 0.027, 0.021),
                loops=6,
                sides=11,
            )


def hanging(m, x, y, z, rng):
    m.cable("sienna", [(x, y, z), (x, y, z - 0.377)], 0.006, sides=5)
    for j in range(17):
        a = 2.399 * j
        d = rng.uniform(0.037, 0.093)
        r = rng.uniform(0.57, 0.84)
        bottom = (x + d * cos(a), y + d * sin(a), z - r)
        m.cable(
            "plumStem",
            [(x, y, z - 0.373), (x + 0.61 * d * cos(a), y + 0.61 * d * sin(a), z - 0.517), bottom],
            0.0041,
            sides=5,
        )
        m.cushion("sienna" if j % 5 == 0 else "jade", bottom, (0.031, 0.019, 0.079), loops=7, sides=11, yaw=a)
    for k in range(5):
        m.hoop("brassThread", (x, y, z - 0.429 - 0.009 * k), 0.043, 0.0047, sides=13)


def workbenches():
    rng = Random("Dispensary | dried specimens")
    m = Model("Pharmacy | scales and dried bundles")
    for centre in (6.113, 31.713):
        bench(m, 7.913, centre, Z, 0.919, 6.39, 0.903, rng)
        scales(m, 7.971, centre + 0.33, Z + 0.903)
        for i in range(12):
            x = 7.717 + 0.37 * (i % 2)
            v = centre + (-1 if i < 6 else 1) * (1.231 + 0.321 * (i % 6))
            jars(m, x, v, Z + 0.903, rng.uniform(0.091, 0.141), i % 3 != 0)
        for s in (-1, 1):
            for j in range(9):
                x = 3.213 + j * 0.531
                y = centre + s * 3.531
                hanging(m, x, y, Z + 3.951, rng)
        for j in range(4):
            d = centre + (j - 1.5) * 3.531
            for s in (-1, 1):
                m.pole(
                    "brassThread",
                    (3.041, d + s * 1.47, Z + 3.71),
                    (3.041, d + s * 0.83, Z + 3.21),
                    0.013,
                    sides=6,
                )
            # Folded reed shades above the open, player-facing wall.
            for k in range(31):
                h = 3.873 - 0.023 * k
                v = 3.041 + 0.04 * sin(0.417 * k)
                m.pole("elm", (v, d - 1.731, Z + h), (v, d + 1.731, Z + h), 0.0117, sides=6)
            for k in range(6):
                v = d + (k - 2.5) * 0.611
                m.cable("ebony", [(3.02, v, Z + 3.925), (3.02, v, Z + 3.173)], 0.0081, sides=6)
    m.build()
