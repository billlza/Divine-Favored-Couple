"""The mask city and the last realms of the chapter route."""

from math import cos, sin, pi, tau

from company import attendant, gaze_at
from craft import column, hall, lantern, stone_lamp
from garden import blades, tree, valley
from geometry import Model, light, track, weather
from lettering import lettering
from mountains import watershed
from stonework import boulder, cliff_path, eroded_ground, ring_seal


def spire(m, x, y, z, r, h, rng):
    levels = max(3, int(h / 5.6))
    rise = h / levels
    m.lathe("midnight", (x, y, z), [(r * 0.928, 0), (r * 0.619, h * 0.666), (r * 0.47, h)], sides=10)
    for k in range(levels):
        a = r * (1.0 - 0.47 * k / levels)
        bottom = z + rise * k
        m.lathe(
            "obsidian",
            (x, y, bottom),
            [
                (a * 1.24, 0),
                (a * 1.223, 0.423),
                (a * 1.094, 0.827),
                (a * 0.991, 1.003),
                (a * 0.951, rise - 0.65),
                (a * 1.261, rise - 0.327),
            ],
            sides=10,
        )
        m.lathe("bronze", (x, y, bottom + 0.54), [(a * 1.182, 0), (a * 1.174, 0.105)], sides=10)
        for j in range(10):
            angle = (j + 0.5) * tau / 10
            u, v = x + cos(angle) * a * 0.974, y + sin(angle) * a * 0.974
            if rng.random() < 0.861:
                m.box(
                    rng.choice(("blueglass", "blueglass", "amberglass", "slateGlass")),
                    (u, v, bottom + rise * 0.526),
                    (0.076, a * 0.169, rise * 0.457),
                    angle,
                )
            if k == levels - 1:
                m.pole(
                    "iron",
                    (u, v, z + h - 0.417),
                    (u + cos(angle) * 0.431, v + sin(angle) * 0.431, z + h + 2.183),
                    a * 0.136,
                    0.019,
                    6,
                )
    m.lathe(
        "obsidian",
        (x, y, z + h - 0.47),
        [(r * 0.821, 0), (r * 0.478, 0.892), (r * 0.247, 2.376), (0.041, h * 0.239)],
        sides=10,
    )
    m.pole("luminous", (x, y, z + h * 1.22), (x, y, z + h * 1.261), 0.107, 0.024, sides=7)


def mask(m, x, y, z, size=1.0, yaw=0.0):
    """A shallow hammered silver face with real apertures for the eyes."""
    first = len(m.points)

    def at(a, b):
        u = (a - 16) / 16
        v = (b - 12) / 12
        cheek = 0.799 + 0.187 * v - 0.154 * v * v
        nose = max(0, 1.0 - abs(u) * 4.6) * max(0, 1.0 - abs(v + 0.147) * 1.91)
        h = 0.052 * u * u - 0.024 * nose + 0.029 * v * v
        return (x + u * size * 0.124 * cheek, y + size * h, z + v * 0.116 * size)

    rows = [[m.point(at(j, k)) for j in range(33)] for k in range(25)]
    for k in range(24):
        for j in range(32):
            u, v = (j - 15.5) / 16, (k - 11.5) / 12
            if ((abs(u) - 0.413) / 0.274) ** 2 + ((v - 0.167 - 0.118 * abs(u)) / 0.119) ** 2 < 1.0:
                continue
            m.smooth.append(len(m.faces))
            m.face("enamel", rows[k][j], rows[k][j + 1], rows[k + 1][j + 1], rows[k + 1][j])
    for side in (-1, 1):
        m.cable(
            "gold",
            [at(16 + side * (4.3 + j * 0.851), 17 + 0.63 * sin(j * 0.28) + 0.24 * j) for j in range(14)],
            0.004 * size,
            sides=5,
            end_radius=0.001 * size,
        )
        m.cable(
            "silver", [at(16 + side * (13.8 - 0.37 * j), 12 - j * 0.79) for j in range(13)], 0.004 * size, sides=5
        )
    m.cushion("jade", (x, y - 0.009 * size, z + 0.068 * size), (0.012 * size, 0.014 * size, 0.021 * size))
    for i in range(first, len(m.points)):
        u, v, w = m.points[i]
        m.points[i] = (x + (u - x) * cos(yaw) - (v - y) * sin(yaw), y + (u - x) * sin(yaw) + (v - y) * cos(yaw), w)


def villa(m):
    z = 4.33
    for storey in range(3):
        h = z + storey * 4.177
        m.box("obsidian", (0.0, 34.491, h - 0.137), (16.66, 19.559, 0.28))
        m.box("bronze", (0.0, 34.491, h - 0.171), (16.769, 19.614, 0.059))
        for side in (-1, 1):
            m.box("midnight", (side * 7.996, 34.347, h + 2.163), (0.474, 18.647, 4.551))
            m.box("obsidian", (side * 4.927, 25.146, h + 2.0), (6.729, 0.473, 4.16))
            for i in range(3):
                x = side * (2.616 + 1.968 * i)
                m.box("ink", (x, 24.834, h + 2.241), (1.143, 0.191, 2.273))
                m.box("slateGlass" if not storey else "blueglass", (x, 24.721, h + 2.24), (0.879, 0.084, 2.017))
                for n in (-1, 0, 1):
                    m.box("iron", (x + 0.241 * n, 24.65, h + 2.276), (0.038, 0.07, 2.013))
        m.box("midnight", (0.0, 43.611, h + 2.058), (15.831, 0.427, 4.879))
        if storey:
            m.box("midnight", (0.0, 25.13, h + 2.136), (3.312, 0.542, 4.274))
            m.box("obsidian", (0.0, 24.062, h - 0.087), (4.636, 2.431, 0.261))
            for j in range(9):
                m.box("silver", ((j - 4) * 0.537, 23.076, h + 0.628), (0.06, 0.063, 1.282))
            m.box("iron", (0.0, 23.076, h + 1.261), (4.519, 0.091, 0.087))
    m.box("obsidian", (0.0, 34.58, z + 12.436), (17.046, 19.73, 0.446))
    m.box("iron", (0.0, 24.779, z + 3.36), (4.171, 0.19, 1.041))
    lettering(m, "723", (0.0, 24.641, z + 3.414), 0.677, "luminous")
    for side in (-1, 1):
        u = side * 1.582
        m.box("silver", (u, 24.782, z + 1.487), (0.093, 0.178, 3.151))
        m.box("ebony", (u, 26.087, z + 1.462), (0.18, 2.074, 2.882))
        m.box("ink", (side * 4.187, 35.736, z + 0.241), (2.611, 4.571, 0.485))
        m.box("fibre", (side * 4.187, 35.653, z + 0.542), (2.463, 4.427, 0.206))
        m.box("midnight", (side * 4.38, 32.13, z + 0.667), (0.782, 0.982, 1.378))
        m.box("office", (side * 4.38, 32.13, z + 1.53), (0.29, 0.367, 0.294))
        light("Blackstone wall lamp", (side * 3.66, 32.13, z + 1.638), 3.05)
        for j in range(4):
            y = 27.59 + j * 4.291
            m.box("silver", (side * 7.311, y, z + 1.891), (0.17, 0.086, 3.743))
    m.box("iron", (0.0, 41.51, z + 0.347), (3.819, 0.818, 0.682))
    m.box("obsidian", (0.0, 41.51, z + 0.702), (4.023, 0.846, 0.093))
    mask(m, -0.396, 41.37, z + 0.877)
    m.box("office", (0.0, 43.248, z + 2.472), (3.982, 0.142, 0.053))
    light("Silent room", (0.0, 42.139, z + 2.447), 4.579)


def tower_city(p, rng):
    from thresholds import teatable

    watershed(
        rng,
        base=-4.73,
        radii=(74.0, 127.0, 246.0),
        heights=(52.0, 101.0, 193.0),
        terrain="spires",
        surface="basalt",
    )
    city = Model("Tower City | blue slate avenue and copper towers")
    city.box("midnight", (0.0, 0.0, -0.818), (181.0, 166.0, 2.857))
    city.box("obsidian", (0.0, -13.673, 0.946), (52.0, 36.784, 1.269))
    city.box("jet", (0.0, -12.527, 0.381), (32.0, 78.612, 0.953))
    for a, b in p.bands(-28.0, 21.0, 1.533):
        corners = [
            (p.edge(y, side) + side * 4.6, y, p.elevation(y) - 0.065)
            for y, side in ((a, -1), (a, 1), (b, 1), (b, -1))
        ]
        city.slab("midnight", corners, 0.71)
    track(
        city, p, -52.0, 25.281, columns=5, span=0.912, keys=("shale", "shale", "shingle"), bed="obsidian", rng=rng
    )
    for side in (-1, 1):
        for j in range(7):
            y = -36.0 + 11.556 * j
            if j == 1:
                continue
            x = side * rng.uniform(17.52 if y > 15 else 12.44, 21.161)
            spire(city, x, y, 0.41, rng.uniform(3.874, 6.315), rng.uniform(14.741, 41.631), rng)
        for i in range(14):
            x = side * rng.uniform(24.11, 55.338)
            y = rng.uniform(-62.0, 61.0)
            spire(city, x, y, 0.412, rng.uniform(2.741, 6.615), rng.uniform(18.195, 58.211), rng)
        for i in range(10):
            y = -15.2 + i * 3.836
            x = p.edge(y, side) + side * 1.41
            z = p.elevation(y)
            city.lathe(
                "obsidian",
                (x, y, z),
                [(0.391, -1.36), (0.391, 0.237), (0.19, 0.306), (0.143, 1.28), (0.344, 1.426)],
                sides=7,
            )
            city.lathe("luminous", (x, y, z + 1.421), [(0.241, 0), (0.141, 0.524), (0.031, 0.732)], sides=6)
            light("Street crystal", (x, y, z + 1.687), 1.71)
    spire(city, -17.116, 65.871, 1.236, 12.17, 81.6, rng)
    city.box("jet", (0.0, 32.067, 2.469), (19.871, 24.371, 3.43))
    city.build()
    lobby = Model("Reception | silver mask and numbered token")
    for side in (-1, 1):
        for i in range(3):
            column(lobby, side * 6.829, -31.735 + 5.193 * i, 1.64, 8.29, 0.561, "obsidian", "silver", "jet")
        lobby.box("midnight", (side * 7.186, -26.624, 5.417), (0.563, 12.683, 9.134))
        lobby.box("midnight", (side * 6.162, -32.482, 5.787), (6.227, 0.476, 8.768))
        lobby.box("luminous", (side * 3.074, -32.771, 5.147), (0.046, 0.031, 6.61))
        for j in range(4):
            y = -31.23 + 2.83 * j
            lantern(lobby, (side * 4.529, y, 6.311), 1.61, "blueglass")
    lobby.box("obsidian", (0.0, -26.3, 10.076), (15.604, 13.59, 0.79))
    lobby.box("iron", (0.0, -32.424, 9.114), (6.31, 0.962, 1.384))
    y = -24.56
    teatable(lobby, 2.907, y, 1.64, yaw=-pi * 0.5, size=1.439)
    mask(lobby, 2.407, y - 0.28, 2.594, 1.278, -pi / 2)
    for i in (-1, 1):
        lobby.pole(
            "silver", (2.41, y + 0.27 + 0.053 * i, 2.41), (2.41, y + 0.27 + 0.053 * i, 2.633), 0.011, sides=6
        )
    lobby.box("iron", (2.342, y + 0.264, 2.68), (0.025, 0.272, 0.206))
    lettering(lobby, "13", (2.321, y + 0.264, 2.68), 0.107, "luminous", yaw=-pi / 2)
    light("Reception window", (1.86, y - 0.37, 3.28), 2.36)
    attendant("Reception clerk", (3.966, y, 1.636), -pi * 0.5, rng, coat="indigo", trim="silver", together=True)
    for j in range(9):
        y = -15.8 + j * 3.368
        side = 1 if j % 2 else -1
        x = p.edge(y, side) + side * 0.741
        attendant(
            "Masked visitor",
            (x, y, p.elevation(y) - 0.064),
            gaze_at(x, y, (0.0, y - 1.417)),
            rng,
            coat="ink" if j % 3 else "indigo",
            trim="silver",
            together=j % 3 == 0,
            masked=True,
        )
    lobby.build()
    house = Model("723 | three storeys of black stone")
    villa(house)
    house.build()


def claw(m):
    """Five articulated fingers close on the silver canopy half a metre above the head."""
    m.cable(
        "dragon",
        [
            (7.841, 24.0, 38.0),
            (6.114, 21.48, 30.66),
            (3.612, 17.67, 22.54),
            (1.129, 13.883, 13.36),
            (0.0, 10.37, 10.223),
        ],
        4.692,
        end_radius=2.281,
        sides=19,
    )
    m.cushion("dragon", (0.0, 10.34, 10.331), (3.174, 3.691, 1.61), loops=13, sides=26)
    for j in range(12):
        x = 1.3 + j * 0.44
        y = 14.0 + 0.87 * j
        z = 14.0 + 1.722 * j
        r = 2.493 + 0.14 * j
        for i in range(12):
            angle = i * tau / 12 + 0.25 * (j % 2)
            u = x + r * 0.928 * cos(angle)
            v = y + r * 0.922 * sin(angle)
            m.cushion(
                "scale" if (i + j) % 3 else "dragon",
                (u, v, z - 0.41 * sin(angle) * r),
                (r * 0.291, 0.47, 0.983),
                sides=9,
                loops=5,
                yaw=angle + pi * 0.5,
            )
        if j % 2:
            m.cable(
                "talon",
                [(x + r * 0.913, y, z), (x + r * 1.34, y + 0.31, z + 0.891), (x + r * 1.412, y + 1.13, z + 2.891)],
                0.48,
                end_radius=0.024,
                sides=7,
            )
    for j in range(5):
        a = (j - 2) * 0.741
        dx, dy = sin(a), -cos(a)
        reach = 5.319 - 0.647 * abs(j - 2)
        origin = (1.441 * dx, 10.1 + 1.527 * dy, 10.413)
        joint = (dx * reach, 10.12 + reach * dy, 9.678 - 0.214 * (j % 2))
        knuckle = (dx * (reach + 0.47), 10.12 + dy * (reach + 0.47), 7.939 + 0.119 * abs(j - 2))
        base = (dx * reach, 10.12 + dy * reach, 7.239)
        m.cable("dragon", [origin, joint, knuckle, base], 1.168, end_radius=0.619, sides=14)
        for k, pos in enumerate((joint, knuckle)):
            m.cushion("scale", pos, (1.08 - 0.24 * k, 1.087 - 0.24 * k, 0.929 - 0.221 * k), loops=8, sides=13)
        m.cable(
            "talon",
            [
                base,
                (reach * dx, 10.18 + reach * dy, 6.843),
                (dx * (reach - 0.526), 10.19 + dy * (reach - 0.526), 6.271),
                (dx * (reach - 1.348), 10.19 + dy * (reach - 1.348), 5.693),
            ],
            0.653,
            end_radius=0.021,
            sides=16,
        )
        for k in range(4):
            z = 7.164 + 0.291 * k
            m.hoop(
                "scale",
                (dx * (reach + k * 0.163), 10.12 + dy * (reach + k * 0.163), z),
                0.677 + 0.042 * k,
                0.055,
                sides=15,
            )


def sea_palace(p, rng):
    from thresholds import bell

    sea = Model("Far shoals | a broken colonnade")
    sea.box("ocean", (0.0, 0.0, -0.411), (1116.0, 1116.0, 0.813))
    for j in range(24):
        a = tau * j / 24
        x = cos(a) * rng.uniform(38.0, 112.0)
        y = sin(a) * rng.uniform(51.0, 97.0)
        h = rng.uniform(3.164, 14.591)
        boulder(sea, "shale", (x, y, -1.661), (h * 0.76, h * 0.919, h), rng, sides=14)
        for k in range(3):
            boulder(
                sea,
                "rock",
                (x + rng.uniform(-8.0, 8.0), y + rng.uniform(-7.0, 7.0), -0.738),
                (h * 0.462, h * 0.451, h * 0.564),
                rng,
            )
    for a, b in ((-44.0, -5.0), (-5.0, 1.0), (1.0, 31.0)):
        track(
            sea,
            p,
            a,
            b,
            span=0.557,
            columns=4,
            apron=0.586,
            base=4.861,
            bed="shale",
            rng=rng,
            keys=("pale", "quartz", "shingle"),
        )
    for side in (-1, 1):
        for j in range(34):
            y = -41.0 + j * 2.096
            x = p.edge(y, side) + side * rng.uniform(0.77, 3.82)
            h = p.elevation(y)
            r = rng.uniform(0.187, 0.881)
            boulder(
                sea,
                "shale" if j % 2 == 0 else "stone",
                (x, y, h - r - 0.162),
                (r, r * 1.31, r * 1.27),
                rng,
                sides=8,
            )
            if j % 3 == 0 and y < -4.0:
                sea.lathe(
                    "limestone",
                    (x, y, -0.644),
                    [
                        (0.58, 0),
                        (0.642, h + 0.661),
                        (0.521, h + 0.918),
                        (0.381, h + 0.924),
                        (0.341, h + rng.uniform(1.87, 6.47)),
                    ],
                    sides=11,
                )
                sea.hoop("verdigris", (x, y, h + 0.332), 0.442, 0.041, sides=15)
        for j in range(7):
            x = side * 8.726
            y = -29.11 + j * 8.031
            sea.pole(
                "shingle",
                (x, y, -0.7),
                (x + rng.uniform(-1.17, 1.13), y + 1.36, rng.uniform(2.88, 9.71)),
                0.782,
                0.671,
                sides=12,
            )
        for j in range(5):
            cx = side * (17.5 + 4.2 * (j % 2))
            cy = -14.52 + 9.56 * j
            sea.lathe("jet", (cx, cy, -2.0), [(6.63, 0), (5.8, 1.38), (4.8, 4.31), (4.91, 4.69)], sides=12)
            hall(
                sea,
                (cx, cy, 2.69),
                7.48,
                6.49,
                rng.uniform(3.71, 6.73),
                gate=j % 2 == 1,
                timber="celadon",
                roof_key="celadon",
            )
            for off in (-1, 1):
                sea.cable(
                    "bronze",
                    [
                        (cx + off * 4.96, cy - 2.63, 5.71),
                        (cx + off * 6.27, cy - 2.61, 6.39),
                        (cx + off * 6.97, cy - 2.26, 8.37),
                    ],
                    0.163,
                    end_radius=0.013,
                )
        for j in range(7):
            cy = -28.11 + 9.239 * j
            cx = p.edge(cy, side) + side * 0.993
            h = p.elevation(cy)
            column(sea, cx, cy, h - 1.21, 2.43, 0.136, "celadon", "bronze", "jet")
            sea.cushion("luminous", (cx, cy, h + 1.386), (0.164, 0.164, 0.19), loops=6, sides=14)
            for k in range(7):
                a = tau * k / 7
                sea.pole(
                    "verdigris",
                    (cx + 0.15 * cos(a), cy + 0.15 * sin(a), h + 1.11),
                    (cx + 0.231 * cos(a), cy + 0.231 * sin(a), h + 1.571),
                    0.062,
                    0.006,
                    6,
                )
        for j in range(29):
            x = rng.uniform(6.181, 12.441) * side
            y = rng.uniform(-39.0, -0.61)
            size = rng.uniform(1.019, 2.491)
            boulder(sea, "shale", (x, y, -0.19), (size * 0.731, size, size * 0.534), rng, sides=10)
            sea.hoop("foam", (x, y, 0.047), size, 0.029, sides=18, oval=1.31)
        for j in range(6):
            x = side * (8.943 + 0.79 * sin(j * 1.845))
            y = 4.63 + 3.237 * j
            distance = rng.uniform(0.884, 3.419)
            sea.pole("pale", (x, y, 3.74), (x + side * distance, y + 1.316, 4.427), 0.356, 0.529, sides=11)
            for height, radius in ((0.0, 0.841), (0.129, 0.713), (0.275, 0.63)):
                sea.hoop("bronze", (x, y, 3.831 + height), radius, 0.031, sides=17)
    sea.box("limestone", (0.0, 13.211, 1.546), (28.32, 23.793, 3.717))
    sea.box("jet", (0.0, 37.4, 1.709), (28.45, 21.28, 3.387))
    hall(sea, (0.0, 39.421, 3.423), 20.29, 12.65, 7.427, gate=True, timber="celadon", roof_key="tile")
    for side in (-1, 1):
        bell(sea, side * 5.447, 32.88, 5.69, 1.41)
        for j in range(5):
            u = side * (6.43 + j * 2.273)
            sea.pole("celadon", (u, 29.08, -0.21), (u, 29.08, 7.361 + j * 0.856), 0.573, 0.449, 12)
    ring_seal(sea, (0.0, 32.89, 7.231), 3.549, key="bronze", count=21, vertical=True)
    sea.build()

    temple = Model("Sea God | fracture lines through the architrave")
    for side in (-1, 1):
        for j in range(4):
            x = side * 6.95
            y = 2.7 + j * 6.581
            temple.lathe(
                "celadon", (x, y, 3.41), [(1.0, 0), (1.0, 0.277), (0.728, 0.473), (0.607, 1.283)], sides=14
            )
            for index in range(12):
                first = len(temple.points)
                z = 4.642 + index * 0.798
                temple.lathe(
                    "masonry", (x, y, z), [(0.652, 0), (0.691, 0.079), (0.674, 0.713), (0.64, 0.777)], sides=12
                )
                for i in range(first, len(temple.points)):
                    temple.chart[i] = (side * (0.431 + 0.031 * index), 0.065 * index + 0.021 * j)
            for k in range(7):
                first = len(temple.points)
                u = side * (0.51 + k * 0.992)
                temple.box("masonry", (u, y, 14.532), (0.966, 1.326, 0.963))
                for i in range(first, len(temple.points)):
                    temple.chart[i] = (side * (0.413 + 0.062 * k), 0.616 + 0.033 * k)
            for k in range(22):
                x1 = rng.uniform(5.38, 12.17) * side
                r = rng.uniform(0.109, 0.718)
                boulder(temple, "pale", (x1, y + rng.uniform(-2.836, 2.772), 3.543), (r, r * 0.688, r * 0.764), rng)
    for j in range(4):
        y = 2.7 + j * 6.581
        for i in range(-9, 10):
            u = i * 0.843
            first = len(temple.points)
            h = 14.971 + 2.348 * (1.0 - abs(i) / 9) ** 1.47
            temple.box("masonry", (u, y, h), (0.856, 2.68, 0.501))
            temple.pole("masonry", (u, y - 1.39, h + 0.264), (u, y + 1.39, h + 0.264), 0.147, sides=8)
            for n in range(first, len(temple.points)):
                temple.chart[n] = ((1 if i >= 0 else -1) * (0.513 + 0.027 * abs(i)), 0.64 + 0.018 * (9 - abs(i)))
        for side in (-1, 1):
            x = side * 6.95
            for dz in (5.627, 6.171, 11.218, 12.359, 13.491):
                first = len(temple.points)
                temple.hoop("masonry", (x, y, dz), 0.719, 0.121, sides=16)
                for n in range(first, len(temple.points)):
                    temple.chart[n] = (side * 0.741, 0.21 + 0.171 * j)
    temple.build()
    ward = Model("Stopped claw | silver sword curtain")
    claw(ward)
    # A fan of interleaved swept edges, whose centre coincides with the claw.
    for j in range(33):
        a = j * tau / 33.0
        r = rng.uniform(3.77, 5.92)
        elevation = rng.uniform(-0.034, 0.036)
        curve = []
        for k in range(25):
            t = k / 24.0
            angle = a + 1.267 * t + 0.069 * sin(4 * t)
            h = 5.631 + elevation - 0.166 * t * t
            curve.append((r * t * cos(angle), 8.0 + r * t * sin(angle), h))
        ward.cable("ward", curve, 0.0095 if j % 3 else 0.018, end_radius=0.004, sides=5)
        if j % 3 == 0:
            edge = [(u + 0.017, v + 0.009, z + 0.015) for u, v, z in curve[8:]]
            ward.cable("ward", edge, 0.006, end_radius=0.002, sides=4)
    for i in range(6):
        a = i * tau / 6.0
        ward.cable(
            "ward",
            [
                (4.46 * cos(a + k * 0.031), 8.0 + 4.46 * sin(a + k * 0.031), 5.68 + 0.031 * sin(0.31 * k))
                for k in range(26)
            ],
            0.031,
            sides=5,
            end_radius=0.003,
        )
    for side in (-1, 1):
        light("Sky glancing off the swords", (side * 2.316, 8.43, 5.62), 4.72)
    weather(ward, "stars", ((-9.0, 9.0), (-4.0, 21.0), (3.67, 18.0)), 923, 0.046, rng)
    ward.build()


def demon(xyz, yaw, rng, *, wings=False):
    """Horned onlookers turn upwards. Split hooves and balled shoulders break the skyline."""
    m = Model("Abyss | witness with raised arms")
    skin = rng.choice(("cinder", "obsidian", "midnight", "cinder"))
    size = rng.uniform(0.769, 1.284)
    m.lathe(
        skin,
        (0.0, 0.0, 0.0),
        [
            (0.18, 0.853),
            (0.256, 0.939),
            (0.228, 1.094),
            (0.301, 1.277),
            (0.398, 1.462),
            (0.327, 1.638),
            (0.137, 1.763),
        ],
        sides=18,
        oval=0.612,
    )
    m.cable(skin, [(0.0, 0.02, 1.582), (0.0, 0.019, 1.769), (0.0, -0.087, 1.879)], 0.154, end_radius=0.121)
    m.cushion(skin, (0.0, -0.066, 1.928), (0.182, 0.173, 0.206), loops=8, sides=12)
    m.cushion("ink", (0.0, -0.229, 1.866), (0.136, 0.076, 0.074))
    m.cushion("obsidian", (0.0, -0.229, 1.798), (0.125, 0.081, 0.041))
    m.cushion(skin, (0.0, -0.201, 1.94), (0.148, 0.113, 0.071))
    for i in range(7):
        x = (i - 3) * 0.029
        m.pole(
            "bone",
            (x, -0.297 + abs(x) * 0.4, 1.902),
            (x, -0.307 + abs(x) * 0.33, 1.862 - 0.009 * (i % 2)),
            0.013,
            0.002,
            6,
        )
    for side in (-1, 1):
        u = side * 0.079
        m.cushion("gilt", (u, -0.217, 2.016), (0.039, 0.019, 0.027))
        m.pole("obsidian", (u * 0.29, -0.223, 2.031), (u * 1.89, -0.167, 2.087), 0.034, 0.016)
        m.cable(
            "bone",
            [
                (0.131 * side, -0.047, 2.01),
                (0.227 * side, 0.004, 2.131),
                (0.323 * side, 0.163, 2.27),
                (0.212 * side, 0.271, 2.418),
                (0.217 * side, 0.177, 2.529),
            ],
            0.088,
            end_radius=0.004,
            sides=8,
        )
        angle = rng.uniform(-0.243, 0.22)
        knee = (side * 0.262, -0.122 + angle, 0.553)
        hock = (side * 0.294, 0.081 + angle, 0.253)
        m.cable(
            skin,
            [(side * 0.158, 0.026, 0.962), knee, hock, (side * 0.31, -0.019 + angle, 0.089)],
            0.159,
            sides=11,
            end_radius=0.071,
        )
        m.cushion("coal", knee, (0.131, 0.147, 0.133))
        for k in (-1, 1):
            m.cushion(
                "obsidian",
                (0.31 * side + 0.046 * k, -0.081 + angle, 0.071),
                (0.057, 0.129, 0.069),
                sides=8,
                loops=5,
            )
        root = (0.371 * side, 0.0, 1.504)
        elbow = (0.617 * side, -0.093, rng.uniform(1.364, 1.948))
        wrist = (0.76 * side, -0.449, elbow[2] + rng.uniform(0.183, 0.572))
        m.cable(skin, [root, elbow, wrist], 0.179, end_radius=0.074, sides=12)
        m.cushion("coal", root, (0.208, 0.187, 0.177))
        m.cushion(skin, wrist, (0.092, 0.083, 0.12))
        for j in range(4):
            v = wrist[1] + (j - 1.5) * 0.034
            m.cable(
                "bone",
                [
                    (wrist[0], v, wrist[2] + 0.073),
                    (wrist[0] - 0.052 * side, v, wrist[2] + 0.208),
                    (wrist[0] - 0.136 * side, v, wrist[2] + 0.236),
                ],
                0.022,
                end_radius=0.004,
                sides=5,
            )
        for j in range(3):
            x = (0.294 + j * 0.081) * side
            m.pole(
                "bone",
                (x, 0.061, 1.637),
                (x + 0.143 * side, 0.147, 1.827 + rng.uniform(-0.061, 0.154)),
                0.064,
                0.003,
                sides=7,
            )
        if wings:
            joint = (0.291 * side, 0.11, 1.344)
            top = (0.924 * side, 0.481, 2.247)
            m.cable("obsidian", [joint, top, (1.661 * side, 0.452, 1.946)], 0.087, end_radius=0.016)
            for j in range(6):
                a = (0.61 + j * 0.16) * side
                b = (0.61 + (j + 1) * 0.16) * side
                down = 0.677 + j * 0.147
                tip = (a, 0.598, down)
                m.pole("ink", top, tip, 0.031, 0.014, sides=6)
                m.face(
                    "membrane",
                    m.point(top),
                    m.point(tip),
                    m.point(((a + b) * 0.5, 0.631, down + 0.246)),
                    m.point((b, 0.598, down + 0.147)),
                )
    obj = m.build()
    obj.location = xyz
    obj.scale = (size, size, size)
    obj.rotation_euler.z = yaw


def thunder_eye(m, rng):
    """Suspended crescent lids, a recessed radial iris and branching arcs."""
    x, y, z = 0.0, 30.0, 19.4
    for side in (-1, 1):
        paths = []
        for layer in range(6):
            row = []
            for i in range(97):
                u = i / 48.0 - 1.0
                h = (1.0 - abs(u) ** 1.67) * (6.19 + 0.217 * layer)
                row.append((15.669 * u, y + 0.611 * layer + 2.0 * u * u, z + side * (h + 0.186 * layer)))
            m.cable("arc" if layer in (0, 3) else "gilt", row, 0.189 - 0.016 * layer, sides=7)
            paths.append(row)
        for j in range(17):
            origin = paths[3][rng.randint(6, 90)]
            tx, ty, tz = origin
            pts = [origin]
            for k in range(rng.randint(8, 19)):
                tx += rng.uniform(-1.26, 1.26)
                ty += rng.uniform(-1.59, 0.061)
                tz += side * rng.uniform(0.32, 1.436)
                pts.append((tx, ty, tz))
            m.cable("arc", pts, 0.073, end_radius=0.009, sides=5)
    m.cushion("thunder", (x, y - 0.319, z), (5.667, 1.994, 5.666), sides=48, loops=24)
    m.cushion("ink", (x, y - 2.177, z), (1.014, 0.49, 2.461), sides=18, loops=12)
    for j in range(113):
        a = tau * j / 113
        start = rng.uniform(1.293, 2.442)
        length = rng.uniform(4.39, 5.57)
        m.cable(
            "arc" if j % 7 == 0 else "gold",
            [
                (cos(a) * start, y - 2.294, z + sin(a) * start),
                (cos(a + 0.059) * 3.237, y - 2.117, z + sin(a + 0.059) * 3.237),
                (cos(a) * length, y - 1.29, z + sin(a) * length),
            ],
            0.039,
            end_radius=0.106,
            sides=5,
        )
    ring_seal(m, (x, y + 0.617, z), 5.981, key="gilt", count=26, vertical=True)
    for side in (-1, 1):
        for j in range(7):
            points = [(side * 14.8, 29.7, z)]
            for i in range(13):
                u, v, h = points[-1]
                points.append(
                    (
                        u + side * rng.uniform(0.437, 3.061),
                        v - rng.uniform(0.71, 2.659),
                        h + rng.uniform(-3.1, 1.659),
                    )
                )
            m.cable("arc", points, 0.146, end_radius=0.019, sides=6)


def abyss(p, rng):
    watershed(
        rng,
        base=-13.0,
        radii=(69.0, 128.0, 213.0),
        heights=(93.0, 187.0, 174.0),
        surface="basalt",
        terrain="spires",
    )
    pit = Model("Sulphur plain | basalt spines and embers")
    pit.box("magma", (0.0, 0.0, -4.313), (311.0, 316.0, 0.813))
    cliff_path(pit, p, -52.0, 36.0, rng, apron=2.418, depth=8.271, key="basalt")
    eroded_ground(pit, p, -52.0, 33.2, rng)
    for j in range(445):
        y = rng.uniform(-48.0, 32.0)
        x = p.centre(y) + rng.uniform(-2.961, 2.961)
        r = rng.uniform(0.027, 0.208)
        boulder(
            pit,
            "coal" if j % 3 == 0 else "basalt",
            (x, y, p.elevation(y) - 0.014),
            (r, r * 0.681, r * 0.363),
            rng,
            sides=5,
        )
    for side in (-1, 1):
        for j in range(67):
            y = rng.uniform(-56.0, 43.0)
            x = p.edge(y, side) + side * rng.uniform(6.56, 28.43)
            r = rng.uniform(1.29, 4.03)
            h = rng.uniform(1.673, 11.931)
            boulder(pit, "basalt", (x, y, -3.715), (r, r * 1.46, h), rng, sides=8, lean=0.713)
            if j % 4 == 0:
                tip = (x + side * r * 1.044, y + 0.613, h - 0.27)
                pit.pole("obsidian", (x, y, -3.174), tip, r * 0.816, 0.037, sides=6)
        for j in range(55):
            y = rng.uniform(-44.0, 30.0)
            x = p.edge(y, side) + side * rng.uniform(0.409, 2.213)
            r = rng.uniform(0.078, 0.457)
            boulder(pit, "coal", (x, y, p.elevation(y) - 0.091), (r, r * 1.141, r * 0.813), rng, sides=7)
        for j in range(10):
            y = -27.721 + j * 5.611 + rng.uniform(-1.64, 1.66)
            x = p.edge(y, side) + side * rng.uniform(1.661, 2.215)
            z = p.elevation(y)
            demon((x, y, z), gaze_at(x, y, (0.0, y + 3.7)), rng, wings=j % 3 == 0)
            light("Sulphur fissure", (x - side * 0.749, y - 0.682, z + 0.213), 2.88)
        for k in range(9):
            points = []
            y0 = -42.167 + k * 8.173 + rng.uniform(-2.7, 2.6)
            shift = rng.uniform(0.463, 1.619)
            for j in range(22):
                y = y0 + j * 0.361
                x = p.edge(y, side) + side * (shift + 0.474 * sin(y * 0.973) + rng.uniform(-0.231, 0.271))
                points.append((x, y, p.elevation(y) + 0.017 + rng.uniform(-0.047, 0.044)))
            pit.cable("sulphur", points, 0.03, sides=5, end_radius=0.009)
            for u, v, z in points[::8]:
                pit.cable(
                    "sulphur",
                    [(u, v, z), (u + side * 0.421, v + 0.28, z + 0.037), (u + side * 1.61, v - 0.08, z + 0.021)],
                    0.021,
                    sides=4,
                    end_radius=0.003,
                )
    weather(pit, "embers", ((-11.0, 13.0), (-46.0, 32.0), (-3.671, 11.441)), 3671, 0.041, rng)
    pit.build()
    omen = Model("Heavenly eye | gold and thunder")
    thunder_eye(omen, rng)
    omen.build()


def spring_canopy(m, rng):
    """An interpretation of the far-off crown of the world tree, above the horizon."""
    for sign in (-1, 1):
        for j in range(7):
            turn = sign * (0.486 + j * 0.134)
            y = 125.0 + 4.711 * j
            start = (0.0, y, -18.0)
            limb = [
                start,
                (turn * 4.0, y, 14.0),
                (turn * 9.12, y - 4.11, 27.6),
                (turn * 26.0, y - 11.6, 38.4),
                (turn * 56.0, y - 3.716, 48.93),
                (turn * 92.0, y - 14.0, 59.7),
            ]
            m.cable("bark", limb, 5.196, sides=9, end_radius=0.19)
            m.cable("gilt", [(x + sign * 0.53, v - 3.132, z) for x, v, z in limb], 0.137, sides=5, end_radius=0.046)
            for k in range(3):
                x, v, z = limb[3 + k]
                t = turn * rng.uniform(1.31, 2.31)
                m.cable(
                    "bark",
                    [(x, v, z), (x - 8 * t, v - 3.19, z + 7.65), (x - 13.71 * t, v - 6.37, z + 18.6)],
                    1.78,
                    end_radius=0.17,
                )
                tree(
                    m,
                    (x - 13.71 * t, v - 6.37, z + 18.6),
                    rng.uniform(19.0, 41.0),
                    rng,
                    species="plum" if k % 2 else "pine",
                    full=False,
                )
    for j in range(81):
        theta = j * 2.399
        x = sin(theta) * rng.uniform(12.0, 113.0)
        y = cos(theta) * 40.61 + 112.0
        z = rng.uniform(34.0, 66.0)
        m.cable(
            "silverline",
            [(x, y, z), (x - 0.71, y + 1.81, z + 0.49), (x + 2.18, y + 10.43, z + 1.17)],
            0.061,
            sides=4,
            end_radius=0.012,
        )


def register(m, x, y, z, angle):
    """Low writing table, bound leaves, ink, seal and the brush held in the right hand."""

    def at(u, v, h):
        return (x + cos(angle) * u - sin(angle) * v, y + sin(angle) * u + cos(angle) * v, z + h)

    for u in (-0.482, 0.482):
        for v in (-0.312, -0.764):
            m.pole("elm", at(u, v, 0.013), at(u * 0.961, v, 0.651), 0.043, 0.047, sides=9)
            m.pole("bronze", at(u, v, 0.066), at(u, v, 0.096), 0.046, sides=9)
        m.pole("cedar", at(u, -0.317, 0.228), at(u, -0.76, 0.228), 0.029, sides=7)
    m.box("elm", at(0, -0.537, 0.647), (1.136, 0.592, 0.082), angle)
    m.box("bronze", at(0, -0.537, 0.693), (1.148, 0.591, 0.021), angle)
    m.box("lacquer", at(0, -0.537, 0.715), (1.138, 0.586, 0.027), angle)
    m.box("indigo", at(-0.046, -0.549, 0.743), (0.51, 0.337, 0.023), angle)
    for sign in (-1, 1):
        centre = -0.046 + sign * 0.123
        m.box("hemp", at(centre, -0.549, 0.759), (0.239, 0.321, 0.022), angle)
        for j in range(6):
            column = centre - 0.086 + j * 0.034
            for k in range(8 - (j % 3)):
                m.box("ink", at(column, -0.667 + 0.028 * k, 0.771), (0.011 + (j % 2) * 0.005, 0.017, 0.002), angle)
        m.pole(
            "bronze",
            at(-0.046 + 0.115 * sign, -0.706, 0.773),
            at(-0.046 + 0.115 * sign, -0.39, 0.773),
            0.0026,
            sides=6,
        )
    m.box("ink", at(0.362, -0.53, 0.753), (0.139, 0.179, 0.048), angle)
    m.cushion("vinyl", at(0.361, -0.512, 0.777), (0.053, 0.061, 0.007))
    m.box("jade", at(-0.411, -0.56, 0.773), (0.081, 0.07, 0.089), angle)
    m.cushion("bronze", at(-0.413, -0.561, 0.837), (0.043, 0.041, 0.031))
    m.pole("ink", at(0.104, -0.534, 0.772), at(0.111, -0.522, 0.805), 0.002, 0.008, sides=9)
    m.pole("cedar", at(0.111, -0.522, 0.805), at(0.174, -0.384, 1.082), 0.008, 0.006, sides=8)
    m.pole("gold", at(0.171, -0.39, 1.069), at(0.174, -0.384, 1.089), 0.008, sides=7)


def daluo(p, rng):
    from thresholds import chair
    from sanctuary import island

    watershed(rng, radii=(87.0, 157.0, 252.0), heights=(52.4, 94.36, 131.77), terrain="peaks", window=27.0)
    mountain = Model("Daluo | spring in year two hundred")
    valley(mountain, p, -69.0, 65.0, rng, width=78.0, rise=11.1, apron=5.4)
    mountain.box("moss", (0.0, -24.91, -1.22), (118.0, 123.0, 3.418))
    mountain.box("shale", (0.0, 23.143, 3.35), (63.21, 53.4, 6.221))
    mountain.box("limestone", (0.0, 18.219, 6.495), (47.48, 39.17, 0.101))
    mountain.box("brick", (0.0, 41.612, 6.939), (32.61, 22.493, 1.141))
    track(
        mountain,
        p,
        -51.0,
        -18.0,
        columns=6,
        apron=3.329,
        keys=("flagstone2", "flagstone3", "flagstone1"),
        span=1.013,
        rng=rng,
        bed="jet",
    )
    for start, end in ((-18.0, -4.0), (26.0, 31.0)):
        for a, b in p.bands(start, end, 0.493):
            h = p.elevation((a + b) * 0.5)
            mountain.box("limestone", (0.0, (a + b) * 0.5, h - 0.172), (14.677, b - a + 0.013, 0.342))
    track(
        mountain,
        p,
        -4.0,
        26.0,
        columns=8,
        apron=2.117,
        span=1.137,
        keys=("flagstone1", "flagstone2"),
        bed="grey",
        rng=rng,
    )
    track(mountain, p, 31.0, 39.0, columns=6, apron=1.318, span=0.942, bed="grey", rng=rng)
    for side in (-1, 1):
        for j in range(8):
            y = -46.11 + j * 4.411
            x = side * rng.uniform(8.319, 10.473)
            tree(
                mountain,
                (x, y, p.elevation(y) - 0.544),
                rng.uniform(6.61, 11.29),
                rng,
                species="plum",
                full=j in (2, 5),
                fine=True,
            )
            for i in range(8):
                blades(
                    mountain,
                    (x + rng.uniform(-2.88, 2.1), y + rng.uniform(-2.07, 2.06), p.elevation(y) - 0.111),
                    rng.uniform(0.21, 1.17),
                    rng,
                    flower="wheat",
                )
        for j in range(11):
            y = -16.7 + 5.57 * j
            x = side * rng.uniform(8.713, 13.34)
            tree(
                mountain,
                (x, y, p.elevation(y) - 0.52),
                rng.uniform(6.29, 12.01),
                rng,
                species="plum",
                full=j in (3, 7),
                fine=True,
            )
        for j in range(5):
            u, v = side * rng.uniform(32.0, 66.0), rng.uniform(-16.0, 98.0)
            h = rng.uniform(18.0, 32.1)
            r = rng.uniform(4.321, 8.937)
            island(mountain, (u, v, h), r, 1.546 * r, rng)
            tree(mountain, (u, v, h), rng.uniform(6.3, 11.7), rng, full=False)
    weather(mountain, "petals", ((-8.0, 8.0), (-46.0, 45.0), (1.714, 15.01)), 3411, 0.061, rng)
    mountain.build()
    canopy = Model("Daluo | the crown beyond the mountain")
    spring_canopy(canopy, rng)
    canopy.build()

    grounds = Model("Recruitment | waiting line and register of new disciples")
    hall(grounds, (0.0, 0.696, 6.53), 18.31, 8.16, 8.078, timber="elm", roof_key="celadon", gate=True, lit=True)
    grounds.box("ebony", (0.0, -3.257, 12.961), (6.263, 0.372, 1.773))
    lettering(grounds, "月影宗", (0.0, -3.504, 12.949), 1.241, "gold")
    for side in (-1, 1):
        for j in range(3):
            hall(
                grounds,
                (18.173 * side, 2.614 + 13.816 * j, 6.471),
                10.491,
                8.963,
                4.583,
                timber="elm",
                roof_key="celadon",
            )
        for j in range(8):
            y = 4.18 + j * 3.029
            stone_lamp(grounds, side * 6.978, y, p.elevation(y) - 0.132, 0.896, lit=False)
        for j in range(6):
            y = -17.48 + j * 2.591
            x = side * 6.485
            z = p.elevation(y)
            grounds.lathe(
                "limestone",
                (x, y, z),
                [(0.368, -0.136), (0.341, 0.113), (0.21, 0.176), (0.175, 1.245), (0.286, 1.284), (0.168, 1.543)],
                sides=9,
            )
            if j:
                grounds.pole(
                    "limestone", (x, y - 2.59, p.elevation(y - 2.59) + 0.76), (x, y, z + 0.76), 0.089, sides=8
                )
    for j in range(21):
        y = -37.01 + 1.464 * j + rng.uniform(-0.183, 0.127)
        x = p.edge(y, -1) - rng.uniform(0.847, 1.483)
        attendant(
            "Applicants | queue",
            (x, y, p.elevation(y)),
            pi + rng.uniform(-0.289, 0.321),
            rng,
            coat=rng.choice(("brocade", "mulberry", "indigo", "teal", "sienna")),
            trim="linen",
            height=rng.uniform(1.413, 1.673),
            role=rng.choice(("dyer", "porter")),
            together=True,
        )
    for j in range(5):
        y = 8.618 + 2.543 * j
        attendant(
            "Assistant at the terrace",
            (5.346, y, 6.541),
            -pi / 2,
            rng,
            coat="linen",
            trim="teal",
            ranked=True,
            role=rng.choice(("dyer", "porter")),
            weapon=True,
        )
    hall(grounds, (0.0, 50.73, 7.48), 23.516, 9.615, 7.127, roof_key="celadon", timber="elm")
    # The measuring stone is half a person's height including the octagonal foot.
    z = 7.531
    grounds.lathe(
        "shale", (0.0, 37.061, z), [(0.701, 0.001), (0.71, 0.047), (0.637, 0.161), (0.573, 0.196)], sides=8
    )
    grounds.lathe(
        "testStone",
        (0.0, 37.061, z + 0.176),
        [(0.441, 0), (0.419, 0.172), (0.356, 0.58), (0.173, 0.714)],
        sides=11,
        irregular=0.084,
    )
    for r, h in ((0.59, 0.171), (0.456, 0.191)):
        grounds.hoop("bronze", (0.0, 37.061, z + h), r, 0.036, sides=14)
    grounds.rim("gilt", (0.0, 36.672, z + 0.533), 0.139, 0.009, sides=24)
    lettering(grounds, "天", (0.0, 36.661, z + 0.549), 0.174, "gold")
    ring_seal(grounds, (0.0, 37.061, z + 0.031), 1.031, key="bronze", count=13)
    chair(grounds, 2.117, 37.419, z, -0.44)
    attendant(
        "Examiner | register",
        (2.04, 37.287, z),
        -0.44,
        rng,
        role="mender",
        height=1.719,
        coat="teal",
        trim="gold",
        ranked=True,
        together=True,
        seated=True,
        writing=True,
    )
    register(grounds, 2.04, 37.287, z, -0.44)
    grounds.build()
