"""One falling flower at Guixu, the pause in the Upper Realm, and the
winter game on the summit. The three positions are separate compositions.
"""

from math import sin, cos, pi, tau
import bpy
from geometry import Model, track, weather, light
from craft import column, roof, stone_lamp, lantern
from company import attendant
from garden import tree, blades
from mountains import watershed, mesa, ridge_pines
from movement import bind, clip, joint
from stonework import boulder, ring_seal, cliff_path
from orders import rails


PITCH = 0.0364
ZERO = (0, 0, 0)
BOARD = 0.838


def stone(m, point, white):
    x, y, z = point
    m.cushion("pearl" if white else "ink", (x, y, z + 0.0083), (0.0167, 0.0167, 0.0087), loops=5, sides=12)


def table(y, z, rng, *, full=False, stone_base=False):
    m = Model("The long game | carved feet and a square board")
    key = "pale" if stone_base else "elm"
    trim = "bronze" if not stone_base else "quartz"
    for s in (-1, 1):
        m.lathe(
            key,
            (s * 0.846, y, z),
            [
                (0.146, -0.011),
                (0.141, 0.071),
                (0.091, 0.187),
                (0.087, 0.283),
                (0.146, 0.349),
                (0.158, 0.365),
                (0.153, 0.411),
            ],
            sides=19,
        )
        m.hoop(trim, (s * 0.846, y, z + 0.327), 0.128, 0.011, sides=23)
        m.cushion("stone" if stone_base else "fibre", (s * 0.846, y, z + 0.418), (0.15, 0.15, 0.017), sides=21)
    m.lathe(
        key,
        (0, y, z),
        [
            (0.312, 0),
            (0.319, 0.071),
            (0.196, 0.136),
            (0.119, 0.281),
            (0.117, 0.44),
            (0.161, 0.578),
            (0.391, 0.646),
            (0.407, 0.721),
        ],
        sides=19,
    )
    for i in range(18):
        a = tau * i / 18
        m.cushion(
            trim, (0.219 * cos(a), y + 0.219 * sin(a), z + 0.117), (0.071, 0.029, 0.045), sides=9, loops=4, yaw=a
        )
    m.panel(key, (0, y, z + 0.701), (0.816, 1.196, 0.127), spacing=0.04)
    for s in (-1, 1):
        m.box(trim, (s * 0.408, y, z + 0.732), (0.011, 1.207, 0.027))
        m.box(trim, (0, y + s * 0.598, z + 0.732), (0.817, 0.011, 0.027))
    m.panel("pale" if stone_base else "carton", (0, y, z + BOARD - 0.037), (0.734, 0.737, 0.074), spacing=0.021)
    for i in range(-9, 10):
        m.box("ink", (0, y + i * PITCH, z + BOARD + 0.0004), (0.658, 0.0014, 0.001))
        m.box("ink", (i * PITCH, y, z + BOARD + 0.0005), (0.0014, 0.658, 0.001))
    for i in (-6, 0, 6):
        for j in (-6, 0, 6):
            m.pole(
                "ink",
                (i * PITCH, y + j * PITCH, z + BOARD),
                (i * PITCH, y + j * PITCH, z + BOARD + 0.0014),
                0.00361,
                sides=10,
            )
    for i in range(-9, 10):
        for j in range(-9, 10):
            if not full and (
                (i <= -8 and 2 <= j <= 6) or rng.random() < (0.813 if max(abs(i), abs(j)) > 7 else 0.573)
            ):
                continue
            coord = (
                i * PITCH + rng.uniform(-0.001, 0.001),
                y + j * PITCH + rng.uniform(-0.001, 0.001),
                z + BOARD + 0.0011,
            )
            stone(m, coord, (i + j * 2 + rng.choice((0, 0, 1))) % 2 == 1)
    for s in (-1, 1):
        x = 0.141 * s
        v = y + s * 0.472
        m.lathe(
            "ebony",
            (x, v, z + 0.764),
            [
                (0.046, 0),
                (0.08, 0.029),
                (0.088, 0.071),
                (0.069, 0.117),
                (0.061, 0.111),
                (0.071, 0.073),
                (0.027, 0.019),
            ],
            sides=24,
        )
        m.hoop(trim, (x, v, z + 0.876), 0.066, 0.0037, sides=23)
        for i in range(12 if not full else 2):
            a = i * 2.401
            r = i**0.5 * 0.014
            stone(m, (x + sin(a) * r, v + cos(a) * r, z + 0.864 - 0.00163 * i), s > 0)
        m.cushion("elm", (-x, v, z + 0.783), (0.079, 0.079, 0.019), loops=6, sides=21)
    m.build()


def crossing(y, z, rng):
    """The petal reaches the board before the swordsman's right hand.
    The stone follows the same elbow until release, then stays on the petal.
    """
    clip(5.0, (-0.26, y, z + 1.017), 1.913, still=4.46)
    position = (-9 * PITCH, y + 4 * PITCH, z + BOARD + 0.0016)
    x, v, h = position
    m = Model("A single peach petal")
    for s in (-1, 1):
        m.cushion(
            "lotus",
            (x + 0.018, v + s * 0.0061, h + 0.0018),
            (0.033, 0.011, 0.0018),
            yaw=s * 0.191,
            loops=5,
            sides=13,
        )
    m.cable(
        "warmred",
        [(x - 0.01, v, h + 0.003), (x + 0.021, v, h + 0.004), (x + 0.049, v, h + 0.003)],
        0.00083,
        sides=4,
    )
    petal = joint(
        "Blossom | settling",
        position,
        [
            (0, (0.281, -0.146, 0.712), (1.66, 0.46, -0.93)),
            (0.481, (0.195, -0.094, 0.587), (0.082, -0.28, -0.451)),
            (0.79, (0.213, -0.069, 0.419), (-0.81, 0.17, 0.57)),
            (1.19, (0.087, -0.061, 0.241), (0.319, 1.23, 0.961)),
            (1.73, (0.029, -0.002, 0.034), (-0.219, 0.23, -0.41)),
            (1.96, ZERO, ZERO),
        ],
    )
    bind(m.build(), petal)
    pivot = (-0.856 + 0.123, y + 0.231, z + 1.253 - 0.416)
    release = [
        (0, ZERO, (0, -0.43, 0.194)),
        (1.41, ZERO, (0, -0.427, 0.194)),
        (2.29, ZERO, (0, -0.489, 0.156)),
        (2.976, ZERO, (0, -0.08, 0.015)),
        (3.256, ZERO, ZERO),
        (3.441, ZERO, ZERO),
    ]
    piece = Model("Guixu | black stone")
    stone(piece, (x, v, h + 0.004), False)
    bind(piece.build(), joint("Black stone | release", pivot, release))
    # Resting fingertips are fitted to the upper face of the stone.
    # Apply a constant wrist roll in local space, shared through release.
    lifting = [*release, (3.806, ZERO, (0, -0.173, 0.019)), (4.73, ZERO, (0, -0.347, 0.431))]
    wrist = joint(
        "Black stone | right elbow", pivot, [(t, offset, (a, b - 0.0612, c)) for t, offset, (a, b, c) in lifting]
    )
    thinker = joint(
        "White robes | noticing the petal",
        (-0.856, y, z + 1.063),
        [
            (0, ZERO, (0, 0.087, 0)),
            (1.087, ZERO, (0, 0.216, 0.05)),
            (2.143, ZERO, (0, 0.281, 0.087)),
            (3.64, ZERO, (0, 0.279, 0.153)),
            (5, ZERO, (0, 0.13, -0.057)),
        ],
    )
    attendant(
        "White robes | Guixu",
        (-0.856, y, z),
        pi * 0.5,
        rng,
        role="porter",
        height=1.69,
        coat="pearl",
        trim="brocade",
        belt="teal",
        writing=True,
        seated=True,
        together=False,
        wrists={1: wrist},
        neck=thinker,
        gesture="play",
    )
    guest = joint(
        "Fox collar | pause",
        (0.871, y, z + 1.067),
        [
            (0, ZERO, (0, -0.156, 0)),
            (0.941, ZERO, (-0.063, -0.094, 0.117)),
            (1.771, ZERO, (0, -0.267, 0.041)),
            (3.31, ZERO, (0.171, -0.114, -0.079)),
            (4.953, ZERO, (0.166, -0.097, -0.084)),
        ],
    )
    attendant(
        "Fox collar | visitor",
        (0.871, y, z),
        -pi * 0.5,
        rng,
        role="dyer",
        height=1.684,
        coat="mulberry",
        trim="linen",
        belt="gold",
        seated=True,
        together=True,
        neck=guest,
    )
    fur = Model("Pearl-grey stole | layered locks")
    for i in range(51):
        a = -1.936 + 3.872 * i / 50
        px = 0.871 + 0.127 * cos(a)
        py = y + 0.198 * sin(a)
        pz = z + 0.942 - 0.163 * max(0.0, abs(a) - 1.076)
        fur.cushion("linen", (px, py, pz), (0.074, 0.044, 0.089), sides=9, loops=5, yaw=a)
        for j in range(7):
            d = rng.uniform(-0.051, 0.049)
            f = rng.uniform(0.036, 0.076)
            fur.pole(
                "pearl" if j % 3 else "brocade",
                (px + d, py, pz + 0.027),
                (px + 0.091 * cos(a) + d, py + 0.081 * sin(a), pz - f),
                0.0087,
                0.0009,
                5,
            )
    fur.build()


def pavilion(m, y, z, rng, *, cloud=False):
    base = "white" if cloud else "cedar"
    frame = "ebony" if cloud else "lacquer"
    for k in range(10):
        for j in range(5):
            m.panel(base, ((j - 2) * 1.934, y - 6.38 + 1.414 * k, z - 0.108), (1.927, 1.41, 0.211), spacing=0.283)
    for s in (-1, 1):
        for i in range(4):
            d = y - 5.96 + 3.91 * i
            column(m, s * 4.21, d, z, 5.674, 0.169, frame, "gold")
            lantern(
                m, (s * 3.918, d, z + 3.117), 1.117, "lamp", frame="gold", illuminated=i % 2 == 1, fringe="teal"
            )
            if i < 3:
                for h in (0.236, 0.816):
                    m.box("bronze" if h < 0.6 else frame, (s * 4.237, d + 1.948, z + h), (0.091, 3.912, 0.11))
                for j in range(11):
                    m.box(frame, (s * 4.237, d + 0.467 + j * 0.289, z + 0.533), (0.041, 0.046, 0.61))
            m.box(frame, (0, d, z + 5.439), (10.182, 0.418, 0.221))
        m.box(frame, (s * 4.21, y, z + 5.291), (0.316, 14.07, 0.34))
        m.box("gold", (s * 4.21, y, z + 5.127), (0.331, 14.23, 0.041))
        for j in range(3):
            x = s * (1.32 + j * 1.43)
            m.box(frame, (x, y + 6.046, z + 0.426), (0.081, 0.081, 1.036))
            m.cushion("jade", (x, y + 6.046, z + 0.954), (0.11, 0.106, 0.14))
    for h in (0.129, 0.697):
        m.box(frame, (0, y + 6.046, z + h), (9.17, 0.11, 0.147))
    for i in range(31):
        m.box("bronze", ((i - 15) * 0.271, y + 6.046, z + 0.407), (0.026, 0.072, 0.591))
    roof(m, (0, y, z + 5.871), 12.59, 16.3, 2.874, colour="celadon" if cloud else "tile", accent="gold")
    ring_seal(m, (0, y, z + 5.613), 2.46, count=16, key="bronze")
    light(
        "Table | sky scattered under the eaves",
        (0.19, y - 0.636, z + 2.296),
        1.678,
        color=(0.816, 0.914, 1.031) if cloud else (1.13, 0.879, 0.723),
    )


def orchard(m, p, rng, begin, end, *, frozen=False):
    # Layer the orchard: silhouette, branching specimen, very near leaves,
    # windfall and emerging leaves, each with its own scale.
    for s in (-1, 1):
        for i in range(16):
            y = begin + (end - begin) * (i + 0.219 + rng.uniform(-0.12, 0.19)) / 16
            x = p.edge(y, s) + s * rng.uniform(2.045, 5.772)
            z = p.elevation(y)
            if y > 15 and not frozen:
                x += s * 3.946
            tree(
                m,
                (x, y, z - 0.571),
                rng.uniform(4.731, 8.59),
                rng,
                species="peach",
                full=i % 3 == 0,
                fine=i in (3, 9, 14),
            )
            if frozen:
                boulder(m, "snowStone", (x, y, z - 0.421), (1.381, 1.216, 0.73), rng)
            else:
                for k in range(7):
                    blades(m, (x + rng.uniform(-0.711, 0.611), y + 0.177 * k, z - 0.193), 0.426, rng, stems=7)
        for i in range(12):
            y = rng.uniform(begin, end)
            x = s * rng.uniform(10.31, 15.139)
            tree(
                m,
                (x, y, p.elevation(y) - 0.723),
                rng.uniform(5.871, 11.13),
                rng,
                species="snow" if frozen and i % 3 else "peach",
                full=False,
            )
    for j in range(539):
        y = rng.uniform(begin, end)
        x = p.centre(y) + rng.choice((-1.0, 1.0)) * rng.uniform(0.46, 4.19)
        m.cushion(
            rng.choice(("lotus", "blush", "blush")),
            (x, y, p.elevation(y) + 0.014),
            (0.036, 0.017, 0.0051),
            loops=3,
            sides=5,
            yaw=rng.random() * pi,
        )
    for i in range(13):
        x = (i - 6) * 2.47
        tree(
            m,
            (x, end + rng.uniform(2, 7), p.elevation(end) - 0.813),
            rng.uniform(5.41, 9.161),
            rng,
            species="peach",
            full=False,
            fine=False,
        )


def peach_isle(p, rng):
    watershed(rng, radii=(83, 171, 241), heights=(19, 68, 136), base=-12, rows=25)
    m = Model("Guixu | landing between two shoals")
    m.box("pond", (0, 7, -0.333), (364, 328, 0.519))
    track(
        m,
        p,
        -41,
        -16,
        keys=("cedar", "elm", "cedar"),
        columns=1,
        span=0.271,
        base=0.153,
        apron=0.149,
        split=0.009,
        bevel=0.009,
        bed="ebony",
        rng=rng,
    )
    track(m, p, -16, 16.21, keys=("old", "quartz", "pale"), columns=4, span=0.79, apron=0.526, bed="jet", rng=rng)
    rails(m, p, -40, -17, 1, 0.13, "elm")
    rails(m, p, -40, -17, -1, 0.13, "elm")
    for s in (-1, 1):
        for i in range(10):
            y = -40 + i * 2.467
            x = p.edge(y, s)
            m.pole("bark", (x, y, -0.387), (x, y, p.elevation(y) - 0.061), 0.113, 0.091, 10)
        prev = None
        for j in range(81):
            y = -18.0 + 0.782 * j
            z = p.elevation(y)
            edge = p.edge(y, s)
            row = []
            for i in range(31):
                f = i / 30
                u = edge + s * (f * (19.86 + 1.676 * sin(y * 0.607)) - 0.246)
                h = z - 0.182 + 0.329 * sin(f * 6.14) + 0.233 * cos(2.24 * y + u * 0.517) - 6.83 * f**5
                h -= 3.419 * max(0.0, 1.0 - (y + 18) / 6.0) ** 2 + 4.73 * max(0.0, (y - 35) / 8.0) ** 2
                h = min(h, z - 0.317) if abs(u) < abs(edge) + 0.826 or y >= 16 and abs(u) < 5.5 else h
                row.append(m.point((u, y, h)))
            if prev:
                m.band("fern", prev, row, smooth=True)
            prev = row
        for k in range(27):
            y = -17.881 + 2.117 * k
            x = s * (18.449 + 2.043 * sin(y * 0.607))
            boulder(m, "moss", (x, y, -0.241), (2.896, 1.915, rng.uniform(1.207, 3.413)), rng)
        for i in range(6):
            y = -15.31 + i * 5.68
            stone_lamp(m, p.edge(y, s) + s * 0.757, y, p.elevation(y) - 0.194, 0.741)
    m.build()
    m = Model("Guixu | island orchard")
    orchard(m, p, rng, -13.47, 31)
    weather(m, "petals", ((-8, 8), (-22, 32), (0.361, 14.336)), 632, 0.079, rng)
    m.build()
    m = Model("Guixu | low eaves")
    y, z = 26.103, 4.319
    pavilion(m, 23.221, z, rng)
    m.build()
    table(y, z, rng)
    crossing(y, z, rng)


def cloud_kiosk(p, rng):
    watershed(rng, base=-57, radii=(68, 131, 248), heights=(66, 118, 229), surface="alpine", rows=26)
    m = Model("Upper realm | high stone bridge and plinths above cloud")
    z = 7.84
    track(
        m, p, -35, 9.074, keys=("white", "pale", "quartz"), columns=4, apron=0.691, span=0.627, bed="jet", rng=rng
    )
    cliff_path(m, p, -35, -20, rng, apron=2.127, depth=36)
    for s in (-1, 1):
        rails(m, p, -34, 8.71, s, 0.47, "white")
        for n in range(7):
            y = -26.471 + n * 5.887
            x = p.edge(y, s) + s * 0.517
            m.pole("shale", (x, y, -51), (x, y, p.elevation(y) - 0.183), 1.267, 0.631, 10)
            if n % 2 == 0:
                stone_lamp(m, x + s * 0.418, y, p.elevation(y) - 0.283, 1.13, lit=False)
        for j in range(14):
            x = s * rng.uniform(17, 51)
            y = rng.uniform(-39, 51)
            h = rng.uniform(5, 31)
            mesa(m, (x, y, h), (rng.uniform(3, 7), rng.uniform(4, 9), 57), rng, key="alpine")
            if j % 3 == 1:
                ridge_pines(m, (x, y, h), 3.3, rng, 2)
    m.lathe(
        "shale",
        (0, 16.09, z),
        [
            (6.741, -51),
            (6.273, -16.61),
            (3.917, -7.51),
            (4.097, -3.51),
            (5.198, -2.137),
            (5.364, -0.411),
            (5.377, -0.11),
        ],
        oval=1.347,
        irregular=0.04,
        sides=28,
    )
    for h, r in ((-1.53, 5.379), (-0.62, 5.559)):
        m.hoop("bronze", (0, 16.09, z + h), r, 0.076, sides=41, oval=1.364)
    pavilion(m, 16.085, z, rng, cloud=True)
    m.build()
    y = 20.49
    table(y, z, rng)
    clip(4.75, (0, y, z + 1.0), 1.86, still=3.38)
    wrist = joint(
        "Bai Jian | finger on the board",
        (-0.733, y + 0.231, z + 0.837),
        [
            (0, ZERO, (0, -0.087, 0)),
            (0.429, ZERO, (0, -0.123, 0)),
            (0.673, ZERO, (0, -0.0085, 0)),
            (0.912, ZERO, (0, -0.079, 0)),
            (1.157, ZERO, (0, -0.0085, 0)),
            (1.382, ZERO, (0, -0.054, 0)),
            (2.427, ZERO, (0, -0.081, 0)),
            (2.897, ZERO, (0, -0.143, 0)),
            (3.196, ZERO, (0, -0.0085, 0)),
            (3.623, ZERO, (0, -0.033, 0)),
            (4.746, ZERO, (0, -0.241, -0.116)),
        ],
    )
    neck = joint(
        "Bai Jian | looking up",
        (-0.856, y, z + 1.03),
        [
            (0, ZERO, (0, 0.411, 0.061)),
            (1.93, ZERO, (0, 0.324, -0.028)),
            (3.21, ZERO, (0, 0.357, -0.089)),
            (4.49, ZERO, (0.071, 0.037, -0.463)),
        ],
    )
    attendant(
        "Bai Jian | waiting for the immortals",
        (-0.856, y, z),
        pi / 2,
        rng,
        role="porter",
        height=1.69,
        coat="pearl",
        trim="brocade",
        belt="teal",
        writing=True,
        seated=True,
        together=False,
        wrists={1: wrist},
        neck=neck,
        gesture="tap",
    )


def sword_mist(p, rng):
    # A finite bank, measured along the same travel distances as the walker.
    # Looking back from the grove still shows the veil across the trail.
    bpy.context.scene["mist_bank"] = [-34.1, 6.891, 6.194, 0.362]
    watershed(rng, base=-44, radii=(68, 144, 253), heights=(95, 126, 219), surface="alpine", rows=27)
    m = Model("Summit | snow borne through the sword mist")
    track(
        m,
        p,
        -43,
        31.86,
        apron=1.09,
        span=0.943,
        columns=4,
        keys=("snowStone",),
        split=0.002,
        bevel=0.005,
        bed="snowStone",
        rng=rng,
    )
    for s in (-1, 1):
        last = None
        for i in range(141):
            y = -53 + 0.774 * i
            row = []
            for j in range(32):
                d = j * 0.679
                u = p.edge(y, s) + s * (d - 0.334)
                h = p.elevation(y) - 0.181 + 0.226 * sin(0.82 * d + 0.071 * y) + 0.17 * sin(0.473 * d - 1.173 * y)
                h += 0.089 * sin(11.61 * d + 2.23 * y) + 0.419 * max(0.0, d - 5.747) ** 0.81
                if d < 1.371 or y > 31 and abs(u) < 3.273:
                    h = min(h, p.elevation(y) - 0.091)
                row.append(m.point((u, y, h)))
            if last:
                m.band("snowStone", last, row, smooth=True)
            last = row
        for i in range(37):
            y = rng.uniform(-41, 34)
            u = rng.uniform(1.391, 6.21)
            h = rng.uniform(0.327, 1.385)
            if y < 1:
                h *= 2.16
            x = p.edge(y, s) + s * (u + 0.54 * h)
            boulder(m, "alpine", (x, y, p.elevation(y) - 0.34), (h * 0.87, h * 1.11, h), rng)
            boulder(
                m, "snowStone", (x, y, p.elevation(y) + h * 0.61 - 0.213), (h * 0.637, h * 0.674, h * 0.231), rng
            )
        for i in range(11):
            y = rng.uniform(-39, 0)
            x = p.edge(y, s) + s * rng.uniform(3.116, 12.89)
            tree(m, (x, y, p.elevation(y) - 0.763), rng.uniform(4.183, 9.78), rng, species="snow", full=False)
    weather(m, "flakes", ((-10, 10), (-41, 42), (1.116, 17.74)), 3526, 0.034, rng)
    m.build()
    m = Model("Summit | trees in perpetual blossom")
    orchard(m, p, rng, 4.973, 37.85, frozen=True)
    weather(m, "petals", ((-8, 8), (4.217, 37.17), (4.237, 15.47)), 411, 0.046, rng)
    m.build()

    y, z = 32.761, 4.211
    m = Model("Century game | worn ledge")
    m.box("snowStone", (0, 33.63, z - 0.226), (6.081, 3.611, 0.452))
    for a in range(27):
        x = rng.uniform(-2.476, 2.471)
        m.cushion("snowStone", (x, rng.uniform(34.07, 34.88), z), (0.48, 0.667, 0.079), sides=9)
    m.build()
    table(y, z, rng, full=True, stone_base=True)
    clip(5.5, (0, y, z + 1.046), 1.881, still=4.741)
    first = joint(
        "Chen Huaian | a voice on the path",
        (-0.861, y, z + 1.041),
        [
            (0, ZERO, (0, 0.38, 0)),
            (1.34, ZERO, (0.016, 0.392, 0.068)),
            (2.641, ZERO, (0.072, 0.154, -0.41)),
            (3.51, ZERO, (-0.047, -0.01, -0.994)),
            (5.46, ZERO, (-0.117, 0.016, -1.193)),
        ],
    )
    second = joint(
        "Bai Jian | waiting",
        (0.861, y, z + 1.06),
        [
            (0, ZERO, (0, -0.391, 0)),
            (2.38, ZERO, (0, -0.327, 0.019)),
            (3.149, ZERO, (-0.109, -0.113, 0.27)),
            (5.5, ZERO, (-0.041, -0.071, 0.461)),
        ],
    )
    attendant(
        "Chen Huaian | no moves remain",
        (-0.861, y, z),
        pi / 2,
        rng,
        role="porter",
        coat="indigo",
        trim="silver",
        together=True,
        seated=True,
        neck=first,
        height=1.693,
    )
    attendant(
        "Bai Jian | waiting under the peach trees",
        (0.861, y, z),
        -pi / 2,
        rng,
        role="porter",
        coat="pearl",
        trim="brocade",
        together=True,
        seated=True,
        neck=second,
        height=1.73,
    )
