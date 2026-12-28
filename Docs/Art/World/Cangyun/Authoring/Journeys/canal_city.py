"""A fictional stretch of Osaka seen from above the plant rooms.
The channel, bridge decks and quays continue below the playable span.
No claim is made about a specific real-world address."""

from math import cos, pi, sin

from city_crowns import balconies, crown, duplex, round_tower, upper_garden
from geometry import Model

BANKS = (33.0, 53.0)
DECK = 74.13


def office_bays(m, a, b, h, u, v, cells, bays):
    def window(t, z):
        return m.mapped(
            (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 1.37 + (h - 1.37) * z),
            u + t * cells,
            1.0 - (v + z * bays),
        )

    m.face("windowBay", window(0.0, 0.0), window(1.0, 0.0), window(1.0, 1.0), window(0.0, 1.0))


def offices(m, x, y, w, d, h, rng, *, trim=True):
    """Hang a curtain wall between the corner columns. Each face gets
    its own bank of rooms with whole bays at the ends and an integer
    floor count. Do not share one lit room across an entire skyline."""
    sign = rng.choice(("blueglass", "amberglass", "slateGlass", "cement"))
    bays = max(2, round(h / 3.437))
    start = rng.randrange(100), rng.randrange(100)
    m.box("cement", (x, y, 0.63), (w * 1.019, d * 1.019, 2.33))
    m.box("slateGlass", (x, y, h * 0.5), (w - 0.093, d - 0.093, h))
    ring = [(x + a * w * 0.5, y + b * d * 0.5) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
        span = w if not i % 2 else d
        cells = max(3, round(span / 2.17))
        u = start[0] + 13 * i
        v = start[1]
        office_bays(m, a, b, h, u, v, cells, bays)
        if trim:
            for k in range(cells):
                t = k / cells
                p = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, h * 0.5
                m.box("cement" if k else "iron", p, (0.113, 0.113, h))
        for k in range(1, 1 + bays, max(1, bays // 8) if trim else max(3, bays // 3)):
            z = 1.37 + (h - 1.37) * k / bays
            m.box(sign, ((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5, z), (span, 0.151, 0.133), i * pi * 0.5)
    m.box("concrete", (x, y, h - 0.073), (w + 0.073, d + 0.073, 0.271))
    m.box(sign, (x, y, h + 0.179), (w + 0.137, d + 0.137, 0.187))
    m.box("cement", (x, y, h + 0.31), (w - 0.537, d - 0.537, 0.11))
    if trim:
        m.box("cement", (x - w * 0.21, y, h + 1.67), (0.31 * w, 0.53 * d, 2.89))
        for i in range(3):
            m.box("iron", (x + w * 0.17, y + (i - 1) * d * 0.23, h + 0.73), (w * 0.17, d * 0.137, 0.713))
            m.cushion("vinyl", (x + w * 0.17, y + (i - 1) * d * 0.23, h + 1.117), (0.457, 0.457, 0.071), sides=11)
    if trim:
        m.pole("iron", (x, y, h), (x, y, h + 4.73), 0.063, 0.037, sides=7)
        m.cushion("redlamp", (x, y, h + 4.79), (0.173, 0.173, 0.231), sides=9)


def blocks(m, rng):
    # Keep an entire block free for the roof, the distant adjacent annex
    # and the two approach links. Subdivide irregularly at street corners.
    for xs in range(-8, 9):
        x = xs * 26.713
        for j, centre in enumerate(
            (-189.0, -161.0, -131.0, -101.0, -73.0, -46.0, -21.0, 7.0, 81.0, 109.0, 137.0, 167.0, 197.0)
        ):
            if abs(x) < 20.0 and -90.0 < centre < 105.0:
                continue
            if xs in (-4, 4) and -30.0 < centre < 85.0:
                continue
            if (xs in (-3, -2) and j == 8) or (xs == -1 and j == 7):
                continue
            near = abs(x) < 89 and abs(centre) < 99
            lot = rng.uniform(13.17, 20.71)
            depth = rng.uniform(12.11, 19.53)
            h = rng.uniform(23.0, 61.0) + 83.0 * rng.random() ** 2
            if j in (6, 7) and abs(xs) < 2:
                h = min(h, 57.13)
            pattern = (j * 19 + xs * 7) % 13
            if pattern in (1, 7):
                round_tower(m, x, centre, lot * 0.511, h, rng)
            elif pattern in (5, 9):
                duplex(m, x, centre, lot, depth, h, offices, rng)
            elif near and (j + xs) % 3 == 0:
                for s in (-1, 1):
                    offices(m, x + s * 5.37, centre, 9.617, depth, h * (0.67 + 0.157 * s), rng)
            else:
                offices(m, x, centre, lot, depth, h, rng, trim=near)
                if near and pattern in (0, 2, 6, 12):
                    balconies(m, x, centre, lot, depth, h)
                elif pattern in (4, 8, 10, 11):
                    crown(m, x, centre, lot, depth, h, rng)
    upper_garden(m, -66.73, 81.0, 113.37, offices, rng)
    round_tower(m, -27.17, 7.31, 9.93, 63.71, rng)
    for d in (-241.0, -213.0, -177.0, -132.0, -87.0, -47.0, 3.0, 93.0, 137.0, 177.0, 223.0):
        for s in (-1, 1):
            x = s * rng.uniform(251.0, 317.0)
            h = rng.uniform(67.0, 173.0)
            offices(m, x, d, 24.0, 23.0, h, rng, trim=False)
    for d in (-23.0, 114.0):
        x = 103.71 if d < 0 else -103.71
        offices(m, x, d, 24.17, 17.3, 151.3, rng)
        offices(m, x + 4.13, d, 9.13, 9.13, 161.0, rng)


def arch(m, x):
    bottom = 6.37
    m.box("concrete", (x, 43.0, bottom - 0.417), (13.0, 39.0, 0.753))
    m.box("asphalt", (x, 43.0, bottom), (12.11, 39.0, 0.113))
    for s in (-1, 1):
        u = x + 6.0 * s
        a = [(u, 23.5 + t * 0.39, bottom + 0.13 + 11.1 * sin(pi * t / 100.0)) for t in range(101)]
        m.cable("iron", a, 0.343, sides=9)
        m.cable("paperLight", [(w + s * 0.341, y, z) for w, y, z in a], 0.047, sides=6)
        m.box("iron", (u, 43.0, bottom + 0.473), (0.217, 39.0, 1.17))
        for j in range(5, 100, 5):
            m.pole("iron", (u, a[j][1], bottom), a[j], 0.063, sides=6)
            m.cushion("lamp", (u, a[j][1], bottom + 1.131), (0.091, 0.091, 0.147), sides=7)
    for y in (32.17, 53.83):
        m.box("concrete", (x, y, 2.113), (12.117, 1.137, 8.017))
    for j in range(11):
        m.box("white", (x, 24.7 + j * 3.47, bottom + 0.063), (0.137, 1.47, 0.019))


def canals(m):
    # UV lengths are metres. Low crests break the strip of reflected
    # lights seen looking down from the pedestrian bridge.
    for a, b in ((-247.0, 33.0), (53.0, 247.0)):
        m.box("cement", (0.0, 0.5 * (a + b), -1.311), (583.0, b - a, 3.117))
    for d in BANKS:
        s = -1 if d < 43.0 else 1
        m.box("concrete", (0, d + s * 0.437, 0.337), (519.0, 0.874, 1.517))
        m.box("asphalt", (0, d + s * 5.71, 0.29), (519.0, 9.617, 0.157))
        for j in range(-71, 72):
            x = j * 3.37
            m.box("white", (x, d + s * 5.71, 0.381), (1.73, 0.13, 0.017))
            if j % 3:
                continue
            m.pole("iron", (x, d + s * 0.471, 0.47), (x, d + s * 0.471, 4.31), 0.071, sides=7)
            m.cushion(
                "sodium" if s > 0 else "paperLight", (x, d + s * 0.471, 4.39), (0.213, 0.211, 0.157), sides=9
            )
    prev = None
    for j in range(42):
        y = 33.0 + 20.0 * j / 41
        row = []
        for k in range(311):
            x = 1.917 * (k - 155)
            z = -0.051 + 0.011 * cos(0.73 * x + 0.3 * y) + 0.031 * sin(x * 1.31 - y * 3.71)
            row.append(m.mapped((x, y, z), x, 1.0 - y))
        if prev:
            m.band("nightCanal", prev, row, smooth=True)
        prev = row
    for x in (-107.0, -43.17, 51.3, 107.0, 161.13):
        arch(m, x)


def road_car(m, x, d, sign, rng):
    def part(colour, shape, *args):
        index = len(m.points)
        shape("nightTraffic", *args)
        for j in range(index, len(m.points)):
            m.chart[j] = (x, 1.0 - sign)
            m.paint[j] = (*colour, 1.0)

    tint = rng.choice(((0.11, 0.17, 0.27), (0.41, 0.19, 0.097), (0.317, 0.37, 0.41), (0.61, 0.671, 0.71)))
    part(tint, m.box, (x, d, 0.91), (4.63, 1.93, 0.93))
    part((0.057, 0.093, 0.17), m.box, (x - 0.11 * sign, d, 1.47), (2.71, 1.83, 0.67))
    part(tint, m.box, (x - 0.091 * sign, d, 1.83), (2.11, 1.69, 0.073))
    for s in (-1, 1):
        part((0.83, 0.87, 1.0), m.box, (x + sign * 2.337, d + s * 0.647, 0.99), (0.131, 0.547, 0.291))
        part((1.0, 0.073, 0.027), m.box, (x - sign * 2.337, d + s * 0.637, 1.071), (0.157, 0.513, 0.291))
        for a in (-1, 1):
            u = x + a * 1.51
            part((0.014, 0.017, 0.019), m.pole, (u, d + s * 0.817, 0.697), (u, d + s * 1.037, 0.697), 0.331)


def road_lights(m, rng):
    """Each local car spans one shared longitudinal phase. Stagger within
    the slot, without allowing a faster vehicle to run through a slower one."""
    for d, sign in ((25.31, -1), (29.31, 1), (56.71, 1), (60.91, -1)):
        for k in range(15):
            x = (k - 7) * 13.0 + rng.uniform(-2.71, 2.71)
            if rng.random() < 0.19:
                continue
            road_car(m, x, d, sign, rng)


def city(rng):
    m = Model("Nightside | skyline")
    blocks(m, rng)
    m.build()
    m = Model("Nightside | quays")
    canals(m)
    road_lights(m, rng)
    m.build()
