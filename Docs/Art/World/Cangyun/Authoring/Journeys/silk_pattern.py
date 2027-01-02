"""A folded panel hung over a small frame on the needlework desk.

Every stitch is laid in the chart of the same piece of silk. A turned
top leads around the rail to the back. The folded hem hides the return.
"""

from math import cos, pi, sin, sqrt, tau

from embroidery_desk import TOP, X, Y
from garment import smooth
from geometry import Model
from mathutils import Vector

PANEL = "Pattern | the turned edge"
FRAME = "Pattern | folding stand"
GREEN = "Pattern | green shell"
MARK = "Pattern | the second question"
CENTRE = Vector((X, Y, TOP + 0.513))
UP = Vector((0, -0.47, 0.8827)).normalized()
NORMAL = Vector((0, UP.z, -UP.y))
RIGHT = Vector((1, 0, 0))
ROLL = 0.022
RISE = 0.171
AXLE = CENTRE + RISE * UP - ROLL * NORMAL


def swatch(u, v, lift=0.0):
    edge = smooth(0.109, 0.203, abs(u))
    loose = 1.0 - smooth(0.071, RISE, v)
    pleat = (
        0.0023 * sin(53 * u - 9 * v) + 0.0013 * sin(103 * u + 12 * v)
        + edge * (0.0073 * sin(117 * u + 11 * v) + 0.0031 * cos(189 * u - 7 * v))
    )
    return CENTRE + RIGHT * u + UP * v + NORMAL * (loose * pleat + lift)


def mount():
    m = Model(FRAME)
    for side in (-1, 1):
        p = AXLE + side * 0.243 * RIGHT
        m.box("walnut", (p.x, Y, TOP + 0.013), (0.043, 0.473, 0.026))
        for d in (-0.201, 0.201):
            foot = Vector((p.x, Y + d, TOP + 0.026))
            m.pole("elm", foot, p, 0.0117, sides=13)
            m.pole("bronze", foot, foot.lerp(p, 0.071), 0.0127, sides=13)
        m.pole("gold", p + side * 0.013 * RIGHT, p + side * 0.019 * RIGHT, 0.023, sides=17)
        m.cushion("jade", p + side * 0.02 * RIGHT, (0.007, 0.016, 0.016), sides=17)
    m.pole("walnut", AXLE - RIGHT * 0.257, AXLE + RIGHT * 0.257, ROLL - 0.001, sides=33)
    m.build()


def silk():
    m = Model(PANEL)
    across = [-0.209 + 0.418 * i / 108 for i in range(109)]
    last = None

    def join(edge, height, key):
        nonlocal last
        row = [m.mapped(edge(u), 3.17 * u, 3.17 * height) for u in across]
        if last is not None:
            m.band(key, row, last, smooth=True)
        last = row

    for i in range(98):
        v = -0.237 + 0.408 * i / 97
        join(lambda u, height=v: swatch(u, height), v, "tideWeave" if i in (2, 3, 6) else "frostBrocade")
    for i in range(1, 24):
        angle = pi * i / 23
        point = AXLE + ROLL * (NORMAL * cos(angle) + UP * sin(angle))
        join(lambda u, base=point: base + RIGHT * u, RISE + angle * ROLL, "frostBrocade")
    for i in range(1, 38):
        drop = 0.351 * i / 37
        join(lambda u, h=RISE - drop: swatch(u, h, -2 * ROLL), RISE + pi * ROLL + drop, "frostBrocade")
    for s in (-1, 1):
        for k, u in enumerate((0.193, 0.201, 0.208)):
            edge = [swatch(s * u, -0.237 + 0.408 * j / 93, 0.00053) for j in range(94)]
            m.cable("tideWeave" if k != 1 else "brassThread", edge, 0.001 if k == 2 else 0.00063)
    for v in (-0.237, -0.218):
        m.cable("tideWeave", [swatch(u, v, 0.00043) for u in across], 0.0013)
    m.build()


def outline(m, key, uv, radius, h, closed=False):
    m.cable(key, [swatch(u, v, h) for u, v in uv], radius, sides=7, closed=closed)


def ring(m, key, x, y, rx, ry, radius, h):
    outline(m, key, [
        (x + rx * cos(tau * i / 79), y + ry * sin(tau * i / 79)) for i in range(79)
    ], radius, h, True)


def satin(m, x, y, rx, ry, tilt, colors, h=0.00073):
    """Parallel satin stitches, with the ridge following the bias of the shell."""
    rows = round(ry / 0.00113)
    for j in range(rows):
        f = (j + 0.5) / rows
        width = rx * sqrt(4 * f * (1 - f))
        pts = []
        for i in range(17):
            t = i / 16
            u, v = width * (2 * t - 1), ry * (2 * f - 1)
            pts.append(swatch(x + u * cos(tilt) - v * sin(tilt),
                              y + v * cos(tilt) + u * sin(tilt), h + 0.0013 * sin(pi * t)))
        m.cable(colors[j % len(colors)], pts, 0.00123, sides=6)


def turtle():
    m = Model(GREEN)
    for flank in (-1, 1):
        for foot in (-1, 1):
            satin(m, flank * 0.077, -0.027 + foot * 0.051, 0.019, 0.009,
                  flank * foot * 0.67, ("jade", "pineStitch"))
    satin(m, 0, 0.051, 0.019, 0.0247, 0.23, ("pineStitch", "springStitch"))
    for u in (-0.009, 0.009):
        ring(m, "deepBand", u, 0.056, 0.00183, 0.00171, 0.00161, 0.0033)
    satin(m, 0, -0.027, 0.093, 0.071, -0.171, ("pineStitch", "springStitch", "springStitch"))
    ring(m, "jade", 0, -0.027, 0.093, 0.071, 0.0023, 0.002)
    ring(m, "jadeLine", 0, -0.027, 0.081, 0.061, 0.00137, 0.0031)
    for j in range(6):
        angle = (j + 0.5) * tau / 6
        spoke = [(0.081 * cos(angle) * r, -0.027 + 0.061 * sin(angle) * r)
                 for r in (0.391, 0.53, 0.71, 0.89, 1)]
        outline(m, "pineStitch", spoke, 0.0017, 0.0037)
        outline(m, "jadeLine", [(0.0317 * cos(a), -0.027 + 0.0239 * sin(a))
                 for a in (angle, angle + tau / 6)], 0.0015, 0.0033)
    m.build()
    m = Model(MARK)
    for j in range(11):
        f = j / 10
        points = []
        for i in range(39):
            t = i / 38
            u = -0.013 + 0.079 * t
            v = 0.085 + 0.017 * sin(4.71 * t) + (f - 0.5) * 0.022 * (1 - t * t)
            points.append(swatch(u, v, 0.00127 + 0.0023 * sin(pi * f) * (1 - t)))
        m.cable("cerise" if j % 4 else "redFelt", points, 0.00141, sides=7, end_radius=0.00061)
    outline(m, "pineStitch", [(-0.011, 0.087), (-0.022, 0.085), (-0.036, 0.093)], 0.00213, 0.0019)
    m.build()


def folded_gift():
    mount()
    silk()
    turtle()
