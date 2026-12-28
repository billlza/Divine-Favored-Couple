"""Steel service walkways, fans and signal gantry above the channel."""

from math import cos, pi, sin, tau

from canal_city import DECK, offices
from geometry import Model, light, track, weather
from mathutils import Vector
from printing_street import AMBER, WHITE

NAV = (1.0, 0.073, 0.039)
COOL = (0.413, 0.637, 1.0)


def motor(m, x, y, z, index):
    m.cushion("vinyl", (x, y, z), (0.657, 0.657, 0.041), sides=49)
    m.lathe(
        "iron",
        (x, y, z),
        [
            (0.699, -0.11),
            (0.69, 0.047),
            (0.707, 0.071),
            (0.691, 0.11),
            (0.633, 0.107),
            (0.624, 0.073),
            (0.599, -0.071),
        ],
        sides=47,
        closed=True,
    )
    for r in (0.157, 0.331, 0.491, 0.583):
        m.hoop("silver", (x, y, z + 0.117), r, 0.0069, sides=47)
    for k in range(17):
        a = tau * k / 17
        m.pole("silver", (x, y, z + 0.119), (x + cos(a) * 0.661, y + sin(a) * 0.661, z + 0.119), 0.0063, sides=6)
    m.cushion("iron", (x, y, z + 0.119), (0.091, 0.091, 0.047), sides=23)
    for k in range(9):
        a = tau * k / 9 + 0.73 * index
        previous = None
        for j in range(21):
            t = j / 20
            row = []
            for l in range(7):
                q = l / 6 - 0.5
                r = 0.077 + 0.53 * t
                turn = a + 0.491 * t * t + q * (0.171 + 0.157 * sin(t * pi))
                dx, dy = cos(turn) * r, sin(turn) * r
                loc = x + dx, y + dy, z + 0.071 + q * 0.047
                row.append(m.mapped(loc, dx, 1.0 + dy))
            if previous:
                m.band("rotorMetal", previous, row, smooth=True)
            previous = row


def exchanger(m, x, y, z):
    for s in (-1, 1):
        m.box("iron", (x + 0.73 * s, y, z + 0.11), (0.147, 4.037, 0.211))
    m.box("cement", (x, y, z + 0.667), (1.913, 3.877, 1.021))
    m.box("iron", (x, y, z + 1.203), (1.937, 3.913, 0.117))
    for i in (-1, 1):
        motor(m, x, y + 0.917 * i, z + 1.271, i)
        for s in (-1, 1):
            a = x + 0.963 * s
            m.box("vinyl", (a, y + 0.94 * i, z + 0.681), (0.031, 1.711, 0.821))
            for k in range(19):
                m.box("iron", (a + s * 0.027, y + 0.94 * i, z + 0.317 + 0.041 * k), (0.061, 1.717, 0.017))
            for d in (-0.83, 0.83):
                m.box("silver", (a + s * 0.071, y + 0.94 * i + d, z + 0.697), (0.031, 0.047, 0.769))
    for i in range(3):
        m.cushion(
            "jadePatina" if i == 1 else "lamp",
            (x - 0.971, y - 0.1 + i * 0.077, z + 1.133),
            (0.021, 0.023, 0.017),
            sides=9,
        )
    for s in (-1, 1):
        outlet = x + s * 0.577
        pipe = [(outlet, y + 1.91, z + 0.537)]
        for j in range(11):
            u = pi * j / 20
            pipe.append((outlet, y + 2.117 + 0.373 * sin(u), z + 0.167 + 0.371 * cos(u)))
        pipe.append((outlet, y + 2.491, z - 0.073))
        m.cable("iron", pipe, 0.087, sides=11)
        m.hoop("vinyl", (outlet, y + 2.491, z + 0.041), 0.093, 0.013, sides=17)


def rail(m, pts):
    for x, y, z in pts:
        m.pole("iron", (x, y, z - 0.041), (x, y, z + 1.151), 0.043, sides=9)
        m.box("vinyl", (x, y, z + 0.061), (0.167, 0.177, 0.117))
    for h, r in ((0.311, 0.017), (0.617, 0.017), (0.911, 0.017), (1.137, 0.051)):
        m.cable("silver", [(x, y, z + h) for x, y, z in pts], r, sides=8)


def link(m, p, a, b, side):
    rails = []
    for i, (q, u) in enumerate(p.bands(a, b, 1.71)):

        def point(y, h, shift=0.0):
            return (p.edge(y, side) + side * (0.617 + shift), y, p.elevation(y) + h)

        if not i:
            rails.append(point(q, 0.0))
        rails.append(point(u, 0.0))
        for h in (-0.17, -1.07):
            m.pole("iron", point(q, h), point(u, h), 0.139, sides=9)
        m.pole("cement", point(q, -0.17), point(u, -1.07), 0.097, sides=8)
        m.pole("cement", point(q, -1.07), point(u, -0.17), 0.097, sides=8)
        m.pole("iron", point(q, -1.07), point(q, -0.17), 0.11, sides=8)
        m.pole("lamp", point(q, 0.031, -0.171), point(u, 0.031, -0.171), 0.011, sides=6)
        if side == 1:
            x = point(q, -1.07)[0]
            m.pole(
                "cement",
                (p.edge(q, -1) - 0.617, q, p.elevation(q) - 1.07),
                (x, q, p.elevation(q) - 1.07),
                0.139,
                sides=9,
            )
        if i % 3 == 0:
            m.cushion("paperLight", point(q, 0.87), (0.097, 0.097, 0.157), sides=11)
            light("Deck | low guide", point(q, 0.871, -0.19), 1.37, color=AMBER)
    rail(m, rails)


def signal(m, x, y, z, scale):
    m.lathe(
        "vinyl",
        (x, y, z),
        [(0.221 * scale, 0.0), (0.227 * scale, 0.091 * scale), (0.159 * scale, 0.171 * scale)],
        sides=27,
    )
    m.cushion(
        "airSignal", (x, y, z + 0.347 * scale), (0.17 * scale, 0.17 * scale, 0.247 * scale), sides=29, loops=14
    )
    for j in range(6):
        m.hoop("silver", (x, y, z + (0.211 + 0.043 * j) * scale), 0.166 * scale, 0.006 * scale, sides=23)


def mast(m, x, y, z):
    legs = [(1.0, 1.0), (1.0, -1.0), (-1.0, -1.0), (-1.0, 1.0)]

    def point(i, h):
        u, v = legs[i % 4]
        a = 0.817 - 0.039 * h
        return Vector((x + u * a, y + v * a, z + h))

    for j in range(12):
        a = j * 1.137
        b = a + 1.137
        for i in range(4):
            key = "redEnamel" if j % 4 < 2 else "iron"
            m.pole(key, point(i, a), point(i, b), 0.073, sides=8)
            m.pole(key, point(i, a), point(i + 1, b), 0.033, sides=8)
            m.pole(key, point(i, b), point(i + 1, b), 0.041, sides=7)
            if j % 2 == 0:
                m.pole(key, point(i + 1, a), point(i, b), 0.027, sides=7)
            if j == 0:
                m.box("concrete", point(i, 0.0), (0.577, 0.571, 0.413))
            if j in (5, 9):
                p = point(i, b)
                m.box("white", (p.x, p.y, p.z + 0.417), (0.171, 0.279, 1.217))
                m.cable(
                    "vinyl", [p + Vector((0.0, 0.0, 0.171)), p + Vector((0.07, 0.11, -0.327)), point(i, a)], 0.023
                )
    for s in (-1, 1):
        m.pole("iron", (x + s * 0.247, y, z), (x + s * 0.247, y, z + 14.7), 0.031, sides=9)
    for i in range(41):
        m.pole("iron", (x - 0.247, y, z + 0.341 * i), (x + 0.247, y, z + 0.341 * i), 0.023, sides=7)
    for h in (5.73, 8.417):
        p = (x + 0.91, y, z + h)
        m.pole("vinyl", (x, y, z + h), p, 0.147, sides=13)
        m.pole("iron", p, (x + 1.177, y, z + h), 0.671, 0.717, sides=39)
        m.pole("white", (x + 1.177, y, z + h), (x + 1.19, y, z + h), 0.679, sides=39)
    m.pole("redEnamel", (x, y, z + 11.17), (x, y, z + 16.137), 0.149, 0.079, sides=13)
    signal(m, x, y, z + 16.09, 1.07)
    light("Deck | mast foot", (x + 1.13, y - 0.473, z + 1.93), 4.07, color=COOL)


def access(m, x, y, z):
    # Sheeted stairwell with a raised rain cap, a door closer and vents.
    m.box("concrete", (x, y, z + 1.713), (5.713, 3.937, 3.41))
    m.box("slateGlass", (x, y, z + 3.17), (5.737, 3.973, 0.347))
    m.box("iron", (x, y, z + 3.47), (6.113, 4.271, 0.171))
    m.box("cement", (x, y, z + 3.573), (5.937, 4.17, 0.117))
    d = y - 1.973
    m.box("vinyl", (x - 0.97, d, z + 1.217), (1.57, 0.093, 2.49))
    m.box("iron", (x - 0.97, d - 0.053, z + 1.227), (1.37, 0.071, 2.417))
    m.box("slateGlass", (x - 0.97, d - 0.091, z + 1.73), (0.873, 0.053, 0.477))
    m.box("silver", (x - 0.431, d - 0.171, z + 1.031), (0.057, 0.079, 0.49))
    m.box("lamp", (x - 0.97, d - 0.157, z + 2.71), (0.79, 0.123, 0.117))
    m.box("iron", (x - 0.97, d - 0.49, z + 2.913), (2.47, 1.17, 0.17))
    light("Roof | doorway", (x - 0.97, d - 0.471, z + 2.63), 2.71, color=AMBER)
    m.box("vinyl", (x + 1.57, d - 0.017, z + 1.31), (1.473, 0.171, 1.317))
    for i in range(21):
        m.box("silver", (x + 1.57, d - 0.131, z + 0.73 + 0.057 * i), (1.391, 0.083, 0.031))
    for s in (-1, 1):
        m.pole("vinyl", (x + 2.47 * s, d - 0.091, z), (x + 2.47 * s, d - 0.091, z + 3.39), 0.061, sides=9)
        for k in range(4):
            m.hoop("iron", (x + 2.47 * s, d - 0.091, z + 0.33 + 0.77 * k), 0.063, 0.017, sides=11)


def roof_joints(m, z):
    # Flashing channels, cable clamps and lifted service boards. Keep
    # all proud fittings outside the shoe lanes and the character marks.
    for u in range(-4, 5):
        x = u * 2.917
        if -4.31 < x < 7.71:
            continue
        for j in range(18):
            d = -22.31 + j * 2.917
            m.box("vinyl", (x, d, z + 0.009), (0.031, 2.917, 0.017))
            m.box("silver", (x + 0.033, d, z + 0.011), (0.011, 2.917, 0.011))
            for s in (-1, 1):
                m.cushion("iron", (x + 0.079 * s, d + 1.37, z + 0.017), (0.041, 0.041, 0.013), loops=5, sides=9)
    for s in (-1, 1):
        for j in range(3):
            x = 4.153 * s + 0.33 * j * s
            for a, b in ((-21.773, -9.13), (10.331, 18.173)):
                m.pole("cement", (x, a, z + 0.091), (x, b, z + 0.091), 0.057, sides=11)
                for k in range(7):
                    t = a + (b - a) * (k + 0.5) / 7
                    m.box("vinyl", (x, t, z + 0.091), (0.151, 0.079, 0.193))
        for d in (-13.1, -3.97, 5.331, 15.71, 24.471):
            x = 3.33 * s
            if d in (-3.97, 5.331) and s > 0:
                continue
            m.box("slateGlass", (x, d, z + 0.017), (0.37, 2.17, 0.051))
            for k in range(29):
                m.box("iron", (x, d + 0.073 * (k - 14), z + 0.043), (0.367, 0.029, 0.013))


def deck(m, z, p):
    roof_joints(m, z)
    access(m, 7.117, 22.31, z)
    access(m, -7.31, -13.37, z)
    # Raised curbs are kept outside the full controllable route profile.
    for s in (-1, 1):
        rail(m, [(s * 13.17, -23.47 + 1.73 * i, z) for i in range(32)])
        for j in range(5):
            d = -19.437 + j * 11.717
            signal(m, s * 12.97, d, z, 0.773)
            light("Deck | corner", (s * 12.437, d, z + 0.471), 0.73, color=NAV)
            x = s * 9.71
            if j not in (2, 4) and not (j == 0 and s == 1):
                exchanger(m, x, d, z)
        for d in (-24.0, 31.0):
            throat = p.edge(d, s) + s * 0.617
            span = abs(s * 13.17 - throat)
            count = round(span / 1.117)
            low = -23.47 if d < 0 else -23.47 + 1.73 * 31
            rail(m, [(throat + s * span * i / count, d + (low - d) * i / count, z) for i in range(count + 1)])
        for j in range(6):
            x = s * (5.37 + j * 0.91)
            for d in (-17.0, 7.0, 17.0):
                m.box("iron", (x, d, z + 0.039), (0.107, 7.171, 0.077))
        for u in range(3):
            pipe = 10.73 + u * 0.397
            m.pole("iron", (s * pipe, -21.377, z + 0.473), (s * pipe, 28.73, z + 0.473), 0.133, sides=13)
            for k in range(27):
                q = -21.0 + 1.83 * k
                m.pole("vinyl", (s * pipe, q, z + 0.473), (s * pipe, q + 0.091, z + 0.473), 0.159, sides=13)
        for j in range(18):
            d = -22.917 + j * 3.037
            m.box("cement", (s * 7.77, d, z + 0.017), (6.41, 0.017, 0.033))
    mast(m, -6.47, 25.13, z)
    mast(m, 7.117, -16.71, z)
    exchanger(m, 5.917, 14.713, z)
    for x, d, h in ((-7.13, -3.17, 2.17), (-8.11, 11.317, 3.117), (9.71, 12.47, 3.17), (7.117, -8.71, 2.93)):
        m.pole("vinyl", (x, d, z), (x, d, z + h), 0.051, sides=9)
        m.cushion("paperLight", (x, d, z + h), (0.157, 0.157, 0.247), sides=13, loops=9)
        light("Deck | low flood", (x, d, z + h + 0.17), 3.37, color=WHITE)
    light("Deck | worklight", (1.13, -2.317, z + 3.131), 5.31, color=AMBER)
    light("Deck | glow", (5.131, 2.717, z + 2.31), 2.97, color=COOL)


def rooftop(p, rng):
    z = DECK
    m = Model("Roof | mechanical")
    offices(m, 0.0, 3.5, 27.0, 55.0, z - 0.813, rng, trim=False)
    m.box("concrete", (0.0, 3.5, z - 0.41), (27.0, 55.0, 0.79))
    m.panel("wornFloor", (0.0, 3.5, z - 0.011), (27.0, 55.0, 0.022), spacing=0.37)
    deck(m, z, p)
    for a, b in ((-54.0, -24.0), (31.0, 71.0)):
        track(
            m,
            p,
            a,
            b,
            keys=("wornFloor", "wet", "wornFloor"),
            span=0.817,
            columns=4,
            apron=0.891,
            bed="iron",
            rng=rng,
        )
        for s in (-1, 1):
            link(m, p, a, b, s)
    for v in (1, -1):
        d = -35.33 + v * 0.17
        x = p.edge(d, v) + v * 2.53
        m.box("cement", (x, d, 69.771), (3.29, 7.171, 3.51))
        exchanger(m, x, d, 71.531)
    offices(m, -4.7, -66.0, 21.37, 26.0, 67.99, rng, trim=False)
    offices(m, 1.0, 77.0, 23.71, 14.713, 73.47, rng, trim=False)
    weather(m, "stars", ((-93.0, 97.0), (-117.0, 131.0), (101.0, 173.0)), 1327, 0.047, rng)
    m.build()
