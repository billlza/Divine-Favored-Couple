"""Early chapters. Original architecture and foliage live in the atlas scene."""

from math import cos, sin, tau

from craft import hall, standard, stone_lamp
from company import attendant, gaze_at
from geometry import Model, track, weather
from stonework import blade, boulder


def qingyun(p, rng):
    stairs = Model("Forecourt | lower flight and path lamps")
    # The atlas frustum ends just above the bottom seven risers.
    for i in range(7):
        y = -42.0 + i * 0.60
        z = 1.91 + 0.171 * (i + 1)
        for j in range(8):
            x = (j - 4) * 1.088
            slab = [
                (x + a, y + b, z + rng.uniform(-0.009, 0.009))
                for a, b in ((0.01, 0.006), (1.083, 0.006), (1.083, 0.598), (0.01, 0.598))
            ]
            stairs.slab(
                rng.choice(("flagstone1", "flagstone2", "flagstone3", "flagstone4")), slab, z - 0.36, bevel=0.019
            )
    for side in (-1, 1):
        for y in (-44, -31, -17.8):
            z = p.elevation(y) - 0.041
            stone_lamp(stairs, side * 4.64, y, z, size=1.36)
        for y in (-41.3, -30.1, -16.53):
            standard(stairs, 4.94 * side, y, p.elevation(y) - 0.204, -side, cloth="banner", height=5.27)
        for j in range(8):
            y = -39.6 + j * 4.21
            z = p.elevation(y)
            for _ in range(3):
                boulder(
                    stairs,
                    rng.choice(("rock", "shale", "moss")),
                    (side * rng.uniform(5.45, 6.72), y + rng.uniform(-1.8, 1.8), z - 0.23),
                    (rng.uniform(0.39, 0.92), 0.82, rng.uniform(0.52, 0.92)),
                    rng,
                    sides=6,
                )
    stairs.build()

    court = Model("Blast | shattered tile bed, radial cracks and impact pits")
    for side in (-1, 1):
        for y in (3.9, 14.0, 24.1):
            standard(court, 7.43 * side, y, 9.54, -side, cloth="banner", height=5.34)
        for _ in range(56):
            y = rng.uniform(4, 24.0)
            x = side * rng.uniform(6.9, 9.88)
            r = rng.uniform(0.053, 0.34)
            boulder(
                court,
                rng.choice(("stone", "grey", "old")),
                (x, y, 9.553 + r * 0.22),
                (r, 0.72 * r, 0.45 * r),
                rng,
                sides=5,
            )
        for _ in range(27):
            x = side * rng.uniform(10.97, 18.54)
            h = rng.uniform(9.92, 12.52)
            r = rng.uniform(0.057, 0.227)
            court.cushion("coal", (x, -0.036, h), (r, 0.043, r * 0.869), loops=4, sides=7)
            boulder(court, "old", (x, rng.uniform(0.1, 1.91), 9.551), (r * 2, r * 1.4, r * 0.93), rng, sides=6)
    for row in range(18):
        angle = (row + rng.uniform(-0.4, 0.4)) * tau / 18
        radius = rng.uniform(0.36, 1.41)
        points = []
        for _ in range(rng.randint(5, 11)):
            a = angle + rng.uniform(-0.031, 0.031)
            x = cos(a) * radius
            y = 13.9 + sin(a) * radius
            points.append((x, y, 9.57))
            if rng.random() < 0.51:
                r = rng.uniform(0.04, 0.172)
                boulder(court, "old", (x, y, 9.552), (r, 0.461 * r, 0.34 * r), rng, sides=5)
            radius += rng.uniform(0.13, 0.98)
        court.cable("coal", points, 0.025, sides=4, end_radius=0.004)
    for _ in range(176):
        a = rng.random() * tau
        r = rng.uniform(1.57, 6.18)
        size = 0.032 + 0.137 * rng.random() ** 2
        x, y = r * cos(a), 13.9 + r * sin(a)
        boulder(
            court,
            "crushed",
            (x, y, 9.565 + size * 0.163),
            (size, size * 0.68, size * 0.29),
            rng,
            floating=-a,
            sides=5,
        )
    court.build()
    rear = Model("Audience hall | distant roofline, side screens and gallery")
    hall(rear, (0, 49.0, 10.88), 30.0, 12.5, 8.52, lit=True)
    for side in (-1, 1):
        for y in (9.5, 28.6):
            hall(rear, (side * 24.1, y, 9.53), 9.4, 14.1, 4.71, timber="elm", lit=True)
    rear.build()
    for side in (-1, 1):
        for i in range(9):
            y = 5.83 + 1.93 * i + rng.uniform(-0.51, 0.41)
            x = side * rng.uniform(7.44, 8.56)
            if abs(y - 14) < 0.45:
                x = side * 8.57
            attendant(
                "Disciples | %d %d" % (side, i),
                (x, y, 9.55),
                gaze_at(x, y, (0, 13.9)) + 0.13 * side,
                rng,
                coat=rng.choice(("teal", "indigo", "linen", "brocade")),
                trim="pearl" if i % 3 else "teal",
                weapon=i % 3 != 0,
                ranked=i in (2, 7),
                lean=-rng.uniform(0.01, 0.051),
            )


def wanqing(p, rng):
    from craft import lantern, screen
    from garden import blades, tree
    from geometry import light

    meadow = Model("Wanqing | path through the sedges")
    for side in (-1, 1):
        for index in range(12):
            y = -31 + index * 2.17 + rng.uniform(-0.58, 0.58)
            x = p.edge(y, side) + side * rng.uniform(1.26, 5.4)
            h = rng.uniform(4.12, 8.3)
            tree(
                meadow,
                (x, y, p.elevation(y) - 0.128),
                h,
                rng,
                species=rng.choice(("pine", "pine", "maple")),
                full=index in (3, 6, 10),
            )
        for i in range(184):
            y = rng.uniform(-34.0, -2.278)
            x = p.edge(y, side) + side * rng.uniform(-0.49, 4.82)
            blades(
                meadow,
                (x, y, p.elevation(y) - 0.046),
                rng.uniform(0.23, 0.76),
                rng,
                stems=rng.randint(6, 14),
                flower="wheat" if i % 7 == 0 else None,
            )
        for i in range(47):
            y = rng.uniform(-34, -5.22)
            x = p.edge(y, side) + side * rng.uniform(0.37, 2.29)
            r = rng.uniform(0.12, 0.491)
            boulder(
                meadow,
                rng.choice(("moss", "rock", "shale")),
                (x, y, p.elevation(y) + r * 0.24),
                (r * 1.24, r, r * 0.83),
                rng,
            )
    for _ in range(186):
        y = rng.uniform(-33.0, -1.67)
        x = p.centre(y) + rng.uniform(-1.54, 1.54)
        r = rng.uniform(0.026, 0.092)
        boulder(
            meadow,
            rng.choice(("moss", "old", "earth")),
            (x, y, p.elevation(y)),
            (r, r * 0.73, r * 0.26),
            rng,
            sides=5,
        )
    weather(meadow, "petals", ((-8, 2), (-32, -2), (2.35, 6.72)), 456, 0.044, rng)
    meadow.build()

    homestead = Model("Outside | wood pile and laundry bench")
    for x in (-6.76, 7.24):
        for j in range(3):
            tree(
                homestead,
                (x + rng.uniform(-1.36, 1.6), j * 3.56 - 0.62, -0.067),
                rng.uniform(5.3, 8.82),
                rng,
                species=("pine", "maple", "pine")[j],
                full=j < 2,
            )
    for x in (-3.59, -2.74):
        for y in (-1.13, -0.47):
            homestead.pole("elm", (x, y, -0.019), (x, y, 0.518), 0.047, sides=7)
    for j in range(5):
        homestead.box("cedar", (-3.18, -1.083 + j * 0.144, 0.452), (1.126, 0.136, 0.065))
    for row in range(3):
        for k in range(6 - row):
            x = -3.686 + 0.184 * k + 0.086 * row
            h = 0.574 + row * 0.169
            size = rng.uniform(0.089, 0.109)
            v = -1.272 + rng.uniform(-0.1, 0.037)
            homestead.pole("bark", (x, v, h), (x, -0.325, h + 0.024), size, size * 0.89, 8)
            homestead.pole("cedar", (x, v - 0.008, h), (x, v + 0.001, h), size * 0.908, sides=8)
    # A low wall shelters the hearth and keeps the stream side open.
    for side in (-1, 1):
        for j in range(15):
            x = side * (2.9 + j * 0.297)
            h = rng.uniform(0.79, 0.971)
            homestead.pole("cedar", (x, 5.5, -0.06), (x + 0.06, 5.44, h), 0.056, 0.045, 6)
        for h in (0.28, 0.619):
            homestead.pole("elm", (side * 2.87, 5.412, h), (side * 7.317, 5.405, h - 0.042), 0.049, sides=6)
    lantern(homestead, (-1.318, -0.61, 1.878), 0.624, "lamp", illuminated=True, frame="elm", fringe="hemp")
    for j in range(4):
        x = -1.47 + j * 0.388
        homestead.box("cedar", (x, -1.04, 0.041), (0.375, 0.305, 0.081))
    for y, h, depth in ((-0.938, 0.09, 0.32), (-0.732, 0.169, 0.193), (-0.55, 0.256, 0.178)):
        homestead.box("elm", (0, y, h * 0.5), (1.127, depth, h))
    homestead.build()

    inside = Model("Interior | sleeping mat, low writing table and paper wards")
    for j in range(21):
        inside.box("elm", (-1.886 + 0.188 * j, 2.307, 0.247), (0.183, 4.681, 0.062))
    screen(inside, -1.973, 3.628, 0.293, 1.105, 0.071, 1.631, 1.5708)
    # Two curling paper strips hang on the jamb, away from the open passage.
    for side in (-1, 1):
        x = 0.756 * side
        inside.box("linen", (x, -0.098, 1.914), (0.176, 0.008, 0.411), 0.02 * side)
        for dx in (-0.069, 0.069):
            inside.box("sienna", (x + dx, -0.104, 1.914), (0.007, 0.005, 0.38))
        inside.cable(
            "gilt",
            [
                (x + u, -0.109, 1.91 + d)
                for u, d in (
                    (-0.05, 0.148),
                    (0.038, 0.139),
                    (-0.043, 0.082),
                    (0.046, 0.069),
                    (0.021, 0.03),
                    (-0.028, 0.035),
                    (0.03, -0.047),
                    (-0.039, -0.081),
                    (0.04, -0.16),
                )
            ],
            0.005,
            sides=4,
        )
    light("Thunderfire | reflected light", (0.2, 0.307, 1.78), 0.77)
    light("Oil over the mat", (-0.62, 2.26, 1.95), 2.16)
    for i in range(6):
        x = -0.75 + i * 0.288
        inside.box("elm", (x, 4.658, 1.28), (0.108, 0.062, 1.82))
    inside.box("cedar", (0.005, 4.591, 1.55), (1.67, 0.197, 0.052))
    for j in range(12):
        x = -0.653 + 0.115 * j
        inside.pole("hemp", (x, 4.518, 1.616), (x + 0.02, 4.682, 1.624), 0.051, sides=9)
        inside.hoop("sienna", (x + 0.007, 4.571, 1.619), 0.044, 0.009, sides=7)
    for side in (-1, 1):
        inside.lathe(
            "celadon",
            (1.327 * side, 3.767, 1.013),
            [
                (0.07, 0),
                (0.079, 0.022),
                (0.134, 0.18),
                (0.137, 0.23),
                (0.061, 0.304),
                (0.06, 0.372),
                (0.075, 0.386),
                (0.072, 0.407),
                (0.051, 0.401),
                (0.046, 0.367),
            ],
            sides=18,
        )
    inside.box("hemp", (-1.374, 2.92, 0.941), (0.573, 0.367, 0.121), 0.13)
    inside.cushion("linen", (-1.391, 2.939, 1.004), (0.3, 0.201, 0.07))
    # A few bowls and chopsticks remain next to the washing basin.
    for j in range(2):
        inside.lathe(
            "pearl",
            (1.612 + 0.078 * j, -1.139, 0.583 + j * 0.047),
            [
                (0.048, 0),
                (0.074, 0.01),
                (0.097, 0.045),
                (0.116, 0.091),
                (0.105, 0.093),
                (0.08, 0.051),
                (0.047, 0.025),
            ],
            sides=16,
        )
    for x in (1.92, 1.945):
        inside.pole("cedar", (x, -1.317, 0.653), (x + 0.107, -0.984, 0.661), 0.006, 0.003, 6)
    inside.build()


def jiange(p, rng):
    from craft import screen
    from garden import blades, cactus, flowers, tree
    from stonework import ring_seal
    from math import pi

    court = Model("Arrival | worn entrance and stone sword racks")
    x = -4.6
    court.box("jet", (x, -54.3, -0.288), (18.86, 23.38, 2.299))
    track(
        court, p, -65, -44, rng=rng, apron=2.51, keys=("shingle", "pale", "quartz"), columns=9, span=1.07, bed="jet"
    )
    for side in (-1, 1):
        u = x + side * 7.12
        hall(court, (u, -54.8, 1.049), 4.68, 7.54, 3.08, timber="elm", aged=True, roof_key="shale")
        tree(court, (x + side * 9.38, -47.4, 0.18), 9.13, rng, species="pine")
        for j in range(6):
            y = -63.36 + j * 3.52
            court.pole("bark", (x + side * 8.77, y, 0.39), (x + side * 8.72, y, 3.55), 0.118, sides=8)
            if j < 5:
                court.box("putty", (x + side * 8.77, y + 1.758, 2.11), (0.192, 3.48, 2.492))
        for i in range(8):
            y = -48.91 + rng.uniform(-0.166, 0.164)
            h = rng.uniform(1.02, 1.26)
            blade(
                court,
                (x + side * (3.957 + i * 0.294), y, h + 1.014),
                (side * rng.uniform(-0.11, 0.368), 0.046, -1.0),
                yaw=rng.uniform(-0.36, 0.28),
            )
        for dz in (0.048, 0.611, 0.831):
            court.box("elm", (x + side * 4.986, -48.83, 1.054 + dz), (2.58, 0.21, 0.097))
        for off in (3.90, 6.06):
            court.pole("cedar", (x + side * off, -48.82, 1.01), (x + side * off, -48.82, 2.185), 0.045, sides=6)
        screen(court, x + side * 5.56, -44.63, 1.04, 4.7, 0.091, 2.72, key="elm")
        for _ in range(39):
            y = rng.uniform(-64, -46)
            point = (p.edge(y, side) + rng.uniform(0.37, 0.93) * side, y, 1.028)
            blades(court, point, rng.uniform(0.167, 0.46), rng, stems=8)
    hall(court, (x, -45.396, 1.041), 8.71, 2.72, 3.724, timber="cedar", gate=True, aged=True)
    ring_seal(court, (x, -50.97, 1.066), 1.427, key="bronze", count=9)
    court.build()
    for side in (-1, 1):
        for seat in range(2):
            at = (x + side * (4.588 + 0.449 * seat), -50.7 + seat * 1.472)
            attendant(
                "Sect elders",
                (*at, 1.04),
                gaze_at(*at, (x, -56)),
                rng,
                coat=("brocade", "indigo")[seat],
                trim="linen",
                weapon=True,
                together=True,
                role=("mender" if side > 0 and not seat else "porter"),
            )

    # Two swords share the moving frame of the rider. Their top faces are
    # at relative shoe height. The companion leads the way at the left hand.
    flying = Model("Journey | two flying blades")
    for shift, advance, h in ((0.0, 0.0, 0.0), (-0.93, 1.524, 0.12)):
        rings = []
        for y, w in [(-1.39, 0.191), (-1.11, 0.271), (-0.56, 0.28), (0.94, 0.245), (1.55, 0.153), (2.137, 0.004)]:
            ids = [
                flying.point((shift + u, y + advance, h + dz))
                for u, dz in ((-w, -0.051), (-w * 0.654, 0), (w * 0.654, 0), (w, -0.051), (0, -0.108))
            ]
            if rings:
                prior = rings[-1]
                for j in range(5):
                    flying.face("edge" if j in (1, 3) else "blade", prior[j - 1], prior[j], ids[j], ids[j - 1])
            rings.append(ids)
        flying.face("silver", *rings[-1])
        flying.face("silver", *reversed(rings[0]))
        flying.pole(
            "ebony", (shift, -2.091 + advance, h - 0.066), (shift, -1.261 + advance, h - 0.051), 0.065, sides=12
        )
        for j in range(8):
            flying.pole(
                "bronze",
                (shift, -2.032 + advance + 0.089 * j, h - 0.066),
                (shift, -2.005 + advance + 0.089 * j, h - 0.063),
                0.071,
                sides=9,
            )
        flying.cable(
            "bronze",
            [
                (shift + u, advance + v, h - 0.044)
                for u, v in ((-0.432, -1.508), (-0.31, -1.32), (0, -1.26), (0.31, -1.32), (0.432, -1.508))
            ],
            0.052,
        )
        for side in (-1, 1):
            flying.cable(
                "edge",
                [
                    (shift + u * side, advance + v, h - 0.079)
                    for u, v in ((0.07, 1.974), (0.26, 0.906), (0.307, -0.841), (0.361, -1.732), (0.469, -3.08))
                ],
                0.014,
                end_radius=0.004,
                sides=4,
            )
        flying.cushion("jade", (shift, advance - 1.33, h + 0.016), (0.098, 0.098, 0.042))
    flying.build()["anchor"] = "flyingSword"
    attendant(
        "Senior disciple | escort",
        (-0.93, 1.524, 0.121),
        pi - 0.12,
        rng,
        coat="indigo",
        trim="teal",
        weapon=True,
        ranked=True,
        role="dyer",
        together=False,
        height=1.803,
        anchor="flyingSword",
    )

    path = Model("Cave peak | switchback and flower beds")
    track(
        path,
        p,
        -19,
        58,
        keys=("shingle", "pale", "shingle", "quartz"),
        span=0.78,
        apron=0.14,
        columns=2,
        rng=rng,
        bed="jet",
    )
    for side in (-1, 1):
        for y in (-42.3, -18.8, 10.42, 36.6, 51.2):
            at = p.edge(y, side) + side * 0.26
            z = p.elevation(y)
            path.pole("grey", (at, y, z - 0.615), (at, y, z + 0.22), 0.187, 0.124, 8)
            stone_lamp(path, at, y, z + 0.169, 0.688)
        for j in range(87):
            y = rng.uniform(-19, 55)
            x = p.edge(y, side) + rng.uniform(0.226, 0.74) * side
            z = p.elevation(y)
            blades(path, (x, y, z - 0.19), rng.uniform(0.22, 0.531), rng, stems=7)
            boulder(path, "moss" if j % 4 else "shale", (x, y, z - 0.207), (0.27, 0.49, 0.282), rng, sides=6)
    for side, y0 in ((1, 15.2), (1, 27.4), (-1, 44.37)):
        x = p.edge(y0, side) + side * 1.371
        z = p.elevation(y0)
        path.box("brick", (x, y0, z - 0.311), (2.114, 4.31, 0.862))
        path.box("earth", (x, y0, z + 0.123), (1.92, 4.18, 0.173))
        for j in range(7):
            y = y0 + (j - 3) * 0.498
            if y0 < 22:
                for i in (-1, 0, 1):
                    blades(path, (x + 0.54 * i, y, z + 0.211), 0.519, rng, flower="wheat")
            elif y0 < 33:
                flowers(path, (x + rng.uniform(-0.54, 0.54), y, z + 0.211), rng, heads=13)
            elif j % 2:
                cactus(path, (x + rng.uniform(-0.317, 0.317), y, z + 0.18), rng.uniform(1.71, 2.46), rng)
    for i in range(2):
        hall(path, (-5.67, 49.86 + i * 8.35, 2.602), 5.68, 4.61, 2.75, timber="elm", roof_key="shale", aged=True)
    for side in (-1, 1):
        for y in (38.72, 55.1, 64.19):
            x = side * rng.uniform(5.64, 9.576)
            tree(path, (x, y, 2.041), rng.uniform(4.54, 8.12), rng, species=rng.choice(("maple", "pine")))
    for side in (-1, 1):
        for i in range(9):
            y = -37.6 + 2.97 * i
            x = p.edge(y, side) + side * rng.uniform(2.72, 5.99)
            if side > 0 or i < 4:
                tree(path, (x, y, 0.12), rng.uniform(4.96, 9.12), rng, species="pine", full=i % 5 == 0)
                boulder(path, "moss", (x, y, 0.557), (1.196, 1.397, 0.761), rng)
        for i in range(134):
            y = rng.uniform(-43, -8)
            x = p.edge(y, side) + side * rng.uniform(1.26, 6.2)
            blades(path, (x, y, 0.236 + 1.11 * (y + 43) / 35), rng.uniform(0.328, 0.718), rng, stems=8)
    weather(path, "stars", ((-9, -1), (-45, -16), (2.6, 9.19)), 371, 0.033, rng)
    path.build()
