"""A low needlework table with a lit, ribbed shade and wound spools."""

from math import cos, sin, tau

from craft import lantern
from geometry import Model, light
from needle_pose import FLOOR, ORIGIN
from quiet_study import books

X = ORIGIN.x
Y = ORIGIN.y + 1.061
TOP = FLOOR + 0.365
DESK = "Mending | moonlit table"


def spool(m, x, y, z, key):
    # The strand runs back across the layer below on every pass.
    m.put(
        "cedar",
        (x, y, z),
        (0, 0, 1),
        [
            (0.019, 0),
            (0.021, 0.002),
            (0.021, 0.005),
            (0.01, 0.006),
            (0.01, 0.063),
            (0.021, 0.064),
            (0.021, 0.067),
            (0.019, 0.069),
        ],
        sides=23,
    )
    m.pole(key, (x, y, z + 0.006), (x, y, z + 0.063), 0.016, sides=21)
    wind = []
    for j in range(521):
        angle = j * tau / 13
        radius = 0.01617 + 0.00021 * sin(0.07 * j)
        wind.append((x + radius * cos(angle), y + radius * sin(angle), z + 0.007 + 0.055 * j / 520))
    m.cable(key, wind, 0.00073, sides=4)
    m.hoop("walnut", (x, y, z + 0.0691), 0.005, 0.00073, sides=15)


def kit(m):
    x, y = X + 0.453, Y + 0.057
    m.box("walnut", (x, y, TOP + 0.007), (0.331, 0.211, 0.014))
    for s in (-1, 1):
        m.box("walnut", (x + s * 0.157, y, TOP + 0.031), (0.017, 0.211, 0.047))
        m.box("walnut", (x, y + s * 0.097, TOP + 0.031), (0.301, 0.017, 0.047))
        m.box("brassThread", (x, y + s * 0.097, TOP + 0.055), (0.313, 0.014, 0.002))
    for i, key in enumerate(("tideWeave", "frostBrocade", "deepBand")):
        spool(m, x - 0.091 + i * 0.056, y - 0.044, TOP + 0.014, key)
    # Pins, heads and tiny reflections are separate from the tuft.
    m.cushion("velvet", (x + 0.063, y + 0.039, TOP + 0.042), (0.069, 0.041, 0.031), sides=23)
    for i in range(9):
        a = tau * i / 9
        u = (x + 0.063 + 0.031 * cos(a), y + 0.039 + 0.017 * sin(a), TOP + 0.061)
        v = (x + 0.063 + 0.043 * cos(a), y + 0.039 + 0.021 * sin(a), TOP + 0.097 + 0.006 * cos(3 * a))
        m.pole("silver", u, v, 0.00053, sides=6)
        m.cushion("cerise" if i % 3 else "enamel", v, (0.0021,) * 3, loops=4, sides=8)
    m.box("bronze", (x, y + 0.109, TOP + 0.037), (0.041, 0.007, 0.033))
    m.cushion("gold", (x, y + 0.117, TOP + 0.037), (0.007, 0.006, 0.007), sides=11)


def desk():
    m = Model(DESK)
    m.box("walnut", (X, Y, TOP - 0.027), (1.813, 0.717, 0.051))
    m.box("inlaidWood", (X, Y, TOP - 0.0015), (1.731, 0.641, 0.003))
    for s in (-1, 1):
        m.box("elm", (X, Y + s * 0.339, TOP - 0.016), (1.813, 0.043, 0.032))
        m.box("brassThread", (X, Y + s * 0.317, TOP + 0.0003), (1.753, 0.004, 0.0009))
        m.box("brassThread", (X + s * 0.876, Y, TOP - 0.0007), (0.004, 0.631, 0.003))
        m.box("walnut", (X, Y + s * 0.214, TOP - 0.082), (1.603, 0.057, 0.061))
        for r in (-1, 1):
            x, y = X + s * 0.773, Y + r * 0.211
            m.put(
                "ebony",
                (x, y, FLOOR),
                (0, 0, 1),
                [
                    (0.061, 0.001),
                    (0.063, 0.019),
                    (0.043, 0.043),
                    (0.031, 0.169),
                    (0.049, 0.237),
                    (0.063, 0.317),
                ],
                sides=16,
            )
            for h, radius in ((0.014, 0.064), (0.049, 0.043), (0.239, 0.051)):
                m.hoop("bronze", (x, y, FLOOR + h), radius, 0.003, sides=23)
    kit(m)
    books(m, X - 0.49, Y + 0.177, TOP)
    m.build()
    lamp = Model("Mending | amber at the elbow")
    x, y = X - 0.637, Y - 0.139
    lamp.put(
        "bronze",
        (x, y, TOP),
        (0, 0, 1),
        [(0.104, 0.0), (0.109, 0.011), (0.087, 0.027), (0.019, 0.057), (0.017, 0.121), (0.093, 0.139)],
        sides=33,
    )
    lantern(lamp, (x, y, TOP + 0.298), 0.52, "lamp", fitted=True)
    for i in range(4):
        a = tau * (i + 0.5) / 4
        lamp.cable(
            "bronze",
            [
                (x + d * cos(a), y + d * sin(a), TOP + h)
                for d, h in ((0.067, 0.019), (0.149, 0.109), (0.163, 0.31), (0.151, 0.429), (0.057, 0.527))
            ],
            0.004,
            sides=8,
        )
    lamp.hoop("bronze", (x, y, TOP + 0.527), 0.059, 0.0051, sides=31)
    lamp.build()
    light("Through silk", (x + 0.131, y - 0.107, TOP + 0.327), 0.837, color=(1.0, 0.621, 0.297), landmark=True)
