"""The lower forecourt after the ruined terrace. An open colonnade
frames the warning, then a narrow channel leads towards the basin.
"""

from math import pi

from bargain import FLOOR
from craft import column, roof, screen, stone_lamp
from crossings import lotus
from empty_hall import distance
from garden import blades, tree
from geometry import Model, light, track
from reed_grove import bamboo
from stonework import boulder, cliff_path


def corner(m, x, y, side):
    for k in range(4):
        d = y + 3.137 * (k - 1.5)
        for a in (-1, 1):
            column(m, x + a * 2.137, d, FLOOR, 4.317, 0.189, timber="cedar")
        m.box("ebony", (x, d, FLOOR + 4.211), (5.513, 0.183, 0.271))
        if k < 3:
            screen(m, x + side * 2.137, d + 1.57, FLOOR + 0.713, 3.13, 0.113, 3.217, pi / 2)
    for a in (-1, 1):
        m.box("cedar", (x + a * 2.137, y, FLOOR + 4.181), (0.231, 10.311, 0.317))
    roof(m, (x, y, FLOOR + 4.377), 6.371, 11.733, 1.477)


def channel(m, y, rng):
    x = 8.671
    m.box("pond", (x, y, FLOOR + 0.137), (1.971, 4.031, 0.17))
    for s in (-1, 1):
        m.box("shale", (x + 1.041 * s, y, FLOOR + 0.131), (0.231, 4.071, 0.437))
        m.box("white", (x + 1.047 * s, y, FLOOR + 0.377), (0.311, 4.071, 0.113))
    if rng.random() < 0.53:
        lotus(m, (x + rng.uniform(-0.317, 0.317), y, FLOOR + 0.231), rng.uniform(0.23, 0.417), rng)
    else:
        for i in range(7):
            blades(
                m,
                (x + rng.uniform(-0.811, 0.831), y + rng.uniform(-1.39, 1.37), FLOOR + 0.177),
                rng.uniform(0.29, 0.61),
                rng,
                stems=9,
            )


def paving(p, rng):
    distance("Jiange | two ridges")
    m = Model("Lower court | channel")
    m.panel("grey", (0, -2.5, FLOOR - 0.217), (25.137, 109, 0.434), spacing=0.517)
    m.box("shale", (0, -2.5, FLOOR - 34.317), (24.937, 109, 67.83))
    track(
        m,
        p,
        52,
        p.d[-1],
        keys=("stoneWalk", "old", "sand", "shingle"),
        apron=1.93,
        columns=7,
        bed="rock",
        rng=rng,
    )
    cliff_path(m, p, 52, p.d[-1], rng, apron=2.13, depth=41)
    for s in (-1, 1):
        for i in range(41):
            y = -55.47 + 2.631 * i
            m.box("shingle", (s * 11.813, y, FLOOR + 0.171), (0.577, 2.617, 0.41))
            m.box("cedar", (s * 11.813, y, FLOOR + 0.673), (0.173, 2.731, 0.231))
            column(m, s * 11.813, y + 1.297, FLOOR, 0.917, 0.097, timber="ebony")
            boulder(
                m,
                "ridge",
                (s * 12.171, y, FLOOR - 17.11),
                (rng.uniform(1.37, 4.71), 2.711, rng.uniform(11.13, 15.73)),
                rng,
                sides=9,
            )
        for i in range(8):
            stone_lamp(m, s * 6.931, -49.831 + 13.43 * i, FLOOR, 0.771)
        for y in (-44, -8, 31):
            corner(m, s * (9.31 if s > 0 and y < 0 else 8.91), y, s)
    for i in range(8):
        channel(m, 1.37 + 4 * i, rng)
    for y, x in ((-31, -1.13), (3, -1.31), (42, 0.83)):
        for s in (-1, 1):
            column(m, x + s * 3.77, y, FLOOR, 5.51, 0.29, timber="ebony")
            m.box("cedar", (x + s * 3.77, y, FLOOR + 5.07), (3.07, 0.371, 0.39))
            for a in (-1, 1):
                m.pole(
                    "gold",
                    (x + s * 3.77, y, FLOOR + 4.17),
                    (x + s * 3.77 + a * 1.11, y, FLOOR + 4.917),
                    0.081,
                    sides=7,
                )
        m.box("ebony", (x, y, FLOOR + 5.341), (9.831, 0.391, 0.531))
        roof(m, (x, y, FLOOR + 5.597), 10.937, 3.73, 1.17)
    m.build()
    grove = Model("Lower court | bamboo and flowering branches")
    for side in (-1, 1):
        for k in range(5):
            y = -52.11 + 23.31 * k
            if abs(y + 8) < 7 and side == 1:
                continue
            # Leave a clear cone over the basin for the player-controlled
            # descent. A tall near-bank maple crossed the lens at 17.8 s.
            at_bowl = side == 1 and 8 < y < 26
            height = rng.uniform(6.17, 10.7)
            tree(
                grove,
                ((11.07 if at_bowl else 9.11) * side, y, FLOOR - 0.217),
                height * 0.51 if at_bowl else height,
                rng,
                species="maple",
                full=k == 0,
            )
        for k in range(16):
            x = side * rng.uniform(8.83, 10.91)
            y = rng.choice((-21.31, 39.31)) + rng.uniform(-3.17, 2.83)
            bamboo(grove, (x, y, FLOOR - 0.071), rng.uniform(4.11, 7.47), rng, fine=k % 4 == 0)
    grove.build()
    light(
        "Plum | return light", (4.171, -7.917, FLOOR + 3.11), 2.737, color=(1.137, 0.89, 0.79), landmark=True
    )
