"""Fitted sliding door, lattice and a braided mat in the meditation room.
The near face of the pull is the hand solver's datum, in world metres.
"""

from math import cos, pi, sin, tau

from mathutils import Vector

from craft import lantern, screen
from geometry import Model, light
from meditation import FIRST_LIGHT as Z
from meditation import ROOM
from movement import FPS, bind, joint
from quiet_study import furnishings

LEAF_X = 4.183
JAMB = 105.411
RUN = 1.32
PULL = Vector((LEAF_X - 0.157, JAMB + RUN + 0.071, Z + 1.217))
RADIUS = 0.0167
MAT = 6.017


def cushion(x=MAT, y=ROOM, floor=Z):
    mat = Model("Stillness | rush cushion")
    mat.put(
        "rug",
        (x, y, floor),
        (0, 0, 1),
        [(0.953, 0.001), (1.013, 0.016), (1.037, 0.051), (1.029, 0.077), (0.997, 0.0905)],
        sides=96,
    )
    mat.build()
    trim = Model("Stillness | bound edge")
    for h, r in ((0.013, 1.011), (0.067, 1.031), (0.089, 0.997)):
        trim.hoop("bronze", (x, y, floor + h), r, 0.0047, sides=123)
    for s in (-1, 1):
        braid = []
        for j in range(539):
            a = j * tau / 539
            radius = 1.04 + s * 0.0031 * cos(46 * a)
            braid.append((x + radius * cos(a), y + radius * sin(a), floor + 0.043 + s * 0.011 * sin(46 * a)))
        trim.cable("cedar" if s < 0 else "gold", braid, 0.0063, closed=True)
    trim.build()


def sliding(shifts):
    panel = Model("Stillness | silk and lattice")
    x = LEAF_X
    a = JAMB + RUN
    mid = a + 0.727
    panel.box("linen", (x, mid, Z + 1.268), (0.043, 1.431, 2.51))
    for u in (0.039, 1.417):
        panel.box("walnut", (x, a + u, Z + 1.269), (0.093, 0.077, 2.519))
        panel.box("bronze", (x - 0.048, a + u, Z + 1.273), (0.005, 0.007, 2.431))
    for h in (0.061, 0.71, 2.453):
        panel.box("walnut", (x, mid, Z + h), (0.087, 1.413, 0.078))
    panel.box("elm", (x, mid, Z + 0.381), (0.061, 1.36, 0.521))
    for i in range(12):
        panel.box("walnut", (x - 0.031, mid + 0.111 * (i - 5.5), Z + 1.571), (0.019, 0.016, 1.671))
    for k in range(8):
        h = Z + 1.577 + 0.223 * (k - 3.5)
        panel.box("walnut", (x - 0.031, mid, h), (0.021, 1.347, 0.016))
        if k in (0, 6):
            for j in range(5):
                y = mid + 0.222 * (j - 2)
                for s in (-1, 1):
                    for u in (-1, 1):
                        panel.pole(
                            "bronze",
                            (x - 0.046, y + s * 0.107, h + 0.111),
                            (x - 0.046, y, h + 0.111 + u * 0.107),
                            0.007,
                            sides=6,
                        )
    # The two bosses are clear of the fingers even in the first pull.
    for s in (-1, 1):
        pos = PULL + Vector((0, 0, s * 0.181))
        panel.pole("bronze", pos, pos + Vector((0.139, 0, 0)), 0.019, sides=11)
        panel.put(
            "bronze",
            pos,
            (1, 0, 0),
            [(0.053, 0.093), (0.059, 0.101), (0.057, 0.121), (0.043, 0.127)],
            sides=24,
        )
        panel.cushion("jade", (pos.x - 0.007, pos.y, pos.z), (0.019, 0.019, 0.031), sides=16)
    panel.pole("bronze", PULL - Vector((0, 0, 0.181)), PULL + Vector((0, 0, 0.181)), RADIUS, sides=28)
    hinge = joint("Stillness | door", PULL, [(i / FPS, (0, dy, 0), (0, 0, 0)) for i, dy in enumerate(shifts)])
    bind(panel.build(), hinge)


def window(m, x, y):
    # An open round window. A real opening keeps distant bamboo in parallax.
    h = Z + 1.49
    radius = 1.271
    for s in (-1, 1):
        for band in range(38):
            corners = []
            for j in (band, band + 1):
                a = pi * (j / 38 - 0.5)
                u = y + radius * sin(a)
                corners.extend([(x, u, h + s * 1.597), (x, u, h + s * radius * cos(a))])
            ids = [m.point(corners[j]) for j in (0, 1, 3, 2)]
            m.face("putty", *(ids[::-1] if s < 0 else ids))
        m.box("putty", (x, y + s * 2.153, h), (0.113, 1.77, 3.193))
        m.box("walnut", (x - 0.079, y + s * 1.771, h), (0.19, 0.177, 3.227))
    for u, r, key in ((-0.039, 1.261, "walnut"), (-0.093, 1.223, "bronze"), (0.037, 1.281, "walnut")):
        m.rim(
            key, (x + u, y, h), r, 0.057 if key == "walnut" else 0.013, vertical=True, angle=pi / 2, sides=93
        )
    for s in (-1, 1):
        for i in range(4):
            d = 1.19 - i * 0.091
            half = (radius**2 - d**2) ** 0.5
            m.pole("walnut", (x, y + s * d, h - half), (x, y + s * d, h + half), 0.019, sides=7)
        for i in range(3):
            d = 1.19 - i * 0.086
            half = (radius**2 - d**2) ** 0.5
            m.pole("walnut", (x, y - half, h + s * d), (x, y + half, h + s * d), 0.019, sides=7)


def chamber():
    cushion()
    furnishings()
    m = Model("Stillness | lined chamber")
    x = LEAF_X + 0.173
    for a, b in ((ROOM - 3.01, JAMB), (JAMB + RUN, ROOM + 3.01)):
        m.box("panel", (x, (a + b) * 0.5, Z + 1.63), (0.123, b - a, 3.27))
        screen(m, x - 0.073, (a + b) * 0.5, Z + 0.031, b - a - 0.04, 0.047, 2.91, pi / 2, "walnut")
    m.box("walnut", (x, ROOM, Z + 2.651), (0.17, 6.03, 0.243))
    m.box("putty", (x, ROOM, Z + 3.217), (0.139, 6.03, 1.017))
    for h in (0.004, 2.549):
        m.box("bronze", (LEAF_X, JAMB + 1.407, Z + h), (0.141, 2.881, 0.008))
    for s in (-1, 1):
        y = ROOM + 3.1 * s
        m.box("panel", (6.173, y, Z + 1.833), (3.87, 0.157, 3.671))
        m.box("walnut", (6.173, y - 0.093 * s, Z + 0.263), (3.93, 0.129, 0.521))
        m.box("ebony", (6.173, y - 0.093 * s, Z + 2.917), (3.93, 0.131, 0.113))
        for j in range(5):
            m.box("walnut", (4.373 + j * 0.91, y - 0.107 * s, Z + 1.787), (0.113, 0.173, 3.617))
        lantern(m, (7.443, ROOM + s * 1.871, Z + 1.873), 0.681, shade="lamp", illuminated=True)
    m.box("ebony", (6.173, ROOM, Z + 3.681), (4.071, 6.337, 0.141))
    for j in range(12):
        m.box("cedar", (6.173, ROOM + 0.51 * (j - 5.5), Z + 3.52), (3.937, 0.087, 0.193))
    window(m, 8.037, ROOM)
    m.box("walnut", (8.037, ROOM, Z + 3.413), (0.181, 6.127, 0.53))
    m.build()
    light("Stillness | moonlight", (6.97, ROOM + 0.91, Z + 2.071), 2.913, color=(0.591, 0.971, 1.517))
    light(
        "Stillness | soft reflection",
        (5.013, ROOM - 0.709, Z + 1.821),
        2.13,
        color=(1.317, 1.013, 0.791),
        landmark=True,
    )
    light("Stillness | skylight", (2.913, 103.67, Z + 2.91), 2.891, color=(0.681, 0.937, 1.33))
