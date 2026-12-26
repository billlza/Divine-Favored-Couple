"""Village trades and a place to rest above the fields."""

import math
import random
from itertools import pairwise

from harvest_mesh import Mesh


def sack():
    m = Mesh()
    m.lathe(
        "sack",
        (0, 0, 0),
        [
            (0.203, -0.02),
            (0.268, 0.044),
            (0.273, 0.205),
            (0.251, 0.369),
            (0.198, 0.479),
            (0.082, 0.55),
            (0.058, 0.596),
            (0.121, 0.687),
            (0.052, 0.668),
        ],
        sides=17,
        oval=0.86,
        irregular=0.091,
    )
    for i in range(3):
        m.hoop("cord", (0, 0, 0.563 + 0.012 * i), 0.083 - i * 0.006, 0.009, oval=0.86)
    m.pole("cord", (-0.05, -0.053, 0.58), (-0.165, -0.135, 0.408), 0.006)
    m.pole("cord", (-0.05, -0.052, 0.58), (-0.128, -0.168, 0.369), 0.005)
    return m.finish("Tied grain sack")


def sieve():
    """Split bamboo winnowing tray. The grains lie in the recessed centre."""
    m = Mesh()
    rng = random.Random(783)
    for i in range(14):
        x = (i - 6.5) * 0.049
        span = 2 * math.sqrt(0.355**2 - x * x)
        m.box(("bamboo", "cane")[i % 2], (x, 0, 0.055), (0.048, span, 0.023))
    m.lathe("cane", (0, 0, 0), [(0.327, 0.013), (0.346, 0.012), (0.391, 0.141), (0.376, 0.143)], closed=True, sides=22)
    for z, r in ((0.024, 0.35), (0.119, 0.385), (0.145, 0.389)):
        m.hoop("cord", (0, 0, z), r, 0.009, sides=22)
    m.lathe("straw", (0, 0, 0), [(0.321, 0.065), (0.312, 0.09), (0.168, 0.114), (0.045, 0.122)], sides=19)
    for _ in range(54):
        a = rng.random() * math.tau
        r = math.sqrt(rng.random()) * 0.3
        x, y, z = r * math.cos(a), r * math.sin(a), 0.126 - 0.365 * r * r
        m.pole(rng.choice(["chaff", "seed", "straw"]), (x - 0.009, y, z), (x + 0.008, y + 0.005, z), 0.009, 0.004, 4)
    return m.finish("Winnowing tray")


def frame():
    """A low rack with mortised legs, rails and two diagonal braces."""
    m = Mesh()
    for sign in (-1, 1):
        for y in (-0.32, 0.32):
            m.box("beam", (0.752 * sign, y, 0.293), (0.085, 0.09, 0.876))
            m.box("iron", (0.752 * sign, y, 0.568), (0.092, 0.098, 0.034))
        m.box("timber", (0.752 * sign, 0, 0.406), (0.075, 0.824, 0.059))
        m.box("beam", (0, 0.31 * sign, 0.68), (1.87, 0.071, 0.098))
        m.pole("timber", (0.75 * sign, -0.32, 0.21), (0.305 * sign, -0.32, 0.672), 0.036, sides=5)
    for i in range(9):
        m.box("timber", ((i - 4) * 0.206, 0, 0.76), (0.196, 0.918, 0.063))
    return m.finish("Sorting trestle")


def timber_stack():
    rng = random.Random(612)
    m = Mesh()
    for x in (-0.66, 0.66):
        m.box("beam", (x, 0, 0.033), (0.091, 0.63, 0.217))
    for level in range(5):
        count = 9 - level
        for i in range(count):
            x = 0.164 * (i - (count - 1) * 0.5)
            z = 0.214 + level * 0.14
            run = rng.uniform(0.434, 0.61)
            y = -0.21 - rng.random() * 0.09
            m.pole("beam", (x, y, z), (x + 0.023, y + run, z), 0.079, 0.071)
            m.pole("cane", (x, y - 0.007, z), (x, y + 0.012, z), 0.064, 0.068)
            if i % 3:
                m.pole("bamboo", (x + 0.009, y - 0.01, z), (x + 0.009, y, z), 0.032)
    return m.finish("Cut winter logs")


def sheaf():
    rng = random.Random(5161)
    m = Mesh()
    m.lathe(
        "straw",
        (0, 0, 0),
        [(0.273, -0.08), (0.224, 0.18), (0.091, 0.595), (0.139, 0.85), (0.253, 1.06), (0.109, 1.12)],
        irregular=0.13,
    )
    for i in range(27):
        angle = i * math.tau / 27
        a, b = math.sin(angle), math.cos(angle)
        end = rng.uniform(0.237, 0.34)
        neck = (0.112 * a, 0.112 * b, 0.59)
        m.pole("bamboo", (0.29 * a, 0.29 * b, -0.064), neck, 0.014, 0.009, 4)
        m.pole("straw" if i % 3 else "chaff", neck, (end * a, end * b, rng.uniform(0.934, 1.31)), 0.018, 0.008, 5)
    for i in range(5):
        m.hoop("cane", (0, 0, 0.542 + 0.018 * i), 0.14, 0.012)
    return m.finish("Bound sheaf")


def bunting(m, x, y, z, width, length, key):
    """A patched hanging linen with fixed upper hem and a free, uneven edge."""
    last = None
    for j in range(9):
        t = j / 8
        row = []
        for i in range(13):
            q = i / 12
            pleat = math.sin(q * 16 + 0.7 * t)
            row.append(
                m.point(
                    (
                        x + width * (q - 0.5) + 0.051 * t * t,
                        y + 0.044 * pleat * (0.3 + t) - 0.087 * math.sin(2.6 * t),
                        z - length * t + 0.03 * t * math.sin(q * 9.7) + 0.024 * t * t * pleat,
                    ),
                    1.0 - t * t,
                )
            )
        if last:
            for i in range(12):
                patch = j in (4, 5) and 2 <= i <= 4
                mat = "linen" if (patch or j == 7 or i in (0, 11)) else key
                m.face(mat, last[i], row[i], row[i + 1], last[i + 1])
        last = row


def drying_rack():
    m = Mesh()
    for sign in (-1, 1):
        m.pole("beam", (1.41 * sign, 0, -0.19), (1.38 * sign, 0, 2.16), 0.05, 0.038)
        m.pole("timber", (1.41 * sign, 0.366, -0.125), (1.39 * sign, 0, 0.576), 0.033)
        for i in range(5):
            m.hoop("cane", (1.38 * sign, 0, 1.92 + i * 0.023), 0.072, 0.012)
    m.pole("bamboo", (-1.62, 0, 1.952), (1.62, 0, 1.952), 0.039)
    for x, w, length, key in [(-0.84, 0.78, 1.11, "flag"), (0.08, 0.77, 1.36, "linen"), (0.88, 0.48, 0.921, "rust")]:
        bunting(m, x, -0.026, 1.96, w, length, key)
        for offset in (-w * 0.38, w * 0.38):
            m.box("cane", (x + offset, -0.037, 1.957), (0.032, 0.06, 0.14))
    return m.finish("Patches on the line")


def canopy():
    m = Mesh()
    for sign in (-1, 1):
        x = 1.16 * sign
        m.pole("beam", (x, 0, -0.19), (x, 0, 2.235), 0.054, 0.04)
        m.pole("timber", (x, 0, 2.097), (x, 1.197, 2.473), 0.041)
        m.pole("timber", (x, 0, 1.53), (x, 0.496, 2.23), 0.032)
        m.pole("cord", (x, -0.013, 2.154), (x, 0, 2.022), 0.061)
    m.pole("beam", (-1.33, 0, 2.069), (1.33, 0, 2.069), 0.047)
    last = None
    for j in range(7):
        t = j / 6
        row = []
        for i in range(25):
            u = i / 24
            z = 2.127 + 0.376 * t - 0.111 * math.sin(t * math.pi) + 0.023 * math.sin(u * 23) * math.sin(t * math.pi)
            row.append(m.point(((u - 0.5) * 2.535, t * 1.13 - 0.058, z)))
        if last:
            for i in range(24):
                m.face("indigo" if i % 6 else "hemp", last[i], last[i + 1], row[i + 1], row[i])
        last = row
    for side in (-1, 1):
        bunting(m, 0.616 * side, -0.061, 2.132, 1.213, 0.284, "flag")
    return m.finish("Shaded grain scales")


def lantern():
    m = Mesh()
    m.pole("iron", (0, 0, 0), (0, 0, -0.127), 0.011)
    shape = [(0.083, -0.537), (0.157, -0.488), (0.178, -0.415), (0.178, -0.227), (0.146, -0.162), (0.082, -0.135)]
    m.lathe("rust", (0, 0, 0), shape, sides=12)
    for i in range(8):
        a = math.tau * i / 8
        path = [(math.cos(a) * r, math.sin(a) * r, z) for r, z in shape]
        for first, end in pairwise(path):
            m.pole("cane", first, end, 0.006, sides=4)
    for z in (-0.549, -0.136):
        m.pole("beam", (0, 0, z - 0.013), (0, 0, z + 0.014), 0.104, sides=12)
    m.pole("bronze", (0, 0, -0.585), (0, 0, -0.534), 0.036)
    for j in range(8):
        angle = math.tau * j / 8
        m.pole(
            "rust",
            (0, 0, -0.58),
            (0.046 * math.cos(angle), 0.046 * math.sin(angle), -0.75),
            0.009,
            0.006,
            4,
            pins=(1.0, 0.0),
        )
    return m.finish("Paper shade and bamboo ribs")


def bell():
    m = Mesh()
    m.pole("iron", (0, 0, 0.013), (0, 0, -0.25), 0.007)
    m.lathe(
        "bronze",
        (0, 0, 0),
        [(0.03, -0.445), (0.113, -0.464), (0.129, -0.435), (0.085, -0.383), (0.071, -0.293), (0.032, -0.247)],
    )
    m.hoop("cane", (0, 0, -0.312), 0.079, 0.008)
    m.hoop("bamboo", (0, 0, -0.436), 0.128, 0.007)
    m.pole("cord", (0, 0, -0.552), (0, 0, -0.39), 0.007)
    m.pole("bronze", (0, 0, -0.481), (0, 0, -0.463), 0.022)
    bunting(m, 0, 0, -0.543, 0.087, 0.327, "rust")
    return m.finish("Wind bell and pennant")
