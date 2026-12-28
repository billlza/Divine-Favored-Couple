"""The inn sits across a covered portion of the road. Screens and
stalls face the same route through both doorways. The first close
camera has an unobstructed angle on the guest's hand and collar.
"""

from math import cos, pi, sin, tau

from mathutils import Vector

from craft import column, lantern, roof, screen
from geometry import Model, light
from lettering import lettering
from remembered_meal import dish
from remembered_meal import table as round_table
from wine_court import TABLE, UP, Z, cup
from yaochi_brazier import bench, jars


def jug(m, pos):
    c = Vector(pos)
    m.lathe(
        "blueglass",
        c,
        [
            (0.081, 0),
            (0.081, 0.031),
            (0.103, 0.057),
            (0.113, 0.11),
            (0.089, 0.173),
            (0.041, 0.207),
            (0.037, 0.267),
            (0.047, 0.283),
            (0.041, 0.287),
            (0.031, 0.271),
            (0.03, 0.209),
            (0.071, 0.161),
        ],
        sides=41,
    )
    for z, r in ((0.033, 0.083), (0.07, 0.107), (0.173, 0.089), (0.241, 0.039), (0.277, 0.046)):
        m.hoop("bronze", c + UP * z, r, 0.0031, sides=37)
    m.cable(
        "celadon",
        [c + Vector((0.093 + 0.084 * sin(tau * i / 46), 0, 0.076 + 0.117 * i / 23)) for i in range(24)],
        0.0137,
        sides=9,
    )
    m.cable(
        "blueglass",
        [c + Vector((-0.071 - 0.097 * i / 20, 0, 0.13 + 0.113 * (i / 20) ** 1.61)) for i in range(21)],
        0.033,
        end_radius=0.013,
        sides=13,
    )
    for j in range(9):
        a = tau * j / 9
        m.cushion(
            "gold", c + Vector((0.113 * cos(a), 0.113 * sin(a), 0.111)), (0.0057, 0.011, 0.019), sides=9, yaw=a
        )


def centre_table(rng):
    m = Model("Inn | bowls and lacquer")
    x, y, z = TABLE
    bench(m, x, y, z, 1.73, 1.19, 0.831, rng)
    top = z + 0.831
    for s in (-1, 1):
        dish(m, (x - 0.037, y + s * 0.337, top), rng)
        for j in (-1, 1):
            v = y + s * (0.37 + j * 0.017)
            m.pole("culm", (x + 0.149, v, top + 0.004), (x + 0.437, v, top + 0.006), 0.0031, 0.0053, sides=9)
        pos = Vector((x - 0.493, y + s * 0.317, top))
        cup(m, pos)
        m.lathe("wine", pos, [(0.017, 0.009), (0.031, 0.037)], sides=32)
    jug(m, (x + 0.419, y, top))
    m.lathe(
        "celadon",
        (x - 0.271, y, top),
        [(0.081, 0), (0.179, 0.019), (0.181, 0.047), (0.17, 0.053), (0.157, 0.021)],
        sides=41,
    )
    for i in range(31):
        a = i * 2.39
        rad = 0.131 * ((i + 0.5) / 31) ** 0.5
        v = Vector((x - 0.271 + rad * cos(a), y + rad * sin(a), top + 0.047))
        m.cushion(rng.choice(("ochre", "sienna", "broth")), v, (0.021, 0.017, 0.009), sides=7, yaw=a)
    m.build()


def sign(m, x, y, z, text, size):
    # Both bronze rods end in the same tenoned arm. It seats in the
    # outside jamb, including the projecting signs above the market.
    side = 1 if x > 0 else -1
    height = z + 1.113 * size
    post = x + side * 0.651 * size
    m.pole("ebony", (post, y, Z), (post, y, height + 0.171), 0.063, 0.059, sides=10)
    m.pole("ebony", (x - 0.571 * side * size, y, height), (post + side * 0.113, y, height), 0.057, sides=10)
    m.hoop("bronze", (post, y, height + 0.091), 0.061, 0.011, sides=13)
    m.box("elm", (x, y, z), (0.981 * size, 0.123, 1.391 * size))
    for s in (-1, 1):
        m.box("bronze", (x + s * 0.431 * size, y, z), (0.033, 0.131, 1.33 * size))
        m.box("gold", (x, y, z + s * 0.603 * size), (0.913 * size, 0.133, 0.017))
        m.pole(
            "bronze",
            (x + s * 0.311 * size, y, z + 0.63 * size),
            (x + s * 0.311 * size, y, z + 1.113 * size),
            0.017,
            sides=7,
        )
        lettering(m, text, (x, y + s * 0.077, z), 0.717 * size, "gold", yaw=pi if s > 0 else 0)


def store(m, x, y, rng):
    m.box("elm", (x + 0.39, y, Z + 1.51), (0.09, 3.837, 3.113))
    for j in range(5):
        shelf = Z + 0.113 + 0.574 * j
        m.box("cedar", (x, y, shelf), (0.813, 4.13, 0.079))
        for k in range(7):
            pos = y + (k - 3) * 0.517
            if rng.random() < 0.77:
                jars(m, x + rng.uniform(-0.137, 0.131), pos, shelf + 0.0395, rng.uniform(0.107, 0.197), k != 1)
            else:
                for i in range(rng.randint(3, 7)):
                    h = shelf + 0.0395 + 0.043 * i
                    m.lathe(
                        "celadon",
                        (x, pos, h),
                        [(0.089, 0), (0.179, 0.061), (0.167, 0.071), (0.142, 0.043)],
                        sides=22,
                    )
    for s in (-1, 1):
        m.box("elm", (x, y + s * 2.017, Z + 1.513), (0.861, 0.093, 3.131))


def hall(p, rng):
    centre_table(rng)
    m = Model("Inn | lights and lattices")
    m.panel("ebony", (0.47, -18.717, Z - 0.271), (15.13, 27.917, 0.521), spacing=0.611)
    for i in range(56):
        m.box(
            rng.choice(("elm", "cedar", "elm", "walnut")),
            (0.471, -32.351 + i * 0.497, Z - 0.051),
            (15.071, 0.491, 0.102),
        )
    # Strong lintels and double-sided inn signs. The uncovered rear door
    # gives the player a preview of the very street the vault will seal.
    for j in range(7):
        y = -32.517 + 4.637 * j
        m.box("ebony", (0.411, y, Z + 4.713), (15.83, 0.213, 0.247))
        for s, x in ((-1, -6.79), (1, 7.41)):
            column(m, x, y, Z, 4.817, 0.237, timber="walnut")
            if j < 6:
                screen(m, x, y + 2.317, Z + 0.771, 4.537, 0.097, 2.831, pi / 2, "elm")
                for h in (0.391, 4.131):
                    m.box("brick", (x + s * 0.071, y + 2.313, Z + h), (0.231, 4.647, 0.831))
                for h in (0.797, 3.639):
                    m.box("walnut", (x, y + 2.313, Z + h), (0.267, 4.647, 0.111))
                if s < 0:
                    for k in range(11):
                        m.box("celadon", (x - 0.113, y + 0.211 + 0.417 * k, Z + 2.311), (0.071, 0.371, 2.771))
            if j in (0, 6):
                column(m, s * 2.937, y, Z, 4.713, 0.187, timber="walnut")
                screen(m, s * 4.923, y, Z, 3.791, 0.113, 4.513)
                sign(m, 3.61 * s, y + (-0.337 if j == 0 else 0.337), Z + 3.217, "酒", 1.331)
            if j in (1, 3, 5):
                u = 4.013 * s
                m.pole("iron", (u, y, Z + 4.77), (u, y, Z + 3.637), 0.017, sides=8)
                lantern(m, (u, y, Z + 3.413), 1.071, "lamp", illuminated=True, oval=1.137, fitted=True)
    m.panel("cedar", (0.437, -18.613, Z + 4.94), (15.717, 28.317, 0.131), spacing=0.813)
    roof(m, (0.537, -18.617, Z + 5.031), 17.371, 30.317, 3.717, pitch=0.493)
    store(m, 6.71, -19.13, rng)
    store(m, 6.71, -13.917, rng)
    for x, y in ((-4.71, -27.37), (-4.31, -17.37), (-4.617, -9.13), (4.733, -24.63)):
        round_table(m, x, y, Z, rng)
    for i in range(4):
        x = 6.113 - 1.597 * i
        m.pole("elm", (x, -31.711, Z + 4.731), (x, -32.917, Z + 4.731), 0.057)
    m.box("ebony", (0.331, -32.713, Z + 3.813), (5.411, 0.16, 1.671))
    for h in (3.113, 4.571):
        m.box("bronze", (0.331, -32.807, Z + h), (5.113, 0.051, 0.039))
    lettering(m, "酒", (0.331, -32.827, Z + 3.837), 1.27, "gold")
    for s in (-1, 1):
        light(
            f"Inn | bounced {s}",
            (4 + s * 0.817, -17.537 + s, Z + 2.411),
            4.137,
            color=(1.171, 0.743, 0.347) if s > 0 else (0.671, 0.911, 1.171),
            landmark=True,
        )
    m.build()
