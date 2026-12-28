"""Two returns to the same healing court. A tiled west bank looks
into an open alcove. The woven mat and the cushion share the foot datum.
"""

from math import atan2, cos, exp, hypot, pi, sin, tau
from random import Random

from craft import lantern, screen
from geometry import Model, light, track
from jade_pavilion import border, moonlight, peaks, water
from phoenix_exit import FLOOR as Z
from phoenix_exit import X, Y
from phoenix_seat import chair
from yaochi_brazier import bench, jars


def inlay(m, x, y, size, phase):
    m.hoop("gold", (x, y, Z - 0.0037), size, 0.0037, sides=53)
    for i in range(8):
        a = tau * i / 8 + phase
        loop = []
        for j in range(24):
            u = tau * j / 24
            k = size * (0.51 + 0.397 * cos(u))
            angle = a + sin(u) * 0.308
            loop.append((x + k * cos(angle), y + k * sin(angle), Z - 0.004))
        m.cable("brassThread", loop, 0.0037, sides=5, closed=True)
    m.hoop("gold", (x, y, Z - 0.0037), size * 0.137, 0.0031, sides=17)


def carpet_pile(m):
    """A central lotus, a pair of scalloped borders and narrow weft marks.
    Pigment lives in the woven face, keeping the thread below the soles.
    """
    first = len(m.points)
    m.panel("lotusPile", (X, Y - 1.617, Z - 0.017), (4.071, 7.451, 0.034), spacing=0.026)
    for i in range(first, len(m.points)):
        x, y, z = m.points[i]
        if z < Z - 0.001:
            continue
        u, v = x - X, y - Y + 1.617
        radius = hypot(u, v)
        a = atan2(v, u)
        petal = 0.711 + 0.27 * cos(8 * a) + 0.037 * sin(16 * a)
        curl = 0.437 + 0.297 * cos(4 * a - 0.63)
        border = min(1.637 - abs(u), 3.241 - abs(v))
        d = min(
            abs(radius - petal),
            abs(radius - 1.071),
            abs(radius - 0.177),
            abs(radius - curl) if radius < 0.813 else 0.173,
            abs(border),
            abs(border - 0.133),
        )
        line = exp(-((d / 0.0317) ** 2))
        fill = sin(pi * min(1, radius / petal)) ** 2 if radius < petal else 0
        braid = 0.37 + 0.33 * cos(18 * u + 18 * v) * cos(18 * u - 18 * v)
        worn = 0.931 + 0.043 * cos(17.31 * u + 3.37 * v) + 0.026 * sin(193.1 * v)
        if border < -0.033 or 0.029 < border < 0.089:
            dye = (0.123 + 0.23 * braid, 0.137 + 0.157 * braid, 0.173 + 0.119 * braid)
        else:
            dye = (0.121 + 0.173 * fill + 0.029 * braid, 0.017 + 0.055 * fill, 0.049 + 0.071 * fill)
        m.paint[i] = (
            *(
                (k * (1.0 - line) + gold * line) * worn
                for k, gold in zip(dye, (0.593, 0.277, 0.101), strict=True)
            ),
            0.741,
        )


def woven():
    m = Model("Inner court | carpet")
    m.panel("grey", (5.717, 11.73, Z - 0.379), (7.637, 23.117, 0.693), spacing=0.503)
    m.panel("plumBorder", (X, Y - 1.617, Z - 0.021), (4.247, 7.741, 0.027), spacing=0.157)
    carpet_pile(m)
    for s in (-1, 1):
        for k in range(3):
            x = X + s * (1.71 + k * 0.11)
            m.box("brassThread", (x, Y - 1.617, Z - 0.002), (0.017, 7.33, 0.0049))
        for j in range(17):
            inlay(m, X + 1.821 * s, Y - 5.097 + j * 0.431, 0.103, 0.11 * j)
        for j in range(89):
            x = X - 1.961 + j * 0.0447
            y = Y - 1.617 + 3.711 * s
            m.cable(
                "gold" if j % 3 else "deepBand",
                [
                    (x, y, Z - 0.011),
                    (x, y + 0.171 * s, Z - 0.011),
                    (x + 0.011 * sin(j * 0.91), y + 0.201 * s, Z - 0.027),
                ],
                0.0067,
                end_radius=0.0023,
                sides=5,
            )
    m.build()


def wall(m, rng):
    for i in range(5):
        y = 3.37 + i * 4.13
        m.panel("elm", (8.591, y, Z + 0.447), (0.167, 4.129, 0.941), spacing=0.471)
        m.panel("jade", (8.617, y, Z + 2.713), (0.123, 4.117, 3.514), spacing=0.753)
        screen(m, 8.521, y, Z + 0.831, 4.113, 0.041, 3.37, pi / 2, "elm")
        moonlight(m, 8.417, y, Z + 2.637, 1.413, i * 0.691)
        for s in (-1, 1):
            m.box("gold", (8.427, y + s * 1.813, Z + 2.511), (0.067, 0.017, 3.337))
    for z in (0.117, 0.897, 3.93, 4.137):
        m.box("ebony", (8.417, 11.71, Z + z), (0.311, 20.397, 0.089))
        m.box("bronze", (8.253, 11.71, Z + z), (0.027, 20.39, 0.03))
    for i in range(4):
        x = 3.37 + i * 1.37
        screen(m, x, 21.573, Z, 1.371, 0.081, 3.973, key="elm")
        m.box("celadon", (x, 21.633, Z + 1.971), (1.371, 0.041, 3.941))
        for k in range(3):
            a = Z + 0.771 + k * 1.117
            m.rim("gold", (x, 21.517, a), 0.511, 0.011, sides=36)
            m.rim("bronze", (x, 21.527, a), 0.437, 0.03, sides=36)
    for x, y, w in ((5.731, 9.917, 3.37), (4.731, 5.113, 2.97), (5.031, 12.31, 3.117)):
        bench(m, x, y, Z - 0.031, w, 0.877, 0.771, rng)
        for i in range(6):
            pos = x + (i - 2.5) * 0.409 + rng.uniform(-0.013, 0.013)
            jars(m, pos, y + rng.uniform(-0.071, 0.107), Z + 0.74, rng.uniform(0.071, 0.171), i != 1)


def evening(m):
    for x in (X - 1.771, X + 1.771):
        y = Y + 0.973
        m.lathe(
            "ebony",
            (x, y, Z),
            [
                (0.271, 0),
                (0.27, 0.031),
                (0.207, 0.043),
                (0.173, 0.19),
                (0.069, 0.237),
                (0.057, 1.11),
                (0.167, 1.213),
                (0.223, 1.237),
            ],
            sides=29,
        )
        for h, r in ((0.13, 0.19), (0.271, 0.077), (0.917, 0.063), (1.17, 0.123), (1.217, 0.183)):
            m.hoop("gold", (x, y, Z + h), r, 0.011, sides=29)
        lantern(m, (x, y, Z + 1.531), 1.013, "lamp", illuminated=True, fringe="teal", oval=1.11, fitted=True)
        light(
            f"Inner court | seat lamp {x}",
            (x, y - 0.17, Z + 1.567),
            3.11,
            color=(1.417, 0.697, 0.317),
            landmark=True,
        )
    light(
        "Inner court | skylight", (3.71, 17.917, Z + 2.713), 4.71, color=(0.737, 1.031, 1.231), landmark=True
    )
    light("Inner court | lintel", (5.317, 16.917, Z + 3.091), 4.11, color=(1.131, 0.713, 0.47), landmark=True)


def chamber(p):
    # The chair and the floor stay put when the curtain is hung.
    peaks(p, Random("Inner court | ridge"), Z)
    rng = Random("Inner court | apothecary")
    m = Model("Inner court | screens and medicine shelves")
    track(
        m,
        p,
        p.d[0],
        p.d[-1],
        keys=("quartz", "shingle", "grey", "pale"),
        span=1.13,
        apron=1.217,
        columns=4,
        rng=rng,
        bed="shale",
    )
    water(m, rng, Z)
    border(m, p, rng)
    wall(m, rng)
    evening(m)
    m.build()
    woven()
    chair()
