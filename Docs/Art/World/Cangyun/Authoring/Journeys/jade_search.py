"""Track one nephrite pendant between two sets of fingers and the
real hook below the mirror. Coordinates are in the ruined court.
"""

from math import cos, pi, sin, tau

from mathutils import Vector

from arm_ik import UP
from felines import rigid
from garment import smooth
from geometry import Model
from movement import FPS, joint

LEVEL = 18.813
END = 20
CONTACT = 6.5
RECEIVE = 16.75
THREAD = 10.375
UNHOOK = 14.0
CHEN = Vector((4.377, 3.741, LEVEL))
YUN = Vector((4.377, 4.741, LEVEL - 0.00373))
MIRROR = Vector((4.561, 4.131, LEVEL + 1.51))
START = Vector((4.14, 4.457, LEVEL + 1.327))
EXCHANGE = Vector((4.117, 4.241, LEVEL + 1.393))
LOOP = Vector((4.422, 4.131, LEVEL + 1.343))
CLOSE = Vector((4.275, 4.131, LEVEL + 1.352))
GRIP = 0.251
LACE = 0.078
PIN = LOOP + UP * 0.0064
TIMES = tuple(k / FPS for k in range(round(END * FPS) + 1))


def arc(a, b, u, lift):
    return a.lerp(b, u) + UP * (lift * sin(pi * u))


def jewel(t):
    if t < CONTACT or t > RECEIVE:
        extend = smooth(3.677, 5.771, t) - smooth(17.61, 19.731, t)
        return arc(START, EXCHANGE, extend, 0.029)
    turn = smooth(7.31, 8.917, t) - smooth(15.13, 15.817, t)
    push = smooth(8.917, 9.97, t) - smooth(14.417, 15.13, t)
    settle = smooth(9.97, THREAD, t) - smooth(UNHOOK, 14.417, t)
    goal = arc(EXCHANGE, CLOSE, turn, 0.039)
    return goal.lerp(LOOP + UP * 0.009, push) - UP * 0.009 * settle


def reflect(t):
    rest = Vector((4.897, 4.047, LEVEL + 1.293))
    raise_hand = smooth(6.857, 8.693, t) - smooth(16.317, 19.137, t)
    return arc(rest, MIRROR, raise_hand, 0.041)


def handle(m, p, h, key):
    a = p - UP * h
    b = p + UP * h
    m.pole(key, a, b, 0.01437, sides=28)
    for side in (-1, 1):
        m.hoop("gold", p + side * UP * (h - 0.0017), 0.01397, 0.00049, sides=25)


def medallion():
    m = Model("Search | carved pendant")
    # The small loop fits through the fingers as Baiyu lets go.
    m.rim("gold", LOOP, 0.011, 0.00151, angle=pi / 2, sides=43)
    handle(m, LOOP - UP * LACE, 0.059, "seaThread")
    handle(m, LOOP - UP * GRIP, 0.061, "seaThread")
    mid = LOOP - UP * 0.163
    m.pole("gold", LOOP - UP * 0.0089, LOOP - UP * 0.214, 0.0043, sides=13)
    m.rim("gold", mid, 0.035, 0.00241, angle=pi / 2, sides=61)
    m.pole("celadon", mid - Vector((0.006, 0, 0)), mid + Vector((0.006, 0, 0)), 0.0343, sides=71)
    m.rim("jade", mid - Vector((0.006, 0, 0)), 0.029, 0.00191, angle=pi / 2, sides=57)
    for i in range(7):
        angle = i * tau / 7
        path = []
        for j in range(23):
            u = j / 22
            r = 0.016 * (1 - cos(tau * u)) * 0.739
            a = angle + 0.43 * sin(tau * u)
            path.append(mid + Vector((-0.00647, (r + 0.003) * cos(a), (r + 0.003) * sin(a))))
        m.cable("jade", path, 0.00103, sides=6)
    m.cushion("pearlGlaze", mid - Vector((0.007, 0, 0)), (0.0037, 0.0037, 0.0037), loops=7, sides=13)
    return m


def frame():
    m = Model("Search | mirror and hook")
    centre = MIRROR
    axis = Vector((1, 0, 0))
    handle(m, centre - UP * 0.213, 0.071, "ebony")
    m.pole("bronze", centre - UP * 0.303, centre - UP * 0.141, 0.009, sides=21)
    m.hoop("gold", centre - UP * 0.293, 0.012, 0.00151, sides=21)
    m.cushion("jade", centre - UP * 0.311, (0.011, 0.011, 0.014), loops=7, sides=13)
    m.pole("bronze", centre - axis * 0.011, centre + axis * 0.016, 0.137, sides=113)
    m.pole("lacquerGlass", centre - axis * 0.014, centre - axis * 0.009, 0.117, sides=131)
    for r, w, key in (
        (0.118, 0.003, "gold"),
        (0.126, 0.004, "ebony"),
        (0.136, 0.0051, "bronze"),
        (0.141, 0.00271, "gold"),
    ):
        m.rim(key, centre - axis * 0.013, r, w, angle=pi / 2, sides=121)
    for i in range(32):
        a = tau * i / 32
        for side in (-1, 1):
            flower = []
            for k in range(11):
                u = k / 10
                r = 0.119 + 0.019 * sin(u * pi)
                t = a + side * 0.087 * u
                flower.append(centre + Vector((-0.017, r * cos(t), r * sin(t))))
            m.cable("gold", flower, 0.00119, end_radius=0.00061, sides=5)
        p = centre + Vector((-0.0187, 0.133 * cos(a), 0.133 * sin(a)))
        m.cushion("jade", p, (0.0021, 0.00319, 0.00319), loops=5, sides=9)
    # A folded hook with a 1.6 mm welt at the tip. Its bearing is
    # physically inside the loop during the entire observation.
    m.pole("bronze", PIN - axis * 0.103, PIN + axis * 0.139, 0.00291, sides=19)
    m.pole("gold", PIN - axis * 0.103, PIN - axis * 0.098, 0.00481, sides=19)
    m.cable(
        "bronze",
        [
            PIN + axis * 0.079,
            PIN + axis * 0.101 + UP * 0.003,
            PIN + axis * 0.117 + UP * 0.017,
            PIN + axis * 0.137 + UP * 0.027,
        ],
        0.0031,
        sides=11,
    )
    return m


def objects():
    for key, source, rest, position in (
        ("nephrite", medallion, LOOP, jewel),
        ("polished bronze", frame, MIRROR, reflect),
    ):
        model = source()
        track = joint("Search | " + key, rest, [(t, position(t) - rest, (0, 0, 0)) for t in TIMES])
        rigid(model, (0, 0, 0), 0, 1, track)
