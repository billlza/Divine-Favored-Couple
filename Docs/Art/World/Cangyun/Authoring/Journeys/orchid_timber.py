"""Join the lamp caps and the lifted tile wings to a continuous frame."""

from math import cos, pi, sin, tau

from craft import stone_lamp
from garden import blades
from geometry import Model
from mathutils import Vector
from orchid_garden import COURT, SOIL
from reed_grove import bamboo


def supports(m, centre, posts, bays, span, depth, rise, key):
    # Each purlin bears on five seats. Their height is evaluated on the
    # concave tiled wings, including the extra rise at the four corners.
    x, y, z = centre
    length = 2 * posts
    for side in (-1, 1):
        m.box(key, (x + side * posts, y, z - 0.106), (0.273, depth, 0.343))
    for v in bays:
        d = y + v * depth / 2
        m.box(key, (x, d, z - 0.081), (length + 1.154, 0.241, 0.323))
        m.box("bronze", (x, d, z - 0.239), (length + 0.621, 0.259, 0.039))
        for t in (-1, -0.5, 0, 0.5, 1):
            a = t * posts
            corner = (a / (0.5 * span * (0.956 + 0.044 * abs(v)))) ** 4
            top = rise * ((1 - abs(v)) ** 1.52 + corner * (0.28 * v * v + 0.063))
            m.box(key, (x + a, d, z + top / 2), (0.203, 0.232, top + 0.157))
            if top > 0.394:
                m.box(key, (x + a, d, z + top - 0.103), (0.734, 0.349, 0.173))
        for side in (-1, 1):
            outer = x + side * posts
            m.pole(
                key,
                (outer, d, z - 0.083),
                (outer - 0.977 * side, d, z + 0.43 * rise * (1 - abs(v)) ** 1.52),
                0.111,
                sides=8,
            )


def braces():
    m = Model("Gallery | bracket seats and beams")
    supports(m, (-1.013, 6, SOIL + 4.371), 4.97, (-0.941, -0.33, 0.326, 0.95), 11.151, 10.11, 1.63, "cedar")
    centre = (1.713, 31.75, COURT + 7.77)
    bays = tuple(k * 5.117 / (25.751 / 2) for k in range(-2, 3))
    supports(m, centre, 10.231, bays, 23.141, 25.751, 4.1, "ebony")
    for side in (-1, 1):
        for j in range(-2, 3):
            x, d = centre[0] + side * 9.231, centre[1] + j * 5.117
            # Each lantern's own 0.70 m neck continues into this hanger.
            m.pole("ink", (x, d, COURT + 5.573), (x, d, COURT + 7.591), 0.016, sides=7)
            for i in range(5):
                m.cushion("bronze", (x, d, COURT + 5.627 + i * 0.079), (0.039, 0.039, 0.056), sides=8)
    m.build()


def incense(m, x, d, angle):
    z = COURT
    m.lathe(
        "ebony", (x, d, z), [(0.361, 0), (0.356, 0.087), (0.31, 0.14), (0.264, 0.271), (0.311, 0.297)], sides=32
    )
    m.lathe(
        "verdigris",
        (x, d, z + 0.298),
        [
            (0.161, 0),
            (0.164, 0.101),
            (0.213, 0.143),
            (0.371, 0.257),
            (0.391, 0.34),
            (0.336, 0.46),
            (0.285, 0.517),
            (0.336, 0.577),
            (0.314, 0.609),
            (0.279, 0.587),
            (0.24, 0.367),
        ],
        sides=44,
    )
    for h, r in ((0.39, 0.167), (0.599, 0.389), (0.829, 0.306), (0.879, 0.331)):
        m.hoop("bronze", (x, d, z + h), r, 0.014, sides=35)
    for k in range(2):
        a = angle + k * pi
        loop = [
            (x + r * cos(a), d + r * sin(a), z + h)
            for r, h in (
                (0.29, 0.751),
                (0.41, 0.813),
                (0.447, 0.964),
                (0.513, 0.991),
                (0.531, 0.891),
                (0.476, 0.763),
                (0.357, 0.604),
            )
        ]
        m.cable("bronze", loop, 0.027, sides=8)
    m.cushion("kilnMarl", (x, d, z + 0.817), (0.262, 0.262, 0.056), sides=26)
    for i in range(3):
        dx = (i - 1) * 0.037
        tip = (x + 2 * dx, d + 0.037 * sin(i * 1.31), z + 1.314 + 0.061 * cos(i * 2.31))
        m.pole("culm", (x + dx, d, z + 0.856), tip, 0.008, sides=6)
        m.cushion("cinder", tip, (0.009, 0.009, 0.021), sides=7)


def inlay(m):
    """A linked pair of fine brass paths in the stone around the seat."""
    centre = Vector((5.317, 31.047, COURT + 0.0061))
    for j in range(24):
        phase = tau * j / 24
        axis = Vector((cos(phase), sin(phase), 0))
        across = Vector((-axis.y, axis.x, 0))
        width = 0.117 if j % 2 else 0.239
        r = 2.317 if j % 2 else 3.617
        path = [
            centre + axis * (1.57 + (r - 1.57) * sin(pi * i / 24) ** 2) + across * width * sin(tau * i / 24)
            for i in range(24)
        ]
        m.cable("bronze", path, 0.0081, closed=True, sides=5)
        m.hoop("bronze", centre + axis * 3.937, 0.083, 0.009, sides=16)


def screens(rng):
    m = Model("Cultivation | brazier, sill and woven threshold")
    for folder in (-1, 1):
        x = 1.713 + folder * 10.231
        for i in range(-2, 3):
            y = 31.75 + i * 5.117
            m.box("cedar", (x, y, COURT + 5.816), (0.257, 5.19, 0.346))
            for j in range(9):
                d = (j - 4) * 0.52
                m.box("ebony", (x, d + y, COURT + 6.687), (0.19, 0.143, 1.497))
        for side in (-1, 1):
            y = 31.75 + side * 11.087
            # The path runs west of the dais. Leave the western rail
            # three metres shorter at the entrance and the exit.
            count = 13 if folder > 0 else 7
            length = 0.497 * (count - 1) + 0.421
            mid = x - folder * (0.39 + 0.497 * (count - 1) * 0.5)
            m.box("ebony", (mid, y, COURT + 0.29), (length, 0.41, 0.571))
            for k in range(count):
                xx = x - folder * (0.39 + 0.497 * k)
                m.box("cedar", (xx, y, COURT + 0.967), (0.117, 0.147, 0.883))
            m.box("ebony", (mid, y, COURT + 1.413), (length, 0.281, 0.111))
            for k in range(8):
                spot = (
                    x + folder * rng.uniform(1.391, 2.373),
                    y - side * (k * 1.219 + rng.uniform(-0.47, 0.47)),
                    COURT - 0.781,
                )
                bamboo(m, spot, rng.uniform(5.71, 10.071), rng, fine=False, facing=-folder)
    inlay(m)
    for j, y in enumerate((26.31, 35.783)):
        incense(m, 7.241, y, 0.713 * j)
        stone_lamp(m, -6.37, y, COURT, 1.791, lit=True)
    m.build()


def nursery(rng):
    m = Model("Orchid | shaded pots and creeping herbs")
    for i, d in enumerate((-13.87, -12.917, -12.13, -6.24, -5.647, -4.671)):
        x = 4.73 + 0.541 * cos(i * 0.773)
        z = SOIL
        w = 0.21 + 0.037 * sin(i * 2.71)
        scale = 0.319 + 0.087 * sin(i * 2.311)
        m.lathe(
            "kilnClay" if i % 2 else "celadon",
            (x, d, z),
            [(0.73 * w, 0), (0.79 * w, 0.13 * scale), (w, 0.86 * scale), (1.021 * w, scale), (0.91 * w, scale)],
            sides=22,
        )
        m.hoop("verdigris", (x, d, z + 0.93 * scale), w * 1.019, 0.007, sides=28)
        m.cushion("earth", (x, d, z + 0.94 * scale), (w * 0.91, w * 0.91, 0.034))
        for k in range(8):
            a = tau * k / 8
            blades(
                m,
                (x + 0.43 * w * cos(a), d + 0.43 * w * sin(a), z + 0.97 * scale),
                rng.uniform(0.181, 0.459),
                rng,
                stems=13,
                flower="bud" if k % 3 == i % 2 else "pollen",
            )
    for i in range(51):
        x = rng.uniform(-9.873, -4.193)
        d = rng.choice((-17, -2.147)) + rng.uniform(-0.191, 0.191)
        blades(m, (x, d, SOIL - 0.013), rng.uniform(0.13, 0.377), rng, stems=11)
    for i in range(17):
        d = -16.17 + 0.817 * i
        bamboo(m, (-9.43 + rng.uniform(-0.473, 0.317), d, SOIL - 0.131), rng.uniform(2.71, 5.617), rng, fine=False)
    m.build()
