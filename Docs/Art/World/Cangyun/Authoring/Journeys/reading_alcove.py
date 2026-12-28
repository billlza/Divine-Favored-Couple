"""The reading room and outside terraces seen from the desk.
Leave the centre of the gallery open for the walking camera.
"""

from math import cos, sin
from random import Random

from garden import blades
from geometry import Model, light
from night_desk import Z


def books(m, x, y, side, rng):
    depth = 0.33
    for i in range(2):
        z = Z + 0.113 + i * 1.477
        gap = 1.44
        m.box("walnut", (x, y + side * 0.173, z + gap * 0.5), (1.813, 0.039, gap))
        for k in (-1, 1):
            m.box("ebony", (x + k * 0.899, y, z + gap * 0.5), (0.053, depth + 0.09, gap + 0.041))
        for j in range(4):
            bottom = z + j * 0.357
            m.box("walnut", (x, y, bottom), (1.817, depth + 0.127, 0.043))
            for k in range(3):
                u = x + (k - 1) * 0.591
                if k < 2:
                    m.box("elm", (u + 0.301, y, bottom + 0.173), (0.039, 0.383, 0.341))
                if not i and j < 2:
                    m.box("cedar", (u, y - side * 0.173, bottom + 0.173), (0.531, 0.059, 0.291))
                    m.pole(
                        "silver",
                        (u, y - side * 0.211, bottom + 0.203),
                        (u, y - side * 0.241, bottom + 0.203),
                        0.023,
                        sides=12,
                    )
                    continue
                if rng.random() < 0.23:
                    # A matte bottle and a single upright sprig.
                    m.lathe(
                        "porcelain",
                        (u, y, bottom + 0.019),
                        [(0.067, 0), (0.091, 0.031), (0.073, 0.101), (0.031, 0.119), (0.031, 0.161)],
                        sides=19,
                    )
                    blades(m, (u, y, bottom + 0.131), 0.163, rng, stems=5)
                    continue
                cursor = u - 0.267
                while cursor < u + 0.193:
                    key = rng.choice(
                        ("ink", "teal", "oxblood", "fibre", "linen", "midnight", "jade", "blueglass")
                    )
                    w = rng.uniform(0.021, 0.069)
                    h = rng.uniform(0.191, 0.303)
                    b = y - side * rng.uniform(0.137, 0.191)
                    m.box(key, (cursor + w / 2, b + side * 0.099, bottom + 0.021 + h / 2), (w, 0.193, h))
                    for dz in (0.057, h - 0.017):
                        m.box(
                            "linen" if rng.random() < 0.37 else "brassThread",
                            (cursor + w / 2, b + side * 0.001, bottom + dz),
                            (0.91 * w, 0.003, 0.011),
                        )
                    cursor += w + 0.0031
    m.box("walnut", (x, y, Z + 3.051), (1.871, 0.501, 0.057))
    m.box("amberglass", (x, y - side * 0.241, Z + 3.011), (1.719, 0.029, 0.039))


def chair(m, x, y):
    m.box("nightWool", (x, y, Z + 0.471), (0.517, 0.577, 0.117))
    for s in (-1, 1):
        for t in (-1, 1):
            m.pole(
                "ebony",
                (x + 0.24 * s, y + 0.261 * t, Z),
                (x + 0.21 * s, y + 0.22 * t, Z + 0.453),
                0.033,
                sides=12,
            )
        m.box("walnut", (x + s * 0.201, y + 0.23, Z + 0.69), (0.031, 0.047, 0.531))
    for j in range(3):
        m.box("teal", (x, y + 0.23, Z + 0.751 + 0.101 * j), (0.53, 0.077, 0.097))


def drape(m, y, phase):
    prev = None
    for j in range(24):
        t = j / 23
        row = []
        for i in range(73):
            u = i / 72
            a = u * 39.7 + phase + t * 0.31
            r = 0.093 * cos(a) + 0.021 * cos(a * 2 + phase)
            row.append(
                m.mapped(
                    (
                        8.337 + r,
                        y + (u - 0.5) * (1.013 + 0.217 * t),
                        Z + 3.493 - 3.413 * t + 0.017 * t * sin(a),
                    ),
                    u,
                    t * 3.37,
                )
            )
        if prev:
            m.band("fibre", prev, row, smooth=True)
        prev = row
    m.box("silver", (8.337, y, Z + 3.531), (0.21, 1.351, 0.11))


def terrace(m, x, y):
    for s in (-1, 1):
        m.box("ebony", (x + 0.913 * s, y, Z + 2.877), (0.11, 10.41, 0.21))
        for k in (-1, 1):
            m.box("ebony", (x + 0.913 * s, y + 4.931 * k, Z + 1.417), (0.143, 0.147, 2.891))
    for j in range(34):
        m.box("walnut", (x, y - 4.95 + 0.3 * j, Z + 3.017), (2.331, 0.147, 0.093))
    points = []
    for j in range(31):
        p = (x - 0.673, y - 4.93 + j * 0.328, Z + 2.87 - 0.33 * (1 - ((j - 15) / 15) ** 2))
        points.append(p)
        if j % 3 == 1:
            m.cushion("lamp", (p[0], p[1], p[2] - 0.057), (0.051, 0.053, 0.081), loops=7, sides=9)
    m.cable("ink", points, 0.013, sides=5)
    light(f"Terrace | {x} {y}", (x, y, Z + 2.311), 3.71, color=(1.371, 0.837, 0.53))


def reading():
    rng = Random("Study | shelves")
    m = Model("Study | reading alcove")
    for s in (1, -1):
        for j in range(3):
            books(m, 3.917 + j * 1.853, 6.37 + s * 3.873, s, rng)
        for j in range(2):
            terrace(m, 4.391 * s, 28.37 + j * 11.43)
    chair(m, 4.837, 7.581)
    chair(m, 6.931, 4.71)
    for j in range(5):
        drape(m, 1.037 + 3.017 * j, 0.31 * j)
    for y in (3.113, 9.531):
        light(f"Study | shelf {y}", (5.617, y, Z + 2.677), 2.81, color=(1.37, 0.83, 0.37))
    # A small side table beyond the chair.
    m.lathe(
        "walnut",
        (7.177, 6.371, Z),
        [
            (0.237, 0),
            (0.291, 0.04),
            (0.057, 0.09),
            (0.047, 0.607),
            (0.11, 0.73),
            (0.431, 0.741),
            (0.437, 0.794),
            (0.011, 0.801),
        ],
        sides=39,
    )
    m.lathe(
        "jade",
        (7.177, 6.371, Z + 0.797),
        [(0.091, 0), (0.147, 0.079), (0.171, 0.197), (0.119, 0.271), (0.061, 0.319), (0.067, 0.37)],
        sides=25,
    )
    blades(m, (7.177, 6.371, Z + 1.093), 0.431, rng, stems=21, flower="bud")
    m.build()
