"""The desk above the clouds. Yu Ci, the clapper and the hand glass are all
measured in the same 24 Hz scene. The visitor is always on the near side.
"""

from math import asin, cos, pi, sin, tau
from mathutils import Vector

from company import attendant, mirror_hand
from seated_portrait import seated_portrait
from craft import column, lantern, roof, screen
from geometry import Model, light, track, weather
from inspections import examine
from looking_glass import live_disk, silk, moon_window
from mountains import mesa
from movement import bind, clip, joint
from orders import rails
from siege import cloud_floor

REST = (0, 0, 0)
END = 8.75
X, Y, Z = 0.147, 20.657, 6.11
ACTOR = (X, Y, Z)


def bell():
    seat = (-1.283, 2.431, 9.371)
    x, y, z = seat
    root = joint(
        "Report | bell",
        seat,
        [
            (t, REST, (0, a, 0))
            for t, a in [
                (0, 0),
                (0.29, -0.047),
                (0.375, -0.037),
                (0.623, 0.193),
                (0.971, -0.121),
                (1.33, 0.049),
                (1.63, -0.027),
                (2.11, 0.021),
                (2.61, -0.011),
                (3.03, 0),
                (END, 0),
            ]
        ],
    )
    m = Model("Report | cast shell")
    m.lathe(
        "bronze",
        seat,
        [
            (0.046, 0.031),
            (0.119, -0.051),
            (0.179, -0.129),
            (0.196, -0.218),
            (0.239, -0.303),
            (0.243, -0.431),
            (0.259, -0.458),
            (0.259, -0.48),
            (0.211, -0.48),
            (0.211, -0.303),
            (0.157, -0.217),
            (0.131, -0.117),
            (0.079, -0.061),
            (0.017, -0.057),
        ],
        sides=96,
    )
    m.rim("gold", (x, y, z + 0.058), 0.049, 0.012, sides=36)
    for r, u in ((0.127, -0.06), (0.169, -0.117), (0.203, -0.237), (0.245, -0.423), (0.261, -0.467)):
        m.hoop("gold", (x, y, z + u), r, 0.006, sides=61)
    for j in range(23):
        a = tau * j / 23
        m.cushion("gold", (x + 0.242 * cos(a), y + 0.242 * sin(a), z - 0.363), (0.014, 0.014, 0.027), sides=7)
    for j in range(3):
        m.cable(
            "jade",
            [
                (x + 0.228 * cos(a), y + 0.228 * sin(a), z - 0.271 - 0.014 * cos(9 * a) - 0.009 * j)
                for a in [tau * i / 111 for i in range(111)]
            ],
            0.0037,
            closed=True,
            sides=6,
        )
    bind(m.build(), root)
    angle = asin((0.211 - 0.048 - 0.00017) / 0.394)
    keys = [
        (0, 0),
        (0.147, -0.253),
        (0.375, angle),
        (0.667, -0.359),
        (0.958, 0.247),
        (1.25, -0.159),
        (1.542, 0.093),
        (1.833, -0.074),
        (2.117, 0.038),
        (2.431, -0.027),
        (2.773, 0.009),
        (3.14, 0),
        (END, 0),
    ]
    tongue = joint("Report | swing", seat, [(t, REST, (0, a, 0)) for t, a in keys], parent=root)
    m = Model("Report | clapper")
    m.pole("ink", (x, y, z - 0.041), (x, y, z - 0.393), 0.012, sides=9)
    m.cushion("gold", (x, y, z - 0.394), (0.048, 0.048, 0.048), sides=36, loops=18)
    m.pole("ink", (x, y, z - 0.411), (x, y, z - 0.629), 0.006, sides=9)
    m.pole("jade", (x, y, z - 0.643), (x, y, z - 0.659), 0.053, sides=19)
    for i in range(27):
        a = tau * i / 27
        path = []
        for j in range(13):
            t = j / 12
            r = (0.021 + 0.026 * t) * (1 - 0.14 * sin(3.67 * t))
            path.append(
                (
                    x + r * cos(a) + 0.113 * t * t,
                    y + r * sin(a) + 0.067 * t * t,
                    z - 0.657 - t * (0.37 + 0.031 * sin(a * 7)),
                )
            )
        m.cable("satin" if i % 4 else "cerise", path, 0.0051, end_radius=0.0031, sides=5)
    bind(m.build(), tongue)
    light("Report | brass", (x + 0.29, y - 0.71, z - 0.429), 0.627, color=(1, 0.683, 0.292))


def reader(rng):
    def hinge(name, position, angles, parent=None):
        pivot = Vector(ACTOR) + Vector(position)
        return joint("Yu Ci | " + name, pivot, [(t, REST, a) for t, a in angles], parent=parent)

    # Keep both soles and the entire lap still as she startles awake.
    waist = hinge(
        "rise",
        (0, 0, 0.566),
        [
            (0, (0.943, 0, -0.047)),
            (0.431, (0.9341, 0, -0.047)),
            (0.533, (0.918, -0.019, -0.036)),
            (0.918, (-0.064, 0.021, 0.049)),
            (1.316, (0.037, 0.004, 0.029)),
            (1.869, REST),
            (2.76, (0.049, 0.016, 0.013)),
            (3.367, REST),
            (END, REST),
        ],
    )
    neck = hinge(
        "regard",
        (0, -0.019, 1.048),
        [
            (0, (0.427, -0.181, -0.159)),
            (0.537, (0.471, -0.193, -0.161)),
            (0.891, (-0.186, 0.059, -0.239)),
            (1.26, (-0.084, 0.041, -0.103)),
            (1.931, (0.157, -0.071, 0.067)),
            (2.71, (0.341, -0.136, 0.394)),
            (3.51, (0.196, 0.024, 0.541)),
            (4.753, (0.124, 0.019, 0.522)),
            (5.231, (-0.147, 0.091, 0.57)),
            (5.719, (-0.016, 0.013, 0.483)),
            (6.137, (0.177, 0.019, 0.581)),
            (7.391, (0.063, 0.049, 0.493)),
            (END, (0.109, 0.037, 0.537)),
        ],
        parent=waist,
    )
    elbow, _, _, grip = mirror_hand()
    elbow.z -= 0.416
    grip.z -= 0.416
    wrist = hinge(
        "wrist",
        elbow,
        [
            (0, (0.773, 0, 0)),
            (0.483, (0.797, 0, 0)),
            (0.947, (1.483, -0.039, -0.017)),
            (1.471, (1.319, 0.011, -0.043)),
            (2.317, (1.397, 0.017, -0.011)),
            (2.74, (1.239, -0.059, 0.079)),
            (3.391, (-0.073, -0.034, -0.058)),
            (3.792, REST),
            (4.637, REST),
            (5.39, (0.151, 0.057, 0.063)),
            (6.081, (-0.087, -0.034, -0.041)),
            (7.124, REST),
            (END, REST),
        ],
        parent=waist,
    )
    other = hinge(
        "free arm",
        (-0.224, -0.104, 0.832),
        [
            (0, (-1.209, 0.052, -0.239)),
            (0.471, (-1.209, 0.052, -0.239)),
            (0.958, (-0.443, 0.067, -0.199)),
            (1.703, (-0.133, 0.049, -0.16)),
            (2.31, (-0.074, 0, -0.281)),
            (3.371, (-0.017, 0, -0.176)),
            (4.997, (-0.067, 0, -0.174)),
            (5.316, (-0.511, 0.047, -0.267)),
            (6.437, (-0.123, 0, -0.17)),
            (END, REST),
        ],
        parent=waist,
    )
    attendant(
        "Yu Ci",
        ACTOR,
        0,
        rng,
        role="dyer",
        coat="turquoise",
        trim="silkHem",
        belt="ink",
        ranked=False,
        together=False,
        gesture="mirror",
        height=1.69,
        seated=True,
        portrait=seated_portrait,
        wrists={1: wrist, -1: other},
        waist=waist,
        neck=neck,
    )
    x, y, z = Vector(ACTOR) + grip
    centre = (x, y, z + 0.311)
    bind(live_disk("Yu Ci | portrait", "portraitGlass", *centre, 0.142), wrist)
    rim = Model("Yu Ci | jade glass")
    rim.pole("jade", (x, y, z - 0.093), (x, y, z + 0.174), 0.011, sides=24)
    for h in (-0.087, 0.095, 0.149):
        rim.pole("gold", (x, y, z + h), (x, y, z + h + 0.009), 0.0137, sides=19)
    rim.cushion("pearl", (x, y, z - 0.104), (0.019, 0.019, 0.019), sides=19)
    for r, width, key in ((0.144, 0.0041, "gold"), (0.151, 0.006, "jade"), (0.159, 0.002, "gold")):
        rim.rim(key, centre, r, width, sides=93)
    for i in range(21):
        a = tau * i / 21 + pi / 2
        span = 0.014 if i % 3 else 0.022
        p = Vector(centre)
        arc = [
            p + Vector((cos(a + t) * (0.16 + span * cos(11 * t)), 0, sin(a + t) * (0.16 + span * cos(11 * t))))
            for t in [0.0139 * j for j in range(-10, 11)]
        ]
        rim.cable("gold", arc, 0.0017, sides=5)
        rim.cushion("pearl", arc[10], (0.0043, 0.0043, 0.0043), sides=9)
    bind(rim.build(), wrist)
    pin = Model("Yu Ci | pearl comb")
    pin.pole("bronze", (X - 0.116, Y + 0.052, Z + 1.244), (X + 0.161, Y + 0.052, Z + 1.31), 0.005, sides=11)
    for k in range(8):
        a = tau * k / 8
        pin.cushion(
            "pearl", (X + 0.132 + 0.024 * cos(a), Y + 0.046, Z + 1.311 + 0.022 * sin(a)), (0.014, 0.009, 0.013)
        )
    bind(pin.build(), neck)


def folio(m, x, y, z, opened, rng):
    angle = rng.uniform(-0.13, 0.13)

    def at(u, v, h):
        return (x + cos(angle) * u - sin(angle) * v, y + sin(angle) * u + cos(angle) * v, z + h)

    depth = 0.294
    key = rng.choice(("indigo", "teal", "plum", "moonFlax"))
    for sign in (-1, 1) if opened else (1,):
        u = 0.117 * sign if opened else 0
        m.box(key, at(u, 0, 0.006), (0.232, depth, 0.011), angle)
        for j in range(4):
            m.box(
                "hemp", at(u + sign * 0.003 * sin(j), 0, 0.014 + j * 0.006), (0.223, depth - 0.011, 0.0058), angle
            )
        for i in range(7):
            v = (i - 3) * 0.041
            m.pole("gold", at(u - 0.1 * sign, v, 0.006), at(u - 0.1 * sign, v, 0.042), 0.002, sides=5)
        if not opened:
            m.box(key, at(0, 0, 0.037), (0.232, depth, 0.007), angle)
            m.box("linen", at(0.063, 0.027, 0.041), (0.046, depth * 0.57, 0.001), angle)
            m.box("cerise", at(0.062, 0.089, 0.042), (0.028, 0.028, 0.001), angle)
        else:
            for j in range(8):
                uline = u + 0.069 - 0.021 * j
                for k in range(11 - rng.randint(0, 4)):
                    v = 0.103 - 0.019 * k
                    if j % 5 == 3 and k % 4 == 1:
                        continue
                    m.box("ink", at(uline, v, 0.0353), (0.008, 0.012, 0.001), angle)
                    m.box("ink", at(uline + 0.003, v + 0.003, 0.0354), (0.007, 0.003, 0.001), angle)
            m.box("cerise", at(u - 0.058, -0.091, 0.0357), (0.043, 0.043, 0.001), angle)


def writing_desk(rng):
    m = Model("Registry | long desk")
    front = Y - 1.144
    level = Z + 0.729
    # The central recess gives the hand glass room to turn. Model the
    # underside too, since the player can approach at a low angle.
    for a, b, reach in (
        (-3.381, -0.446, 0.413),
        (-0.446, -0.041, 0.704),
        (-0.041, 0.074, 0.423),
        (0.074, 0.563, 0.653),
        (0.563, 3.381, 0.413),
    ):
        width = b - a
        depth = Y - reach - front
        u, v = X + 0.5 * (a + b), front + 0.5 * depth
        m.panel("waxed", (u, v, level - 0.027), (width, depth, 0.054), spacing=0.079)
        m.box("gold", (u, Y - reach - 0.002, level - 0.031), (width, 0.004, 0.009))
    for s in (-1, 1):
        for i, u in enumerate((1.031, 3.211)):
            for j in (0.123, 0.573):
                x = X + s * u
                m.lathe(
                    "ebony",
                    (x, front + j, Z),
                    [
                        (0.061, 0),
                        (0.074, 0.046),
                        (0.049, 0.089),
                        (0.037, 0.561),
                        (0.061, 0.594),
                        (0.101, 0.665),
                        (0.099, 0.677),
                    ],
                    sides=15,
                )
                for h, r in ((0.089, 0.052), (0.567, 0.054), (0.621, 0.082)):
                    m.hoop("gold", (x, front + j, Z + h), r, 0.005, sides=17)
            if not i:
                continue
            m.box("elm", (X + 2.12 * s, front + 0.371, Z + 0.53), (2.184, 0.55, 0.281))
            for k in range(4):
                a = X + s * (1.331 + 0.523 * k)
                m.box("cedar", (a, front + 0.086, Z + 0.527), (0.511, 0.041, 0.243))
                m.box("bronze", (a, front + 0.057, Z + 0.551), (0.17, 0.012, 0.093))
                m.rim("gold", (a, front + 0.036, Z + 0.511), 0.054, 0.007, sides=17)
        for i in range(3):
            for j in range(4 - i):
                u = 0.779 + 0.504 * i
                folio(m, X + u * s, front + 0.341, level + 0.041 * j, False, rng)
        for i in range(4):
            for j in range(3):
                xx = X + s * (2.21 + i * 0.226)
                h = level + 0.046 + 0.092 * j
                m.pole("hemp", (xx, front + 0.11, h), (xx, front + 0.569, h), 0.046, sides=24)
                for offset in (0.237, 0.431):
                    m.pole(
                        "teal" if i % 2 else "plum",
                        (xx, front + offset, h),
                        (xx, front + offset + 0.026, h),
                        0.0464,
                        sides=19,
                    )
                m.pole("bronze", (xx, front + 0.071, h), (xx, front + 0.59, h), 0.012, sides=11)
    m.box("ebony", (X, front + 0.031, level - 0.064), (6.75, 0.063, 0.113))
    for h in (0.031, 0.076):
        m.box("bronze", (X, front - 0.001, level - h), (6.781, 0.007, 0.006))
    folio(m, X - 0.059, front + 0.304, level, True, rng)
    m.box("ink", (X + 0.367, front + 0.254, level + 0.021), (0.16, 0.163, 0.039))
    m.cushion("slag", (X + 0.381, front + 0.261, level + 0.039), (0.046, 0.063, 0.008), sides=23)
    for k in range(3):
        u = X - 0.441 - 0.034 * k
        m.pole("ink", (u, front + 0.119, level + 0.004), (u, front + 0.16, level + 0.008), 0.001, 0.009, sides=7)
        m.pole(
            "cedar",
            (u, front + 0.157, level + 0.008),
            (u, front + 0.416 + 0.021 * k, level + 0.009),
            0.008,
            sides=11,
        )
        m.pole("bronze", (u, front + 0.169, level + 0.008), (u, front + 0.191, level + 0.008), 0.009, sides=9)
    m.box("jade", (X + 0.627, front + 0.197, level + 0.043), (0.108, 0.079, 0.083))
    m.cushion("gold", (X + 0.627, front + 0.197, level + 0.089), (0.061, 0.041, 0.03), sides=13)
    m.build()
    stool = Model("Yu Ci | seat")
    stool.lathe(
        "ebony",
        (X, Y + 0.033, Z),
        [(0.251, 0.018), (0.247, 0.073), (0.134, 0.28), (0.203, 0.392), (0.251, 0.428)],
        sides=29,
    )
    stool.cushion("plum", (X, Y + 0.033, Z + 0.428), (0.234, 0.241, 0.047), sides=31)
    stool.build()
    light("Registry | key", (X + 0.397, Y - 1.813, Z + 1.961), 1.357, color=(1, 0.774, 0.574))
    light("Registry | fill", (X - 1.33, Y - 0.871, Z + 1.173), 0.861, color=(0.581, 0.719, 1))


def court(m, p, rng):
    """A continuous cloud bridge, covered registries and three open bays."""
    track(
        m,
        p,
        -41,
        -15.97,
        keys=("pale", "quartz", "wet"),
        apron=1.322,
        span=1.173,
        columns=5,
        base=0.76,
        bed="grey",
        rng=rng,
    )
    cloud_floor(m, 1, -5.31)
    for s in (-1, 1):
        rails(m, p, -39, -16.831, s, apron=0.881, key="white")
        for j in range(9):
            x = s * rng.uniform(19, 47)
            d = -58 + 13.39 * j
            z = rng.uniform(1.37, 23.17)
            mesa(
                m,
                (x, d, z),
                (rng.uniform(4.31, 7.14), rng.uniform(4.31, 7.17), 24),
                rng,
                floating=True,
                resolution=17,
            )
            if j % 3 == 1:
                for height in range(3):
                    span = 7.131 - height * 1.39
                    u = z + 3.31 * height
                    m.box("plasterwork", (x, d, u + 1.271), (span - 0.971, span - 0.791, 3.73))
                    roof(m, (x, d, u + 2.631), span, span, 1.391, colour="celadon")
        for j in range(6):
            d = -33.61 + j * 3.29
            x = p.edge(d, s) + s * 1.034
            z = p.elevation(d)
            column(m, x, d, z - 0.31, 2.327, 0.097, timber="teal", stone="pale")
            lantern(m, (x, d, z + 2.437), 0.791, shade="lamp")
    m.panel("pale", (0, 5.41, Z - 0.316), (16.631, 42.823, 0.611), spacing=0.69)
    for j in range(77):
        d = -16 + (0.5 + j) * 0.5575
        m.box("waxed" if j % 3 else "walnut", (0, d, Z - 0.03), (16.391, 0.552, 0.0599))
    for j in range(-8, 9):
        m.box("bronze", (2.947 * j / 8, 5.417, Z + 0.001), (0.013, 42.84, 0.003))
    for s in (-1, 1):
        for i in range(8):
            d = -10.831 + i * 4.881
            x = s * 5.691
            column(m, x, d, Z, 7.673, 0.279, timber="teal", metal="bronze", stone="pale")
            for k in range(6):
                a = tau * k / 6
                m.pole(
                    "bronze",
                    (x + 0.287 * cos(a), d + 0.287 * sin(a), Z + 0.29),
                    (x + 0.277 * cos(a), d + 0.277 * sin(a), Z + 7.261),
                    0.019,
                    sides=6,
                )
            m.box("walnut", (x, d, Z + 7.261), (1.11, 2.81, 0.421))
            m.box("cedar", (x, d, Z + 7.527), (2.171, 1.31, 0.474))
            if s > 0:
                m.box("ebony", (0, d, Z + 7.451), (13.63, 0.461, 0.49))
                m.box("gold", (0, d, Z + 7.229), (11.971, 0.511, 0.057))
            lantern(m, (x - 1.174 * s, d, Z + 4.274), 1.3, shade="lamp", illuminated=True)
            m.pole("ink", (x - 1.174 * s, d, Z + 4.741), (x - 1.174 * s, d, Z + 7.33), 0.014, sides=7)
            if i < 7:
                screen(m, s * 6.391, d + 2.391, Z + 0.327, 4.881, 0.091, 4.371, angle=pi / 2)
                m.box("teal", (s * 6.391, d + 2.391, Z + 0.263), (0.269, 4.889, 0.526))
                for sign in (-1, 1):
                    silk(m, s * 6.283, d + 2.391 + sign * 2.113, Z + 0.323, s, 6.81, 1.641, "moonFlax")
        for d in (-10.617, 11.27, 24.97):
            silk(m, s * 4.342, d, Z + 0.18, s, 7.037, 2.39, "moonFlax")
    # The eave beam also carries the alarm.
    m.box("ebony", (0, 2.431, Z + 7.357), (12.716, 0.484, 0.496))
    for x in (-1.314, -1.252):
        m.pole("bronze", (x, 2.431, 9.477), (x, 2.431, Z + 7.29), 0.009, sides=9)
    for k in range(16):
        m.cushion("jade", (-1.283, 2.431, 9.545 + 0.217 * k), (0.041, 0.041, 0.071), sides=9)
    m.box("ebony", (0, 6.31, Z + 7.872), (14.313, 35.146, 0.217))
    roof(m, (0, 6.217, Z + 7.96), 16.01, 36.61, 3.371, colour="celadon")
    moon_window(m, 0, 24.61, Z + 3.411, 2.917)
    m.box("ebony", (0, 24.703, Z + 0.176), (6.137, 0.21, 0.351))
    for s in (-1, 1):
        x = s * 4.631
        screen(m, x, 24.67, Z + 0.11, 3.043, 0.131, 5.913)
        m.box("plasterwork", (x, 24.81, Z + 3.043), (3.047, 0.163, 6.031))
        m.box("ebony", (s * 3.064, 24.641, Z + 3.641), (0.194, 0.317, 7.443))
        for h in (0.376, 1.351, 5.67):
            m.box("bronze", (x, 24.531, Z + h), (3.171, 0.039, 0.043))
        for j in range(22):
            u = 3.019 * (j + 0.5) / 22
            low = 3.411 - max(0, 3.013**2 - u**2) ** 0.5
            high = 6.822 - low
            m.box("cedar", (s * u, 24.678, Z + 0.5 * low), (0.14, 0.122, low))
            m.box("cedar", (s * u, 24.678, Z + (7.45 + high) * 0.5), (0.143, 0.121, 7.45 - high))
        silk(m, s * 2.651, 23.68, Z + 0.091, s, 7.12, 2.091, "moonFlax")
        for u in (1.277, 2.283):
            x0 = s * u
            m.pole("ink", (x0, 23.557, Z + 2.241), (x0, 23.557, Z + 7.17), 0.011, sides=7)
            lantern(m, (x0, 23.556, Z + 1.793), 0.849, shade="lamp", illuminated=True)
        for j in range(3):
            lantern(m, (x + 0.719 * s * j, 23.317, Z + 1.441 + j * 0.671), 0.671, shade="lamp", illuminated=True)
            m.pole(
                "bronze",
                (x + 0.719 * s * j, 23.317, Z + 1.671 + j * 0.671),
                (x + 0.719 * s * j, 23.317, Z + 7.13),
                0.009,
                sides=7,
            )
    weather(m, "stars", ((-36, 36), (-47, 31), (3.77, 28)), 1941, 0.013, rng)


def ascension_desk(p, rng):
    clip(END, (0, 11.37, 7.451), 14.04, still=4.42)
    m = Model("Registry | cloud bridge and bell roof")
    court(m, p, rng)
    m.build()
    bell()
    writing_desk(rng)
    reader(rng)
    examine("wait", (-0.041, -13.916, 7.787), (0.037, -10.477, 7.816), 11.93)
    examine("bell", (-0.716, 1.09, 8.723), (-1.283, 2.431, 8.947), 44.26)
    examine("portrait", (-0.032, 19.251, 7.323), (0.264, 20.39, 7.182), 33.27)
