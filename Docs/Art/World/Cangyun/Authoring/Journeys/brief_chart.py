"""The public passage identifies the mountain, but supplies no survey.
The hand-drawn contours on the removable teaching sheet are schematic.
"""

from math import cos, pi, sin, tau

from felines import rigid
from garment import smooth
from geometry import Model
from lettering import lettering
from lin_portrait import SCALE
from mathutils import Vector
from movement import FPS, joint

END = 15
DATES = tuple(i / FPS for i in range(1 + END * FPS))
ZERO = (0, 0, 0)
UP = Vector((0, 0, 1))
FLOOR = 5.11
DAIS = 0.537
BASE = Vector((3.917, 10.674, FLOOR + DAIS - 0.003 * SCALE))
CATCH = Vector((0.207, -0.407, 1.481))
PAPER = -0.571
RIM = 1.606
RIGHT = -2.217
FRONT = -0.609
# Grip pivot and tip marks in the speaker's local frame.
MARK = Vector((-1.287, PAPER + 0.021, 1.219))


def sheet_shift(t):
    rise = smooth(0.51, 2.831, t)
    towards = smooth(2.731, 3.197, t)
    lower = smooth(3.181, 3.761, t)
    return Vector((0.063 * (1 - rise), 0.059 * (1 - towards), -0.389 + 0.441 * rise - 0.052 * lower))


def landmarks(m):
    # Viewed from the south aisle, the horizontal coordinate decreases
    # in the speaker's frame. No roads or invented points of interest.
    m.box("chartStock", (-0.991, PAPER - 0.007, 0.971), (2.447, 0.014, 1.214))
    # Keep the print slightly warmer than the marker board. Use only
    # a fraction of the fibre colour under the ink.
    for j in range(8):
        m.paint[j] = (0.756, 0.691, 0.529, 0.713)
    for z in (0.357, 1.579):
        m.pole("cedar", (0.297, PAPER - 0.009, z), (RIGHT - 0.043, PAPER - 0.009, z), 0.014, sides=13)
    for x in (0.119, RIGHT + 0.105):
        m.pole("ink", (x, PAPER + 0.001, 0.423), (x, PAPER + 0.001, 1.507), 0.0017, sides=5)
    for z in (0.423, 1.507):
        m.pole("ink", (0.119, PAPER + 0.001, z), (RIGHT + 0.105, PAPER + 0.001, z), 0.0017, sides=5)

    for j, (x0, z0, radial, vertical) in enumerate(
        (
            (-1.237, 1.113, 0.677, 0.331),
            (-0.423, 0.753, 0.393, 0.209),
            (-1.764, 0.621, 0.321, 0.167),
        )
    ):
        last = None
        for layer in range(1, 14):
            outline = []
            for k in range(107):
                a = k * tau / 107
                height = 0.054 + 0.0573 * layer
                r = height * (
                    1
                    + 0.083 * sin(7 * a + 7 * j)
                    + 0.107 * sin(4 * a + 3.4 * j)
                    + 0.051 * cos(15 * a + 0.16 * layer - 1.437)
                )
                x = x0 + radial * r * cos(a)
                z = z0 + vertical * r * sin(a) + 0.121 * (x - x0) * sin(j + 0.33)
                outline.append((x, PAPER + 0.003, z))
            # The printed contour and its altitude tint share the same
            # boundaries. These two layers never share a depth value.
            row = [m.point((x, PAPER + 0.0011, z)) for x, _, z in outline]
            if last:
                m.join("oldLinen", last, row)
            else:
                pole = m.point((x0, PAPER + 0.0011, z0))
                for i, v in enumerate(row):
                    m.face("oldLinen", pole, row[i - 1], v)
                m.paint[pole] = (0.697, 0.461, 0.139, 0.841)
            for v in row:
                v1 = layer / 13
                m.paint[v] = (0.617 - 0.53 * v1, 0.431 + 0.087 * v1, 0.147 + 0.209 * v1, 0.806)
            last = row
            m.cable(
                "verdigris" if layer % 3 else "ink",
                outline,
                0.00173 if layer % 3 else 0.00271,
                sides=4,
                closed=True,
            )

    river = []
    for i in range(81):
        t = i / 80
        river.append(
            (-0.343 - 1.587 * t, PAPER + 0.007, 1.401 - 0.891 * t - 0.21 * sin(5.61 * t) + 0.047 * sin(19 * t))
        )
    m.cable("teal", river, 0.0067, sides=6)
    x, _, z = MARK
    m.rim("warmred", (x, PAPER + 0.009, z), 0.047, 0.007, sides=26)
    m.cushion("warmred", (x, PAPER + 0.008, z), (0.017, 0.006, 0.017))
    lettering(m, "溙山", (-0.121, PAPER + 0.012, 1.343), 0.134, key="ink", yaw=pi)


def board(station):
    m = Model("Meeting | enamel and runners")
    # 3.70 local units tall: twice the fitted speaker's full height
    # still falls short of the board itself (not including its supports).
    h = 1.417
    m.box("teachingBoard", (-1, FRONT - 0.035, h), (4.59, 0.07, 3.7))
    for s in (-1, 1):
        x = -1 + s * 2.319
        m.box("silver", (x, FRONT - 0.026, h), (0.049, 0.127, 3.797))
        m.box("silver", (-1, FRONT - 0.029, h + s * 1.873), (4.617, 0.119, 0.046))
        rear = x - 0.37 * s
        m.box("ink", (rear, FRONT - 0.17, 0.447), (0.059, 0.063, 2.247))
        m.box("silver", (rear, FRONT - 0.17, -0.661), (0.077, 0.617, 0.069))
    m.box("silver", (-1, FRONT + 0.047, -0.377), (3.347, 0.136, 0.037))
    for i in range(3):
        centre = -1.971 + i * 0.241
        for key, start, width in (
            ("linen", centre, 0.143),
            (("teal", "ink", "warmred")[i], centre + 0.143, 0.041),
        ):
            m.pole(key, (start, FRONT + 0.093, -0.34), (start + width, FRONT + 0.093, -0.34), 0.016, sides=8)
    for x in (0.354, RIGHT - 0.121):
        # The bar rests on two L-shaped hooks outside the paper edges.
        # It clears the upstands before it drops. No depth bias is used.
        m.box("bronze", (x, FRONT + 0.007, RIM - 0.025), (0.039, 0.014, 0.101))
        m.box("bronze", (x, FRONT + 0.031, RIM - 0.0223), (0.043, 0.062, 0.014))
        m.box("bronze", (x, FRONT + 0.058, RIM - 0.002), (0.043, 0.011, 0.043))
    rigid(m, BASE, 0, 1, station)

    chart = Model("Meeting | hanging map")
    # A vertical handle projects from the removable top bar. Fingers
    # can slide down the open end after the bar settles onto the hooks.
    chart.pole("ink", CATCH - UP * 0.081, CATCH + UP * 0.071, 0.0145, sides=24)
    for x in (CATCH.x, RIGHT + 0.077):
        chart.box("ebony", (x, FRONT + 0.071, RIM - 0.011), (0.043, 0.036, 0.049))
    chart.pole("bronze", (0.413, PAPER - 0.009, RIM), (RIGHT - 0.183, PAPER - 0.009, RIM), 0.0149, sides=16)
    chart.cable(
        "silver",
        [
            CATCH + UP * 0.07,
            CATCH + UP * 0.098,
            (CATCH.x, PAPER + 0.043, RIM - 0.009),
            (CATCH.x, PAPER - 0.009, RIM),
        ],
        0.009,
        sides=8,
    )
    landmarks(chart)
    hanger = joint("Meeting | hang and settle", BASE, [(t, sheet_shift(t), ZERO) for t in DATES], parent=station)
    rigid(chart, BASE, 0, 1, hanger)
