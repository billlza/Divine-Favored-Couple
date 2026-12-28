"""The large relief and small motifs on the pillar share the same fluted profile."""

from math import cos, pi, sin, tau

from geometry import Model, light
from sight_marks import PILLAR
from stonework import ring_seal


def pillar():
    x, y, z = PILLAR
    m = Model("Ascent | plinth")
    last = 0.0
    for h, r, s, stone in (
        (0.147, 1.913, 1.887, "wet"),
        (0.293, 1.69, 1.673, "pale"),
        (0.341, 1.511, 1.51, "bronze"),
        (0.447, 1.413, 1.331, "blackSteel"),
        (0.673, 1.313, 0.967, "wet"),
        (0.731, 0.963, 0.871, "bronze"),
    ):
        m.pole(stone, (x, y, z + last), (x, y, z + h), r, s, sides=48)
        last = h
    for r, h in ((1.787, 0.153), (1.53, 0.297), (1.133, 0.591)):
        m.hoop("gilt", (x, y, z + h), r, 0.017, sides=91)
    ring_seal(m, (x, y, z + 0.344), 1.487, count=9, key="jade")
    m.build()

    m = Model("Ascent | fluted column")
    top = 10.71

    def point(a, h, extra=0.0):
        r = 0.851 - 0.143 * sin(pi * (h - 0.69) / (top - 0.69)) + 0.013 * cos(a * 24.0) + extra
        return x + cos(a) * r, y + sin(a) * r, z + h

    last = None
    for i in range(87):
        h = 0.701 + (top - 0.701) * i / 86
        row = [m.point(point(tau * j / 144, h)) for j in range(144)]
        if last:
            m.smooth.extend(range(len(m.faces), len(m.faces) + len(last)))
            m.join("lakeGlaze" if i % 13 else "bronze", last, row)
        last = row
    for j in range(12):
        a = tau * j / 12
        for s in (-1, 1):
            # Reflected vines enclose tapering, voided lotus petals.
            arc = []
            for k in range(239):
                t = k / 238
                h = 0.721 + 9.941 * t
                theta = a + s * (0.039 + 0.167 * sin(5 * pi * t) ** 2)
                arc.append(point(theta, h, 0.027))
            m.cable("bronze", arc, 0.027, sides=7)
            m.cable(
                "gilt", [point(a + s * 0.237, 0.73 + 9.97 * k / 87, 0.023) for k in range(88)], 0.0097, sides=5
            )
            for k in range(5):
                line = []
                for i in range(39):
                    t = i / 38
                    phi = a + s * 0.127 * sin(t * pi) ** 0.77
                    line.append(point(phi, 1.071 + k * 1.983 + t * 1.317, 0.071))
                m.cable("jade", line, 0.021, sides=6, end_radius=0.009)
        for k in range(5):
            centre = point(a, 1.653 + k * 1.983, 0.057)
            m.cushion("silverline", centre, (0.041, 0.041, 0.13), loops=8, sides=9)
    for i in range(6):
        h = 0.817 + i * 1.933
        radius = point(0.0, h)[0] - x + 0.067
        for delta in (-0.057, 0.057):
            m.hoop("bronze", (x, y, z + h + delta), radius, 0.031, sides=67)
        m.hoop("gilt", (x, y, z + h), radius, 0.017, sides=71)
    m.pole("bronze", (x, y, z + top - 0.137), (x, y, z + top + 0.231), 0.917, 1.261, sides=51)
    m.pole("blackSteel", (x, y, z + top + 0.231), (x, y, z + top + 0.413), 1.291, 1.177, sides=39)
    for k in range(12):
        a = tau * k / 12
        m.cable(
            "bronze",
            [point(a, top + 0.413 + i / 12, 0.143 + 0.27 * sin(i * pi / 12) - 0.043 * i) for i in range(13)],
            0.103,
            sides=13,
            end_radius=0.037,
        )
    m.cushion("sealBlue", (x, y, z + top + 0.831), (0.491, 0.491, 0.743), sides=23, loops=21)
    m.build()
    for i in range(7):
        a = tau * i / 7
        light(
            "Ascent | casting", (x + 1.79 * cos(a), y + 1.79 * sin(a), z + 1.217), 2.27, color=(1.0, 0.637, 0.27)
        )
    light("Ascent | crown", (x, y, z + top + 1.171), 6.47, color=(0.413, 0.717, 1.0))
