"""A straight road out of the water to the battlement. The river
meanders along its east side. The inner and outer gates are open."""

from math import cos, pi, sin

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from craft import column, hall, lantern, roof, stone_lamp
from garden import tree
from geometry import Model, light, track
from inspections import examine
from kiln_vault import voussoir
from mountains import watershed, wooded_peak
from movement import clip
from replay_camera import dolly, moves
from shenjiang import AT, END, swordsman
from stonework import boulder
from windward import pine_group

PASS = 117.0
HEIGHT = 24.713
RIVER = 7.013


def hills(rng):
    # Leave the vanishing point of the road and the sunset clear.
    watershed(
        rng,
        centre=(0, 53),
        base=-16.31,
        heights=(91, 167, 271),
        radii=(197, 313, 479),
        columns=401,
        rows=41,
        window=0.237,
    )
    m = Model("Pass | amber crags")
    for x, y, w, h in (
        (-53, -19, 39, 41),
        (-43, 39, 33, 43),
        (-62, 81, 35, 67),
        (-57, 119, 43, 94),
        (-89, 169, 47, 111),
        (-37, 191, 39, 83),
        (53, -13, 41, 53),
        (87, 39, 35, 41),
        (111, 103, 53, 77),
        (127, 157, 59, 137),
        (93, 211, 37, 87),
        (7, 263, 53, 49),
    ):
        wooded_peak(m, (x, y, RIVER + h * 0.61), (w, w * 1.11, h * 1.3), h * 0.103, rng, 31, resolution=31)
    m.build()


def wall(m, p, side, rng):
    last = None
    # Continuous stone from a changing road to the level waterline.
    for y0, y in p.bands(-73, 191, 1.37):
        for d in (y0, y) if last is None else (y,):
            x = p.edge(d, side)
            z = p.elevation(d)
            right = max(1.3, (0.97 + 0.427 * sin(d * 0.137) + 0.21 * cos(d * 0.31)) * (z - RIVER) * 0.47)
            row = []
            for j, (off, h) in enumerate(
                (
                    (0.071, z - 0.117),
                    (0.337, z - 0.193),
                    (0.71, z - 0.371),
                    (0.91 + right * 0.117, z - 0.791),
                    (0.831 + right * 0.63, 0.31 * z + 0.69 * RIVER),
                    (1.41 + right, RIVER - 0.71),
                    (5.17 + right, RIVER - 3.17),
                )
            ):
                a = x + off * side + (rng.uniform(-0.13, 0.13) if j > 2 else 0.0)
                row.append(m.point((a, d, h)))
            if last:
                m.band("basalt", *((last, row) if side < 0 else (row, last)), smooth=True)
            last = row
    for j in range(76):
        y = rng.uniform(-69, 187)
        crown = j % 7 == 1 and (y < 5 or y > 24)
        setback = rng.uniform(3.713, 5.71) if crown else rng.uniform(1.47, 4.71)
        x = p.edge(y, side) + side * setback
        z = p.elevation(y)
        base = len(m.points)
        first = len(m.faces)
        if z > RIVER + 1.7:
            boulder(
                m,
                "shale" if j % 5 == 0 else "basalt",
                (x, y, (z + RIVER) * 0.5 - 1.31),
                (1.037, 2.831, 0.491 * (z - RIVER)),
                rng,
                lean=0.027,
            )
        if crown:
            if first == len(m.faces):
                boulder(m, "wet", (x, y, RIVER - 0.31), (1.171, 1.831, 1.137), rng, lean=0.031)
            stone = BVHTree.FromPolygons(
                m.points[base:], [[i - base for i in face] for face in m.faces[first:]]
            )
            seat = stone.ray_cast((x, y, z + 3.0), (0, 0, -1), 53.0)[0]
            if seat is None:
                raise ValueError("The pine must be rooted on its buttress")
            tree(m, (x, y, seat.z - 0.231), rng.uniform(5.131, 9.23), rng, full=False)


def current(p, rng):
    m = Model("Pass | long river")
    last = None
    for i in range(269):
        y = -111 + i * 1.37
        w = 63.137 + 17.31 * sin(y * 0.043) + 4.17 * cos(y * 0.117)
        bank = w + 2.71
        row = []
        for j in range(67):
            t = j / 66
            row.append(m.point((w * t, y, RIVER)))
        if last:
            m.band("pond", last, row, smooth=True)
        last = row
        if i % 3 == 1:
            h = 3.17 + 2.73 * cos(y * 0.071)
            boulder(m, "wet", (bank, y, RIVER + 0.119), (5.13, 5.31, h), rng, sides=8)
    # Continue the dark earthen bed behind the reed banks. The west
    # slope meets the base of the high road along its whole length.
    for s in (-1, 1):
        last = None
        for i in range(173):
            y = -103 + i * 2.13
            w = 63.137 + 17.31 * sin(y * 0.043) + 4.17 * cos(y * 0.117)
            start = 0 if s < 0 else w - 1.73
            row = []
            for k in range(24):
                x = start + s * (6.93 * k)
                z = RIVER - 2.31 + 0.73 * cos(0.371 * y)
                if s < 0:
                    z += min(1.0, max(0.0, (k - 1) / 3)) * max(3.0, p.elevation(y) - RIVER + 3.71)
                else:
                    z += min(1.0, k) * 2.831
                z += min(1.0, k * 0.13) * (6.31 + 2.71 * sin(0.713 * k) + 3.13 * cos(0.13 * y))
                row.append(m.point((x, y, z)))
            if last:
                m.band("basalt" if s < 0 else "moss", *((last, row) if s > 0 else (row, last)), smooth=True)
            last = row
        wall(m, p, s, rng)
    slope = BVHTree.FromPolygons(m.points, m.faces)
    for i in range(31):
        y = -74.0 + i * 9.13 + rng.uniform(-2.7, 2.7)
        w = 63.137 + 17.31 * sin(y * 0.043) + 4.17 * cos(y * 0.117)
        pine_group(m, (w + 10.31, y, RIVER + 1.13), rng.uniform(4.71, 9.13), rng, 4, ground=slope, sign=1)
    m.build()


def stair(p, rng):
    m = Model("Pass | straight stone road")
    for lo, hi in ((-71, -9), (29, 187)):
        track(
            m,
            p,
            lo,
            hi,
            span=1.137,
            columns=5,
            split=0.013,
            apron=0.57,
            bed="basalt",
            keys=("stoneWalk", "grey", "shingle", "stoneSteps"),
            rng=rng,
        )
    # A dressed slab supports both soles above the broken paving.
    track(
        m,
        p,
        -9,
        29,
        span=0.93,
        columns=9,
        split=0.013,
        apron=0.61,
        bed="basalt",
        keys=("stoneWalk", "grey", "shingle"),
        rng=rng,
    )
    (island,) = p.islands.values()
    x = (island.left + island.right) / 2
    y = (island.near + island.far) / 2
    m.panel(
        "grey",
        (x, y, AT.z - 0.0391),
        (island.right - island.left, island.far - island.near, 0.0782),
        spacing=0.141,
    )
    for s in (-1, 1):
        for j in range(19):
            d = 32.137 + j * 4.137
            if 106 < d < 126:
                continue
            x = p.edge(d, s) + 0.417 * s
            z = p.elevation(d)
            m.box("grey", (x, d, z + 0.371), (0.311, 0.317, 1.17))
            m.box("bronze", (x, d, z + 0.831), (0.323, 0.327, 0.137))
            m.cushion("stoneWalk", (x, d, z + 1.017), (0.227, 0.217, 0.27), loops=6)
            if j < 18:
                future = d + 4.137
                m.pole(
                    "basalt",
                    (x, d, z + 0.67),
                    (p.edge(future, s) + s * 0.417, future, p.elevation(future) + 0.67),
                    0.073,
                    sides=8,
                )
        for d in (-51, -31, -13, 2, 26.73, 53.11, 83.13, 94.117, 103.31, 143.117, 167.13):
            x = p.edge(d, s) + 0.97 * s
            z = p.elevation(d)
            m.box("basalt", (x, d, z - 0.513), (1.213, 1.117, 1.217))
            stone_lamp(m, x, d, z + 0.071, 1.13)
    m.build()


def bastion(rng):
    m = Model("Pass | gate and curtain wall")
    z = HEIGHT
    # A deep barrel vault, with a stone-lined opening on either side.
    for i in range(7):
        d = PASS - 4.41 + 1.26 * i
        for j in range(31):
            a = j * pi / 31
            b = (j + 1) * pi / 31
            voussoir(
                m,
                rng.choice(("grey", "stoneSteps", "basalt")),
                0,
                d,
                z + 4.31,
                a + 0.00061,
                b - 0.00061,
                5.117,
                6.137,
                1.263,
            )
    for s in (-1, 1):
        m.box("basalt", (s * 6.041, PASS, z - 3.0), (1.91, 8.82, 14.62))
        m.box("stoneSteps", (s * 6.07, PASS, z + 4.17), (1.991, 9.113, 0.331))
        for i in range(8):
            d = PASS - 3.937 + i * 1.119
            m.box("grey", (s * 5.083, d, z + 1.891), (0.11, 1.017, 4.17))
        for i in range(11):
            x = s * (9.43 + i * 5.13)
            d = PASS + 4.17 * sin(i * 0.73)
            h = 8.17 + i * 0.531 + 2.31 * sin(i * 0.73)
            m.box("basalt", (x, d, z + h * 0.5 - 9.73), (5.371, 9.31, h + 19.46))
            for j in range(9):
                m.box(
                    "stoneWalk" if j % 3 == 1 else "grey",
                    (x, d - 4.713, z + 1.713 + (h - 1.713) * j / 9),
                    (5.213, 0.171, 0.13),
                )
            m.box("stoneSteps", (x, d, z + h + 0.117), (5.43, 9.617, 0.371))
            for j in range(3):
                m.box("grey", (x + s * (j - 1) * 1.731, d - 4.43, z + h + 0.973), (1.091, 0.913, 1.37))
            if i in (1, 5, 9):
                hall(m, (x, d, z + h + 0.713), 9.37, 7.137, 4.13, timber="cedar", lit=False)
                roof(m, (x, d, z + h + 6.173), 8.17, 6.71, 2.971, frame="cedar", accent="bronze")
        for j in range(7):
            d = PASS - 4.117 + 1.371 * j
            column(m, s * 6.737, d, z + 5.53, 5.731, 0.267, timber="lacquer")
        lantern(m, (s * 4.917, PASS - 4.837, z + 7.73), 2.31, "redlamp", illuminated=True)
    m.box("basalt", (0, PASS, z + 10.617), (17.31, 8.87, 0.867))
    for s in (-1, 1):
        m.pole(
            "bronze",
            (s * 4.917, PASS - 4.837, z + 8.21),
            (s * 4.917, PASS - 4.837, z + 10.617),
            0.037,
            sides=8,
        )
        m.pole(
            "bronze",
            (s * 4.917, PASS - 4.837, z + 10.61),
            (s * 4.917, PASS - 4.117, z + 10.61),
            0.047,
            sides=8,
        )
    hall(m, (0, PASS, z + 11.17), 17.31, 8.71, 5.37, timber="lacquer", lit=True)
    hall(m, (0, PASS, z + 17.531), 11.37, 6.171, 3.371, timber="cedar", lit=False)
    m.build()


def overlook(eye, landmark, lens):
    """Frame the remote ridge through a local sight on the parapet.
    The reader's camera stays on the same stretch of road."""
    axis = (Vector(landmark) - Vector(eye)).normalized()
    return eye, tuple(Vector(eye) + 5.137 * axis), lens


def sunset():
    light("Pass | reflected light", (3.417, 11.71, 14.91), 1.91, color=(1.0, 0.741, 0.53), landmark=True)
    light("Pass | cold fill", (5.93, 13.17, 14.97), 1.27, color=(0.39, 0.51, 0.73), landmark=True)
    wide = ((3.317, 9.731, 13.671), (4.37, 13.41, 13.371), 33.17)
    hilt = ((3.917, 11.997, 13.417), (4.317, 12.917, 13.337), 27.713)
    level = ((4.437, 10.937, 13.41), (4.413, 13.017, 13.46), 26.131)
    face = ((3.73, 12.13, 13.731), (4.311, 13.313, 13.681), 19.73)
    gate = overlook((4.917, 9.31, 15.413), (0.47, 117.317, 33.117), 29.71)
    river = overlook((8.13, 13.917, 17.513), (21.37, 38.71, 9.431), 43.137)
    horizon = overlook((2.931, 20.31, 16.31), (6.571, 71.13, 23.17), 51.71)
    for note, key in (
        ("sword", wide),
        ("draw", hilt),
        ("level", level),
        ("hair", face),
        ("pass", gate),
        ("river", river),
        ("horizon", horizon),
    ):
        examine(note, *key)
    dolly(
        "sword",
        moves(
            (0, *wide),
            (1.131, *hilt),
            (2.217, (4.417, 11.671, 13.19), (4.317, 12.917, 13.287), 31.71),
            (2.873, (4.713, 11.73, 13.293), (4.373, 12.983, 13.273), 33.13),
            (3.931, (5.217, 11.313, 13.511), (4.481, 13.011, 13.397), 33.13),
            (5.73, *level),
            (7.071, *face),
            (8.137, (3.171, 12.313, 13.717), (4.287, 13.31, 13.731), 19.93),
            (9.73, (2.73, 11.47, 14.717), (4.17, 13.71, 13.97), 43.117),
            (11.231, *gate),
            (12.831, *overlook((7.517, 10.431, 16.437), (19.0, 64.0, 19.71), 41.173)),
            (14.713, *river),
            (16.17, *overlook((7.31, 12.31, 15.71), (11.31, 31.171, 17.97), 43.173)),
            (17.737, *overlook((4.171, 11.713, 15.417), (14.731, 57.31, 24.31), 39.317)),
            (20.0, (3.71, 7.371, 13.717), (4.731, 18.21, 14.73), 43.73),
            turn=True,
        ),
    )


def river_pass(p, rng):
    clip(END, (4.317, 13.41, 13.37), 6.271, still=7.13)
    hills(rng)
    current(p, rng)
    stair(p, rng)
    bastion(rng)
    swordsman()
    sunset()
