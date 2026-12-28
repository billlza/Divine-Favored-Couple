"""An open medicine case against present-day transit chests, at hand scale."""

from math import cos, pi, sin, tau

from geometry import light
from mathutils import Vector
from printing_street import AMBER


def field_trunk(m, x, d, z, size=0.91):
    def box(key, w, y, h, a, b, c):
        m.box(key, (x + w * size, d + y * size, z + h * size), (a * size, b * size, c * size))

    box("tyre", 0, 0, 0.266, 1.13, 0.683, 0.523)
    box("nightWool", 0, 0, 0.413, 1.17, 0.697, 0.027)
    for s in (-1, 1):
        box("silver", 0, s * 0.34, 0.414, 1.11, 0.027, 0.019)
        box("iron", s * 0.551, 0, 0.517, 0.041, 0.667, 0.031)
        box("silver", s * 0.541, 0, 0.413, 0.061, 0.663, 0.017)
        for u in (-1, 1):
            box("iron", s * 0.563, u * 0.341, 0.261, 0.031, 0.031, 0.522)
            box("silver", s * 0.367, u * 0.353, 0.398, 0.113, 0.021, 0.127)
            box("vinyl", s * 0.367, u * 0.367, 0.397, 0.079, 0.013, 0.093)
            box("silver", s * 0.367, u * 0.379, 0.386, 0.053, 0.013, 0.039)
            box("bronze", s * 0.119, u * 0.363, 0.227, 0.061, 0.049, 0.071)
        box("vinyl", 0, s * 0.397, 0.207, 0.291, 0.039, 0.037)
    for i in range(-3, 4):
        box("vinyl", 0.139 * i, 0, 0.532, 0.037, 0.479, 0.017)


def engraved_point(x, d, z, scale, a):
    def mark(h, r, offset):
        return (x + scale * r * sin(a + offset), d + scale * r * cos(a + offset), z + scale * h)

    return mark


def fluted(m, x, d, z, hue, scale):
    centre = Vector((x, d, z))
    m.lathe(
        hue,
        centre,
        [
            (r * scale, z * scale)
            for r, z in (
                (0.036, 0.0),
                (0.037, 0.007),
                (0.039, 0.011),
                (0.043, 0.017),
                (0.043, 0.077),
                (0.041, 0.083),
                (0.037, 0.091),
                (0.023, 0.103),
                (0.02, 0.107),
                (0.019, 0.121),
                (0.021, 0.122),
                (0.022, 0.129),
                (0.017, 0.133),
                (0.012, 0.131),
                (0.012, 0.116),
            )
        ],
        sides=37,
    )
    for height, radius in ((0.012, 0.04), (0.077, 0.043), (0.106, 0.021), (0.127, 0.021)):
        m.hoop("ormolu", (x, d, z + height * scale), radius * scale, 0.0013 * scale, sides=41)
    for i in range(12):
        a = i * tau / 12
        mark = engraved_point(x, d, z, scale, a)
        m.cable(
            "brassThread",
            [
                mark(0.083, 0.041, 0.0),
                mark(0.061, 0.043, 0.157),
                mark(0.031, 0.043, 0.117),
                mark(0.021, 0.043, 0.0),
                mark(0.031, 0.043, -0.117),
                mark(0.061, 0.043, -0.157),
                mark(0.083, 0.041, 0.0),
            ],
            0.0011 * scale,
            sides=6,
        )
    m.lathe(
        "walnut",
        centre,
        [
            (r * scale, h * scale)
            for r, h in ((0.011, 0.119), (0.013, 0.134), (0.023, 0.136), (0.023, 0.149), (0.017, 0.151))
        ],
        sides=19,
    )
    m.cushion("ormolu", (x, d, z + 0.151 * scale), (0.011 * scale, 0.011 * scale, 0.0071 * scale), sides=13)


def stock(m, x, d, z, rng):
    for s in (-1, 1):
        for u in (-1, 1):
            foot = Vector((x + s * 0.469, d + u * 0.831, z))
            join = Vector((x - s * 0.369, d + u * 0.831, z + 0.871))
            m.pole("iron", foot, join, 0.031, sides=9)
            m.cushion("vinyl", foot, (0.047, 0.047, 0.031), sides=13)
        m.pole("iron", (x + s * 0.29, d - 0.83, z + 0.79), (x + s * 0.29, d + 0.83, z + 0.79), 0.043, sides=9)
    m.box("walnut", (x, d, z + 0.861), (0.953, 1.97, 0.083))
    # The hinge stands against the far side so the fluting reads in silhouette.
    floor = z + 0.903
    m.box("cedar", (x, d, floor + 0.029), (0.609, 1.33, 0.057))
    m.box("mulberry", (x, d, floor + 0.061), (0.563, 1.317, 0.011))
    for s in (-1, 1):
        m.box("lacquer", (x + s * 0.291, d, floor + 0.064), (0.027, 1.33, 0.123))
        m.box("lacquer", (x, d + s * 0.649, floor + 0.063), (0.571, 0.031, 0.123))
        m.box("brassThread", (x + s * 0.291, d, floor + 0.123), (0.033, 1.33, 0.009))
        m.box("brassThread", (x, d + s * 0.661, floor + 0.123), (0.573, 0.031, 0.009))
        m.box("ormolu", (x - 0.317, d + s * 0.461, floor + 0.071), (0.013, 0.087, 0.057))
        m.box("bronze", (x + 0.301, d + s * 0.473, floor + 0.131), (0.051, 0.091, 0.051))
    m.box("lacquer", (x + 0.311, d, floor + 0.451), (0.043, 1.33, 0.641))
    m.box("oldLinen", (x + 0.287, d, floor + 0.451), (0.011, 1.231, 0.561))
    for i in range(5):
        r = 0.071 + 0.017 * i
        m.rim("ormolu", (x + 0.281, d, floor + 0.461), r, 0.0027, sides=51, angle=pi / 2)
    for j in range(6):
        y = d - 0.529 + j * 0.207
        if j:
            m.box("walnut", (x, d - 0.631 + j * 0.207, floor + 0.117), (0.563, 0.011, 0.123))
        fluted(
            m,
            x + 0.137,
            y,
            floor + 0.067,
            ("lakeGlaze", "pearlGlaze", "porcelain")[j % 3],
            rng.uniform(1.191, 1.71),
        )
        for i in range(3):
            mid = Vector((x - 0.129, y + 0.047 * (i - 1), floor + 0.073))
            stem = mid + Vector((-0.097, 0.0, 0.011))
            end = mid + Vector((0.101, rng.uniform(-0.011, 0.011), 0.013))
            m.pole("sandFlax", stem, end, 0.017, 0.011, sides=11)
            for k in range(4):
                t = tau * k / 4
                m.pole(
                    "sandFlax", end, end + Vector((0.049, 0.011 * cos(t), 0.011 * sin(t))), 0.0067, 0.0009, sides=6
                )
            m.pole("redFelt", mid, mid + Vector((0.017, 0.0, 0.001)), 0.019, sides=13)
    light("Camp | case lamp", (x - 0.29, d + 0.427, z + 1.77), 0.67, color=AMBER)
