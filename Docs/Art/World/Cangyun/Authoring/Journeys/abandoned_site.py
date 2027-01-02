"""Two visits to the construction site. The cranes, beams, stacks of
pipe and lights use the same world positions on both visits."""

from math import cos, pi, sin
from random import Random

from canal_city import offices
from earthworks import tower_crane
from garden import blades
from geometry import Model, light, track
from overpass import car, cone
from terraces import dais
from tide_spider import still
from watchers import FLOOR


def reinforcement(m, x, d, z, rng):
    m.box("wornWall", (x, d, z + 0.77), (0.691, 0.673, 1.54))
    for side in (-1, 1):
        for flank in (-1, 1):
            a = x + side * 0.283
            b = d + flank * 0.283
            m.pole("iron", (a, b, z + 1.513), (a, b, z + rng.uniform(2.131, 2.71)), 0.021, sides=7)
    for h in (1.627, 1.894, 2.1):
        m.cable(
            "iron",
            [(x + i * 0.304, d + j * 0.304, z + h) for i, j in ((1, -1), (1, 1), (-1, 1), (-1, -1))],
            0.0117,
            sides=6,
            closed=True,
        )


def stack(m, x, y, z):
    for j in range(4):
        for i in range(5 - j):
            u = x + 0.381 * (i - 2 + 0.5 * j)
            h = z + 0.193 + j * 0.331
            m.put(
                "iron",
                (u, y, h),
                (0, 1, 0),
                [(0.191, -2.31), (0.191, 2.31), (0.167, 2.31), (0.167, -2.303)],
                sides=21,
            )
            m.pole("ink", (u, y - 1.91, h), (u, y + 1.91, h), 0.163, sides=19)
    for sign in (-1, 1):
        m.box("walnut", (x + sign * 1.01, y, z + 0.097), (0.131, 3.331, 0.193))


def skeleton(m, x, d, floors, rng):
    for i in range(floors):
        z = FLOOR + 3.613 * i
        m.box("cement", (x, d, z - 0.157), (14.131, 23.097, 0.313))
        for side in (-1, 1):
            for j in range(5):
                u = x + side * 5.571
                v = d + (j - 2) * 4.97
                if i == floors - 1:
                    reinforcement(m, u, v, z, rng)
                else:
                    m.box("concrete", (u, v, z + 1.831), (0.913, 0.817, 3.663))
                    m.box("cement", (x, v, z + 3.217), (12.71, 0.537, 0.413))
        m.box("wornWall", (x + 3.91, d, z + 1.417), (3.717, 5.317, 2.817))
    # Exterior bracing with working landings and kick plates.
    for s in (-1, 1):
        u = x + 7.37 * s
        for j in range(11):
            v = d + 2.237 * (j - 5)
            top = FLOOR + 3.613 * (floors - 1)
            m.pole("iron", (u, v, FLOOR), (u, v, top + 1.11), 0.037, sides=7)
            for i in range(floors - 1):
                z = FLOOR + i * 3.613
                if j < 10:
                    m.pole(
                        "iron",
                        (u, v, z + (3.37 if j % 2 else 0.17)),
                        (u, v + 2.237, z + (0.17 if j % 2 else 3.37)),
                        0.033,
                        sides=6,
                    )
                for h in (0.771, 3.317):
                    m.pole("iron", (u, v, z + h), (u, v + 0.37, z + h), 0.053, sides=6)
        for i in range(floors):
            h = FLOOR + 3.613 * i
            m.box("walnut", (u, d, h - 0.031), (1.037, 22.617, 0.067))
            m.box("emberwood", (u + s * 0.497, d, h + 0.071), (0.057, 22.637, 0.211))
            for h1 in (0.413, 1.03):
                m.pole("iron", (u, d - 11.21, h + h1), (u, d + 11.21, h + h1), 0.046, sides=8)


def hardstand(m, x, d, width, depth, key):
    """Cast bays on the working surface. Recess joints below the
    finished grade so the spear footwork and stacks both rest on it.
    """
    cols, rows = max(1, round(width / 2.5)), max(1, round(depth / 3.3))
    a, b = width / cols, depth / rows
    m.box("asphalt", (x, d, FLOOR - 0.207), (width, depth, 0.377))
    for i in range(cols):
        for j in range(rows):
            u, v = x - width / 2 + a * i, d - depth / 2 + b * j
            m.slab(
                key,
                [(u + k, v + h, FLOOR) for k, h in (
                    (0.006, 0.006), (a - 0.006, 0.006), (a - 0.006, b - 0.006), (0.006, b - 0.006)
                )],
                FLOOR - 0.071,
                bevel=0.011,
            )


def cuttings(m):
    """Offcuts of rebar and bundles of tie wire lie at the scaffold foot."""
    rng = Random("South service lane | steel offcuts")
    for j, d in enumerate((8.671, 13.731)):
        x = 13.513 - 0.71 * j
        for side in (-1, 1):
            m.box("walnut", (x, d + 0.671 * side, FLOOR + 0.037), (0.911, 0.093, 0.074))
        for row in range(3):
            for col in range(9 - row):
                u = x + 0.071 * (col - 4 + row * 0.5)
                z = FLOOR + 0.107 + row * 0.061
                m.pole(
                    "iron" if (col + row) % 3 else "emberwood",
                    (u, d - rng.uniform(0.971, 1.341), z),
                    (u, d + rng.uniform(1.13, 1.43), z),
                    0.033,
                    sides=9,
                )
        for side in (-1, 1):
            m.cable(
                "ink",
                [(x + u, d + side * 0.471, FLOOR + h)
                 for u, h in ((-0.361, 0.063), (0.361, 0.063), (0.273, 0.271), (-0.273, 0.271))],
                0.011,
                sides=6,
                closed=True,
            )
        for i in range(9):
            h = FLOOR + 0.011 + i * 0.021
            m.rim("iron", (x - 0.871, d, h), 0.337 + 0.003 * sin(i * 1.73), 0.011,
                  vertical=False, sides=31)


def scattered_stone(m, rng):
    # Crevices catch fine gravel; the larger pieces are angular chunks of
    # concrete instead of a regular field of round pebbles.
    for i in range(251):
        x = rng.uniform(11.53, 15.317)
        d = rng.uniform(7.83, 16.93)
        if min((x - u) ** 2 + (d - v) ** 2 for u, v in
               ((11.83, 9.31), (13.1, 8.671), (12.43, 13.73))) < 1.93:
            continue
        span = rng.uniform(0.023, 0.117) * (1.371 if i % 11 == 0 else 0.617)
        angle = rng.random() * pi
        corners = []
        for j in range(5):
            a = angle + 2 * pi * j / 5
            r = span * rng.uniform(0.813, 1.097)
            corners.append((x + r * cos(a), d + r * 0.713 * sin(a), FLOOR + span * rng.uniform(0.37, 0.83)))
        m.slab(("cement", "concrete", "asphalt", "basalt")[i % 4], corners, FLOOR - 0.011, bevel=span * 0.119)
        if i % 17 == 1:
            blades(m, (x, d, FLOOR), span * 2.71, rng, stems=13)


def yard():
    rng = Random("Abandoned site | north crane")
    m = Model("Worksite | south service lane")
    m.box("asphalt", (0, 10, -0.841), (337, 281, 1.67))
    m.box("wornFloor", (0, 13, FLOOR - 0.357), (103, 173, 0.571))
    tower_crane(m, 17.017, 27.413, FLOOR, 0.971, rng)
    tower_crane(m, -29.717, -7.313, FLOOR, -1.337, rng)
    for x, d, n in ((22.731, 4.471, 7), (28.171, 37.13, 5), (-22.171, 23.13, 6), (-17.131, -13.11, 4)):
        skeleton(m, x, d, n, rng)
    hardstand(m, 14.113, 17.13, 8.317, 28.713, "grit")
    stack(m, 13.171, 5.171, FLOOR)
    stack(m, 13.317, 19.713, FLOOR)
    car(m, (12.93, 25.931, FLOOR), pi + 0.173, "ink", lit=True)
    for j in range(3):
        cone(m, 11.73 + j * 0.747, 2.917, FLOOR)
    for x in (11.937, 15.171):
        for j in range(6):
            d = 6.93 + 3.617 * j
            if j in (1, 2):
                continue
            reinforcement(m, x, d, FLOOR, rng)
    cuttings(m)
    scattered_stone(m, Random("South service lane | gravel"))
    m.build()
    m = Model("Worksite | flats beyond the wall")
    for side in (-1, 1):
        for j in range(8):
            x = side * (41.0 + 6.0 * sin(j * 2.397))
            d = -57.31 + j * 21.131
            offices(m, x, d, 12.91, 16.537, 19.37 + rng.uniform(11.0, 51.0), rng)
        for j in range(4):
            offices(
                m,
                -27.0 + j * 17.73,
                117.0 if side > 0 else -89.0,
                14.37,
                18.71,
                17.0 + j * 6.313,
                rng,
                trim=False,
            )
    m.build()


def site_lamp(m, x, d, z, side, *, hot, power=12.71, landmark=True):
    m.box("ink", (x, d, z + 0.117), (0.631, 0.479, 0.223))
    m.pole("iron", (x, d, z + 0.131), (x, d, z + 4.271), 0.063, 0.041, sides=11)
    m.box("iron", (x, d, z + 4.071), (0.371, 1.271, 0.171))
    for j in (-1, 1):
        m.box("blackSteel", (x, d + 0.317 * j, z + 3.877), (0.417, 0.517, 0.293))
        m.box("lamp" if hot else "strikeCold", (x, d + 0.317 * j, z + 3.711), (0.317, 0.449, 0.059))
    light(
        "Floodlight",
        (x + side * 0.171, d, z + 3.531),
        power,
        color=(1.0, 0.653, 0.317) if hot else (0.481, 0.731, 1.0),
        landmark=landmark,
    )


def upper_floor(m, a, level):
    # The floor runs below the catwalk; the slope links the two levels.
    m.box("concrete", (-2.31, 1.21, 2.13), (11.517, 48.31, 4.197))
    hardstand(m, 6.6815, 9.13, 6.546, 41.617, "grit")
    for i in range(17):
        d = -21.31 + i * 2.97
        m.box("concrete", (3.813, d, 2.031), (0.371, 0.539, 3.217))
        m.pole("iron", (3.997, d, 3.437), (3.997, d, 4.831), 0.047, sides=9)
        m.box("brassThread", (3.997, d, 4.831), (0.117, 0.097, 0.093))
    for h in (3.713, 4.739):
        m.pole("iron", (3.997, -21.31, h), (3.997, 26.21, h), 0.057, sides=11)
    x, d = dais(m, a, 4.53, level, key="wet", fillet="iron")
    for s in (-1, 1):
        m.box("cement", (x + 0.851 * s, d, level + 0.011), (0.037, 13.717, 0.019))
        site_lamp(m, x, d + s * 5.113, level, 1, hot=s < 0)


def sightline(p, level, rng):
    m = Model("Worksite | scaffold stairs")
    track(
        m,
        p,
        -56,
        87,
        keys=("grit", "grit", "grit", "grit"),
        columns=5,
        span=1.137,
        bed="concrete",
        bevel=0.007,
        split=0.008,
        rng=rng,
    )
    a, b = p.islands.values()
    upper_floor(m, a, level)
    x, d = dais(m, b, FLOOR, FLOOR + 0.117, key="concrete", fillet="iron")
    reinforcement(m, x, d, FLOOR + 0.117, rng)
    for sign in (-1, 1):
        for h in (-47, -34, -22, 31, 39, 48, 56, 63, 71, 83):
            u = p.edge(h, sign) + sign * 1.177
            z = p.elevation(h)
            m.box("concrete", (u, h, z - 0.23), (1.231, 1.127, 0.591))
            if h % 3:
                cone(m, u, h, z + 0.067)
    site_lamp(m, 11.83, 9.31, FLOOR, -1, hot=False, power=34.7)
    site_lamp(m, 5.313, 16.717, FLOOR, 1, hot=True, power=97.3)
    for x, d, s in ((7.171, 16.217, 0.713), (9.711, 15.671, 0.621), (6.117, 4.713, 0.671)):
        still(m, (x, d, FLOOR), s, -0.137, detailed=True)
    m.build()
