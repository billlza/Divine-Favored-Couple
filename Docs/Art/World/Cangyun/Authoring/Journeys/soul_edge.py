"""The curse and the missing root, a pair of diagrams on the windward side."""

from math import cos, pi, sin, tau

from mathutils import Vector

from echo_blade import BASE, UP, ZERO, temper
from geometry import Model, light
from inspections import examine
from movement import bind, clip, joint
from replay_camera import dolly, moves
from stonework import ring_seal
from wind_notch import spine

ROOTS = Vector((4.81, 22.271, 10.251))


def socket(m, base, height, index):
    m.lathe(
        "slag",
        base,
        [
            (0.341, 0.017),
            (0.317, 0.073),
            (0.247, 0.131),
            (0.171, 0.284),
            (0.161, height - 0.147),
            (0.177, height - 0.119),
            (0.317, height - 0.083),
            (0.347, height - 0.037),
            (0.341, height),
        ],
        sides=22,
    )
    for z, r in ((height - 0.11, 0.214), (height, 0.341), (0.117, 0.272)):
        m.hoop("bronze", base + UP * z, r, 0.017, sides=31)
    m.lathe("jade", base, [(0.219, height + 0.001), (0.187, height + 0.011)], sides=37)
    for c in range(12):
        a = tau * c / 12
        rad = Vector((cos(a), sin(a), 0))
        m.put(
            "verdigris",
            base + UP * (height - 0.159) + rad * 0.141,
            UP * 0.371 + rad,
            [(0.017, -0.027), (0.031, 0.071), (0.017, 0.157), (0.003, 0.231)],
            sides=6,
        )
    # The channels of all five pedestals are complete, even the one
    # without a seed. A fifth light would change the meaning of the scene.
    for sign in (-1, 1):
        line = []
        for j in range(37):
            w = j / 36
            a = index + sign * (0.3 + 1.4 * pi * w)
            line.append(base + Vector((0.171 * cos(a), 0.171 * sin(a), 0.271 + (height - 0.413) * w)))
        m.cable("ormolu", line, 0.012, sides=6)


def seed(index, pivot):
    m = Model(f"Roots | celadon seed {index}")
    m.lathe(
        "soul",
        pivot,
        [(0.018, -0.21), (0.11, -0.114), (0.127, -0.017), (0.107, 0.071), (0.007, 0.251)],
        sides=7,
        irregular=0.017,
    )
    for i in range(7):
        v = Vector((cos(i * tau / 7), sin(i * tau / 7), 0))
        m.cable(
            "gold",
            [
                pivot + v * r + UP * h
                for r, h in ((0.021, -0.217), (0.137, -0.131), (0.149, 0.031), (0.013, 0.257))
            ],
            0.008,
            end_radius=0.003,
            sides=5,
        )
    for j in range(3):
        trail = []
        for step in range(51):
            t = step / 50
            a = j * tau / 3 + tau * t
            w = 0.16 + 0.057 * sin(t * pi)
            trail.append(pivot + Vector((w * cos(a), w * sin(a), 0.56 * (t - 0.5))))
        m.cable("silverline", trail, 0.004, end_radius=0.001, sides=5)
    start = 9.813 + index * 1.077
    axis = joint(
        f"Roots | light {index}",
        pivot,
        [
            (start, (0, 0, -0.31), ZERO),
            (start + 0.91, (0, 0, 0.067), (0, 0, 1.57)),
            (start + 1.47, ZERO, (0, 0, 2.371)),
            (start + 2.41, (0, 0, 0.031), (0, 0, 3.17)),
            (18, ZERO, (0, 0, 5.73)),
        ],
        appearance=(start, start + 0.75, 18, 18),
    )
    bind(m.build(), axis)


def pedestal():
    m = Model("Roots | five unbroken settings")
    m.lathe("slag", ROOTS, [(1.991, -0.11), (2.017, 0.061), (1.873, 0.128), (1.731, 0.157)], sides=80)
    m.hoop("bronze", ROOTS + UP * 0.131, 1.843, 0.031, sides=81)
    m.hoop("silver", ROOTS + UP * 0.161, 1.731, 0.013, sides=79)
    ring_seal(m, ROOTS + UP * 0.161, 0.837, key="ormolu", count=15)
    for i in range(5):
        a = pi + (i - 4) * tau / 5
        base = ROOTS + Vector((1.341 * cos(a), 1.341 * sin(a), 0.153))
        h = 0.93 + 0.17 * cos(a)
        socket(m, base, h, i)
        if i < 4:
            seed(i, base + UP * (h + 0.387))
    m.build()
    light(
        "Five seats | spill",
        ROOTS + Vector((-0.37, -0.6, 2.317)),
        4.327,
        landmark=True,
        color=(0.291, 0.781, 1.28),
    )


def vision():
    plinth = Model("Abyss | obsidian shard")
    plinth.lathe(
        "slag",
        BASE,
        [(1.113, -0.11), (1.086, 0.071), (0.947, 0.111), (0.913, 0.197), (0.717, 0.317), (0.731, 0.367)],
        sides=12,
    )
    ring_seal(plinth, BASE + 0.372 * UP, 0.685, key="bronze", count=27)
    plinth.hoop("bronze", BASE + UP * 0.124, 0.927, 0.021, sides=61)
    plinth.build()
    temper()
    light(
        "Abyss | from the edge",
        BASE + Vector((-0.763, -0.71, 1.371)),
        2.831,
        color=(1.47, 0.173, 0.137),
        landmark=True,
    )
    light(
        "Abyss | skimming the back",
        BASE + Vector((0.47, 0.713, 1.617)),
        5.713,
        color=(0.371, 0.613, 1.147),
        landmark=True,
    )


def views():
    examine("recoil", (2.73, -7.67, 12.531), (4.83, -6.75, 12.073), 51)
    examine("knot", (4.21, -7.073, 12.813), (4.832, -6.74, 12.81), 31)
    examine("missing", (1.413, 21.93, 13.381), (4.612, 22.151, 11.27), 44)
    dolly(
        "recoil",
        moves(
            (0, (4.137, -7.51, 12.981), (4.831, -6.771, 12.831), 39.717),
            (1.717, (3.793, -7.371, 13.071), (4.847, -6.741, 12.91), 33.711),
            (3.311, (3.231, -7.877, 12.413), (4.811, -6.837, 12.411), 56.391),
            (4.311, (2.791, -7.47, 12.291), (4.817, -6.717, 12.367), 52.913),
            (5.893, (2.531, -6.717, 12.61), (4.81, -6.77, 12.437), 54.187),
            (7.671, (3.43, -6.113, 13.29), (4.831, -6.77, 12.847), 39.311),
            (9, (2.371, -5.361, 12.67), (4.817, -6.737, 12.071), 49.711),
            turn=True,
        ),
        span=(0, 9),
    )
    dolly(
        "missing",
        moves(
            (0, (2.127, 19.813, 12.113), (4.87, 22.31, 11.427), 39.1),
            (9, (2.127, 19.813, 12.113), (4.87, 22.31, 11.427), 39.1),
            (11.63, (1.083, 21.671, 13.417), (4.781, 22.317, 11.429), 41.714),
            (14.171, (2.013, 23.381, 14.347), (4.673, 22.171, 11.443), 46.137),
            (16.713, (3.247, 22.41, 13.111), (4.431, 22.374, 11.243), 49.117),
            (18, (2.173, 20.81, 13.671), (4.631, 22.17, 11.31), 47.41),
            turn=True,
        ),
        span=(9, 18),
    )


def soul_edge(p, rng):
    clip(18, (4.81, 7.7, 12.02), 33, still=5.5)
    spine(p, rng)
    vision()
    pedestal()
    views()
