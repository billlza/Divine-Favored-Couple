"""Suspended timber deck over the forest cleft. Rails and crossbeams
share the bend and sag of the footpath, including the anchor landings.
"""

from math import cos, sin, tau

from geometry import Model
from mathutils import Vector

NEAR = -45
FAR = -25
UP = Vector((0.0, 0.0, 1.0))


def corner(p, s, d, offset=0.0):
    return Vector((p.edge(d, s) + s * offset, d, p.elevation(d)))


def main_cable(m, p, s):
    def place(d):
        k = (d - NEAR) / (FAR - NEAR)
        return corner(p, s, d, 0.237) + UP * (1.347 + 6.141 * (k - 0.5) ** 2)

    for j in range(3):
        lay = []
        for i in range(613):
            d = NEAR + (FAR - NEAR) * i / 612
            phi = (j / 3 + 32 * i / 612) * tau
            lay.append(place(d) + Vector((0.028 * sin(phi), 0.0, 0.028 * cos(phi))))
        m.cable("hemp" if j else "walnut", lay, 0.0267, sides=6)
    for i in range(21):
        d = NEAR + i
        at = place(d)
        foot = corner(p, s, d, 0.237) - UP * 0.21
        m.pole("iron", foot, at, 0.019, sides=7)
        m.pole("bronze", foot, foot + UP * 0.411, 0.057, sides=8)
        for k in range(3):
            m.rim("bronze", at + Vector((0.0, (k - 1) * 0.039, 0.0)), 0.061, 0.0117, sides=11)
        m.pole("walnut", foot, foot + UP * 1.247, 0.047, sides=8)
    for h, r, key in ((1.013, 0.057, "walnut"), (0.471, 0.027, "hemp"), (0.149, 0.037, "hemp")):
        line = [corner(p, s, a, 0.237) + UP * h for a, b in p.bands(NEAR, FAR, 0.231)]
        line.append(corner(p, s, FAR, 0.237) + UP * h)
        m.cable(key, line, r, sides=8)
    for d in (NEAR, FAR):
        foot = corner(p, s, d, 0.237)
        top = foot + 2.946 * UP
        m.pole("cedar", foot - 0.91 * UP, top, 0.193, 0.164, sides=11)
        for dh in (-0.027, 0.361, 1.091, 2.713, 2.91):
            m.pole("iron", foot + dh * UP, foot + (dh + 0.079) * UP, 0.197, sides=12)
        anchor = corner(p, s, d + (-4.31 if d == NEAR else 4.31), 0.814)
        m.pole("hemp", top, anchor, 0.061, sides=8)
        m.cushion("bronze", top + UP * 0.077, (0.147, 0.137, 0.159), sides=11)
        m.pole("shale", anchor - 0.391 * UP, anchor + 0.537 * UP, 0.167, sides=8)


def suspension(p, rng):
    m = Model("Pass | timber, plaited hand ropes and stirrups")
    for s in (-1, 1):
        main_cable(m, p, s)
    for i, (a, b) in enumerate(p.bands(NEAR, FAR, 0.267)):
        u = (a + b) / 2
        low = min(p.elevation(a), p.elevation(b))

        def board(width, gap, lift, a=a, b=b):
            return [
                corner(p, s, d, width) + UP * lift
                for s, d in ((-1, a + gap), (1, a + gap), (1, b - gap), (-1, b - gap))
            ]

        # The seam is an inlaid strip, with a solid crosswise beam below.
        m.slab("ebony", board(0.339, 0.0, -0.024), low - 0.193, bevel=0.013)
        m.slab(rng.choice(("cedar", "cedar", "walnut")), board(0.413, 0.0041, 0.0), low - 0.117, bevel=0.009)
        for s in (-1, 1):
            bolt = corner(p, s, u, 0.073)
            m.pole("iron", bolt - 0.019 * UP, bolt + 0.0031 * UP, 0.028, sides=7)
            m.cushion("bronze", bolt + 0.004 * UP, (0.011, 0.011, 0.006), sides=7, loops=4)
            m.pole("chestnut", corner(p, s, a) - UP * 0.193, corner(p, s, b) - UP * 0.193, 0.143, sides=7)
        if not i % 4:
            m.pole(
                "cedar", corner(p, -1, u, 0.633) - UP * 0.257, corner(p, 1, u, 0.633) - UP * 0.257, 0.124, sides=8
            )
    m.build()
