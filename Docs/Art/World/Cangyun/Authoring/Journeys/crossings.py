"""Water passages and the snow pass. Coordinates share the measured atlas relief."""

from math import cos, sin, pi, tau

from craft import hall, lantern, moon_gate, roof, stone_lamp
from company import attendant, gaze_at
from garden import blades, tree
from geometry import Model, light, track, weather
from stonework import boulder, cliff_path, ring_seal


def lotus(m, xyz, size, rng, *, golden=False):
    x, y, z = xyz
    if not golden:
        for j in range(3):
            a = j * tau / 3.0
            u, v = x + size * 0.132 * cos(a), y + size * 0.132 * sin(a)
            radius = size * rng.uniform(0.122, 0.272)
            centre = m.point((u, v, z + 0.009))
            last = None
            for k in range(15):
                t = tau * k / 15 + a
                index = m.point((u + radius * cos(t), v + radius * sin(t), z + 0.027 + 0.009 * sin(3.0 * t)))
                if last is not None:
                    m.face("spruce" if j == 2 else "willow", centre, last, index)
                last = index
    h = z + size * rng.uniform(0.19, 0.387)
    m.pole("gold" if golden else "reed", (x, y, z - 0.04), (x, y, h), size * 0.014, sides=5)
    m.cushion(
        "gilt" if golden else "wheat", (x, y, h), (size * 0.049, size * 0.049, size * 0.061), loops=4, sides=9
    )
    for j in range(14):
        a = j * 2.399
        r = size * (0.132 - 0.007 * j)
        rise = size * (0.062 + 0.007 * j)

        def point(d, w, b):
            return m.point((x + cos(a) * d - sin(a) * w, y + sin(a) * d + cos(a) * w, h + b))

        base = point(0.016 * size, 0, -0.019 * size)
        left = point(0.54 * r, -0.035 * size, 0.27 * rise)
        right = point(0.54 * r, 0.035 * size, 0.27 * rise)
        tip = point(r, 0, rise)
        keel = point(0.56 * r, 0, 0.057 * rise)
        key = ("gilt" if j % 2 else "gold") if golden else ("blush" if j % 2 else "lotus")
        m.face(key, base, left, tip, keel)
        m.face(key, base, keel, tip, right)


def macaque(m, xyz, rng):
    """The little macaque sits low with its paws close together and ears pinned back."""
    x, y, z = xyz
    m.cushion("sienna", (x, y + 0.067, z + 0.22), (0.166, 0.147, 0.204))
    m.cushion("hemp", (x, y - 0.022, z + 0.254), (0.122, 0.098, 0.155))
    m.cushion("sienna", (x, y - 0.026, z + 0.447), (0.133, 0.117, 0.122), sides=15, loops=9)
    m.cushion("tanned", (x, y - 0.119, z + 0.426), (0.101, 0.056, 0.085))
    m.cushion("skin", (x, y - 0.155, z + 0.393), (0.062, 0.046, 0.048))
    for side in (-1, 1):
        u = x + side * 0.045
        m.cushion("sienna", (x + side * 0.119, y - 0.052, z + 0.451), (0.041, 0.024, 0.053))
        m.cushion("skin", (x + side * 0.124, y - 0.071, z + 0.448), (0.025, 0.012, 0.031))
        m.cushion("hazel", (u, y - 0.168, z + 0.458), (0.019, 0.012, 0.022))
        m.cushion("pearl", (u - 0.004, y - 0.181, z + 0.467), (0.004, 0.003, 0.004), loops=4, sides=6)
        m.cushion("ink", (x + side * 0.012, y - 0.196, z + 0.405), (0.006, 0.008, 0.004), loops=4, sides=6)
        m.cushion("sienna", (x + 0.128 * side, y + 0.016, z + 0.139), (0.083, 0.137, 0.14), yaw=-side * 0.38)
        m.cushion("tanned", (x + 0.143 * side, y - 0.071, z + 0.038), (0.063, 0.099, 0.041), yaw=-side * 0.26)
        m.cable(
            "sienna",
            [
                (x + side * 0.089, y + 0.024, z + 0.34),
                (x + side * 0.151, y - 0.039, z + 0.251),
                (x + side * 0.106, y - 0.151, z + 0.221),
                (x + side * 0.061, y - 0.164, z + 0.289),
            ],
            0.051,
            end_radius=0.028,
        )
        m.cushion("tanned", (x + side * 0.041, y - 0.164, z + 0.289), (0.043, 0.029, 0.044))
        for j in range(4):
            h = z + 0.267 + j * 0.011
            m.pole(
                "skin", (x + side * 0.037, y - 0.184, h), (x + side * 0.004, y - 0.18, h + 0.003), 0.006, 0.004, 5
            )
    m.cable(
        "sienna",
        [
            (x, y + 0.12, z + 0.164),
            (x - 0.142, y + 0.24, z + 0.094),
            (x - 0.277, y + 0.162, z + 0.04),
            (x - 0.396, y + 0.072, z + 0.05),
            (x - 0.422, y + 0.026, z + 0.129),
        ],
        0.026,
        end_radius=0.017,
        sides=7,
    )
    for j in range(42):
        a = rng.uniform(-pi, pi)
        h = rng.uniform(0.526, 0.545)
        root = (x + 0.067 * cos(a), y - 0.028 + 0.067 * sin(a), z + h)
        m.pole(
            "sienna",
            root,
            (root[0] + 0.014 * cos(a), root[1] + 0.037, root[2] + rng.uniform(0.021, 0.061)),
            0.009,
            0.0011,
            4,
        )


def yueying(p, rng):
    shore = Model("Moon gate | willows and lantern-lit lotus leaves")
    for side in (-1, 1):
        for j in range(5):
            x = side * rng.uniform(4.26, 7.83)
            y = -39.4 + j * 3.33
            tree(shore, (x, y, 0.847), rng.uniform(5.26, 8.21), rng, species="willow", full=j % 3 == 0)
        for j in range(27):
            y = rng.uniform(-38.91, -25.58)
            x = side * rng.uniform(3.12, 9.06)
            blades(shore, (x, y, 0.913), rng.uniform(0.16, 0.84), rng, flower="wheat")
        for y in (-36.0, -31.0, -26.42):
            stone_lamp(shore, 3.05 * side, y, 0.963, 1.05)
        for i in range(74):
            x = rng.uniform(2.73, 12.56) * side
            y = rng.uniform(-17.76, 3.74)
            if i % 3 == 0 or (x > 0 and y > 0):
                lotus(shore, (x, y, 0.008), rng.uniform(0.67, 1.38), rng)
            else:
                shore.cushion(
                    "spruce", (x, y, 0.026), (0.294, 0.217, 0.019), loops=4, sides=8, yaw=rng.random() * pi
                )
        for y in (-14.0, -7.0, -0.6):
            light("Moon bridge lantern", (side * 2.28, y, p.elevation(y) + 1.52), 1.81)
        for j in range(3):
            y = 8.21 + j * 1.36
            x = side * (4.537 + 0.17 * j)
            attendant(
                "Gate disciples",
                (x, y, p.elevation(y) + 0.063),
                gaze_at(x, y, (2.943, 11.82)),
                rng,
                role="dyer" if j % 2 else "porter",
                coat="brocade" if j == 0 else "linen",
                trim="teal",
                weapon=j != 1,
            )
    macaque(shore, (2.857, 11.757, 2.682), rng)
    weather(shore, "stars", ((-11, 11), (-30, 13), (0.54, 5.96)), 398, 0.036, rng)
    shore.build()

    court = Model("Behind the moon gate | listening terrace")
    court.box("brick", (0, 33.0, 1.893), (38.0, 25.65, 1.543))
    track(
        court,
        p,
        20.56,
        43.0,
        keys=("flagstone1", "flagstone2", "flagstone4"),
        span=0.88,
        apron=0.21,
        columns=6,
        rng=rng,
        bed="limestone",
    )
    court.box("pond", (0, 32.63, 2.726), (32.0, 21.0, 0.024))
    for side in (-1, 1):
        for i in range(71):
            x = side * rng.uniform(4.56, 14.61)
            y = rng.uniform(23.23, 42.71)
            lotus(court, (x, y, 2.748), rng.uniform(0.83, 1.65), rng)
        for j in range(9):
            x = 4.27 * side
            y = 24.2 + j * 2.067
            court.pole("limestone", (x, y, 2.591), (x, y, 3.652), 0.071, sides=9)
            if j % 3 == 0:
                stone_lamp(court, x, y, 2.638, 1.038)
            if j < 8:
                court.pole("limestone", (x, y, 3.561), (x, y + 2.067, 3.561), 0.073, sides=9)
        hall(court, (side * 14.6, 38.462, 2.853), 7.721, 6.0, 4.29, lit=True, roof_key="celadon", timber="elm")
        tree(court, (side * 11.74, 24.32, 2.599), 10.0, rng, species="willow")
    hall(court, (0, 47.0, 2.83), 19.53, 11.14, 7.2, roof_key="celadon", lit=True)
    moon_gate(court, (0, 38.514, 2.956), 2.61, width=14.22, frame="elm", band="bronze", lit=True, cap="celadon")
    court.build()


def cangbo(p, rng):
    from mountains import watershed

    watershed(
        rng,
        base=-69.0,
        radii=(71.0, 147.0, 257.0),
        heights=(117.0, 164.0, 210.0),
        terrain="gorge",
        window=142.0,
        columns=476,
        rows=42,
    )
    ledge = Model("Cangbo | projecting shelf and the split ridgeline")
    cliff_path(ledge, p, -52.0, 19.5, rng, apron=1.17, depth=25.72, spacing=3.67)
    track(
        ledge,
        p,
        -44.0,
        19.68,
        keys=("shale", "shale", "rock", "shale"),
        span=1.239,
        columns=3,
        apron=0.944,
        base=0.894,
        bevel=0.039,
        bed="jet",
        rng=rng,
    )
    for side in (-1, 1):
        # The wind is strongest where the slab narrows. The gap in the rocks
        # frames the hanging waterfall on the east side of the original gorge.
        for j in range(11):
            y = -44.0 + j * 3.71
            x = p.edge(y, side) + side * rng.uniform(2.29, 4.51)
            h = p.elevation(y)
            scale = rng.uniform(1.035, 4.74) * (0.411 if y > -28 else 1.0)
            boulder(ledge, "shale", (x, y, h - 3.69), (1.89, 2.618, 4.18 + scale), rng, sides=10)
            if j in (1, 4, 7) or j == 9 and side < 0:
                tree(ledge, (x, y, h + scale - 0.61), rng.uniform(8.3, 13.7), rng)
        for j in range(22):
            y = rng.uniform(-46.0, 19.0)
            at = p.edge(y, side) + side * rng.uniform(0.35, 1.04)
            size = rng.uniform(0.121, 0.453)
            h = p.elevation(y)
            boulder(
                ledge,
                rng.choice(("shale", "rock", "moss")),
                (at, y, h - 0.24),
                (size, 1.75 * size, 1.37 * size),
                rng,
                sides=7,
            )
            blades(ledge, (at, y, h - 0.111), rng.uniform(0.22, 0.79), rng, keys=("reed", "autumn", "wheat"))
        for j in range(19):
            x = side * rng.uniform(14.0, 39.0)
            y = rng.uniform(-53.0, 7.0)
            width = rng.uniform(1.79, 6.18)
            drop = rng.uniform(16.0, 22.58)
            boulder(
                ledge,
                "shale",
                (x, y, -drop),
                (width, width * 1.14, drop + rng.uniform(6.14, 16.239)),
                rng,
                sides=11,
                lean=0.21,
            )
        for _ in range(41):
            y = rng.uniform(-32, 15.7)
            x = p.edge(y, side) + side * rng.uniform(1.21, 3.24)
            z = p.elevation(y)
            width = rng.uniform(0.314, 1.244)
            for j in range(rng.randint(2, 6)):
                boulder(
                    ledge,
                    rng.choice(("shale", "coal", "rock")),
                    (x, y, z - 0.438 + 0.162 * j),
                    (width, width * 1.246, 0.175 + rng.uniform(0.024, 0.11)),
                    rng,
                    sides=7,
                )
    ledge.build()
    spell = Model("A held breath | pressure lines, stone cairns and motionless spray")
    x, y, z = -0.713, 2.7, 1.73
    ring_seal(spell, (x, y, z + 0.086), 2.359, key="soul", count=16)
    ring_seal(spell, (x, y, z + 0.092), 1.472, key="bronze", count=9)
    for j in range(9):
        a = j * tau / 9
        spell.pole(
            "soul",
            (x + 0.28 * cos(a), y + 0.28 * sin(a), z + 0.078),
            (x + 1.23 * cos(a + 0.87), y + 1.23 * sin(a + 0.87), z + 0.079),
            0.013,
            0.008,
            sides=5,
        )
    for side in (-1, 1):
        for j in range(3):
            x = p.edge(2.172 + 1.736 * j, side) + side * 0.706
            v = 1.381 + 1.975 * j
            z = p.elevation(v)
            for k in range(5):
                w = 0.51 - 0.082 * k
                boulder(spell, "shale", (x, v, z - 0.093 + 0.169 * k), (w, w * 0.74, 0.198), rng, sides=7)
            spell.cushion("soul", (x, v, z + 0.873), (0.111, 0.11, 0.234))
            light("Charged stones", (x, v, z + 0.96), 2.013)
        for j in range(45):
            x = rng.uniform(4.93, 19.62) * side
            v = rng.uniform(-19.0, 41.0)
            size = rng.uniform(0.086, 0.628)
            boulder(spell, "shale", (x, v, rng.uniform(-3.0, 12.0)), (size, size * 0.82, size * 0.67), rng, sides=6)
        for j in range(5):
            x = side * (13.8 + 3.04 * j)
            v = 30.9 + 8.63 * j
            r = rng.uniform(0.82, 2.13)
            boulder(spell, "shale", (x, v, rng.uniform(-1, 8.3)), (r, r * 1.23, r * 0.748), rng, sides=12)
    for j in range(83):
        angle = tau * j / 83
        r = rng.uniform(3.6, 9.24)
        h = rng.uniform(2.198, 7.82)
        size = rng.uniform(0.032, 0.149)
        boulder(
            spell,
            "debris",
            (-0.713 + r * cos(angle), y + r * sin(angle), h),
            (size, 0.684 * size, 0.621 * size),
            rng,
            sides=5,
            floating=True,
        )
    weather(spell, "embers", ((-7, 7), (-19, 18), (1.3, 9.0)), 434, 0.022, rng)
    spell.build()
    for side in (-1, 1):
        a = p.edge(2.68, side) + side * 0.704
        attendant(
            "Formation keeper",
            (a, 2.68, 1.743),
            gaze_at(a, 2.68, (0, 2.69)),
            rng,
            role="porter",
            ranked=True,
            together=True,
            coat="teal" if side < 0 else "indigo",
            trim="linen",
        )


def pendant(m, centre, phase, key):
    """A folded paper slip, weighted at the tassel and open along its two sides."""
    x, y, z = centre
    prev = None
    for k in range(9):
        t = k / 8
        row = []
        for j in range(5):
            u = j / 4
            row.append(
                m.mapped(
                    (
                        x + (u - 0.5) * 0.197 + 0.061 * t * sin(5 * t + phase),
                        y - 0.065 * t - 0.018 * t * cos(4.3 * u + phase),
                        z - 0.352 * t,
                    ),
                    t,
                    u,
                )
            )
        if prev:
            m.band(key, prev, row, smooth=True)
        prev = row


def youdu(p, rng):
    from lettering import lettering

    street = Model("Youdu | New Year's Eve lantern strings")
    for row, y in enumerate((-9.0, -3.47, 7.0, 14.9, 23.0, 30.5, 41.0, 50.0, 62.0, 73.0, 86.0, 96.14, 104.0)):
        centre = p.centre(y)
        left = centre - (2.37 if y < 39 else 2.19)
        right = centre + (2.47 if y < 54 else 2.692)
        a, b = left - 0.082, right + 0.082
        z = p.elevation(y)
        for x in (a, b):
            street.lathe("limestone", (x, y, z - 0.087), [(0.16, 0), (0.16, 0.17), (0.092, 0.281)], sides=8)
            street.pole("elm", (x, y, z + 0.114), (x, y, z + 4.362), 0.077, 0.054, 9)
            street.lathe("bronze", (x, y, z + 4.26), [(0.054, 0), (0.083, 0.022), (0.089, 0.101), (0.036, 0.149)])

        def line(t):
            return (a + (b - a) * t, y + 0.072 * sin(4 * t), z + 4.233 - 0.561 * 4 * t * (1 - t))

        street.cable("hemp", [line(j / 18) for j in range(19)], 0.022)
        for i in range(5):
            u, v, h = line(0.105 + i * 0.1975)
            size = 0.843 if i % 2 == 0 else 0.719
            shade = "lamp" if (i + row) % 3 == 1 else "redlamp"
            lantern(street, (u, v, h - 0.638 * size), size, shade, illuminated=i in (0, 2, 4))
            if row % 2 == 0 or row == 5:
                pendant(street, (u, v, h - 1.152 * size), i, "saffron" if shade == "redlamp" else "scroll")
    # Across the water small golden lotus lamps accompany the painted boat.
    for j in range(58):
        y = rng.uniform(-3.21, 101.46)
        x = rng.uniform(-8.3, -3.125) if y < 57 else rng.uniform(-3.4, 1.9)
        if 10.0 < y < 26.0:
            continue
        size = rng.uniform(0.46, 1.15)
        street.lathe(
            "sienna", (x, y, 0.012), [(size * 0.134, 0), (size * 0.266, 0.063), (size * 0.268, 0.091)], sides=11
        )
        lotus(street, (x, y, 0.079), size, rng, golden=True)
        if j % 3 == 0:
            light("Lotus glimmer", (x, y, 0.396), 1.591)
    for y in (13.0, 16.0, 19.3, 22.1):
        light("Cabin light", (-2.755, y, 2.61), 4.02)
    street.build()

    stall = Model("Lantern fair | a rack of riddles, sweets and tea")
    for index, (x, y, title) in enumerate(((5.732, -6.81, "元初节"), (4.27, 32.6, "灯谜"), (8.631, 79.383, "茶"))):
        z = p.elevation(y)
        for dy in (-1.51, 1.51):
            for dx in (-0.569, 0.566):
                stall.pole("elm", (x + dx, y + dy, z - 0.052), (x + dx, y + dy, z + 3.281), 0.064, sides=7)
        stall.box("cedar", (x, y, z + 0.978), (1.391, 3.383, 0.142))
        stall.box("lacquer", (x, y, z + 0.474), (1.28, 3.171, 0.907))
        for i in range(18):
            stall.box("ebony", (x - 0.662, y + (i - 8.5) * 0.167, z + 0.461), (0.061, 0.052, 0.899))
        stall.box("ebony", (x, y, z + 2.914), (1.529, 3.61, 0.137))
        roof(stall, (x, y, z + 3.046), 2.291, 3.768, 0.527, colour="celadon")
        # The sign is turned to the walking side of the counter.
        stall.box("lacquer", (x - 0.963, y - 1.293, z + 2.023), (0.096, 0.593, 1.584))
        for edge in (-0.266, 0.266):
            stall.box("bronze", (x - 1.016, y - 1.293 + edge, z + 2.023), (0.027, 0.036, 1.477))
        lettering(stall, title, (x - 1.039, y - 1.293, z + 2.029), 0.349, "gilt", vertical=True, yaw=-pi / 2)
        for j in range(5):
            v = y - 1.088 + j * 0.524
            lantern(stall, (x - 0.404, v, z + 2.281), 0.651, "lamp", illuminated=j % 2 == 0)
            if index == 1:
                pendant(stall, (x - 0.427, v, z + 1.928), j + 0.5, "scroll")
            stall.lathe(
                "celadon",
                (x - 0.376, v, z + 1.051),
                [(0.13, 0), (0.184, 0.036), (0.192, 0.07), (0.167, 0.071), (0.12, 0.031)],
                sides=12,
            )
            for k in range(9):
                a = tau * k / 9
                stall.cushion(
                    ("wheat", "sienna", "cerise")[k % 3],
                    (x - 0.376 + 0.102 * sin(a), v + 0.095 * cos(a), z + 1.14),
                    (0.041, 0.04, 0.054),
                    loops=4,
                    sides=8,
                )
        attendant(
            "Lamp seller", (x + 0.618, y, z + 0.186), -pi / 2, rng, coat="mulberry", trim="brocade", role="dyer"
        )
    stall.build()
    for j, (x, y, target) in enumerate(
        [
            (0.24, -5.0, (4.0, -5)),
            (4.882, 3.84, (2.0, 6.14)),
            (4.936, 9.98, (4.0, 7.3)),
            (4.88, 17.3, (-4.0, 17.0)),
            (4.777, 18.21, (-4.0, 18.2)),
            (4.56, 21.041, (-4.0, 18.0)),
            (4.573, 28.3, (4.0, 31.0)),
            (3.31, 30.237, (4.0, 31.0)),
            (3.64, 37.91, (4.0, 31.0)),
            (4.04, 42.51, (0.0, 40.0)),
            (5.833, 53.47, (4.0, 56.0)),
            (6.88, 58.54, (4.0, 55.0)),
            (7.92, 69.647, (6.8, 73.0)),
            (3.241, 72.13, (1.2, 71.0)),
            (3.312, 76.452, (7.97, 79.0)),
            (7.839, 81.951, (8.03, 79.0)),
            (8.1, 90.083, (1.0, 89.142)),
            (7.722, 91.2, (3.01, 91.216)),
        ]
    ):
        attendant(
            "River wanderer %02d" % j,
            (x, y, p.elevation(y)),
            gaze_at(x, y, target),
            rng,
            coat=rng.choice(("mulberry", "teal", "sienna", "brocade", "indigo", "cerise")),
            trim=rng.choice(("linen", "ink", "wheat")),
            weapon=j in (3, 6, 12),
            ranked=j % 4 == 0,
        )


def omens(m):
    """A long horned shape and a fan-tailed bird outlined against the snow sky."""
    dragon = [(-13.2 + 1.074 * j, 25.66 + 3.13 * sin(j * 0.39), 21.1 + 2.611 * sin(0.591 * j)) for j in range(20)]
    m.cable("aureole", dragon, 0.037, end_radius=0.267, sides=9)
    for i in range(4, 19):
        x, y, z = dragon[i]
        m.pole("aureole", (x, y, z), (x - 0.37, y, z + 0.527), 0.131, 0.007, sides=5)
        for side in (-1, 1):
            m.cable(
                "aureole",
                [
                    (x - 0.34, y + side * 0.16, z),
                    (x, y + side * 0.267, z - 0.126),
                    (x + 0.281, y + side * 0.108, z),
                ],
                0.028,
                sides=4,
                end_radius=0.009,
            )
    x, y, z = dragon[-1]
    m.cushion("aureole", (x + 0.397, y, z + 0.082), (0.681, 0.468, 0.397), loops=6, sides=11)
    for side in (-1, 1):
        m.cable(
            "aureole",
            [
                (x + 0.41, y + 0.26 * side, z + 0.138),
                (x + 0.11, y + 0.38 * side, z + 0.52),
                (x - 0.054, y + 0.39 * side, z + 0.857),
                (x - 0.61, y + 0.594 * side, z + 1.17),
            ],
            0.079,
            end_radius=0.018,
        )
        m.cable(
            "aureole",
            [
                (x + 0.85, y + 0.26 * side, z),
                (x + 1.71, y + 0.58 * side, z - 0.233),
                (x + 2.41, y + 0.493 * side, z + 0.51),
                (x + 2.84, y + 0.351 * side, z + 0.953),
            ],
            0.046,
            end_radius=0.007,
        )
    x, y, z = -8.361, 22.06, 16.183
    m.cable(
        "aureole",
        [
            (x - 0.54, y, z - 0.41),
            (x, y, z),
            (x + 0.12, y, z + 0.58),
            (x + 0.496, y, z + 0.72),
            (x + 0.766, y, z + 0.586),
        ],
        0.151,
        end_radius=0.023,
    )
    for side in (-1, 1):
        for j in range(13):
            t = j / 12
            m.cable(
                "aureole",
                [
                    (x, y, z),
                    (x + 0.961 * side, y + 0.93 * t, z + 0.627 - 0.52 * t),
                    (x + side * 1.972, y + 1.694 * t, z + 1.142 - 1.164 * t),
                    (x + side * (3.524 - 0.93 * t), y + 2.718 * t, z + 2.726 - 3.018 * t),
                ],
                0.076,
                end_radius=0.008,
            )
        for j in range(5):
            m.cable(
                "aureole",
                [
                    (
                        x - 0.271 - 0.367 * i,
                        y + side * j * 0.136 + 0.169 * i,
                        z - 0.199 - 0.411 * i + 0.511 * sin(0.7 * i + j * 0.46),
                    )
                    for i in range(12)
                ],
                0.08,
                end_radius=0.008,
            )


def north_gate(p, rng):
    from mountains import watershed

    watershed(
        rng,
        terrain="glacier",
        surface="alpine",
        base=-8.0,
        radii=(133.0, 242.0, 376.0),
        heights=(71.0, 159.0, 222.0),
        window=94.0,
    )
    trail = Model("Snow line | broken slates emerging from the moraine")
    track(
        trail,
        p,
        -59.4,
        8.91,
        keys=("snowStone", "snowStone", "frostStone", "snowStone"),
        columns=2,
        span=1.472,
        apron=0.173,
        rng=rng,
        bed="shale",
        bevel=0.044,
    )
    for side in (-1, 1):
        for j in range(182):
            y = rng.uniform(-59.0, 8.14)
            x = p.edge(y, side) + side * rng.uniform(0.18, 1.77)
            r = rng.uniform(0.167, 0.967)
            z = p.elevation(y) - 0.251
            trail.cushion(
                "snowStone", (x, y, z - 0.061), (r, r * 1.573, rng.uniform(0.221, 0.478)), sides=9, loops=5
            )
            if j % 5 == 1:
                boulder(trail, "frostStone", (x + side * 0.517, y, z), (r * 0.69, r, r * 0.741), rng)
        for y in (-48.0, -37.0, -12.0, 4.29):
            x = p.edge(y, side) + side * 0.976
            z = p.elevation(y)
            h = rng.uniform(0.581, 1.972)
            trail.lathe(
                "shale",
                (x, y, z),
                [(0.371, -0.33), (0.322, 0.086), (0.288, 0.113), (0.176, 0.367), (0.173, h)],
                sides=6,
                irregular=0.027,
            )
            trail.cushion("snowStone", (x, y, z + h), (0.188, 0.17, 0.066), sides=9)
            for i in range(4):
                a = rng.uniform(0, tau)
                u, v = x + 0.163 * cos(a), y + 0.163 * sin(a)
                trail.pole("ice", (u, v, z + h), (u, v, z + h - rng.uniform(0.081, 0.384)), 0.024, 0.001, 5)
    weather(trail, "flakes", ((-13, 13), (-59, 34), (-1.1, 16.3)), 5561, 0.026, rng)
    trail.build()
    gate = Model("Restoration | rising keystones and revolving laws")
    for side in (-1, 1):
        for i in range(11):
            # Each stone carries its destination, a rigid delay and a rise distance.
            x = side * (4.876 - 0.054 * i)
            z = 6.71 + i * 0.814
            start = len(gate.points)
            gate.box("keystone", (x, 22.69, z), (0.916, 1.337, 0.794), 0.014 * sin(i))
            for n in range(start, len(gate.points)):
                gate.chart[n] = (0.121 + 0.077 * i, 0.014 + 0.087 * i)
        for j in range(18):
            y = rng.uniform(6.98, 22.314)
            x = side * rng.uniform(4.189, 7.31)
            lotus(gate, (x, y, p.elevation(y) + 0.036), rng.uniform(0.83, 1.64), rng, golden=True)
        for j in range(3):
            x = side * (4.66 + 2.713 * j)
            y = 21.43 + rng.uniform(-1.17, 2.93)
            for k in range(56):
                a = k * 2.399
                z = rng.uniform(7.1, 28.67)
                r = rng.uniform(0.34, 1.271)
                u, v = x + r * cos(a), y + r * sin(a)
                gate.pole("aureole", (u, v, z), (u + 0.016, v, z + rng.uniform(0.167, 1.47)), 0.014, 0.008, sides=4)
            light("Gold under snow", (x, y, 7.481), 6.76)
    for i in range(13):
        a = i / (13 - 1) * pi
        start = len(gate.points)
        x, z = 4.22 * cos(a), 15.467 + 3.886 * sin(a)
        gate.put(
            "keystone",
            (x, 22.71, z),
            (-sin(a), 0, cos(a)),
            [(0.536, -0.431), (0.63, -0.37), (0.637, 0.358), (0.557, 0.44)],
            sides=8,
        )
        for n in range(start, len(gate.points)):
            gate.chart[n] = (0.972, 0.407 + 0.42 * abs(cos(a)))
    for slot, (y, r, n) in enumerate(((21.923, 4.062, 22), (21.831, 3.137, 18))):
        first = len(gate.points)
        ring_seal(gate, (0, y, 13.117), r, key="glyph", count=n, vertical=True)
        for i in range(first, len(gate.points)):
            gate.chart[i] = (slot, 0.0)
    ring_seal(gate, (0, 21.716, 6.659), 2.564, key="bronze", count=15)
    weather(gate, "embers", ((-10.0, 10.0), (17.0, 28.0), (6.0, 24.0)), 1192, 0.061, rng)
    omens(gate)
    gate.build()
