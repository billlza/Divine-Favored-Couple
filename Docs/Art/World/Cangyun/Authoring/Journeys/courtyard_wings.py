"""The old family courtyard survives between new residential blocks.
The arcade and vacant side rooms are open to the walking camera.
"""

from math import pi
from random import Random

from craft import column, moon_gate, roof, screen
from earth import block
from garden import blades, tree
from geometry import Model, track
from last_look import FLOOR
from urban_distance import distant

JAMB = (-7.81, 12.13, FLOOR)


def streets():
    rng = Random("Neighbourhood near the old home")
    m = Model("Wang estate | skyline")
    m.box("asphalt", (0, 0, 0.921), (277, 293, 1.917))
    for s in (-1, 1):
        for row in range(2):
            for k in range(9):
                x = s * (39.71 + 27.91 * row) + rng.uniform(-1, 1)
                y = -95.11 + 23.941 * k
                h = rng.randint(4, 9) if row == 0 else rng.randint(11, 23)
                make = distant if row or abs(y) > 61 else block
                make(
                    m,
                    x,
                    y,
                    1.817,
                    rng.uniform(13.17, 19.971),
                    rng.uniform(16.39, 21.113),
                    h,
                    rng,
                )
        for k in range(3):
            block(
                m,
                (k - 1) * 22.37,
                83.71 * s,
                1.87,
                19.73,
                17.41,
                rng.randint(5, 11),
                rng,
                frontage_distance=51,
            )
        for k in range(13):
            x = -30 + 5 * k
            y = s * 58.17
            m.box("pale", (x, y, 1.887), (2.571, 0.157, 0.013))
            if abs(x) > 8:
                m.box("putty", (x, y - s * 11.7, 2.073), (5.003, 9.71, 0.547))
                if k % 2:
                    tree(m, (x, y - 10.71 * s, 2.31), rng.uniform(5, 9), rng, species="maple", full=False)
    m.build()


def opening(m, x, y):
    """Deep pivot doors fold inward. A bare beam and empty sockets
    remain above the entrance where a plaque used to sit."""
    z = FLOOR
    for s in (-1, 1):
        column(m, x + s * 3.737, y, z, 4.971, 0.297, timber="ebony")
        m.box("lacquer", (x + s * 3.467, y + 1.391, z + 1.967), (0.167, 3.337, 4.07))
        for k in range(9):
            m.box("cedar", (x + s * 3.377, y - 0.191 + k * 0.387, z + 2.031), (0.027, 0.379, 3.971))
        for k in range(3):
            a = z + 0.717 + k * 1.437
            m.box("ebony", (x + s * 3.337, y + 1.391, a), (0.101, 3.363, 0.191))
            for i in range(6):
                m.pole(
                    "bronze",
                    (x + s * 3.331, y + 0.003 + i * 0.571, a),
                    (x + s * 3.23, y + 0.003 + i * 0.571, a),
                    0.029,
                    sides=9,
                )
        m.box("putty", (x + s * 11.37, y, z + 2.231), (15.41, 0.613, 4.471))
        m.box("brick", (x + s * 11.37, y, z + 0.317), (15.417, 0.813, 1.117))
        for k in range(4):
            screen(m, x + s * (5.77 + 3.37 * k), y - 0.343, z + 1.11, 2.817, 0.171, 2.51, key="cedar")
        roof(m, (x + s * 11.77, y, z + 4.481), 15.113, 1.717, 0.393, pitch=0.29)
    m.box("cedar", (x, y, z + 4.517), (9.73, 0.93, 0.731))
    m.box("ebony", (x, y - 0.47, z + 4.541), (5.771, 0.057, 0.641))
    for s in (-1, 1):
        m.pole("iron", (x + 1.711 * s, y - 0.417, z + 4.537), (x + 1.711 * s, y - 0.691, z + 4.537), 0.039)
    roof(m, (x, y, z + 4.961), 11.713, 5.37, 1.737)


def bay(m, x, y, s, rng):
    """Mottled plaster, bronze hinges, joists and dust-free furniture prints."""
    z = FLOOR
    m.box("putty", (x + s * 7.117, y, z + 2.173), (0.417, 10.077, 4.347))
    m.box("ebony", (x + s * 3.53, y, z + 4.231), (7.417, 10.091, 0.177))
    m.box("putty", (x + s * 3.53, y - 4.97, z + 2.13), (7.417, 0.217, 4.264))
    m.box("brick", (x + s * 6.871, y, z + 0.411), (0.113, 10, 0.823))
    m.box("brick", (x + s * 2.731, y, z + 0.123), (8.731, 10.06, 0.237))
    m.panel("wornFloor", (x + s * 3.421, y, z + 0.254), (7.083, 9.91, 0.073), spacing=0.537)
    for k in range(6):
        b = y - 4.91 + k * 1.973
        m.box("ebony", (x + 2.93 * s, b, z + 4.07), (9.417, 0.171, 0.27))
        if k < 5:
            for h in (3.047, 3.891):
                m.box("ebony", (x, b + 0.977, z + h), (0.217, 2.031, 0.143))
            m.box("cedar", (x, b + 0.971, z + 3.481), (0.123, 1.591, 0.107))
            for d in (-1, 1):
                m.pole(
                    "ebony",
                    (x, b + 0.21, z + (3.13 if d < 0 else 3.81)),
                    (x, b + 1.73, z + (3.81 if d < 0 else 3.13)),
                    0.037,
                    sides=6,
                )
            if k != 2:
                screen(m, x, b + 0.99, z + 0.91, 1.917, 0.131, 2.13, pi / 2)
                m.box("cedar", (x, b + 0.99, z + 0.573), (0.217, 1.981, 0.743))
                m.box("ebony", (x, b + 0.99, z + 0.931), (0.23, 2.017, 0.113))
    for d in (-1, 1):
        m.box("ebony", (x, y + d * 1.051, z + 1.817), (0.231, 0.233, 3.177))
        for a in (0.71, 2.53):
            m.pole(
                "bronze",
                (x - 0.137 * s, y + d * 1.051, z + a),
                (x - 0.137 * s, y + d * 1.051, z + a + 0.217),
                0.041,
            )
        m.box("cedar", (x + 1.221 * s, y + d * 1.073, z + 1.661), (2.43, 0.11, 2.741))
        for i in range(4):
            m.box("ebony", (x + 1.211 * s, y + d * 1.073, z + 0.411 + i * 0.837), (2.431, 0.147, 0.117))
        column(m, x - 1.713 * s, y + 2.47 * d, z, 4.017, 0.147, timber="cedar")
    h = rng.uniform(1.13, 2.87)
    for d in (-1, 1):
        for u in (-1, 1):
            m.box("sand", (x + (5.971 + 0.411 * d) * s, y + u * h, z + 0.291), (0.171, 0.16, 0.003))


def growth(m):
    """Pencil cuts at uneven heights on the corner of the door frame."""
    x, y, z = JAMB
    m.box("cedar", (x + 0.117, y, z + 1.33), (0.013, 0.193, 1.417))
    for i, h in enumerate((0.887, 0.947, 1.037, 1.11, 1.143, 1.23, 1.347, 1.417, 1.473)):
        w = 0.047 + (i % 3) * 0.017
        m.pole(
            "limestone",
            (x + 0.123, y - w, z + h),
            (x + 0.123, y + 0.043, z + h + 0.007),
            0.00371,
            0.00137,
            sides=7,
        )
        m.pole(
            "ink",
            (x + 0.124, y - w, z + h - 0.003),
            (x + 0.124, y + 0.03, z + h + 0.004),
            0.0027,
            0.00137,
            sides=6,
        )
        for n in range(1 + (i % 3)):
            m.pole(
                "ink",
                (x + 0.124, y + 0.047 + n * 0.013, z + h - 0.004),
                (x + 0.124, y + 0.05 + n * 0.013, z + h + 0.017),
                0.0021,
                0.0017,
                sides=6,
            )


def arcade(p, rng):
    streets()
    m = Model("Wang estate | paving, two gates and corners")
    track(m, p, p.d[0], -38, apron=4.411, columns=6, bed="brick", rng=rng)
    track(m, p, 43, p.d[-1], apron=4.411, columns=6, bed="brick", rng=rng)
    m.panel("stoneWalk", (0, 2.5, FLOOR - 0.743), (36.311, 81, 1.486), spacing=0.441)
    for i in range(9):
        # A paired line of drain covers either side of the central walk.
        for s in (-1, 1):
            for k in range(10):
                y = -37.517 + 9 * i + 0.9 * k
                x = 5.647 * s
                m.box("wet", (x, y, FLOOR - 0.013), (0.313, 0.891, 0.031))
                for b in range(6):
                    m.box("ebony", (x, y - 0.371 + 0.147 * b, FLOOR + 0.003), (0.223, 0.041, 0.003))
    opening(m, 2.573, -38)
    opening(m, -2.317, 43)
    moon_gate(m, (-0.77, -9, FLOOR), 3.947, width=37.317, frame="ebony")
    moon_gate(m, (-0.017, 37, FLOOR), 3.877, width=37.317, frame="ebony")
    m.build()
    for side in (-1, 1):
        m = Model(f"Wang estate | unoccupied rooms {side:+}")
        m.box("putty", (side * 17.417, 2.5, FLOOR + 1.813), (0.71, 81, 4.117))
        for j in range(4):
            y = 1.08 + 10 * j
            bay(m, side * 7.81, y, side, rng)
        for y in (6.08, 26.08):
            roof(m, (side * 10.911, y, FLOOR + 4.337), 12.13, 20.11, 2.119, frame="cedar")
        if side == -1:
            growth(m)
        m.build()
        m = Model(f"Wang estate | last leaves {side:+}")
        for i in range(4):
            x = side * (9.13 + 4.917 * (i % 2))
            y = -30.71 + 13.417 * (i // 2)
            m.box("brick", (x, y, FLOOR + 0.171), (4.11, 9.71, 0.341))
            m.box("earth", (x, y, FLOOR + 0.313), (3.71, 9.317, 0.117))
            tree(m, (x, y, FLOOR + 0.27), rng.uniform(6.71, 10.731), rng, species="maple", full=i == 2)
            for _ in range(47):
                blades(
                    m,
                    (x + rng.uniform(-1.71, 1.71), y + rng.uniform(-4, 4), FLOOR + 0.337),
                    rng.uniform(0.077, 0.377),
                    rng,
                    stems=7,
                )
        for i in range(13):
            # Fall is concentrated in corners instead of covering the empty square.
            x = side * (4.417 + 2.31 * rng.random())
            y = rng.uniform(-36, 37)
            for _ in range(17):
                a = x + rng.uniform(-0.411, 0.417)
                b = y + rng.uniform(-0.53, 0.731)
                m.cushion(
                    rng.choice(("autumn", "wheat", "mapleSprig")),
                    (a, b, FLOOR + 0.009),
                    (0.041, 0.017, 0.007),
                    loops=3,
                    sides=5,
                    yaw=rng.uniform(-pi, pi),
                )
        m.build()
