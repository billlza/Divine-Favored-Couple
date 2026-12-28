"""A ground-level archive overlooking the street.
A walk through the stacks separates two accounts that are not simultaneous.
"""

from random import Random

from mathutils import Vector

from agency_hall import EDGE, lobby, pendant
from brief_chart import FLOOR
from bureau import terminal
from disc_witness import TABLE
from earth import block
from garden import blades, tree
from geometry import Model, light, track
from lettering import lettering
from office_cast import UP
from urban_distance import distant


def towers(m, rng):
    m.box("asphalt", (0, 4, -0.481), (311, 273, 0.89))
    for side in (-1, 1):
        for row in range(3):
            x = side * (33.31 + 28.11 * row)
            for k in range(10):
                y = -99 + 21.417 * k + rng.uniform(-0.971, 0.971)
                w, d = rng.uniform(11.73, 19.01), rng.uniform(11, 17.11)
                h = rng.randint(5, 12) if row == 0 else rng.randint(13, 25)
                if row or abs(y) > 57:
                    distant(m, x, y, 0, w, d, h, rng)
                else:
                    block(m, x, y, 0, w, d, h, rng, frontage_distance=71)
                if row == 0:
                    for i in range(h):
                        for j in range(4):
                            m.box(
                                "windowBay",
                                (x - w * 0.503 * side, y + (j - 1.5) * d * 0.231, 1.63 + 3.08 * i),
                                (0.139, d * 0.153, 1.47),
                            )
        for x in (-9.31, 9.31):
            distant(m, x, side * 91.37, 0, 16.3, 15.31, 11, rng)
        for k in range(41):
            y = -91 + 4.77 * k
            m.box("pale", (18.311 * side, y, 0.013), (0.111, 2.637, 0.017))
            if k % 2 == 1:
                x = 13.31 * side
                m.pole("iron", (x, y, 0), (x, y, 7.31), 0.091, 0.069, sides=7)
                m.cable(
                    "iron", [(x, y, 7.29), (x + 0.517 * side, y, 7.77), (x + 1.431 * side, y, 7.97)], 0.071
                )
                m.box("vinyl", (x + 1.377 * side, y, 7.897), (1.073, 0.411, 0.311))
                m.box("office", (x + 1.377 * side, y, 7.71), (0.937, 0.341, 0.113))
            elif k % 4 == 0:
                tree(m, (14.31 * side, y, -0.19), rng.uniform(5.113, 8.727), rng, species="willow", full=False)


def glass(m, side):
    x = side * EDGE
    for k in range(23):
        y = -34.13 + k * 3.473
        m.box("concrete", (x, y, FLOOR + 0.427), (0.297, 3.48, 0.853))
        m.box("ebony", (x, y, FLOOR + 0.867), (0.433, 3.497, 0.071))
        for h in (1.193, 3.91):
            m.box("silver", (x, y, FLOOR + h), (0.091, 3.473, 0.067))
        m.box("vinyl", (x, y - 1.719, FLOOR + 2.711), (0.137, 0.097, 3.773))
        m.box("cement", (x, y, FLOOR + 4.393), (0.331, 3.48, 0.613))
        for n in range(7 if k % 3 else 17):
            m.box("panel", (x - side * 0.141, y, FLOOR + 4.117 - 0.139 * n), (0.137, 3.417, 0.041))
        for offset in (-1.341, 1.341):
            m.pole(
                "vinyl",
                (x - side * 0.141, y + offset, FLOOR + 4.11),
                (x - side * 0.141, y + offset, FLOOR + 3.311 - (1.43 if not k % 3 else 0)),
                0.009,
                sides=5,
            )


def directories(m, x, y, side, rng):
    """A deep shelf of alternating stacked and vertical case folders."""
    # All spines and handles face the open side of the aisle.
    m.box("vinyl", (x + side * 0.417, y, FLOOR + 1.593), (0.087, 4.93, 3.217))
    for k in range(6):
        m.box("iron", (x, y - 2.43 + 0.971 * k, FLOOR + 1.611), (0.931, 0.081, 3.223))
    for row in range(7):
        z = FLOOR + 0.079 + 0.507 * row
        m.box("jet", (x, y, z), (0.931, 4.931, 0.064))
        if row == 6:
            continue
        for section in range(5):
            start = y - 2.39 + section * 0.971
            if rng.random() < 0.19:
                continue
            for book in range(rng.randint(3, 8)):
                key = rng.choice(("linenScreen", "slateGlass", "panel", "night", "teal"))
                h = rng.uniform(0.341, 0.419)
                b = Vector(
                    (x - side * rng.uniform(0.171, 0.271), start + 0.073 + book * 0.109, z + 0.03 + h / 2)
                )
                m.box(key, b, (0.411, 0.101, h))
                front = b - Vector((side * 0.211, 0, 0))
                m.box("chartStock", front + UP * 0.061, (0.011, 0.077, 0.161))
                for i in range(3):
                    m.box(
                        "ink" if i else "cerise",
                        front + Vector((-0.007 * side, 0, 0.103 - 0.037 * i)),
                        (0.003, 0.051, 0.0081),
                    )
                m.pole(
                    "silver", front - UP * 0.093, front + Vector((-0.013 * side, 0, -0.093)), 0.021, sides=9
                )
                m.pole("ink", front - UP * 0.093, front + Vector((-0.017 * side, 0, -0.093)), 0.013, sides=8)


def cabinet(m, x, y, side, rng):
    """Paired locks, flush hinges and inset indicator windows."""
    height = FLOOR + 1.307
    m.box("concrete", (x, y, height), (1.151, 3.971, 2.613))
    for n in range(6):
        for j in range(3):
            d = y + (j - 1) * 1.283
            z = FLOOR + 0.311 + 0.394 * n
            u = x - 0.613 * side
            m.box("jet", (u, d, z), (0.1, 1.26, 0.379))
            m.box("iron", (u - 0.049 * side, d, z), (0.037, 1.193, 0.357))
            for shift in (-0.473, -0.357):
                m.box("bronze", (u - 0.071 * side, d + shift, z), (0.023, 0.081, 0.117))
            m.box("chartStock", (u - 0.077 * side, d, z + 0.039), (0.019, 0.391, 0.149))
            for _ in range(4):
                m.box(
                    "ink", (u - 0.09 * side, d + rng.uniform(-0.159, 0.16), z + 0.039), (0.011, 0.017, 0.101)
                )
            m.box(
                "lamp" if n == 3 and j == 2 else "blueglass",
                (u - 0.073 * side, d + 0.437, z + 0.091),
                (0.021, 0.087, 0.033),
            )
            for offset in (-0.087, 0.087):
                m.pole(
                    "silver",
                    (u - 0.057 * side, d + 0.41, z + offset),
                    (u - 0.157 * side, d + 0.41, z + offset),
                    0.019,
                    sides=8,
                )
            m.pole(
                "silver",
                (u - 0.157 * side, d + 0.41, z - 0.087),
                (u - 0.157 * side, d + 0.41, z + 0.087),
                0.022,
                sides=11,
            )


def desk(m):
    x, y, z = TABLE
    m.panel("walnut", TABLE - UP * 0.067, (2.17, 1.327, 0.091), spacing=0.081)
    m.panel("nightWool", TABLE - UP * 0.011, (1.739, 1.221, 0.022), spacing=0.057)
    for s in (-1, 1):
        m.box("iron", (x + 0.917 * s, y, z - 0.503), (0.17, 1.171, 0.914))
        m.box("ebony", (x + 0.917 * s, y, FLOOR + 0.041), (0.371, 1.239, 0.083))
        for v in (-1, 1):
            m.box("bronze", (x + s * 1.007, y + v * 0.533, z - 0.237), (0.029, 0.089, 0.147))
    # Two vacant recesses, with their own velvet and clasps.
    box = Vector((x + 0.81, y - 0.11, z))
    m.box("ebony", box + UP * 0.071, (0.379, 0.663, 0.137))
    m.box("plumBorder", box + UP * 0.143, (0.341, 0.629, 0.013))
    for j in (-1, 1):
        q = box + Vector((0, j * 0.147, 0.151))
        m.hoop("gold", q, 0.121, 0.003, sides=47)
        m.lathe("night", q, [(0.107, -0.003), (0.113, 0.003)], sides=41)
        m.box("bronze", q + Vector((-0.191, 0, -0.039)), (0.021, 0.073, 0.071))
    light(
        "Testimony | stand",
        TABLE + Vector((-0.391, -0.221, 1.371)),
        2.571,
        color=(0.681, 0.913, 1.237),
        landmark=True,
    )


def archives(p, rng):
    m = Model("Records | city outside the tall windows")
    towers(m, Random("Service wing | neighbouring offices"))
    m.build()
    m = Model("Records | reception, lockers and report desk")
    track(m, p, p.d[0], -38, apron=4.317, columns=6, bed="concrete", rng=rng)
    track(m, p, 48, p.d[-1], apron=4.317, columns=6, bed="concrete", rng=rng)
    for start, stop, key in (
        (-38, -23, "wornFloor"),
        (-23, -2, "carpetTile"),
        (-2, 12, "wornFloor"),
        (12, 34, "carpetTile"),
        (34, 48, "wornFloor"),
    ):
        m.panel(key, (0, (start + stop) / 2, FLOOR - 0.163), (22.917, stop - start, 0.326), spacing=0.417)
    m.box("concrete", (0, 5, FLOOR - 3.173), (22.731, 86, 5.713))
    m.box("panel", (0, 5, FLOOR + 4.717), (23.431, 86, 0.291))
    for y in (-35.817, -23.117, -1.831, 11.13, 33.71, 44.117):
        centre = (p.edge(y, 1) + p.edge(y, -1)) * 0.5
        lobby(m, y, centre, 5.411, 4.717)
    for side in (-1, 1):
        glass(m, side)
        for i in range(12):
            d = -33.417 + 6.871 * i
            pendant(m, side * 4.713, d, 4.63, amber=side == 1 and d < 0)
            x = p.edge(d, side) + 2.971 * side
            if (-23 < d < 33.7 and side == 1) or 0 < d < 10:
                continue
            m.lathe(
                "porcelain",
                (x, d, FLOOR),
                [(0.241, 0), (0.317, 0.11), (0.361, 0.463), (0.431, 0.591), (0.421, 0.64)],
                sides=21,
            )
            m.lathe("earth", (x, d, FLOOR + 0.59), [(0.386, 0), (0.407, 0.029)], sides=24)
            for _ in range(11):
                blades(m, (x, d, FLOOR + 0.573), rng.uniform(0.581, 1.377), rng, stems=13)
    for y in (1.11, 6.713, 38.371):
        for side in (-1, 1):
            directories(m, -1.77 + 5.47 * side, y, side, rng)
    for y in (-18.117, -11.617, -5.813, 16.31, 23.117, 29.31):
        cabinet(m, 8.731, y, 1, rng)
        terminal(m, -6.817, y, FLOOR, rng, False)
    for j in range(23):
        z = FLOOR + 4.473
        x = -10.717
        m.box("concrete", (0, -36.7 + 3.71 * j, z), (22.71, 0.093, 0.167))
        for k in (0, 1, 2):
            if j == 0:
                m.pole(
                    "iron" if k != 1 else "oxblood",
                    (x + 0.27 * k, -36.7, z - 0.243),
                    (x + 0.27 * k, 45, z - 0.243),
                    0.071,
                    sides=9,
                )
            m.rim("bronze", (x + 0.27 * k, -36.7 + 3.71 * j, z - 0.241), 0.083, 0.013, sides=12)
    m.box("slateGlass", (6.631, -23.3, FLOOR + 2.413), (4.731, 0.19, 2.147))
    lettering(m, "斩妖司", (6.631, -23.417, FLOOR + 2.413), 0.801, "silver")
    light("Records | entrance", (6.41, -24.713, FLOOR + 2.171), 3.11)
    light(
        "Records | interview", (4.231, -11.271, FLOOR + 2.87), 4.79, color=(1.217, 0.991, 0.73), landmark=True
    )
    m.build()
    cabinet_top = Model("Records | table, mat and case")
    desk(cabinet_top)
    cabinet_top.build()
