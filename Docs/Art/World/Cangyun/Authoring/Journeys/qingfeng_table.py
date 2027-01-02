"""The guest brings out one Huichun pill. The other offerings stay on
the trestle table and never enter the player's inventory.
"""

from math import cos, sin, tau
from random import Random

from brief_chart import FLOOR
from geometry import Model, light
from palm_fit import on_palm
from yaochi_brazier import jars

TOP = FLOOR + 0.831
TABLE = (4.957, 6.271)
PLATE = "Qingfeng guest | medicine dish"


def huichun(m, pos, radius):
    x, y, z = pos
    # A burnished band in the surface follows the small curve of the
    # pellet, with a hairline vein running over its upper hemisphere.
    m.cushion("pillVein", pos, (radius,) * 3, loops=17, sides=37)
    m.hoop("mulberry", pos, radius, 0.00051, sides=37)
    line = []
    for i in range(28):
        a = -1.037 + 2.17 * i / 27
        b = 0.137 * sin(a * 7.17)
        line.append((x + radius * sin(a), y + radius * cos(a) * sin(b), z + radius * cos(a) * cos(b)))
    m.cable("gold", line, 0.00051, sides=5, end_radius=0.00021)


def dish(side, palm):
    if side < 0:
        return None
    m = Model(PLATE)
    m.lathe("whiteJade", (0, 0, 0), [
        (0.011, 0), (0.039, 0.001), (0.045, 0.007), (0.069, 0.016),
        (0.074, 0.021), (0.075, 0.025), (0.073, 0.027), (0.068, 0.024),
        (0.057, 0.016), (0.037, 0.013), (0.001, 0.013),
    ], sides=57)
    m.hoop("gold", (0, 0, 0.024), 0.075, 0.00123, sides=53)
    m.hoop("jade", (0, 0, 0.013), 0.031, 0.00091, sides=53)
    huichun(m, (0, 0, 0.0311), 0.018)
    for i in range(8):
        a = tau * i / 8
        petal = []
        for j in range(17):
            t = j / 16
            r = 0.041 + 0.024 * t
            angle = a + 0.097 * sin(2 * tau * t)
            petal.append((r * cos(angle), r * sin(angle), 0.0137 + 0.0097 * t * t))
        m.cable("jade", petal, 0.00057, sides=6, end_radius=0.00031)
    return on_palm(palm, m)


def casket(m, x, d, base, colour):
    m.box(colour, (x, d, base + 0.049), (0.307, 0.217, 0.097))
    m.box("ink", (x, d, base + 0.099), (0.311, 0.219, 0.007))
    m.box(colour, (x, d, base + 0.121), (0.307, 0.217, 0.041))
    for side in (-1, 1):
        m.box("gold", (x + 0.123 * side, d, base + 0.142), (0.007, 0.211, 0.002))
        for face in (-1, 1):
            m.box("bronze", (x + 0.123 * side, d + face * 0.109, base + 0.071), (0.011, 0.003, 0.141))
        m.box("gold", (x, d + side * 0.083, base + 0.142), (0.247, 0.004, 0.003))
    m.box("bronze", (x, d - 0.113, base + 0.091), (0.057, 0.011, 0.071))
    m.cushion("jade", (x, d - 0.121, base + 0.097), (0.011, 0.007, 0.017), sides=11)
    m.hoop("gold", (x, d, base + 0.143), 0.049, 0.0017, sides=21)


def table():
    m = Model("Agency | gifts from Qingfeng")
    x, d = TABLE
    m.panel("walnut", (x, d, TOP - 0.029), (4.077, 0.771, 0.057), spacing=0.137)
    for s in (-1, 1):
        for edge in (-1, 1):
            u, v = x + s * 1.881, d + edge * 0.297
            m.box("ebony", (u, v, FLOOR + 0.39), (0.103, 0.097, 0.781))
            m.box("bronze", (u, v, FLOOR + 0.179), (0.111, 0.103, 0.027))
        m.box("iron", (x, d + s * 0.317, TOP - 0.111), (3.877, 0.077, 0.127))
        m.box("bronze", (x, d + s * 0.387, TOP - 0.017), (4.061, 0.009, 0.017))
    rng = Random("Qingfeng | inventory")
    for i in range(3):
        for j in range(2):
            u, v = 4.667 + 0.37 * i, 6.13 + 0.259 * j
            count = (2, 3, 1, 2, 1, 3)[2 * i + j]
            for layer in range(count):
                casket(m, u, v, TOP + 0.146 * layer, ("jade", "lacquer", "cedar")[(i + j + layer) % 3])
    for i in range(6):
        for j in range(3):
            r = rng.uniform(0.041, 0.077)
            jars(m, 5.83 + 0.173 * i, 6.047 + j * 0.197, TOP, r, True)
    for i in range(4):
        u = 3.197 + 0.301 * i
        m.box("mulberry", (u, 6.131, TOP + 0.037), (0.271, 0.231, 0.073))
        m.box("ochreSilk", (u, 6.131, TOP + 0.077), (0.023, 0.233, 0.011))
        m.box("ochreSilk", (u, 6.131, TOP + 0.078), (0.273, 0.021, 0.011))
        m.cushion("gold", (u, 6.131, TOP + 0.088), (0.027, 0.023, 0.007), sides=17)
    m.build()
    light("Agency | gifts", (5.13, 5.93, 7.913), 3.81, color=(1.07, 0.821, 0.573), landmark=True)
    light("Agency | counterlight", (2.971, 7.817, 7.831), 4.67, color=(0.53, 0.671, 1.0), landmark=True)
