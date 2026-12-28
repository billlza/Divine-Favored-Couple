"""Twelve columns and an unfolding celestial dial (283–284).
The four concentric registers grow at different rates. Their teeth
remain aligned with the chain stations while the inside wheels turn.
"""

from math import cos, sin, tau

from geometry import Model
from lake_cliffs import CENTRE, UP, station
from lake_companions import END, ZERO
from mathutils import Vector
from movement import bind, joint
from stonework import ring_seal

DISC = Vector((CENTRE.x, CENTRE.y, 37.4))


def column(i):
    top, out = station(i)
    root = top + 1.107 * out
    height = DISC.z - root.z
    side = UP.cross(out)
    m = Model(f"Seal | ascent {i:02}")
    start = 5.08 + (i % 3) * 0.157
    for j in range(3):
        last = None
        sign = j - 1
        for k in range(65):
            v = k / 64
            twist = 9.317 * v + 0.781 * i
            span = (0.157 + 0.483 * v * v) * sign
            path = root + UP * (v * height) + span * (cos(twist) * side + sin(twist) * out)
            radius = (0.081 if not sign else 0.027) * (1 - v * 0.46)
            row = [
                m.mapped(path + radius * (cos(a * tau / 6) * out + sin(a * tau / 6) * side), start + 0.03 * j, v)
                for a in range(6)
            ]
            if last:
                m.join("dawnRay", last, row)
            last = row
    m.build()


def seal():
    for i in range(12):
        column(i)

    for j, (radius, when, turn) in enumerate(
        ((45.107, 6.31, 0), (35.813, 6.72, 0.417), (21.771, 7.143, -1.308), (8.311, 7.391, 2.711))
    ):
        h = DISC.z - j * 0.237
        centre = Vector((DISC.x, DISC.y, h))
        dial = Model(f"Seal | wheel {j}")
        ring_seal(dial, centre, radius, key="sunLink", count=24 if j < 2 else 12)
        for i in range(12):
            a = tau * i / 12
            ray = Vector((sin(a), cos(a), 0))
            tangent = ray.cross(UP)
            if j == 0:
                ring_seal(dial, centre + ray * radius, 1.374, key="gilt", count=8)
            # An unbroken line through the outer ring with paired capillaries.
            outer = centre + ray * (radius * 0.781)
            inner = centre + ray * (radius * (0.49 if j == 1 else 0.367))
            for s in (-1, 1):
                dial.cable(
                    "gilt",
                    [
                        outer + s * 0.074 * tangent,
                        outer.lerp(inner, 0.338) + s * 0.477 * tangent,
                        outer.lerp(inner, 0.676) + s * 0.271 * tangent,
                        inner,
                    ],
                    0.057,
                    sides=4,
                )
            for k in range(3):
                x = 0.0273 * k + 0.635
                width = radius * (0.027 + 0.019 * cos(7.247 * i + j + k))
                u = centre + ray * radius * x
                dial.pole("sunLink", u - width * tangent, u + width * tangent, 0.047, sides=5)
        axle = joint(
            f"Seal | unfolding {j}",
            centre,
            [
                (0, (0, 0, 0.81), ZERO),
                (when, (0, 0, 0.81), ZERO),
                (when + 1.167, ZERO, (0, 0, 0.317 * turn)),
                (13.421, (0, 0, 0.16), (0, 0, 0.713 * turn)),
                (END, ZERO, (0, 0, turn)),
            ],
            appearance=(when, when + 1.231, END, END),
        )
        bind(dial.build(), axle)
