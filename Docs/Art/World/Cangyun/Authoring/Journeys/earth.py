"""Chapter 96. The city block, boardwalk and the two floors of the rented flat."""

from math import sin, cos, pi

from apartment import entry, frontage, furniture, grounds
from garden import blades
from geometry import Model, light, track
from stonework import boulder


def block(m, x, y, z, width, depth, floors, rng, *, frontage_distance=58):
    height = floors * 3.08
    colour = rng.choice(("cement", "concrete", "vinyl"))
    m.box(colour, (x, y, z + height * 0.5), (width, depth, height))
    m.box("vinyl", (x, y, z + height + 0.18), (width * 1.029, depth * 1.029, 0.36))
    m.box(colour, (x, y, z + height + 1.1), (width * 0.493, depth * 0.589, 2.14))
    m.pole("silver", (x, y, z + height + 2.14), (x, y, z + height + 6.708), 0.084, 0.041, 6)
    m.cushion("redlamp", (x, y, z + height + 6.708), (0.137, 0.137, 0.164), loops=4, sides=7)
    if x * x + y * y < frontage_distance**2:
        frontage(m, x, y, z, width, depth, floors, rng)
    for side in (-1, 1):
        for i in range(floors):
            h = z + 1.62 + i * 3.08
            if i % 3 == 0:
                m.box("ink", (x, y + side * depth * 0.506, h - 0.99), (width, 0.407, 0.18))
            for j in range(6):
                u = width * (j - 2.5) * 0.168
                key = rng.choice(("blueglass", "blueglass", "slateGlass", "slateGlass", "amberglass", "office"))
                m.box(key, (x + u, y + side * (depth * 0.5 + 0.031), h), (0.114 * width, 0.086, 1.77))
            for j in range(4):
                v = depth * (j - 1.5) * 0.239
                key = rng.choice(("blueglass", "slateGlass", "slateGlass", "studio", "amberglass"))
                m.box(key, (x + side * (width * 0.5 + 0.039), y + v, h), (0.085, 0.147 * depth, 1.77))


def suitcase(m, x, y, z):
    m.box("teal", (x, y, z + 0.343), (0.436, 0.291, 0.604))
    for j in range(7):
        m.box("jade", (x + (j - 3) * 0.056, y - 0.151, z + 0.345), (0.027, 0.031, 0.49))
    for sign in (-1, 1):
        for dy in (-0.087, 0.087):
            m.pole(
                "ink",
                (x + 0.159 * sign, y + dy - 0.029, z + 0.037),
                (x + 0.159 * sign, y + dy + 0.029, z + 0.037),
                0.037,
                sides=10,
            )
        m.pole(
            "silver",
            (x + 0.059 * sign, y + 0.061, z + 0.609),
            (x + 0.059 * sign, y + 0.061, z + 0.952),
            0.0124,
            sides=8,
        )
    m.box("ink", (x, y + 0.061, z + 0.956), (0.168, 0.041, 0.029))
    m.box("linen", (x + 0.12, y - 0.171, z + 0.44), (0.077, 0.009, 0.164), 0.131)
    m.box("vinyl", (x, y + 0.069, z + 0.416), (0.447, 0.029, 0.471))


def duplex(m, rng):
    z = 1.76
    for i in range(48):
        m.box("cedar", (-5.875 + i * 0.25, 8.5, z - 0.046), (0.248, 19.292, 0.089))
    m.box("concrete", (0.0, 8.5, z - 0.28), (12.31, 19.25, 0.413))
    m.box("plasterwork", (0.0, 8.5, z + 6.1), (12.36, 19.29, 0.296))
    for side in (-1, 1):
        x = side * 6.036
        m.box("plasterwork", (x, 8.5, z + 2.991), (0.128, 19.35, 5.981))
        m.box("vinyl", (x - 0.089 * side, 8.5, z + 0.092), (0.053, 19.33, 0.182))
        m.box("concrete", (side * 3.704, -1.049, z + 2.983), (4.648, 0.273, 5.987))
        m.box("vinyl", (side * 1.36, -1.069, z + 1.424), (0.152, 0.274, 2.849))
        # The opening is continuous from the lobby to the moving boxes.
        m.box("ink", (side * 4.016, -1.207, z + 1.639), (2.357, 0.12, 2.042))
        for i in range(3):
            m.box("amberglass", (side * 4.015 + (i - 1) * 0.744, -1.291, z + 1.642), (0.687, 0.037, 1.89))
    m.box("cement", (0.0, -1.034, z + 4.377), (2.823, 0.279, 3.046))
    m.box("vinyl", (0.0, -1.831, z + 3.179), (6.771, 2.771, 0.22))
    m.box("studio", (0.0, -2.943, z + 3.061), (5.961, 0.082, 0.043))
    light("Lobby strip", (0.0, -2.33, z + 2.539), 4.48)
    m.box("panel", (0.0, 17.971, z + 0.358), (12.0, 0.204, 0.891))
    m.box("vinyl", (0.0, 17.864, z + 0.771), (12.0, 0.393, 0.086))
    for j in range(9):
        x = -5.918 + j * 1.481
        m.box("vinyl", (x, 17.898, z + 3.23), (0.082, 0.117, 5.618))
        if j < 8:
            m.box("vinyl", (x + 0.741, 17.921, z + 3.523), (1.481, 0.119, 0.066))
    # The mezzanine returns over the front third, with a staircase by the left wall.
    m.box("panel", (1.121, 2.297, z + 3.014), (9.682, 6.473, 0.288))
    m.box("vinyl", (1.121, 5.517, z + 2.967), (9.78, 0.162, 0.087))
    for i in range(18):
        x = -3.614 + i * 0.552
        m.pole("iron", (x, 5.467, z + 3.12), (x, 5.467, z + 4.127), 0.024, sides=6)
    m.box("elm", (1.106, 5.467, z + 4.14), (9.619, 0.091, 0.062))
    for i in range(17):
        h = z + (i + 1) * 3.151 / 17
        y = 10.477 - 0.321 * i
        m.box("cedar", (-4.432, y, h - 0.054), (1.54, 0.338, 0.11))
        m.pole("vinyl", (-3.732, y, h), (-3.732, y, h + 0.846), 0.023, sides=6)
    m.pole("bronze", (-3.732, 10.477, z + 1.033), (-3.732, 5.317, z + 3.972), 0.038, sides=7)
    for i in range(2):
        x = -1.36 + 3.31 * i
        m.box("brocade", (x, 2.35, z + 3.45), (1.944, 2.321, 0.61))
        m.cushion("pearl", (x, 1.625, z + 3.783), (0.61, 0.419, 0.12))
    for y in (1.63, 4.12):
        for x in (-1.941, 1.941):
            m.box("studio", (x, y, z + 2.845), (0.211, 0.92, 0.034))
            light("Landing downlight", (x, y, z + 2.44), 3.46)
    for i in range(4):
        x = -2.52 + i * 1.715
        m.pole("vinyl", (x, 12.87, z + 5.907), (x, 12.87, z + 3.942 + 0.37 * (i % 2)), 0.013, sides=6)
        h = z + 3.996 + 0.37 * (i % 2)
        m.lathe("bronze", (x, 12.87, h), [(0.321, -0.232), (0.319, -0.166), (0.152, 0.068), (0.034, 0.188)])
        m.cushion("studio", (x, 12.87, h - 0.228), (0.257, 0.247, 0.089))
        light("Dining pendants", (x, 12.87, h - 0.343), 4.08)
    # Kitchen, basin, open shelves and sparsely furnished sitting room.
    for i in range(6):
        y = 1.39 + i * 0.82
        m.box("fibre", (5.432, y, z + 0.467), (0.94, 0.786, 0.933))
        m.box("stone", (5.432, y, z + 0.968), (1.041, 0.816, 0.094))
        m.box("vinyl", (4.944, y, z + 0.731), (0.036, 0.377, 0.034))
        m.box("panel", (5.703, y, z + 2.177), (0.523, 0.79, 0.972))
    m.box("iron", (5.31, 3.073, z + 1.029), (0.693, 1.137, 0.04))
    m.cable(
        "silver",
        [(5.648, 3.031, z + 0.943), (5.648, 3.031, z + 1.38), (5.513, 3.031, z + 1.512), (5.336, 3.031, z + 1.375)],
        0.023,
    )
    for i in range(3):
        y = 9.347 + 1.016 * i
        m.box("vinyl", (4.697, y, z + 0.231), (1.173, 0.976, 0.419))
        m.cushion("fibre", (4.561, y, z + 0.411), (0.714, 0.549, 0.18))
        m.cushion("fibre", (5.157, y, z + 0.657), (0.21, 0.546, 0.51))
    for side in (-1, 1):
        m.box("fibre", (4.657, 10.371 + side * 1.54, z + 0.413), (1.301, 0.207, 0.684))
    for i in range(4):
        y = 5.973 + 0.617 * i
        m.box("carton", (-2.691, y, z + 0.286), (0.611, 0.583, 0.566))
        m.box("sand", (-2.691, y, z + 0.571), (0.098, 0.562, 0.007))
        m.box("linen", (-2.383, y, z + 0.337), (0.013, 0.226, 0.148))
    suitcase(m, -1.947, 5.86, z)
    suitcase(m, 2.593, 3.738, z)
    m.box("hemp", (-1.669, 12.641, z + 0.014), (3.043, 3.674, 0.024))
    m.box("elm", (-1.657, 12.66, z + 0.78), (2.727, 1.263, 0.089))
    for side in (-1, 1):
        for sign in (-1, 1):
            at = -1.651 + side * 1.147
            m.pole(
                "vinyl",
                (at, 12.66 + sign * 0.487, z + 0.032),
                (at, 12.66 + sign * 0.487, z + 0.77),
                0.062,
                side * 0.008 + 0.044,
            )
    m.box("ink", (-1.261, 12.187, z + 0.836), (0.374, 0.246, 0.023))
    m.box("ink", (-1.261, 12.298, z + 0.933), (0.374, 0.014, 0.21))
    m.box("blueglass", (-1.261, 12.289, z + 0.933), (0.354, 0.006, 0.189))
    m.box("ink", (-0.583, 12.254, z + 0.838), (0.163, 0.079, 0.017), 0.183)
    m.box("office", (-0.583, 12.254, z + 0.849), (0.146, 0.068, 0.006), 0.183)
    light("Unclaimed bounty", (-0.74, 12.334, z + 1.141), 0.483)
    for x, y in ((-4.55, 16.122), (4.711, 16.96), (3.459, 1.273)):
        m.lathe("cement", (x, y, z), [(0.261, 0), (0.337, 0.582), (0.371, 0.618)], sides=14)
        blades(m, (x, y, z + 0.56), 1.08, rng, keys=("spruce", "willow", "pine"), stems=22)


def wetland(p, rng):
    skyline = Model("Earth | city blocks across the wetland")
    skyline.box("ocean", (0.0, 0.0, -0.32), (960.0, 960.0, 0.58))
    for ring, d in enumerate((44.0, 92.0, 151.0)):
        for j in range(15 + 4 * ring):
            a = 2 * pi * j / (15 + 4 * ring) + 0.23 * ring
            x, y = d * sin(a), d * cos(a)
            if y < 0 and abs(x) < 24.0 and ring == 0:
                continue
            w = rng.uniform(8.15, 14.71)
            depth = rng.uniform(10.3, 15.28)
            skyline.box("cement", (x, y, 0.109), (w + 6.3, depth + 5.83, 0.463))
            block(skyline, x, y, 0.337, w, depth, rng.randint(5, 13 + 3 * ring), rng)
    for side in (-1, 1):
        for j in range(4):
            x = (13.5 + j * 12.5) * side
            skyline.box("concrete", (x, 8.51, 0.133), (14.0, 18.26, 0.831))
            block(skyline, x, 8.51, 0.492, 11.96, 15.24, rng.randint(4, 9), rng)
    grounds(skyline, rng)
    skyline.build()

    reeds = Model("Landing | sedges, cattails and wet timber")
    track(
        reeds,
        p,
        -48.0,
        -10.0,
        columns=1,
        span=0.241,
        keys=("cedar", "cedar", "elm"),
        apron=0.212,
        base=0.261,
        bevel=0.009,
        split=0.008,
        bed="ebony",
        rng=rng,
    )
    for side in (-1, 1):
        for t in range(21):
            y = -46.0 + t * 1.78
            x = p.edge(y, side) + side * 0.113
            reeds.pole("vinyl", (x, y, -0.093), (x, y, 1.944), 0.057, sides=8)
            reeds.pole("silver", (x, y, 1.94), (x, y, 1.969), 0.063, sides=8)
            if t % 3 == 0:
                reeds.box("studio", (x, y, 1.819), (0.13, 0.133, 0.162))
                light("Deck fixture", (x, y, 1.76), 0.81)
        for h in (0.814, 1.389, 1.64, 1.925):
            rail = [(p.edge(y, side) + side * 0.113, y, h) for y in (-46.0, -35.0, -28.0, -21.0, -14.0, -10.4)]
            reeds.cable("elm" if h > 1.8 else "iron", rail, 0.042 if h > 1.8 else 0.019, sides=7)
        for n in range(17):
            y = -48.0 + n * 2.337
            x = p.edge(y, side) + side * rng.uniform(1.7, 5.46)
            boulder(reeds, "moss", (x, y, -0.541), (1.77, 2.53, 0.672), rng)
            for _ in range(16):
                v = y + rng.uniform(-1.97, 1.97)
                u = x + side * rng.uniform(-0.98, 1.62)
                blades(reeds, (u, v, -0.07), rng.uniform(0.832, 2.356), rng, stems=9, flower="wheat")
    track(
        reeds, p, -10.0, -0.82, columns=5, span=0.54, keys=("concrete", "cement"), apron=0.33, bed="vinyl", rng=rng
    )
    reeds.box("cement", (0.0, -5.611, 0.492), (36.0, 9.359, 1.179))
    reeds.box("concrete", (0.0, 8.43, 0.55), (15.32, 19.1, 1.21))
    for side in (-1, 1):
        for j in range(5):
            x = side * (5.06 + 3.147 * j)
            reeds.pole("ink", (x, -8.0, 0.991), (x, -8.0, 4.171), 0.05, sides=8)
            reeds.pole("silver", (x, -8.0, 4.171), (x - 0.639 * side, -8.0, 4.171), 0.043, sides=8)
            reeds.box("office", (x - 0.596 * side, -8.0, 4.118), (0.432, 0.146, 0.061))
            light("Quayside light", (x - 0.59 * side, -8.0, 4.06), 3.2)
    reeds.build()
    house = Model("Wetland duplex | mezzanine and half-unpacked suitcases")
    duplex(house, rng)
    entry(house, 1.76)
    furniture(house, 1.76, rng)
    house.build()
