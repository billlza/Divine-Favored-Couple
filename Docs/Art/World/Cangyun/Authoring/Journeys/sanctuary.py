"""Zhongzhou, the remnants of the lesser realm, and the five broken concealments."""

from math import cos, sin, pi, tau

from company import attendant, gaze_at
from craft import column, hall, standard, stone_lamp
from garden import tree
from geometry import Model, light, track, weather
from lettering import lettering
from mountains import watershed
from stonework import boulder, cliff_path, eroded_ground, ring_seal


def island(m, xyz, radius, depth, rng, *, stone="ridge", rim="shale"):
    """A torn crag and the low stone pavement above it."""
    x, y, z = xyz
    sides = 38
    section = [rng.uniform(0.89, 1.12) for _ in range(sides)]
    profile = (
        (0.021, -1.0),
        (0.184, -0.822),
        (0.387, -0.675),
        (0.587, -0.421),
        (0.938, -0.222),
        (0.97, -0.099),
        (1.0, -0.02),
        (0.941, -0.007),
    )
    last = None
    for sz, h in profile:
        row = []
        for j in range(sides):
            a = j * tau / sides + 0.061 * h
            r = sz * radius * section[j] * rng.uniform(0.901, 1.061)
            row.append(
                m.point(
                    (
                        x + cos(a) * r + 0.311 * h * radius,
                        y + sin(a) * r + 0.047 * h * radius,
                        z + h * depth * (0.86 + 0.29 * rng.random()),
                    )
                )
            )
        if last:
            m.join(stone, last, row)
        else:
            m.face(stone, *reversed(row))
        last = row
    m.face(rim, *last)
    for i in range(27):
        a = i * 2.399
        peak = radius * rng.uniform(0.09, 0.25)
        r = radius * rng.uniform(0.672, 0.867)
        boulder(
            m,
            stone,
            (x + r * cos(a), y + r * sin(a), z - 0.269 * depth),
            (peak, peak, depth * rng.uniform(0.18, 0.258)),
            rng,
            sides=7,
            lean=0.34,
        )
    m.lathe(
        rim,
        (x, y, z),
        [(radius * 0.881, -0.57), (radius * 0.902, -0.293), (radius * 0.864, -0.061), (radius * 0.84, 0)],
        sides=38,
    )


def whirlpool(m, xyz, radius, height, dye):
    x, y, z = xyz
    centre = m.mapped(xyz, 0.0, 1.0)
    prev = None
    for j in range(1, 22):
        t = j / 21
        row = []
        for i in range(96):
            a = tau * i / 96
            u, v = t * cos(a), t * sin(a)
            p = (
                x + u * radius,
                y + radius * 0.54 * (1.0 - t) ** 2 - 0.43 * t * t + 0.14 * t * sin(6 * a + 11 * t),
                z + v * height,
            )
            row.append(m.mapped(p, u, 1.0 - v))
        if prev:
            m.join(dye, prev, row)
        else:
            for i in range(len(row)):
                m.face(dye, centre, row[i - 1], row[i])
        prev = row


def gate(m, x, y, z, radius, *, small):
    r = radius
    h = radius * 1.481
    dye = "flow" if small else "halo"
    edge = "silverline" if small else "gilt"
    z0 = z + h + 0.137
    whirlpool(m, (x, y, z0), r, h, dye)
    m.rim("verdigris", (x, y - 0.413, z0), r * 1.036, 0.11 * r, width=1.466, sides=72)
    m.rim("bronze", (x, y - 0.522, z0), r * 1.022, 0.073 * r, width=1.476, sides=72)
    m.rim(edge, (x, y - 0.577, z0), r * 0.973, 0.011 * r, width=1.482, sides=72)
    for i in range(56):
        a = i * tau / 56
        u = x + cos(a) * 1.069 * r
        v = z0 + sin(a) * 1.51 * r
        m.cushion("gold", (u, y - 0.59 - 0.077 * r, v), (0.018 * r, 0.027 * r, 0.018 * r), loops=4, sides=7)
    for sign in (-1, 1):
        for row in range(4):
            points = []
            for j in range(91):
                a = pi * (0.056 + 0.893 * j / 90)
                distance = r * (1.195 + 0.019 * row + 0.041 * sin(a * 17.13 + row * 0.75))
                points.append((x + cos(a) * distance * sign, y - 0.172 * r, z0 + sin(a) * distance * 1.343))
            m.cable("bronze", points, r * 0.016, sides=6)
    for side in (-1, 1):
        u = x + side * 1.103 * r
        m.box("verdigris", (u, y, z0), (0.363 * r, 0.272 * r, 2.137 * h))
        for size, offset in ((0.522, 0.183), (0.473, 0.297), (0.483, 2.926), (0.566, 3.068)):
            m.box("bronze", (u, y, z + r * offset), (size * r, 0.407 * r, 0.113 * r))
        m.pole("bronze", (u, y - 0.173 * r, z + 0.261 * r), (u, y - 0.173 * r, z + 2.913 * r), 0.132 * r, sides=12)
        for j in range(9):
            m.hoop("gold", (u, y - 0.178 * r, z + r * (0.41 + 0.291 * j)), r * 0.136, r * 0.021, sides=14)
        # A hinged bronze leaf seen from both the approach and the far flank.
        angle = -side * 0.94
        ca, sa = cos(angle), sin(angle)

        def place(a, b, c):
            return (u + side * ca * a * r - sa * b * r, y + side * sa * a * r + ca * b * r - 0.273 * r, z + c * r)

        m.box("bronze", place(0.532, 0, 1.443), (1.07 * r, 0.119 * r, 2.832 * r), angle)
        for v in (0.161, 1.427, 2.737):
            m.box("gold", place(0.531, -0.074, v), (1.042 * r, 0.043 * r, 0.091 * r), angle)
        for a in (0.087, 0.951):
            m.box("gold", place(a, -0.086, 1.422), (0.057 * r, 0.039 * r, 2.581 * r), angle)
        for v in (0.764, 2.11):
            m.box("verdigris", place(0.528, -0.067, v), (0.691 * r, 0.032 * r, 1.014 * r), angle)
            m.rim("bronze", place(0.538, -0.105, v), 0.253 * r, 0.041 * r, angle=angle, sides=28)
            m.rim(edge, place(0.538, -0.123, v), 0.173 * r, 0.009 * r, angle=angle, width=1.42, sides=24)
        for i in range(7):
            for a in (0.13, 0.899):
                m.cushion(
                    "gold", place(a, -0.119, 0.311 + 0.387 * i), (0.037 * r, 0.037 * r, 0.037 * r), loops=4, sides=7
                )
        m.rim("gold", place(0.715, -0.162, 1.275), r * 0.147, r * 0.022, angle=angle, sides=23)
        for j in range(4):
            m.box(
                "bronze",
                (u, y, z + (3.17 + 0.131 * j) * r),
                (0.889 * r - 0.134 * r * j, 0.851 * r - 0.131 * r * j, 0.125 * r),
            )
    for k, w in enumerate((2.384, 2.644, 2.714)):
        m.box(
            "bronze" if k == 1 else "verdigris", (x, y, z + (3.079 + 0.139 * k) * r), (w * r, 0.528 * r, 0.137 * r)
        )
    m.box("ink", (x, y - 0.31 * r, z + 3.26 * r), (0.893 * r, 0.097 * r, 0.483 * r))
    lettering(m, "问道", (x, y - 0.371 * r, z + 3.264 * r), r * 0.284, "gold")
    for i in range(19):
        m.pole(
            "gold",
            (x + (i - 9) * r * 0.131, y - 0.294 * r, z + 3.024 * r),
            (x + (i - 9) * r * 0.131, y - 0.29 * r, z + 3.13 * r),
            0.022 * r,
            sides=6,
        )
    return light("Portal irradiance", (x, y - 2.4, z + 1.76), 5.8 if small else 4.3)


def zhongzhou(p, rng):
    watershed(
        rng, base=-26.0, radii=(81.0, 134.0, 244.0), heights=(52.0, 103.0, 137.0), terrain="spires", window=76.0
    )
    massif = Model("Floating mountains | approach to the terrace")
    island(massif, (0.0, 8.0, 5.446), 22.18, 29.6, rng)
    island(massif, (1.0, -41.44, 1.49), 9.336, 17.57, rng)
    cliff_path(massif, p, -37.0, -9.0, rng, apron=1.67, depth=11.549)
    for j in range(17):
        a = tau * j / 17
        r = rng.uniform(39.0, 76.0)
        scale = rng.uniform(4.5, 13.0)
        x, y, z = cos(a) * r, sin(a) * r, rng.uniform(-8.94, 18.6)
        if abs(x) < 18.0 and y < 0.0:
            y -= 32.0
        island(massif, (x, y, z), scale, scale * 1.78, rng)
        if j % 3 == 1:
            tree(massif, (x, y, z), 8.71, rng, full=False)
        if j % 5 == 0:
            hall(massif, (x, y, z), scale * 0.746, scale * 0.537, 3.71, timber="cedar", roof_key="celadon")
    massif.build()
    for side in (-1, 1):
        moving = Model("Approaching island | " + ("east" if side > 0 else "west"))
        x, y, z = side * 26.34, 9.183, 8.69
        island(moving, (x, y, z), 7.339, 12.07, rng)
        hall(moving, (x, y, z), 6.746, 5.531, 3.669, gate=True, roof_key="celadon")
        tree(moving, (x + side * 4.395, y - 2.31, z), 7.32, rng, full=False)
        moving.build()["anchor"] = "easternPeak" if side > 0 else "westernPeak"
    court = Model("Two bronze doors | the smaller purple vortex")
    track(court, p, -47.0, -15.0, span=0.655, columns=4, apron=0.39, bed="jet", rng=rng)
    track(court, p, -15.0, 17.12, span=1.062, columns=8, apron=0.412, bed="jet", rng=rng)
    court.box("shale", (0.0, 5.11, 5.311), (33.0, 26.325, 0.412))
    for side in (-1, 1):
        for y in (-35.78, -29.46, -24.84, -18.42, -11.82, -4.29):
            x = p.edge(y, side) + side * 0.372
            stone_lamp(court, x, y, p.elevation(y), 1.145)
        for j in range(4):
            standard(court, 8.382 * side, -8.519 + 5.54 * j, 5.49, -side, cloth="banner", height=6.245)
        for j in range(4):
            x = side * rng.uniform(7.993, 10.874)
            y = -6.315 + j * 2.42
            attendant(
                "Sect delegate",
                (x, y, 5.514),
                gaze_at(x, y, (-1.0, 18.0)),
                rng,
                ranked=True,
                weapon=True,
                coat=rng.choice(("linen", "indigo", "teal")),
                trim="bronze",
            )
    gate(court, -6.1, 18.073, 5.503, 2.464, small=True)
    gate(court, 4.903, 18.792, 5.514, 5.062, small=False)
    ring_seal(court, (0.0, -1.0, 5.648), 4.79, key="bronze", count=18)
    weather(court, "stars", ((-13.0, 14.0), (-14.0, 22.0), (5.537, 22.0)), 1336, 0.051, rng)
    court.build()


def broken_wall(m, xyz, length, height, rng, *, heading=0.0):
    x, y, z = xyz
    ca, sa = cos(heading), sin(heading)
    for row in range(height):
        for col in range(length):
            if row > height * 0.35 and (rng.random() < 0.24 or col % 6 == 1):
                continue
            u = (col - 0.5 * length + 0.42 * (row % 2)) * 0.793
            m.box(
                rng.choice(("moss", "brick", "rock", "shingle")),
                (x + u * ca, y + u * sa, z + row * 0.421),
                (rng.uniform(0.73, 0.793), 0.58, 0.412),
                heading + rng.uniform(-0.032, 0.038),
            )
    for _ in range(length * 2):
        u = rng.uniform(-0.43, 0.43) * length
        v = rng.uniform(-0.861, 0.86)
        stone = rng.uniform(0.12, 0.467)
        boulder(
            m,
            "shale",
            (x + ca * u - sa * v, y + sa * u + ca * v, z),
            (stone, stone * 0.831, stone * 0.549),
            rng,
            sides=6,
        )


def cauldron(m, x, y, z, r):
    m.lathe(
        "bronze",
        (x, y, z),
        [
            (r * w, r * h)
            for w, h in (
                (0.37, 0.16),
                (0.816, 0.37),
                (0.919, 0.686),
                (0.964, 1.154),
                (0.878, 1.32),
                (1.019, 1.418),
                (0.994, 1.467),
                (0.837, 1.473),
                (0.814, 0.873),
                (0.631, 0.397),
            )
        ],
        sides=32,
    )
    for h, s in ((0.46, 0.881), (0.89, 0.953), (1.16, 0.96), (1.41, 1.017)):
        m.hoop("verdigris", (x, y, z + r * h), r * s, 0.042 * r, sides=32)
    for side in (-1, 1):
        m.cable(
            "bronze",
            [
                (x + side * 0.766 * r, y, z + 1.33 * r),
                (x + side * 0.923 * r, y, z + 1.821 * r),
                (x + side * 1.267 * r, y, z + 1.614 * r),
                (x + side * 1.186 * r, y, z + 1.19 * r),
                (x + 0.871 * side * r, y, z + 0.961 * r),
            ],
            r * 0.077,
            sides=8,
        )
    for j in range(3):
        a = tau * j / 3.0
        m.put(
            "bronze",
            (x + 0.69 * r * cos(a), y + 0.69 * r * sin(a), z),
            (-0.26 * cos(a), -0.26 * sin(a), 1.0),
            [(r * w, r * h) for w, h in ((0.169, 0), (0.093, 0.073), (0.137, 0.341), (0.102, 0.492))],
            sides=8,
        )


def ruins(p, rng):
    from garden import valley, fringe

    watershed(rng, radii=(61.0, 121.0, 211.0), heights=(46.0, 106.0, 162.0))
    earth = Model("Ruins | slumped mountain paths")
    valley(earth, p, -60.0, 66.0, rng, gully=True)
    for side in (-1, 1):
        for n in range(21):
            y = -44.0 + n * 5.2
            x = side * rng.uniform(13.6, 26.7)
            h = rng.uniform(7.1, 28.6)
            boulder(earth, "ridge", (x, y, 1.699), (rng.uniform(3.0, 7.61), 5.911, h), rng, lean=0.337, sides=12)
            if n % 2 == 0:
                tree(earth, (x - side * 5.0, y, 1.398), rng.uniform(7.0, 11.94), rng, full=False)
        for n in range(9):
            y = -43.0 + n * 7.6
            x = p.edge(y, side) + side * rng.uniform(3.83, 5.33)
            if y <= -4 or side < 0:
                tree(
                    earth,
                    (x, y, p.elevation(y) - 0.246),
                    rng.uniform(5.18, 10.04),
                    rng,
                    species="maple" if n % 3 == 0 else "pine",
                    full=n % 4 == 0,
                    fine=True,
                )
    fringe(earth, p, -44.0, 14.0, rng, left=0.31, density=4.671, scale=0.734)
    track(
        earth,
        p,
        -47.0,
        14.0,
        keys=("shingle", "quartz", "stone", "shingle"),
        span=1.04,
        apron=0.174,
        rng=rng,
        bed="jet",
    )
    for side in (-1, 1):
        for i in range(106):
            y = rng.uniform(-44.0, 14.0)
            x = p.edge(y, side) + side * rng.uniform(0.4, 2.6)
            r = rng.uniform(0.091, 0.566)
            boulder(
                earth,
                "moss" if i % 3 == 0 else "rock",
                (x, y, p.elevation(y) - 0.156),
                (r, r * 0.754, r),
                rng,
                sides=6,
            )
    earth.build()
    ash = Model("Broken hall | the fork towards the alchemy pavilion")
    for side in (-1, 1):
        for i in range(5):
            y = -23.0 + i * 1.291
            x = p.edge(y, side) + side * 1.113
            column(ash, x, y, p.elevation(y) - 0.432, rng.uniform(1.936, 5.671), 0.293, "elm", "bronze", "shale")
        broken_wall(ash, (side * 9.0 - 1.616, -18.66, 2.317), 12, 8, rng)
    ash.pole("cedar", (-6.023, -22.12, 6.414), (4.839, -21.514, 5.079), 0.271, 0.196, 10)
    for i in range(5):
        y = -14.937 + i * 6.02
        broken_wall(ash, (-4.716, y, p.elevation(y)), 6, rng.randint(4, 11), rng, heading=pi * 0.47)
    for i in range(6):
        x = -7.74 + (i % 3) * 5.71
        y = 25.261 + 11.2 * (i // 3)
        if abs(x) > 3.0:
            hall(ash, (x, y, 3.213), 7.81, 7.7, 4.19, timber="elm", aged=True)
    hall(ash, (11.41, 9.825, 3.179), 11.763, 8.274, 5.13, roof_key="celadon", timber="elm", aged=True)
    ash.box("ebony", (11.4, 5.929, 7.226), (3.527, 0.288, 1.029))
    lettering(ash, "丹阁", (11.4, 5.74, 7.249), 0.836, "gold")
    for i in range(8):
        ash.box("shingle", (7.68 + i * 0.489, 3.52, 2.617), (0.46, 2.804, 0.46))
    # Bronze furnace, its fallen lid and a separate trail to the side.
    cauldron(ash, 6.18, -1.517, 2.638, 0.91)
    ash.lathe(
        "verdigris", (7.346, -2.822, 2.711), [(0.874, 0), (0.814, 0.091), (0.432, 0.314), (0.137, 0.389)], sides=20
    )
    ash.pole("elm", (4.846, -4.46, 1.97), (4.896, -4.46, 5.111), 0.089, sides=7)
    ash.box("cedar", (5.633, -4.46, 4.817), (2.476, 0.13, 0.614))
    lettering(ash, "丹阁", (5.612, -4.536, 4.836), 0.467, "gold")
    broken_wall(ash, (8.129, 13.681, 2.888), 9, 6, rng)
    for side in (-1, 1):
        for j in range(4):
            x = side * (8.287 + 5.047 * j)
            y = 16.127 + j * 6.317
            boulder(ash, "ridge", (x, y, 3.81), (3.718, 5.581, 5.737), rng, sides=10)
    ash.build()

    lower = Model("Cells | stepped descent and bolt-barred doors")
    for a, b in p.bands(14.0, 34.0, 0.401):
        x = p.centre((a + b) * 0.5)
        z = p.elevation((a + b) * 0.5)
        lower.box("stone", (x, (a + b) * 0.5, z - 0.194), (3.692, b - a + 0.019, 0.389))
    track(lower, p, 34.0, 52.0, columns=4, span=0.718, apron=0.552, rng=rng, bed="jet")
    for side in (-1, 1):
        for j in range(23):
            y = 14.56 + 1.56 * j
            z = p.elevation(y)
            x = p.centre(y) + side * 2.183
            if side < 0 and j >= 18:
                # The last two rooms share an antechamber. Leave room
                # beside the route for both leaves to swing fully open.
                continue
            if y < 34.0 or j % 3 == 0:
                height = max(1.127, 4.768 - z)
                lower.box("jet", (x, y, z + height * 0.5 - 0.23), (0.768, 1.651, height))
            else:
                for i in range(7):
                    v = y + (i - 3) * 0.219
                    lower.pole("iron", (x, v, -3.627), (x, v, 0.774), 0.034, sides=7)
                for level in (-3.29, -2.473, -1.398, -0.26):
                    lower.box("iron", (x, y, level), (0.122, 1.72, 0.082))
                if j % 3 == 1:
                    lower.rim("bronze", (x - side * 0.146, y, -2.315), 0.116, 0.023, angle=pi * 0.5)
            if j in (2, 6, 9, 12, 16, 20):
                lower.pole("ebony", (x, y, z + 1.411), (x - 0.377 * side, y, z + 1.687), 0.046, sides=7)
                lower.put("iron", (x - 0.422 * side, y, z + 1.52), (0, 0, 1), [(0.067, 0), (0.131, 0.231)], sides=8)
                lower.cushion("lamp", (x - 0.41 * side, y, z + 1.814), (0.065, 0.069, 0.176), loops=6, sides=8)
                light("Tallow torch", (x - 0.691 * side, y, z + 1.863), 2.388)
        back = 8.113 if side < 0 else 6.0
        lower.box("jet", (side * back, 41.0, -1.6), (0.74, 23.75, 5.63))
        for j in range(5):
            if side < 0 and j == 3:
                continue
            y = 34.733 + j * 3.664
            lower.box("brick", (side * (back + 2.1) / 2, y, -1.687), (back - 2.044, 0.237, 4.432))
            for i in range(9):
                lower.rim(
                    "iron",
                    (side * 3.17, y + 0.681, -0.134 - i * 0.161),
                    0.126,
                    0.013,
                    angle=(i % 2) * pi * 0.5,
                    sides=14,
                    width=1.166,
                )
    lower.box("jet", (-1.071, 39.0, 0.937), (15.877, 24.0, 0.324))
    lower.box("stone", (-1.071, 40.077, -3.694), (16.278, 24.91, 0.286))
    lower.box("brick", (0.0, 51.22, -1.424), (12.276, 0.621, 4.588))
    for i in range(6):
        lower.box("elm", (0.0, 28.213 + 4.102 * i, 0.563), (4.923, 0.386, 0.418))
    for j in range(5):
        lower.pole("iron", (-1.83 + j * 0.89, 50.571, -3.59), (-1.83 + j * 0.89, 50.571, 0.731), 0.044, sides=8)
    from cells import prisoners

    prisoners(lower)
    lower.build()


def wilds(p, rng):
    from garden import valley, fringe

    watershed(rng, base=1.7, radii=(54.0, 113.0, 233.0), heights=(72.0, 103.0, 197.0), terrain="forest")
    land = Model("Ten Thousand Mountains | forest floor and ravines")
    valley(land, p, -63.0, 51.0, rng, rise=17.0)
    # One scar along the entire valley. Both sides turn over at its edge.
    eroded_ground(land, p, -49.0, 30.0, rng, surface="earth", apron=0.36)
    fringe(land, p, -46.0, 25.0, rng, left=-0.28, right=3.67, density=6.54, scale=0.871)
    for side in (-1, 1):
        for n in range(24):
            y = -48.0 + n * 3.589
            x = p.edge(y, side) + side * rng.uniform(4.18, 11.66)
            h = rng.uniform(8.06, 15.843)
            tree(
                land,
                (x, y, p.elevation(y) - 0.337),
                h,
                rng,
                species="maple" if n % 8 == 0 else "pine",
                full=n % 5 == 1,
                fine=True,
            )
            for k in range(2):
                x = side * rng.uniform(13.41, 34.92)
                size = rng.uniform(3.614, 12.589)
                z = p.elevation(y) - 2.0
                boulder(land, "ridge", (x, y, z), (6.278, 7.312, size * 1.731), rng, lean=0.416, sides=13)
        for i in range(71):
            y = rng.uniform(-44.0, 27.0)
            x = p.edge(y, side) + side * rng.uniform(0.92, 3.771)
            r = rng.uniform(0.227, 0.937)
            boulder(
                land,
                rng.choice(("shale", "moss", "moss")),
                (x, y, p.elevation(y) - 0.41),
                (r, 1.369 * r, 1.194 * r),
                rng,
                sides=8,
            )
    for j in range(14):
        tree(
            land,
            (rng.uniform(-19.0, 19.0), rng.uniform(28.0, 44.0), 4.551),
            rng.uniform(8.3, 14.8),
            rng,
            full=False,
        )
    land.build()

    spells = Model("Five wards | torn mirror surfaces and a single sword groove")
    path = []
    for j in range(150):
        y = -18.35 + j * 0.242
        x = p.centre(y) + 0.026 * cos(y * 0.415)
        path.append((x, y, p.elevation(y) + 0.021))
        if rng.random() < 0.571:
            for side in (-1, 1):
                r = rng.uniform(0.037, 0.131)
                x = p.centre(y) + (0.043 + r * 0.598) * side
                boulder(
                    spells,
                    "basalt",
                    (x, y, p.elevation(y) - 0.011),
                    (r, rng.uniform(0.058, 0.26), r * 0.579),
                    rng,
                    sides=6,
                )
    spells.cable("silverline", path, 0.019, end_radius=0.034, sides=5)
    for j, y in enumerate((-16.0, -10.0, -4.0, 2.0, 8.0)):
        z = p.elevation(y)
        x = p.centre(y)
        radius = 5.0 - j * 0.368
        for side in (-1, 1):
            # Each half terminates at a different fracture, leaving the lane open.
            for stripe in range(4):
                r = radius + 0.071 * stripe
                points = []
                for k in range(63):
                    a = pi * 0.41 * (k / 62 - 0.31)
                    offset = 0.065 * sin(33 * a + stripe) + 0.13 * stripe
                    points.append((x + side * (r * cos(a) + 0.461), y + offset, z + r * sin(a) + 1.25))
                spells.cable("sulphur" if stripe % 2 == 0 else "bronze", points, 0.026, end_radius=0.009, sides=5)
            for k in range(11):
                a = pi * 0.356 * ((k + 0.3) / 11 - 0.323)
                centre = (x + side * (radius * cos(a) + 0.572), y, z + radius * sin(a) + 1.25)
                if (k + j) % 4 == 1:
                    continue
                x0, y0, z0 = centre
                boulder(spells, "jet", centre, (0.251, 0.118, 0.219), rng, sides=7)
                trace = [
                    (x0 + side * u, y0 - 0.149, z0 + v)
                    for u, v in ((-0.061, 0.134), (0.074, 0.081), (-0.057, -0.021), (0.073, -0.141))
                ]
                spells.cable("sulphur", trace, 0.013, end_radius=0.007, sides=5)
            for k in range(18):
                a = rng.uniform(0.571, 1.341)
                at = (
                    x + side * (0.471 + radius * cos(a)),
                    y + rng.uniform(-0.54, 0.61),
                    z + 1.27 + radius * sin(a),
                )
                boulder(spells, "debris", at, (0.093, 0.147, 0.083), rng, floating=True, sides=6)
            light("Residue", (x + 2.611 * side, y, z + 1.7), 2.71)
        ring_seal(spells, (x, y, z + 0.062), radius * 0.364, key="sulphur", count=9, broken=0.192, offset=2.11)
    # The rent foundation has a line of silver through its cracked centre.
    x, y, z = p.centre(17.0), 17.0, p.elevation(17.0)
    for j in range(24):
        a = tau * j / 24
        r = 3.715 + rng.uniform(0.111, 0.933)
        px, py = x + r * cos(a), y + r * sin(a)
        separation = px - p.centre(py)
        if abs(separation) < 3.523:
            continue
        px = p.centre(py) + (1 if separation > 0 else -1) * max(abs(separation), 4.594)
        h = rng.uniform(0.261, 2.711)
        boulder(spells, "coal", (px, py, z), (1.17, 0.941, h), rng, sides=9)
        spells.pole("silverline", (px, py, z + 0.139), (px - 0.153, py - 0.064, z + h), 0.026, 0.012, 4)
    ring_seal(spells, (x, y, z + 0.069), 2.337, key="bronze", count=16, broken=0.15, offset=1.827)
    ring_seal(spells, (x, y, z + 0.085), 1.627, key="silverline", count=11, broken=0.24, offset=2.237)
    weather(spells, "embers", ((-7.0, 8.0), (-21.0, 21.0), (4.91, 12.5)), 1213, 0.028, rng)
    weather(spells, "petals", ((-9.0, 9.0), (-40.0, 23.0), (4.0, 14.0)), 681, 0.062, rng)
    spells.build()
