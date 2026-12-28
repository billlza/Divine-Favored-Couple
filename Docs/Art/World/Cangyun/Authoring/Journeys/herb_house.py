"""A continuous mountain walk serving the inventory and the four beds.

Only the west wall is open to the path. The rooms and the far skyline
are built from the same seeds for both visits.
"""

from math import cos, pi, sin, tau
from random import Random

from craft import column, lantern, roof, screen, stone_lamp
from dispensary import floor, workbenches
from empty_hall import distance
from garden import blades, tree
from geometry import Model, light, track
from lotus_heights import medicinal
from medicine_chests import Z
from reed_grove import bamboo
from stonework import boulder, cliff_path
from yaochi_brazier import bench, jars


def terraces(m, p, rng):
    for a, b in ((p.d[0], -24), (48, p.d[-1])):
        track(
            m,
            p,
            a,
            b,
            keys=("old", "sand", "stoneWalk", "shingle"),
            span=0.791,
            apron=1.71,
            columns=6,
            bed="rock",
            rng=rng,
        )
        cliff_path(m, p, a, b, rng, apron=1.871, depth=27)
        for d, e in p.bands(a, b, 3.73):
            y = (d + e) / 2
            for s in (-1, 1):
                x = p.edge(y, s) + s * 1.127
                z = p.elevation(y)
                column(m, x, y, z - 0.17, 1.137, 0.071, timber="ebony")
                m.pole(
                    "cedar",
                    (p.edge(d, s) + s * 1.127, d, p.elevation(d) + 0.673),
                    (p.edge(e, s) + s * 1.127, e, p.elevation(e) + 0.673),
                    0.061,
                    sides=8,
                )
                m.cushion("bronze", (x, y, z + 0.973), (0.111, 0.111, 0.113), loops=6, sides=9)

    floor(m)
    m.box("shale", (0, 12, Z - 14.237), (21.29, 71.917, 27.89))
    for side in (-1, 1):
        for j in range(24):
            y = -22.5 + j * 3
            x = 10.231 * side
            m.box("shingle", (x, y, Z + 0.171), (0.63, 2.999, 0.417))
            m.box("white", (x, y, Z + 0.451), (0.741, 2.997, 0.143))
            boulder(
                m,
                "ridge",
                (x, y, Z - 15),
                (rng.uniform(2.31, 6.373), 4.113, rng.uniform(11, 15)),
                rng,
                sides=9,
            )
    # A long shallow runnel descends into a stream below the cliff.
    m.box("pond", (-6.873, 12, Z + 0.073), (2.917, 71.91, 0.211))
    m.box("pond", (-18.113, 3, -0.71), (27.331, 273.11, 0.57))
    for i in range(24):
        y = -22.5 + 3 * i
        for s in (-1, 1):
            x = -6.873 + s * 1.511
            m.box("shale", (x, y, Z + 0.127), (0.213, 3, 0.477))
            m.box("pale", (x, y, Z + 0.39), (0.311, 2.971, 0.091))
        for k in range(3):
            x = -6.873 + rng.uniform(-1.171, 1.171)
            v = y + rng.uniform(-1.371, 1.371)
            boulder(m, "moss", (x, v, Z + 0.061), (0.331, 0.297, rng.uniform(0.149, 0.381)), rng, sides=8)
            blades(m, (x + 0.211, v, Z + 0.137), rng.uniform(0.237, 0.713), rng, stems=11)
    for j in range(5):
        y = -14.93 + j * 13.37
        for k in range(9):
            m.box(
                "cedar", (-6.87, y + 0.17 * (k - 4), Z + 0.456 - 0.031 * cos(k * 0.371)), (3.617, 0.161, 0.113)
            )
        stone_lamp(m, -4.717, y + 1.19, Z, 0.971)


def drying(m, x, y, rng):
    bench(m, x, y, Z, 1.437, 0.917, 0.781, rng)
    for s in (-1, 1):
        a = x + 0.347 * s
        h = Z + 0.781
        m.lathe(
            "sienna",
            (a, y, h),
            [
                (0.019, 0),
                (0.211, 0.001),
                (0.31, 0.014),
                (0.31, 0.029),
                (0.29, 0.031),
                (0.27, 0.017),
                (0.071, 0.013),
                (0.013, 0.011),
            ],
            sides=43,
        )
        for j in range(-14, 15):
            u = 0.019 * j
            length = (0.283**2 - u**2) ** 0.5
            m.cable(
                "plumStem", [(a + u, y - length, h + 0.019), (a + u, y + length, h + 0.019)], 0.0027, sides=5
            )
        m.hoop("elm", (a, y, h + 0.043), 0.299, 0.013, sides=49)
        for j in range(53):
            angle = tau * j * 0.618034
            rad = 0.247 * ((j + 0.5) / 53) ** 0.5
            c = (a + cos(angle) * rad, y + sin(angle) * rad, h + 0.033 + rng.uniform(0, 0.011))
            m.cushion(
                "plumPetal" if s < 0 else "jadeLine", c, (0.031, 0.013, 0.011), loops=4, sides=7, yaw=angle
            )


def cupboard(m, y, rng):
    back = 8.171
    for s in (-1, 1):
        m.box("cedar", (back, y + 1.291 * s, Z + 1.517), (0.731, 0.11, 3.031))
    m.box("ebony", (back + 0.311, y, Z + 1.437), (0.083, 2.571, 2.817))
    for i in range(6):
        z = Z + 0.251 + i * 0.463
        m.box("elm", (back, y, z), (0.73, 2.477, 0.061))
        for j in range(7):
            a = y + 0.347 * (j - 3)
            if i < 3:
                m.box("cedar", (back, a, z + 0.241), (0.601, 0.323, 0.394))
                m.box("linen", (back - 0.31, a, z + 0.321), (0.021, 0.181, 0.093))
                m.cushion("bronze", (back - 0.321, a, z + 0.173), (0.037, 0.05, 0.037), loops=7, sides=10)
                for k in range(4):
                    height = rng.uniform(0.031, 0.067)
                    m.box("indigo", (back - 0.3217, a - 0.051 + 0.033 * k, z + 0.321), (0.0021, 0.009, height))
            elif rng.random() < 0.86:
                jars(m, back - 0.113, a, z + 0.031, rng.uniform(0.097, 0.131), True)


def ward(m, y, rng):
    for i in range(5):
        d = y + 3.53 * (i - 2)
        for x in (2.971, 8.777):
            if x > 3.1 or i in (0, 4):
                column(m, x, d, Z, 4.117, 0.164, timber="cedar")
        m.box("ebony", (5.877, d, Z + 4.013), (7.719, 0.273, 0.211))
        if i < 4:
            m.box("putty", (8.877, d + 1.761, Z + 0.471), (0.17, 3.531, 0.947))
            m.box("linen", (8.931, d + 1.761, Z + 2.441), (0.091, 3.531, 3.017))
            screen(m, 8.813, d + 1.761, Z + 0.913, 3.517, 0.093, 2.961, pi * 0.5, key="elm")
            if i in (0, 3):
                cupboard(m, d + 1.731, rng)
            else:
                m.rim(
                    "bronze",
                    (8.671, d + 1.771, Z + 2.337),
                    1.117,
                    0.037,
                    vertical=True,
                    angle=pi * 0.5,
                    sides=49,
                )
    for s in (-1, 1):
        x = 5.877 + s * 2.903
        m.box("ebony", (x, y, Z + 3.927), (0.27, 14.713, 0.273))
        for k in (-1, 1):
            v = y + k * 5.43
            m.pole("bronze", (x, v, Z + 3.911), (x, v, Z + 3.171), 0.011, sides=7)
            lantern(m, (x, v, Z + 2.91), 0.881, "lamp", fitted=True, illuminated=True, fringe="teal")
    for i in range(31):
        d = y + 0.477 * (i - 15)
        m.box("cedar", (5.877, d, Z + 4.161), (7.517, 0.107, 0.151))
    roof(m, (5.877, y, Z + 4.337), 7.711, 16.071, 1.113, colour="tile")
    light(
        f"Pharmacy | window {y}", (7.17, y + 0.311, Z + 2.713), 3.71, color=(1.137, 1.23, 1.41), landmark=True
    )
    light(
        f"Pharmacy | west {y}", (3.937, y - 0.347, Z + 2.917), 3.71, color=(1.113, 0.831, 0.713), landmark=True
    )


def herb_house(p):
    distance("Pharmacy | blue peaks")
    rng = Random("Pharmacy | valley path")
    road = Model("Pharmacy | path and stream")
    terraces(road, p, rng)
    road.build()
    m = Model("Pharmacy | cabinets and eaves")
    ward(m, 6.113, rng)
    ward(m, 31.713, rng)
    for i in range(3):
        y = -18.317 + 4.713 * i
        drying(m, 5.517, y, rng)
        for s in (-1, 1):
            jars(m, 6.773, y + 0.471 * s, Z, 0.273, True)
    for i in range(4):
        screen(m, 3.917 + 1.427 * i, 18.881, Z, 1.431, 0.083, 3.27)
    m.build()
    workbenches()
    green = Model("Pharmacy | herbs")
    for i in range(8):
        y = -18.37 + i * 8.91
        x = -9.24
        tree(
            green,
            (x, y, Z - 0.031),
            rng.uniform(5.41, 9.17),
            rng,
            species="maple" if i % 3 else "pine",
            full=i % 3 == 0,
        )
    for j in range(6):
        y = -17.13 + 11.87 * j
        for i in range(5):
            x = -4.813 + rng.uniform(-0.143, 0.111)
            medicinal(green, (x, y + i * 0.891, Z - 0.017), rng.uniform(0.731, 1.19), rng, close=i == 3)
    for j in range(14):
        x = rng.uniform(4.113, 9.311)
        y = rng.choice((-21.37, -4.171, 16.317, 44.331)) + rng.uniform(-0.91, 0.91)
        bamboo(green, (x, y, Z - 0.117), rng.uniform(3.91, 6.71), rng, fine=j % 5 == 0)
    green.build()
