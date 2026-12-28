"""Two long runners keep the lids supported as the boxes open.
The contents are deliberately unnamed. Their colours distinguish the
two packets in the tracking shot, without specifying a prescription.
"""

from math import cos, sin, tau
from random import Random

from mathutils import Vector

from felines import rigid
from garment import smooth
from geometry import Model
from movement import FPS, joint
from palm_fit import on_palm
from yaochi_brazier import bench, jars

END = 17
Z = 9.37
X, Y = 4.83, 6.713
LIU = Vector((X, Y, Z - 0.00371))
TOP = Z + 0.924
FLOOR = Vector((X, Y, Z))
TOUCH = TOP + 0.153
SLIDE = 0.161
DATES = {-1: (1.21, 2.71), 1: (4.83, 6.47)}
BOXES = {s: Vector((X + s * 0.237, Y - 0.559, TOP)) for s in DATES}


def distance(side, t):
    return SLIDE * smooth(*DATES[side], t)


def tab(side, t):
    centre = BOXES[side]
    return Vector((centre.x, centre.y + 0.083 - distance(side, t), TOUCH))


def leaf(m, centre, theta, length, width, lift, key="jadeLine"):
    along = Vector((cos(theta), sin(theta), 0))
    across = Vector((-sin(theta), cos(theta), 0))
    previous = None
    for k in range(13):
        u = k / 12
        depth = sin(u * 3.14159)
        half = width * (0.017 + depth**0.891)
        p = centre + along * (u * length) + Vector((0, 0, lift * u + 0.003 * depth))
        row = []
        for j in range(-2, 3):
            q = p + across * half * (j / 2 + 0.13 * depth)
            q.z += 0.0023 * (1 - abs(j) / 2) * depth
            row.append(m.mapped(q, u, j / 4 + 0.5))
        if previous:
            m.band(key, previous, row, smooth=True)
        previous = row
    m.cable(
        "celadon",
        [
            centre,
            centre + along * length * 0.47 + Vector((0, 0, 0.0054 + lift * 0.47)),
            centre + along * length + Vector((0, 0, lift)),
        ],
        0.00057,
        end_radius=0.00017,
        sides=5,
    )


def specimens(m, base, s, rng):
    if s < 0:
        for k in range(4):
            p = base + Vector((-0.063, -0.051 + k * 0.033, 0.0011 + k * 0.0013))
            leaf(m, p, rng.uniform(-0.131, 0.117), 0.147, 0.019, 0.009, "jade" if k % 2 else "jadeLine")
            leaf(m, p + Vector((0.019, 0.003, 0.007)), rng.uniform(-0.19, 0.257), 0.096, 0.014, 0.011)
        for k in range(21):
            p = base + Vector((-0.093 + rng.random() * 0.021, -0.061 + 0.0061 * k, 0.0027))
            m.cushion("gilt", p, (0.0037, 0.0041, 0.0033), sides=7, loops=4)
    else:
        for k in range(7):
            x = -0.087 + 0.029 * k
            basepoint = base + Vector((x, 0.046, 0.01))
            line = [
                basepoint + Vector((0.0051 * sin(k + 0.7 * j), -0.0111 * j, 0.003 * sin(k + j * 0.93)))
                for j in range(9)
            ]
            m.cable("plumStem", line, 0.009, end_radius=0.003, sides=12)
            for i in range(4):
                m.cable(
                    "sienna",
                    [
                        line[i + 4],
                        line[i + 4] + Vector((0.003, -0.007, 0.007)),
                        line[i + 4] + Vector((0.009, -0.021, 0.01)),
                    ],
                    0.0013,
                    end_radius=0.00043,
                    sides=5,
                )
            for j in range(5):
                a = tau * j / 5
                m.cushion(
                    "plumPetal",
                    basepoint + Vector((0.006 * cos(a), 0.008 * sin(a), 0.008)),
                    (0.0053, 0.0047, 0.0051),
                    sides=8,
                    loops=5,
                )


def case(m, anchor, s):
    x, y, z = anchor
    m.box("jade", (x, y, z + 0.014), (0.253, 0.213, 0.027))
    m.box("mulberry", (x, y, z + 0.031), (0.237, 0.189, 0.009))
    for k in (-1, 1):
        m.box("celadon", (x, y + k * 0.096, z + 0.049), (0.234, 0.014, 0.063))
        m.box("gold", (x, y + k * 0.103, z + 0.063), (0.234, 0.0027, 0.0061))
        m.box("celadon", (x + k * 0.124, y - 0.071, z + 0.061), (0.012, 0.355, 0.119))
        m.box("jade", (x + k * 0.117, y - 0.072, z + 0.093), (0.0071, 0.354, 0.013))
        m.box("gold", (x + k * 0.126, y - 0.073, z + 0.121), (0.007, 0.353, 0.0021))
        for j in range(5):
            m.cushion(
                "jade",
                (x + k * 0.13, y - 0.203 + 0.063 * j, z + 0.059),
                (0.004, 0.017, 0.016),
                loops=7,
                sides=12,
            )
    specimens(m, Vector((x, y, z + 0.035)), s, Random(f"Runners {s}"))


def top(s, *, opened):
    pos = BOXES[s]
    m = Model(f"Medicine chest | lid {s:+}")
    m.box("celadon", (0, 0, 0.107), (0.231, 0.209, 0.014))
    for k in (-1, 1):
        m.box("jade", (k * 0.103, 0, 0.114), (0.0043, 0.19, 0.0021))
        m.box("gold", (0, k * 0.091, 0.115), (0.209, 0.0019, 0.0011))
    m.hoop("gold", (0, -0.021, 0.115), 0.053, 0.0011, sides=58)
    for j in range(6):
        mid = tau * j / 6
        loop = []
        for k in range(23):
            a = tau * k / 23
            r = 0.027 + 0.021 * cos(a)
            b = mid + 0.291 * sin(a)
            loop.append((r * cos(b), -0.021 + r * sin(b), 0.115))
        m.cable("jade", loop, 0.0017, sides=6, closed=True)
    m.cushion("gold", (0, -0.021, 0.115), (0.0073, 0.0073, 0.0027), sides=13, loops=6)
    # A low push tab on the edge nearest Liu. Its face is the finger datum.
    m.box("jade", (0, 0.073, 0.139), (0.083, 0.02, 0.05))
    m.box("gold", (0, 0.072, 0.164), (0.084, 0.019, 0.0023))
    m.box("brassThread", (0, 0.073, 0.127), (0.086, 0.021, 0.0037))
    if opened:
        rigid(m, pos - Vector((0, distance(s, END), 0)), 0, 1)
        return
    keys = [(k / FPS, (0, -distance(s, k / FPS), 0), (0, 0, 0)) for k in range(1 + END * FPS)]
    slide = joint(f"Medicine chest | runner {s:+}", pos, keys)
    rigid(m, pos, 0, 1, slide)


def table(*, opened=False):
    m = Model("Medicine chest | bench")
    bench(m, X, Y - 0.669, Z, 1.583, 0.681, TOP - Z, Random("workbench"))
    for side in DATES:
        case(m, BOXES[side], side)
        top(side, opened=opened)
    for j in range(3):
        jars(m, X + 0.519 + 0.089 * j, Y - 0.871 + 0.143 * (j % 2), TOP, 0.061 + j * 0.009, True)
    m.build()


def saucer(side, palm):
    if side < 0:
        return None
    m = Model("Dan Bai | sample")
    m.lathe(
        "celadon",
        (0, 0, 0),
        [
            (0.011, 0),
            (0.043, 0.001),
            (0.049, 0.007),
            (0.081, 0.019),
            (0.083, 0.027),
            (0.077, 0.031),
            (0.071, 0.027),
            (0.061, 0.017),
            (0.031, 0.009),
            (0.001, 0.009),
        ],
        sides=46,
    )
    m.hoop("gold", (0, 0, 0.029), 0.079, 0.0021, sides=57)
    for j in range(6):
        a = tau * j / 6
        leaf(m, Vector((0, 0, 0.011 + j * 0.0009)), a, 0.063, 0.013, 0.011)
    m.cushion("mulberry", (0, 0, 0.023), (0.014, 0.016, 0.009), sides=15, loops=8)
    return on_palm(palm, m)
