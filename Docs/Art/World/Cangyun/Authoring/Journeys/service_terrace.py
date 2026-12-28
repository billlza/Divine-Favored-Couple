"""The mountain service terrace and open culvert. The intervention and
its aftermath revisit the same structures from different approaches.
"""

from math import cos, sin, tau
from random import Random

from barter_goods import field_trunk
from camp_footing import footings
from cliff_pines import ledges
from geometry import Model, light, track, weather
from hill_tracks import edges, ramble
from mathutils import Vector
from mountains import watershed, wooded_peak
from printing_street import AMBER, WHITE, standard
from stonework import boulder, cliff_path
from summit_range import grass
from summit_spurs import fold, timberline


def tower(m, x, d, z, h):
    """Legs, cross braces, caged ladder, feed line, and a panel antenna."""

    def point(i, t):
        a = tau * i / 3 + 0.31
        span = 1.173 - 0.83 * t
        return Vector((x + span * cos(a), d + span * sin(a), z + t * h))

    for i in range(3):
        p = point(i, 0.0)
        m.box("concrete", p, (0.817, 0.817, 0.719))
        m.pole("iron", p, point(i, 1.0), 0.087, 0.043, sides=9)
        for k in range(13):
            u, v = k / 13, (k + 1) / 13
            shade = "redlamp" if k == 12 and i == 2 else "iron"
            m.pole("iron", point(i, u), point(i + 1, u), 0.027, sides=6)
            m.pole(shade, point(i, u), point(i + 1, v), 0.021, sides=6)
            m.pole("iron", point(i, v), point(i + 1, u), 0.021, sides=6)
        tip = point(i, 1.0)
        m.box("iron", tip, (0.21, 0.21, 0.27))
        m.pole("iron", tip, tip + Vector((0, 0, 1.137)), 0.039, 0.021, sides=9)
    m.box("vinyl", (x, d, z + h), (0.93, 0.913, 0.11))
    m.pole("iron", (x, d, z + h), (x, d, z + h + 2.91), 0.079, 0.017, sides=11)
    m.cushion("redlamp", (x, d, z + h + 2.97), (0.057, 0.057, 0.097), sides=13)
    for k in range(4):
        a = 1.317 + k * 0.17
        m.pole("silver", (x - 0.621, d, z + h + a), (x + 0.621, d, z + h + a), 0.027, sides=6)
    m.cable(
        "vinyl", [(x + 0.13 * sin(t * 0.37), d + 0.23, z + 0.1 + h * t / 67) for t in range(68)], 0.021, sides=7
    )
    for side in (-1, 1):
        m.pole("iron", (x + side * 0.211, d - 0.73, z), (x + side * 0.211, d - 0.73, z + h + 0.17), 0.017, sides=7)
    for j in range(round(h / 0.27)):
        v = z + (j + 1) * 0.27
        m.pole("iron", (x - 0.211, d - 0.73, v), (x + 0.211, d - 0.73, v), 0.014, sides=5)
        if j % 4 == 1:
            m.hoop("bronze", (x, d - 0.731, v), 0.41, 0.014, sides=21)
    light("Beacon | high", (x, d - 0.471, z + h + 3.13), 1.73, color=(1.0, 0.127, 0.073))


def lamps(m, x, y, z, height, side):
    # Tripod with levelling feet, an angled yoke and a matrix of bulbs.
    for i in range(3):
        a = i * tau / 3
        p = x + 0.61 * cos(a), y + 0.61 * sin(a), z + 0.047
        m.pole("iron", (x, y, z + 0.917), p, 0.021, sides=7)
        m.cushion("tyre", p, (0.067, 0.067, 0.049), loops=5, sides=11)
    t = z + height
    m.pole("iron", (x, y, z + 0.71), (x, y, t), 0.041, 0.029, sides=9)
    m.pole("iron", (x, y - 0.81, t), (x, y + 0.81, t), 0.037, sides=8)
    for s in (-1, 1):
        d = y + 0.47 * s
        m.box("blackSteel", (x, d, t + 0.177), (0.237, 0.731, 0.51))
        for j in range(7):
            k = t + 0.371 - 0.063 * j
            m.box("iron", (x + 0.119 * side, d, k), (0.079, 0.641, 0.013))
        for j in range(8):
            for i in range(4):
                v = t + 0.041 + 0.087 * i
                m.cushion(
                    "office" if side == 1 else "paperLight",
                    (x - 0.121 * side, d + 0.081 * (j - 3.5), v),
                    (0.017, 0.031, 0.031),
                    loops=4,
                    sides=7,
                )
        light("Lighting | tripod", (x - side * 0.37, d, t + 0.047), 5.17, color=WHITE if side == 1 else AMBER)


def rail(m, points):
    for i, (x, y, z) in enumerate(points):
        m.box("concrete", (x, y, z + 0.127), (0.41, 0.41, 0.347))
        m.pole("iron", (x, y, z + 0.163), (x, y, z + 1.13), 0.061, 0.041, sides=9)
        m.cushion("redlamp" if i % 5 == 2 else "silver", (x, y, z + 1.17), (0.053, 0.053, 0.073), sides=11)
        if i:
            u, d, h = points[i - 1]
            m.pole("vinyl", (u, d, h + 1.07), (x, y, z + 1.07), 0.053, sides=10)
            m.pole("iron", (u, d, h + 0.69), (x, y, z + 0.69), 0.031, sides=9)
            m.pole("iron", (u, d, h + 0.347), (x, y, z + 0.347), 0.037, sides=8)


def terrace(z):
    # The floor stays single-valued under the moving boots. Joint lines
    # and countersunk drains live outside the protected contact lanes.
    pad = Model("Service | flags")
    pad.panel("wornFloor", (7.391, 0.411, z - 0.241), (10.731, 16.931, 0.482), spacing=0.197)
    pad.build()
    m = Model("Service | station")
    m.box("shale", (7.47, 0.41, z - 14.13), (10.731, 17.137, 27.317))
    for d in (-7.471, 8.19):
        for i in range(13):
            x = 2.591 + 0.777 * i
            m.box("iron", (x, d, z - 0.031), (0.767, 0.391, 0.079))
            for j in range(10):
                m.box("vinyl", (x + (j - 4.5) * 0.067, d, z + 0.011), (0.031, 0.293, 0.017))
        rail(m, [(2.691 + 2.37 * j, d, z) for j in range(5)])
    rail(m, [(12.391, -7.471 + 2.24 * j, z) for j in range(8)])
    tower(m, 10.81, 5.73, z, 18.71)
    lamps(m, 10.617, -4.617, z, 3.37, 1)
    lamps(m, 3.47, 6.93, z, 2.37, -1)
    lamps(m, 3.411, -6.47, z, 2.931, -1)
    for j in range(4):
        field_trunk(m, 7.11 + j * 0.993, -6.171, z)
    for j in range(3):
        field_trunk(m, 7.311 + j * 0.711, 6.117, z, 0.613)
    for s in (-1, 1):
        y = 0.19 + s * 5.317
        for i in range(21):
            a = i * tau / 21
            p = (9.717 + 0.431 * cos(a), y + 0.327 * sin(a), z + 0.017 + 0.007 * i)
            m.hoop("vinyl", p, 0.281, 0.021, sides=31)
    m.build()


def channel(p, rng):
    """Narrow downcut beside the approach. Reeds follow the longitudinal
    pitch of the channel while the stone lintels span it transversely.
    """
    m = Model("Ravine | culvert")
    last = None
    for a, b in p.bands(-38.91, -13.11, 0.217):
        strip = None
        for d in (a, b):
            x = p.edge(d, 1)
            z = p.elevation(d)
            row = [
                m.mapped((x + w, d, z + v), w * 3.17, d)
                for w, v in (
                    (0.277, -0.013),
                    (0.417, 0.213),
                    (0.791, 0.213),
                    (0.891, -0.171),
                    (2.217, -0.171),
                    (2.317, 0.21),
                    (2.817, 0.21),
                    (2.917, -0.731),
                )
            ]
            if strip:
                for j, key in enumerate(("wet", "shingle", "concrete", "charcoal", "concrete", "shingle", "wet")):
                    m.band(key, strip[j : j + 2], row[j : j + 2])
            strip = row
        t = (a + b) * 0.5
        x = p.edge(t, 1) + 1.573
        z = p.elevation(t) - 0.119
        # One continuous sheet over the sloped bed, not one level per
        # paving stone. Its irregular edge meets the retaining stones.
        for d in (a, b) if last is None else (b,):
            h = p.elevation(d)
            water = []
            for j in range(21):
                w = p.edge(d, 1) + 0.813 + j * 0.073
                r = 0.0047 * sin(11.31 * d + 3.71 * w) + 0.0031 * cos(11.37 * w - 5.17 * d)
                water.append(m.mapped((w, d, h - 0.117 + r), w, d))
            if last:
                m.band("pond", last, water, smooth=True)
            last = water
        if rng.random() < 0.423:
            grass(m, x + rng.choice((-0.611, 0.577)), t, z - 0.057, rng.uniform(0.137, 0.427), rng, 8, leaf="reed")
        if rng.random() < 0.571:
            q = rng.uniform(-0.63, 0.61)
            for i in range(3):
                w = x + q + rng.uniform(-0.037, 0.037)
                m.cable(
                    "silver",
                    [
                        (w + 0.011 * sin(17 * t + k), t + k * 0.031, p.elevation(t + k * 0.031) - 0.113)
                        for k in range(4)
                    ],
                    0.0027,
                    sides=4,
                    end_radius=0.0013,
                )
        if rng.random() < 0.41:
            for i in range(3):
                h = rng.uniform(0.113, 0.417)
                x0 = x + rng.uniform(-0.451, 0.39)
                boulder(
                    m, "moss" if i == 0 else "rock", (x0, t, z - 0.077), (0.121, 0.149, h * 0.53), rng, sides=7
                )
    for d in (-35.71, -29.83, -27.871, -19.73, -15.13):
        x = p.edge(d, 1) + 1.591
        z = p.elevation(d)
        m.box("concrete", (x, d, z + 0.271), (2.177, 0.351, 0.183))
        for j in range(5):
            m.box("iron", (x, d + 0.059 * (j - 2), z + 0.361), (2.041, 0.021, 0.031))
    m.build()


def service_road(p, rng, z):
    m = Model("Ravine | upper trail")
    start, end = float(p.d[0]), float(p.d[-1])
    for a, b in ((start, -32.19), (38.21, end)):
        ramble(m, p, a, b, 1.273)
        edges(p, a + 0.43, b - 0.41, sparse=True)
    track(
        m,
        p,
        -32.19,
        38.21,
        keys=("wet", "asphalt", "shingle"),
        span=0.931,
        columns=5,
        apron=0.647,
        bed="concrete",
        rng=rng,
    )
    cliff_path(m, p, start, end, rng, apron=1.397, depth=46.0)
    for k in range(25):
        d = -53.31 + k * 5.19
        side = -1 if k % 2 else 1
        if side == 1 and -39.0 < d < 11.0:
            side = -1
        standard(m, p, d, side, 2.71 + 0.47 * sin(d))
    for side in (-1, 1):
        for a, b in ((-51.0, -43.0), (13.31, 27.0), (46.11, 57.31), (62.31, 73.71)):
            count = round((b - a) / 2.417)
            marks = [a + (b - a) * j / count for j in range(count + 1)]
            rail(m, [(p.edge(d, side) + side * 0.419, d, p.elevation(d)) for d in marks])
    weather(m, "stars", ((-33.0, 27.0), (start + 1.0, end), (13.0, 53.0)), 537, 0.023, rng)
    m.build()
    terrace(z)
    channel(p, rng)
    footings(p)

    ridge = Random("Ravine beyond the pylon")
    boundary = watershed(
        ridge,
        base=-41.0,
        centre=(0.097, 4.31),
        radii=(92.0, 153.0, 237.0),
        heights=(73.0, 116.0, 173.0),
        columns=337,
        rows=43,
        terrain="gorge",
        sculpt=fold,
    )
    timberline(boundary)
    hills = Model("Ravine | northern summits")
    for side in (-1, 1):
        for j in range(13):
            d = -69.93 + j * 12.89
            x = side * ridge.uniform(29.0, 61.0)
            h = ridge.uniform(23.0, 53.0)
            if j % 4 == 0:
                ledges(hills, x, d, h, 8.33, 11.33, ridge)
            else:
                wooded_peak(hills, (x, d, h), (11.71, 10.73, h + 37.31), 4.37, ridge, 9, resolution=34)
    hills.build()
