"""A short beam balance, scale pans and a mortar on a separate work tray."""

from math import cos, sin, tau
from random import Random

from brief_chart import FLOOR
from geometry import Model


def balances():
    x, y, z = 5.677, 10.157, FLOOR + 1.013
    m = Model("Bay | weighing station")
    m.panel("walnut", (x, y, z - 0.037), (0.631, 1.371, 0.073), spacing=0.071)
    for s in (-1, 1):
        for side in (-1, 1):
            px, py = x + s * 0.237, y + side * 0.617
            m.pole("iron", (px, py, FLOOR), (px, py, z - 0.033), 0.027, sides=17)
            m.hoop("steelRib", (px, py, FLOOR + 0.013), 0.027, 0.007, sides=19)
        m.box("iron", (x + s * 0.237, y, FLOOR + 0.217), (0.041, 1.231, 0.071))
    m.panel("stoneWalk", (x, y, FLOOR + 0.173), (0.47, 1.21, 0.061), spacing=0.117)
    y += 0.217
    m.lathe("bronze", (x, y, z), [(0.137, 0), (0.137, 0.023), (0.041, 0.041),
                                    (0.021, 0.073), (0.013, 0.423), (0.021, 0.467)], sides=41)
    m.hoop("gold", (x, y, z + 0.027), 0.109, 0.0031, sides=51)
    m.box("ebony", (x - 0.027, y, z + 0.419), (0.021, 0.701, 0.019))
    m.pole("gold", (x, y, z + 0.419), (x - 0.051, y, z + 0.419), 0.0071, sides=19)
    m.cushion("jade", (x, y, z + 0.467), (0.017, 0.017, 0.021))
    for i in range(49):
        h = 0.017 if i % 4 == 0 else 0.007
        m.box("gold", (x - 0.0377, y + 0.013 * (i - 24), z + 0.419), (0.001, 0.00131, h))
    for s in (-1, 1):
        cx, cy = x - 0.027, y + s * 0.313
        m.lathe("bronze", (cx, cy, z + 0.143), [(0.033, -0.0061), (0.073, 0.0017),
                 (0.109, 0.031), (0.101, 0.031), (0.071, 0.0071), (0.031, 0.001)], sides=51)
        m.hoop("gold", (cx, cy, z + 0.173), 0.104, 0.00371, sides=49)
        for i in range(3):
            a = tau * i / 3
            m.pole("brassThread", (cx + 0.103 * cos(a), cy + 0.103 * sin(a), z + 0.173),
                   (cx, cy, z + 0.419), 0.0017, sides=7)
    x, y = x - 0.041, y - 0.597
    m.lathe("shale", (x, y, z), [(0.079, 0), (0.073, 0.023), (0.121, 0.093),
                                 (0.131, 0.151), (0.113, 0.151), (0.087, 0.093), (0.051, 0.051)], sides=51)
    m.pole("cedar", (x, y, z + 0.057), (x + 0.177, y + 0.073, z + 0.343), 0.027, sides=23)
    rng = Random("Pestle and leaves")
    for _ in range(31):
        a, r = tau * rng.random(), 0.073 * rng.random() ** 0.5
        m.cushion("celadonLeaf", (x + r * cos(a), y + r * sin(a), z + 0.081 + 0.17*r),
                  (0.017, 0.013, 0.009), loops=5, sides=9)
    m.build()
