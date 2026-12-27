"""Continuous route from the side court to a field of weathered swords.
The steep fold in the middle keeps the two moments out of sight of one another.
"""

from math import sin, cos, pi, tau
from random import Random
from mathutils import Vector
from geometry import Model, track, weather, light
from stonework import boulder, blade, cliff_path
from garden import tree, fringe, blades
from reed_grove import bamboo
from craft import hall, roof, lantern, column, stone_lamp, standard
from mountains import watershed, mesa, distant_grove
from lettering import lettering
from sword_court import burner, STONE
from sword_rider import HEIGHT
from petition import HALL


def east_gallery(m, z):
    """The gallery tracks beside the climb. Deep reveals and a change
    of lattice pattern let the player read the wall at arm's length."""
    rng = Random("Jiange | courtside gallery")
    x = -3.636
    for j in range(3):
        y = -17.007 + 1.879 * j
        for s in (-1, 1):
            m.box("elm", (x, y + 0.872 * s, z + 1.961), (0.119, 0.114, 3.741))
            m.box("bronze", (x + 0.057, y + 0.872 * s, z + 0.864), (0.037, 0.116, 0.087))
        m.box("ebony", (x, y, z + 0.623), (0.178, 1.794, 1.216))
        m.box("walnut", (x + 0.091, y, z + 0.627), (0.04, 1.366, 0.661))
        for h in (0.341, 1.097, 1.218, 2.883, 3.077):
            m.box("elm", (x + 0.071, y, z + h), (0.211, 1.711, 0.093))
        m.box("amberglass" if j != 1 else "slateGlass", (x, y, z + 2.041), (0.056, 1.68, 1.561))
        for k in range(-4, 5):
            m.box("ebony", (x + 0.061, y + 0.193 * k, z + 2.041), (0.073, 0.031, 1.667))
        for k in range(-4, 5):
            h = z + 2.041 + 0.183 * k
            if k % 3:
                m.box("ebony", (x + 0.067, y, h), (0.076, 1.681, 0.021))
        for angle in (0, pi * 0.5):
            dy = 0.407 * sin(angle)
            dz = 0.407 * cos(angle)
            for s in (-1, 1):
                a = Vector((x + 0.116, y + dy * s, z + 2.041 + dz * s))
                b = Vector((x + 0.116, y + dz * s, z + 2.041 - dy * s))
                m.pole("bronze", a, b, 0.017, sides=7)
        for i in range(8):
            a = tau * i / 8
            dy = 0.311 * sin(a)
            dz = 0.311 * cos(a)
            m.cushion("bronze", (x + 0.137, y + dy, z + 2.041 + dz), (0.018, 0.023, 0.023), loops=5, sides=7)
        if j != 1:
            light("Hall | lattice", (x + 0.327, y, z + 2.036), 0.977, color=(1, 0.627, 0.347))
    centre = Vector((-3.141, -16.064, z))
    m.lathe(
        "celadon",
        centre,
        [
            (0.209, 0),
            (0.244, 0.049),
            (0.214, 0.126),
            (0.293, 0.357),
            (0.303, 0.416),
            (0.324, 0.447),
            (0.347, 0.46),
            (0.341, 0.493),
            (0.286, 0.493),
            (0.253, 0.41),
        ],
        sides=31,
    )
    m.cushion("moss", centre + Vector((0, 0, 0.439)), (0.272, 0.271, 0.081), sides=24)
    # Keep even the windward leaves inside the unwalkable verge.
    for side in (-1, 1):
        for k in range(3):
            start = len(m.points)
            bamboo(m, (-0.161 + 0.201 * k, side * 0.19, 0), rng.uniform(3.513, 5.11), rng, facing=side * pi * 0.5)
            for index in range(start, len(m.points)):
                x, y, h = m.points[index]
                m.points[index] = tuple(centre + Vector((0.286 * x, 0.469 * y, 0.421 * h + 0.416)))


def petition_court(p, rng):
    m = Model("Jiange | south colonnade")
    z = HALL
    m.box("ridge", (-2.31, -28.019, z - 6.167), (23.336, 33.537, 12.074))
    for k in range(7):
        x = -3.618 - k * 1.573
        for i in range(10):
            y = -28.781 + i * 1.347
            m.box(rng.choice(STONE), (x, y, z - 0.13), (1.568, 1.34, 0.26))
    hall(m, (-7.77, -14.923, z), 8.711, 6.987, 5.79, timber="ebony", roof_key="celadon", lit=True)
    east_gallery(m, z)
    roof(m, (-7.89, -18.891, z + 4.983), 10.937, 4.991, 1.667, colour="celadon", frame="ebony", accent="gold")
    m.box("elm", (-7.797, -19.611, z + 4.343), (9.771, 0.914, 0.317))
    for x in (-12.31, -9.473, -5.984, -3.339):
        column(m, x, -19.628, z, 4.41, 0.172, "ebony", "bronze", "rock")
        for i in range(3):
            m.box("ebony", (x, -19.627, z + 4.477 + i * 0.217), (0.757 + i * 0.317, 0.911 + i * 0.391, 0.203))
        lantern(m, (x + 0.167, -19.99, z + 3.364), 0.911, illuminated=True)
    m.box("walnut", (-7.776, -20.114, z + 3.961), (3.153, 0.219, 1.116))
    m.box("deepBand", (-7.776, -20.233, z + 3.961), (3.011, 0.041, 1.013))
    lettering(m, "剑阁", (-7.776, -20.271, z + 3.947), 0.817)
    for x in (-11.313, -3.534):
        burner(m, x, -26.677, z, rng)
    for j in range(5):
        for s in (-1, 1):
            x = -12.633 if s < 0 else 4.261
            y = -39.781 + j * 5.214
            standard(m, x, y, z, s, height=5.316, span=1.133)
            if j % 2:
                stone_lamp(m, x - 0.469 * s, y + 1.211, z, 1.261)
    for j in range(16):
        x = 5.497 + 1.047 * sin(12.73 * j)
        y = -42.433 + j * 1.894
        boulder(m, "rock", (x, y, z - 0.174), (1.163, 1.34, 0.534), rng, sides=9)
        if j % 3 == 1:
            tree(m, (x, y, z - 0.331), rng.uniform(4.71, 10.857), rng, full=True, species="maple")
    for j in range(4):
        tree(m, (-10.99, -27.279 - 4.156 * j, z - 0.319), rng.uniform(7.719, 10.934), rng, full=True)
    light("Hall | reflected light", (-2.738, -21.943, z + 1.743), 0.937, color=(0.997, 0.833, 0.733))
    light("Hall | west door", (-4.237, -22.451, z + 3.074), 2.116, color=(0.974, 0.677, 0.461), landmark=True)
    m.build()


def rune_rock(m, x, y, z):
    # A low split stone outside the cave and a worn lintel, both set
    # into the ledge. Keep inscriptions clear of the walking envelope.
    m.box("coal", (x, y, z + 1.911), (1.473, 1.174, 3.881))
    m.box("shale", (x, y - 0.589, z + 1.997), (1.28, 0.137, 3.631))
    for s in (-1, 1):
        m.box("bronze", (x + 0.536 * s, y - 0.661, z + 1.993), (0.016, 0.014, 3.039))
    for h in (0.481, 3.501):
        m.box("bronze", (x, y - 0.661, z + h), (1.101, 0.012, 0.016))
    lettering(m, "剑冢", (x, y - 0.683, z + 2.011), 0.861, vertical=True)
    for j, span in enumerate((1.927, 1.779, 1.613)):
        m.box("jet" if j % 2 else "rock", (x, y, z + 0.061 + 0.117 * j), (span, span * 0.771, 0.118))
    m.box("rock", (x, y, z + 3.941), (1.66, 1.28, 0.241))


def forest(m, center, rng, count, radius):
    """Bury each blade point below its rock bed. Leave angled, broken
    silhouettes in the middle distance instead of a wall of parallel posts."""
    x, d, z = center
    for j in range(count):
        a = tau * rng.random()
        r = radius * rng.random() ** 0.61
        p = Vector((x + r * cos(a), d + 0.769 * r * sin(a), z - 0.136))
        size = rng.uniform(0.131, 0.431)
        boulder(m, rng.choice(("shale", "jet", "rock")), p, (size * 1.276, size, size * 1.063), rng, sides=7)
        axis = Vector((rng.uniform(-0.43, 0.49), rng.uniform(-0.47, 0.51), -1)).normalized()
        scale = rng.uniform(0.731, 1.814)
        if j % 9 == 0:
            scale *= 1.431
        steel = "silver" if j % 4 else "iron"
        blade(
            m,
            p - axis * (scale * 0.891),
            axis,
            scale,
            guard=rng.choice(("bronze", "silver", "verdigris")),
            steel=steel,
            yaw=a,
        )
        if j % 3:
            blades(m, p + Vector((0.211, -0.139, 0)), rng.uniform(0.273, 0.636), rng)


def cleft(m, z):
    """A second, tapering opening behind the entrance. The rock breaks
    the line of sight to the back wall without closing Chen's path."""
    rng = Random("Tomb | inner vault")
    m.box("coal", (5.3, 38.41, z + 2.97), (12.46, 1.471, 8.13))
    m.box("jet", (5.31, 33.873, z + 5.937), (11.32, 11.31, 1.578))
    m.box("shale", (5.37, 35.739, z - 0.296), (10.36, 6.211, 0.591))
    for level in range(5):
        y = 29.741 + 1.811 * level
        cx = 5.207 + 0.037 * level * level
        for side in (-1, 1):
            for j in range(5):
                a = 0.61 * pi * j / 5
                offset = (3.114 - 0.186 * level) * cos(a)
                h = 1.09 + (4.227 - 0.153 * level) * sin(a)
                radius = rng.uniform(0.947, 1.439)
                boulder(
                    m,
                    rng.choice(("jet", "coal", "shale")),
                    (cx + side * offset, y, h + z),
                    (radius, 1.63, radius * 1.41),
                    rng,
                    sides=11,
                    lean=0.117,
                )
            if level > 0:
                bank = Vector((cx + side * 1.681, y, z))
                for j in range(9):
                    stone = bank + Vector(
                        (rng.uniform(-0.58, 0.58), rng.uniform(-0.89, 0.94), rng.uniform(-0.03, 0.13))
                    )
                    size = rng.uniform(0.077, 0.38)
                    boulder(
                        m, "rock" if j % 4 == 0 else "shale", stone, (size, 0.811 * size, size * 0.67), rng, sides=8
                    )
                    if j in (2, 5, 8):
                        axis = Vector((rng.uniform(-0.36, 0.32), rng.uniform(-0.24, 0.24), -1)).normalized()
                        scale = rng.uniform(0.89, 1.623)
                        blade(
                            m,
                            stone - axis * 0.73 * scale,
                            axis,
                            scale,
                            guard="verdigris",
                            steel="blade",
                            yaw=side * (j + 0.17),
                        )
    for j in range(11):
        x = 2.913 + j * 0.577
        r = rng.uniform(0.61, 1.47)
        boulder(m, "shale" if j % 3 == 0 else "coal", (x, 36.773, z + 1.763), (r, r, 3.314), rng, sides=13)
    for j in range(3):
        light(
            "Vault | reflected skylight",
            (5.514 + 0.731 * cos(j * 4), 29.647 + 2.362 * j, z + 2.417 + 0.441 * j),
            (1.614, 2.841, 1.716)[j],
            color=(0.214, 0.553, 0.871),
        )
    # Wind has blown the fine broken stone away from the middle of the path.
    for side in (-1, 1):
        for i in range(79):
            s = rng.uniform(0.023, 0.141)
            x = 5.17 + side * rng.uniform(1.573, 2.971)
            y = rng.uniform(25.46, 30.71)
            boulder(
                m,
                rng.choice(("shale", "jet", "rock")),
                (x, y, z - 0.004),
                (s * 1.763, s * 0.913, s * 0.56),
                rng,
                sides=7,
            )


def mouth(rng):
    m = Model("Sword tomb | threshold and sword beds")
    z = HEIGHT
    # The shelf starts at the *end* of the last continuous climb.
    # A flat platform extended onto the rising path hides its stone flags.
    front, back = 12.0, 36.2665
    m.box("ridge", (2.46, (front + back) * 0.5, z - 8.871), (25, back - front, 17.524))
    for j in range(12):
        y = 12.837 + j * 1.807
        for i in range(5):
            x = 2.73 + 1.827 * i
            colour = rng.choice(("shale", "shale", "rock", "coal"))
            # Chip only the outer edge. The central tread remains level
            # for both the exit walk and Chen's planted boot.
            m.slab(
                colour,
                [
                    (x + u * 0.911, y + v * 0.902, z)
                    for u, v in (
                        (-0.91, -1),
                        (0.984, -1),
                        (1, -0.94),
                        (1, 0.927),
                        (0.943, 1),
                        (-0.961, 1),
                        (-1, 0.906),
                        (-1, -0.884),
                    )
                ],
                z - 0.38,
                bevel=0.012,
            )
    m.box("coal", (6.311, 22.773, z - 0.241), (9.331, 21.84, 0.397))
    cleft(m, z)
    for s in (-1, 1):
        for j in range(14):
            x = 5.13 + s * (2.741 + rng.uniform(1.581, 3.816))
            y = 29.834 + rng.uniform(-1.344, 3.499)
            boulder(
                m,
                "coal" if j % 3 else "shale",
                (x, y, z + 3.431),
                (2.191, 2.331, rng.uniform(5.817, 13.918)),
                rng,
                sides=12,
                lean=0.137,
            )
        for j in range(9):
            a = pi * (0.019 + 0.474 * j / 8)
            x = 5.351 + s * 3.381 * cos(a)
            h = z + 1.341 + 4.763 * sin(a)
            boulder(m, "jet" if j % 4 else "rock", (x, 28.616, h), (1.161, 1.753, 1.463), rng, sides=11, lean=0.047)
        stone_lamp(m, 5.37 + s * 2.183, 27.319, z, 1.737)
        light("Cave | cold daylight", (5.31 + s * 1.719, 27.36, z + 2.126), 1.191, color=(0.371, 0.619, 1))
    rune_rock(m, 1.276, 27.071, z)
    for j in range(24):
        x = -10.416 + j * 1.641
        boulder(
            m,
            "ridge",
            (x, 39.771 if 0 < x < 11 else 32.771, z + 10.71 + rng.uniform(-1.2, 3.8)),
            (3.913, 4.931, 9.171),
            rng,
            sides=12,
        )
    for x, d, r, n in (
        (-6.47, 17.61, 3.157, 35),
        (-6.61, 24.17, 3.59, 43),
        (11.73, 16.31, 3.13, 39),
        (11.616, 23.663, 3.13, 44),
        (13.319, 27.517, 3.347, 29),
        (3.861, 12.477, 1.216, 7),
    ):
        forest(m, (x, d, z), rng, n, r)
    for x, d in ((-4.03, 13.281), (-4.746, 21.611), (10.711, 24.677), (-6.711, 28.311), (13.211, 17.41)):
        tree(m, (x, d, z - 0.231), rng.uniform(6.441, 11.671), rng, species="pine", full=True, fine=True)
    light("Sword tomb | open sky", (3.317, 20.971, z + 3.436), 3.681, color=(0.648, 0.816, 0.999), landmark=True)
    m.build()


def landscape(p, rng):
    petition_court(p, Random("Jiange.main"))
    mouth(Random("Jiange.tomb"))
    m = Model("Sword tomb | the connecting ridge")
    cliff_path(m, p, -46, 26, rng, apron=2.211, depth=23.661, key="ridge")
    track(m, p, -46, 25.2, rng=rng, columns=4, span=0.681, apron=0.741, bed="shale", keys=STONE)
    fringe(m, p, -15, 16, rng, left=0.526, right=1.281, density=8.13, scale=0.671)
    for j in range(22):
        d = -14.73 + j * 1.286
        for s in (-1, 1):
            # Keep the first three buttresses clear of the side windows.
            # The grove starts beyond the north corner of the gallery.
            if s < 0 and j < 3:
                y = -10.376 + 0.39 * j
                x = p.edge(y, s) + s * (1.617 + 0.437 * j)
            else:
                y = d
                x = p.edge(d, s) + s * 1.594
            h = p.elevation(y)
            r = rng.uniform(0.427, 0.896)
            boulder(m, "shale", (x, y, h - 0.181), (r, 1.013 * r, 0.833 * r), rng, sides=7)
            if j % 6 == 1:
                tree(m, (x, y, h - 0.34), rng.uniform(6.371, 11.313), rng, full=False)
            if (s < 0 and d < 6) or (s > 0 and d > 1):
                boulder(
                    m,
                    "ridge",
                    (x + s * 2.331, y, h + 1.103),
                    (2.216, 2.94, rng.uniform(4.63, 9.781)),
                    rng,
                    sides=12,
                    lean=0.131,
                )
            if j % 4 == 1:
                stone_lamp(m, p.edge(d, s) + s * 1.03, d, p.elevation(d) - 0.099, 0.91)
    for j in range(11):
        y = rng.uniform(-48, 51)
        x = (-1 if j % 2 else 1) * rng.uniform(21, 58)
        z = rng.uniform(-4.316, 32)
        mesa(m, (x, y, z), (9.38, 7.471, z + 43.147), rng)
        distant_grove(m, (x, y, z), 3.491, rng, 9)
    weather(m, "petals", ((-8.417, 6.311), (-37.71, -8.71), (HALL + 0.433, HALL + 6.47)), 211, 0.023, rng)
    m.build()
    watershed(
        rng, base=-41, radii=(76.0, 147.0, 209.0), heights=(73.0, 137.0, 179.0), terrain="spires", window=96.0
    )
