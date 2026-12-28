"""Paired street traffic, in metres. The two streams translate one repeat
per clip. Consecutive clips present the same shells and wheel orientations
at every visible station. The turnarounds are behind the two portals.
"""

from math import cos, sin, pi, tau
from mathutils import Vector

from geometry import Model
from movement import FPS, bind, joint

SECONDS = 10
TYRE = 0.326
TURNS = 40
TRAVEL = tau * TYRE * TURNS
DECK = 0.217
LANES = {1: -6.31, -1: -10.517}
SEATS = ("cobalt", "oyster", "wine", "spruceCar")
AXLES = (-1.351, 1.341)
REST = (0, 0, 0)


def shell(m, x, y, s, colour, high):
    """Glazed cabin over a rounded waist. Each arch is cut into the sill."""

    def at(a, b, h):
        return (x + a * s, y + b * s, DECK + h)

    def run(key, pts, w):
        m.cable(key, [at(*p) for p in pts], w, sides=6)

    cabin = 0.13 if high else 0.0
    last = None
    for j in range(105):
        d = -2.221 + j * 4.441 / 104
        width = 0.909 - 0.109 * (abs(d) / 2.221) ** 4 - 0.078 * max(0, d - 1.943)
        upper = 0.939 - 0.063 * d - 0.134 * (abs(d) / 2.221) ** 5
        underside = 0.163 + 0.074 * (abs(d) / 2.221) ** 2
        clearance = min(abs(d - u) for u in AXLES)
        if clearance < 0.391:
            underside = 0.28 + (0.391**2 - clearance**2) ** 0.5
        row = []
        for u, v in (
            (-0.927, 0),
            (-0.982, 0.09),
            (-1, 0.357),
            (-0.999, 0.794),
            (-0.946, 0.899),
            (-0.829, 0.979),
            (-0.553, 0.997),
            (-0.321, 1.009),
            (0, 1.022),
            (0.321, 1.009),
            (0.553, 0.997),
            (0.829, 0.979),
            (0.946, 0.899),
            (0.999, 0.794),
            (1, 0.357),
            (0.982, 0.09),
            (0.927, 0),
        ):
            h = underside + (0.131 if v < 0.001 else 0.0) * (1 - v) * (1 - abs(u)) + (upper - underside) * v
            row.append(m.point(at(u * width, d, h)))
        if last:
            m.band(colour, last, row, smooth=True)
            m.face("tyre", last[-1], last[0], row[0], row[-1])
        else:
            m.face(colour, *row)
        last = row
    m.face(colour, *reversed(last))
    m.box("tyre", at(0, 0, 0.311), (1.393, 3.787, 0.224))

    # Both the windscreen and quarter lights are three-dimensional facets.
    last = None
    for i, (d, h, w) in enumerate(
        (
            (-1.881, 1.028, 0.819),
            (-1.671, 1.123, 0.794),
            (-1.069, 1.473, 0.701),
            (-0.889, 1.529, 0.667),
            (-0.571, 1.559, 0.653),
            (0.263, 1.547, 0.657),
            (0.416, 1.516, 0.673),
            (0.673, 1.381, 0.709),
            (1.27, 0.937, 0.787),
            (1.359, 0.851, 0.812),
        )
    ):
        h += cabin * min(1, max(0, (h - 1.171) / 0.243))
        row = []
        for a in (-1, -0.91, -0.71, -0.37, 0, 0.37, 0.71, 0.91, 1):
            row.append(m.point(at(w * a, d, h - 0.036 * a * a - 0.026 * abs(a) ** 4)))
        if last:
            m.band(colour if i in (4, 5, 6) else "avenueGlass", last, row, smooth=True)
        last = row
    for side in (-1, 1):

        def p(w, d, h):
            return at(w * side, d, h)

        top = [
            (-1.825, 0.963, 0.779),
            (-1.037, 1.391 + cabin, 0.689),
            (-0.826, 1.437 + cabin, 0.67),
            (-0.246, 1.462 + cabin, 0.661),
            (0.297, 1.447 + cabin, 0.668),
            (0.524, 1.369 + cabin, 0.697),
            (1.313, 0.878, 0.784),
        ]
        rim = [p(w, d, h) for d, h, w in top]
        lower = [p(0.823, d, 0.881 - 0.054 * d) for d, _, _ in top]
        for i in range(1, len(top)):
            m.face("avenueGlass", *[m.point(a) for a in [rim[i - 1], rim[i], lower[i], lower[i - 1]]])
        m.cable(colour, rim, 0.067, sides=8)
        m.cable("silver", lower, 0.018, sides=6)
        for j in (1, 3, 5):
            a, b = rim[j], lower[j]
            m.pole("ink" if j == 3 else colour, a, b, 0.046, sides=7)
        for pos in (-0.91, 0.071):
            m.pole("silver", p(0.917, pos, 0.771), p(0.921, pos + 0.164, 0.771), 0.018, sides=9)
        m.pole("ink", p(0.809, 0.921, 0.943), p(1.034, 0.804, 0.976), 0.031, sides=9)
        m.cushion(colour, p(1.031, 0.79, 1.021), (0.107, 0.084, 0.047), loops=7, sides=14)
        for d in AXLES:
            m.cable(
                "tyre",
                [p(0.893, d + 0.369 * cos(i * pi / 24), 0.319 + 0.368 * sin(i * pi / 24)) for i in range(25)],
                0.026,
                sides=6,
            )
        run("silver", [(side * 0.912, d, 0.251) for d in (-0.879, 0.02, 0.923)], 0.014)
        run("ink", [(side * 0.91, -0.243, h) for h in (0.247, 0.479, 0.781, 0.894)], 0.009)
        # Twin lenses, indicators and a wraparound tail strip.
        for i in range(2):
            u = side * (0.47 + 0.161 * i)
            m.cushion("office", at(u, 2.218, 0.531), (0.108, 0.043, 0.059), sides=13)
            m.cushion("cerise", at(u, -2.221, 0.613), (0.12, 0.041, 0.091), sides=15)
        run(
            "redlamp",
            [(side * 0.271, -2.238, 0.643), (side * 0.726, -2.242, 0.669), (side * 0.831, -2.136, 0.659)],
            0.023,
        )
        run(
            "office",
            [(side * 0.412, 2.241, 0.631), (side * 0.741, 2.24, 0.603), (side * 0.827, 2.124, 0.613)],
            0.019,
        )
    for sgn in (-1, 1):
        m.box("tyre", at(0, 2.228 * sgn, 0.319), (1.431, 0.049, 0.117))
        m.box("cobalt", at(0, 2.267 * sgn, 0.426), (0.421, 0.037, 0.117))
        m.box("silver", at(0, 2.277 * sgn, 0.504), (0.397, 0.027, 0.019))
        for j in range(7):
            m.box("pearl", at((j - 3.0) * 0.057, 2.288 * sgn, 0.427), (0.026, 0.009, 0.068))
    for j in range(5):
        m.box("ink", at(0, 2.237, 0.537 + j * 0.022), (0.654 - j * 0.043, 0.021, 0.016))


def axle(group, x, at_y):
    for side in (-1, 1):

        def point(depth, u=0, v=0):
            return Vector((x + side * depth, at_y + u, DECK + TYRE + v))

        group.pole("tyre", point(0.701), point(0.933), TYRE, sides=56)
        group.pole("silver", point(0.932), point(0.947), 0.226, sides=41)
        group.pole("tyre", point(0.946), point(0.957), 0.207, sides=41)
        group.pole("silver", point(0.948), point(0.966), 0.057, sides=17)
        group.rim("tyre", point(0.931), 0.274, 0.024, sides=37, angle=pi / 2)
        for i in range(7):
            angle = tau * i / 7
            for k in (-1, 1):
                a = angle + 0.179 * k
                group.pole(
                    "silver",
                    point(0.958, 0.037 * cos(angle), 0.037 * sin(angle)),
                    point(0.96, 0.213 * cos(a), 0.213 * sin(a)),
                    0.017,
                    0.009,
                    sides=5,
                )
        group.pole("tyre", point(0.963, 0.084, 0), point(0.967, 0.195, 0), 0.008, sides=6)


def wheels(label, x, y, offset, parent, direction):
    at_y = y + direction * offset
    centre = (x, at_y, DECK + TYRE)
    group = Model(label + " | hubs")
    axle(group, x, at_y)
    # Wheel turns at exactly distance / radius, including halfway between
    # samples in the client's shortest-arc quaternion interpolation.
    steps = SECONDS * FPS
    keys = [(i / FPS, REST, (-direction * tau * TURNS * i / steps, 0, 0)) for i in range(steps + 1)]
    bind(group.build(), joint(label, centre, keys, parent=parent))


def traffic():
    for sign, x in LANES.items():
        keys = [
            (i / FPS, (0, sign * TRAVEL * (i / (SECONDS * FPS) - 0.5), 0), REST) for i in range(SECONDS * FPS + 1)
        ]
        parent = joint(f"Avenue | lane {sign}", (x, 0, DECK), keys)
        for row in range(-3, 4):
            y = TRAVEL * 0.5 * row + (7.163 if sign == 1 else -9.618)
            label = f"Saloon {sign}.{row}"
            m = Model(label)
            shell(m, x, y, sign, SEATS[(0 if sign == 1 else 2) + row % 2], row % 2 == 1)
            bind(m.build(), parent)
            for i, d in enumerate(AXLES):
                wheels(f"{label} | axle {i}", x, y, d, parent, sign)
