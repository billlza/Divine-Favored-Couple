"""A shared writing desk, handset and touch datum for both Earth visits."""

from itertools import pairwise
from math import cos, pi, sin

from mathutils import Vector

from geometry import Model, light

END = 17
Z = 13.137
X, Y = 4.81, 6.137
TOP = Z + 0.917
PANEL = TOP + 0.012
BASE = Vector((X - 0.097, Y + 0.577, Z))
TAP = Vector((X, Y + 0.0623, PANEL))
UP = Vector((0, 0, 1))
START = 6.5


def handset():
    m = Model("Study | frame and rear cameras")
    last = None
    for height, edge, key in (
        (0.0013, 0.008, None),
        (0.0031, 0.01, "shellBlack"),
        (0.0081, 0.01, "silver"),
        (0.0117, 0.009, "blackSteel"),
    ):
        row = []
        for side in range(4):
            for tick in range(21):
                a = pi * 0.5 * (side + tick / 20)
                row.append(
                    m.point(
                        (
                            X + (0.0397 if side in (0, 3) else -0.0397) + edge * cos(a),
                            Y + (0.0843 if side < 2 else -0.0843) + edge * sin(a),
                            TOP + height,
                        )
                    )
                )
        if last:
            m.join(key, last, row)
        else:
            m.face("shellBlack", *reversed(row))
        last = row
    m.face("shellBlack", *last)
    for s in (-1, 1):
        for k in range(7):
            x = X + s * (0.0137 + 0.0039 * k)
            m.pole("ink", (x, Y + 0.09417, TOP + 0.0057), (x, Y + 0.09471, TOP + 0.0057), 0.00107, sides=9)
        m.box("silver", (X + s * 0.049, Y - 0.021, TOP + 0.0057), (0.002, 0.031, 0.0031))
    m.box("ink", (X, Y + 0.0947, TOP + 0.0057), (0.017, 0.001, 0.0047))
    for y in (-0.071, 0.071):
        m.hoop("silver", (X, Y + y, TOP + 0.00091), 0.017, 0.00091, sides=27)
    m.build()
    panel = Model("Study | touchscreen")
    uv = [(0, 0), (0, 1), (1, 1), (1, 0)]
    points = [panel.top_origin((X + 0.09 * (0.5 - u), Y + 0.18 * (v - 0.5), PANEL), u, v) for u, v in uv]
    panel.face("phoneScreen", *points)
    panel.build()


def vessel(m, x, y, z):
    m.lathe(
        "porcelain",
        (x, y, z),
        [
            (0.037, 0),
            (0.043, 0.004),
            (0.051, 0.11),
            (0.05, 0.119),
            (0.047, 0.121),
            (0.043, 0.113),
            (0.039, 0.011),
            (0.003, 0.011),
        ],
        sides=44,
    )
    m.hoop("celadon", (x, y, z + 0.117), 0.049, 0.0023, sides=47)
    m.lathe("sienna", (x, y, z + 0.091), [(0.001, 0), (0.041, 0.00047), (0.043, 0.0011)], sides=42)
    m.cable(
        "porcelain",
        [(x + 0.041 + 0.039 * sin(t * pi / 19), y, z + 0.069 + 0.037 * cos(t * pi / 19)) for t in range(20)],
        0.0073,
        sides=11,
    )


def lamp(m):
    x, y = X - 0.613, Y - 0.107
    m.lathe(
        "blackSteel",
        (x, y, TOP),
        [(0.013, 0), (0.149, 0.001), (0.152, 0.011), (0.127, 0.019), (0.017, 0.027)],
        sides=37,
    )
    path = [
        Vector((x, y, TOP + 0.021)),
        Vector((x - 0.093, y, TOP + 0.397)),
        Vector((x + 0.183, y + 0.053, TOP + 0.617)),
    ]
    for a, b in pairwise(path):
        for k in [-1, 1]:
            shift = Vector((0, 0.017 * k, 0))
            m.pole("silver", a + shift, b + shift, 0.0077, sides=11)
    for anchor in path:
        m.pole("ink", anchor - Vector((0, 0.031, 0)), anchor + Vector((0, 0.031, 0)), 0.024, sides=16)
        m.pole("bronze", anchor - Vector((0, 0.034, 0)), anchor + Vector((0, 0.034, 0)), 0.009, sides=13)
    h = path[-1]
    m.lathe(
        "teal",
        h,
        [(0.119, -0.149), (0.123, -0.143), (0.053, -0.071), (0.031, -0.057), (0.027, 0.011)],
        sides=47,
    )
    m.hoop("bronze", h - UP * 0.143, 0.121, 0.0037, sides=48)
    m.cushion("lamp", h - UP * 0.144, (0.109, 0.109, 0.017), loops=9, sides=23)
    m.cable(
        "vinyl",
        [
            (x + 0.017, y - 0.119, TOP + 0.011),
            (x + 0.137, Y - 0.21, TOP + 0.004),
            (x + 0.21, Y - 0.31, TOP + 0.004),
            (x + 0.273, Y - 0.351, TOP - 0.013),
            (x + 0.317, Y - 0.37, TOP - 0.377),
            (x + 0.331, Y - 0.353, Z + 0.213),
        ],
        0.0037,
        sides=8,
    )
    light("Study | task light", h - UP * 0.237, 0.713, color=(1.317, 0.937, 0.633), landmark=True)


def desk():
    m = Model("Study | desk")
    m.panel("walnut", (X, Y, TOP - 0.023), (1.697, 0.689, 0.046), spacing=0.037)
    for s in (-1, 1):
        x = X + 0.777 * s
        m.box("ink", (x, Y, TOP - 0.097), (0.071, 0.617, 0.103))
        for k in (-1, 1):
            m.box("ebony", (x, Y + 0.27 * k, Z + 0.441), (0.061, 0.067, 0.883))
            m.box("silver", (x, Y + 0.27 * k, Z + 0.039), (0.071, 0.077, 0.077))
    for i in range(5):
        x = X + 0.53 + 0.013 * sin(2.77 * i)
        y = Y + 0.091 + 0.013 * cos(3.17 * i)
        for z, h, key in ((0.001, 0.003, "indigo"), (0.011, 0.017, "linen"), (0.021, 0.003, "teal")):
            m.box(key, (x, y, TOP + 0.023 * i + z), (0.29, 0.191, h))
        m.box("amberglass", (x + 0.041, y - 0.099, TOP + 0.023 * i + 0.013), (0.071, 0.003, 0.007))
    vessel(m, X + 0.371, Y - 0.117, TOP)
    lamp(m)
    m.build()
    handset()
