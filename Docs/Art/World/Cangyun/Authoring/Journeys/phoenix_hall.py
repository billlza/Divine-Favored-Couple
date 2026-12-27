"""An airborne hall. Curved keel carried over from Cangyun's sky barge,
section widened for the screen, the gilt birds and the open side galleries.
"""

from math import cos, pi, sin

from craft import column, lantern, roof, screen
from geometry import Model, light
from mathutils import Vector
from mountains import watershed, wooded_peak
from phoenix_exit import FLOOR, SCREEN, X, Y
from silk_screen import TOP
from voyage import Hull, field

SOFFIT = 21.328


class Carriage(Hull):
    def beam(self, d):
        centre = (self.stern + self.stem) / 2
        return 8.831 - 4.241 * abs((d - centre) / (self.stem - centre)) ** 7


def heaven(rng):
    watershed(
        rng, base=-93, radii=(108, 211, 331), heights=(116, 173, 243), columns=321
    )
    m = Model("Mountain crests above the cloud ocean")
    field(m, "cloudSea", 368, 352, 151, 137, -12)
    for s in (-1, 1):
        for k in range(14):
            y = -84 + 13.271 * k
            x = s * rng.uniform(29.7, 82.31)
            r = rng.uniform(7.731, 15.868)
            h = rng.uniform(6.91, 37.4)
            wooded_peak(
                m,
                (x, y, h),
                (r, r * 0.89, h + 42),
                0.19 * h + 1.94,
                rng,
                6,
                resolution=29,
            )
        for j in range(5):
            x = -26.73 + j * 13.71
            h = rng.uniform(9.913, 33.37)
            wooded_peak(
                m,
                (x, s * rng.uniform(54, 81), h),
                (10.19, 9.947, 60.17),
                5.17,
                rng,
                7,
                resolution=26,
            )
    m.build()


def emblems(m, x, y, z, size):
    # Raised filigree. A narrow quill separates the two gently hollowed
    # vanes of each feather. The crest and curved beak stand off the panel.
    def at(a, b, h):
        return Vector((x + size * a, y + size * b, z + size * h))

    m.cushion(
        "bronze",
        at(0, 0.052, 0),
        (0.173 * size, 0.057 * size, 0.254 * size),
        loops=13,
        sides=26,
    )
    m.cushion(
        "gold",
        at(0.037, -0.011, 0.216),
        (0.111 * size, 0.066 * size, 0.117 * size),
        loops=9,
        sides=16,
    )
    m.cushion(
        "jade",
        at(0.099, -0.079, 0.233),
        (0.029 * size, 0.011 * size, 0.029 * size),
        sides=12,
    )
    m.cable(
        "gold",
        [at(0.113, -0.026, 0.213), at(0.227, -0.031, 0.174), at(0.211, -0.027, 0.136)],
        0.036 * size,
        end_radius=0.004 * size,
        sides=9,
    )
    for i in range(5):
        a = (i - 2) * 0.394
        curve = [
            at(
                -0.024 - 0.161 * t * sin(a + 0.473 * t),
                -0.013,
                0.267 + 0.194 * cos(a) * t,
            )
            for t in (j / 8 for j in range(9))
        ]
        m.cable("brassThread", curve, 0.011 * size, sides=6)
        m.cushion("jade", curve[-1], (0.019 * size, 0.013 * size, 0.019 * size))
    for s in (-1, 1):
        for i in range(14):
            u = i / 13
            prev = None
            spine = []
            for k in range(17):
                t = k / 16
                dx = (0.087 + 0.844 * t * (1 - 0.417 * u)) * s
                h = 0.017 + 0.241 * t + 0.266 * t * t - u * (0.089 + 0.526 * t)
                width = 0.068 * sin(pi * t) ** 0.781 + 0.001
                centre = at(dx, -0.017 - 0.043 * sin(t * pi) - 0.002 * i, h)
                spine.append(centre)
                row = [
                    m.point(
                        centre
                        + size
                        * Vector(
                            (-0.019 * s * b * sin(pi * t), 0.021 * b * b, width * b)
                        )
                    )
                    for b in (-1, -0.5, 0, 0.5, 1)
                ]
                if prev:
                    m.band("brassThread" if i % 3 else "gold", prev, row, smooth=True)
                prev = row
            m.cable("bronze", spine, 0.0067 * size, end_radius=0.001 * size, sides=4)
        for j in range(4):
            curve = []
            for k in range(17):
                t = k / 16
                curve.append(
                    at(
                        s * t * (0.143 + j * 0.142 + 0.092 * sin(4 * t)),
                        0.013,
                        -0.11 - 0.344 * t + 0.053 * j,
                    )
                )
            m.cable("gold", curve, 0.021 * size, end_radius=0.003 * size, sides=6)
            m.cushion(
                "jade",
                curve[-1],
                (0.016 * size, 0.016 * size, 0.024 * size),
                loops=5,
                sides=8,
            )


def rug():
    # Continuous outer deck beneath the actor, including the planted
    # contact frame and the walking toe-turn across the plank joints.
    m = Model("Phoenix | outer deck")
    m.panel(
        "mulberry", (X, 17.817, FLOOR - 0.006), (2.949, 6.143, 0.012), spacing=0.234
    )
    for s in (-1, 1):
        for j in range(4):
            m.box(
                "brassThread" if j % 2 else "deepBand",
                (X + s * (1.451 - j * 0.037), 17.817, FLOOR + 0.001),
                (0.019, 6.141, 0.002),
            )
        for i in range(24):
            y = 14.858 + 0.258 * i
            for side in (-1, 1):
                m.box(
                    "gold",
                    (X + 1.214 * s, y + 0.071 * side, FLOOR + 0.002),
                    (0.183, 0.013, 0.003),
                    side * 0.641,
                )
    m.build()


def canopy(m):
    for y in (-17, -8.4, 0.2, 8.8, 17.4, 26.0):
        for s in (-1, 1):
            x = 6.914 * s
            column(m, x, y, FLOOR, SOFFIT - FLOOR + 0.22, 0.17, "lacquer", "gold")
            for k in range(3):
                w = 0.781 + 0.371 * k
                m.box(
                    "ebony" if k % 2 else "lacquer",
                    (x, y, SOFFIT - 0.331 + k * 0.151),
                    (w, 0.287, 0.142),
                )
                m.box(
                    "gold",
                    (x, y, SOFFIT - 0.384 + k * 0.151),
                    (w + 0.013, 0.321, 0.034),
                )
            for w in (-1, 1):
                v = (6.83 - 0.86) * s
                point = (v, y + 0.819 * w, SOFFIT - 0.921)
                m.pole("gold", (v, point[1], SOFFIT + 0.31), point, 0.013)
                lantern(m, point, 0.897, "lamp", illuminated=True, fringe="teal")
        m.box("lacquer", (0, y, SOFFIT + 0.217), (15.117, 0.319, 0.434))
        m.box("gold", (0, y, SOFFIT + 0.016), (15.119, 0.357, 0.032))
        for i in range(-10, 11):
            m.box(
                "brassThread",
                (i * 0.682, y - 0.169, SOFFIT + 0.203),
                (0.127, 0.042, 0.114),
                0.297,
            )
    for j in range(5):
        v = -12.7 + j * 8.6
        for i in range(-8, 9):
            m.box(
                "cedar" if i % 2 else "elm",
                (i * 0.851, v, SOFFIT + 0.51),
                (0.837, 8.611, 0.281),
            )
        roof(
            m,
            (0, v, SOFFIT + 0.891),
            16.54,
            9.096,
            1.326,
            frame="ebony",
            accent="gold",
            pitch=0.369,
        )
    for y in (-17.269, 26.24):
        m.box("ebony", (0, y, SOFFIT + 0.31), (9.631, 0.194, 1.118))
        emblems(m, 0, y - 0.14, SOFFIT + 0.311, 1.173)


def dais(m):
    # The moving folds slide under the rail. The open western gallery
    # gives a continuous view into the seated bay before the screen opens.
    for x in (X - 1.937, X + 1.941):
        column(m, x, SCREEN - 0.146, FLOOR, 3.717, 0.077, "ebony", "bronze")
    m.pole(
        "gold",
        (X - 2.073, SCREEN, TOP + 0.076),
        (X + 2.166, SCREEN, TOP + 0.076),
        0.021,
        sides=13,
    )
    m.box("lacquer", (X, SCREEN, TOP + 0.463), (4.271, 0.163, 0.597))
    emblems(m, X, SCREEN - 0.131, TOP + 0.467, 0.527)
    for j in range(7):
        h = TOP + 0.843 + 0.136 * j
        m.box("ebony", (X, SCREEN, h), (4.176, 0.161, 0.079))
    m.box("ebony", (X, Y + 1.683, FLOOR + 1.813), (4.133, 0.231, 3.637))
    screen(m, X, Y + 1.511, FLOOR, 4.078, 0.053, 3.571, key="gold")
    m.rim("brassThread", (X, Y + 1.429, FLOOR + 1.493), 1.193, 0.023, sides=68)
    m.rim("gold", (X, Y + 1.418, FLOOR + 1.493), 1.121, 0.011, sides=68)
    emblems(m, X, Y + 1.339, FLOOR + 1.731, 1.008)
    for x in (X - 1.554, X + 1.554):
        m.lathe(
            "bronze",
            (x, Y + 0.667, FLOOR),
            [(0.237, 0), (0.243, 0.061), (0.113, 0.11), (0.071, 0.871), (0.249, 0.917)],
            sides=16,
        )
        lantern(
            m,
            (x, Y + 0.667, FLOOR + 1.337),
            0.873,
            "lamp",
            illuminated=True,
            fringe="teal",
        )
    light(
        "Phoenix | skylight",
        (X - 1.431, Y - 1.214, FLOOR + 2.074),
        1.261,
        color=(0.761, 0.836, 1),
    )
    light(
        "Phoenix | warm door",
        (X - 1.891, 15.317, FLOOR + 2.311),
        1.271,
        color=(1, 0.751, 0.533),
    )


def cabinet():
    rug()
    m = Model("Phoenix | screen rail and throne alcove")
    dais(m)
    m.build()


def fly(p, rng):
    Carriage(p).build()
    heaven(rng)
    m = Model("Phoenix | gilt ceiling and side screens")
    canopy(m)
    for s in (-1, 1):
        for i in range(4):
            y = -13.217 + i * 4.01
            screen(m, 7.141 * s, y, FLOOR + 0.941, 3.917, 0.091, 2.916, angle=pi / 2)
        for y in (-25.511, -21.113, 29.117):
            a = 4.371 * s
            m.pole("gold", (a, y, FLOOR), (a, y, FLOOR + 2.783), 0.039, 0.021, sides=12)
            lantern(
                m, (a, y, FLOOR + 2.891), 0.91, "lamp", illuminated=True, fringe="teal"
            )
    m.build()
