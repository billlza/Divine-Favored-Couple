"""Earth, chapters 324–326 and 532. Confinement, an interrupted file transfer,
and a late appointment in the city. Furnishings are stage design.
"""

from math import cos, sin, pi, tau

from civilian import person
from company import face
from geometry import Model, light
from garden import blades
from earth import block


def sofa(m, x, y, z, side, fabric="fibre"):
    for a in (-1, 1):
        for b in (-1, 1):
            m.pole(
                "bronze", (x + 0.28 * a, y + 1.361 * b, z), (x + 0.23 * a, y + 1.326 * b, z + 0.23), 0.022, 0.034
            )
        m.box(fabric, (x, y + a * 1.441, z + 0.386), (0.949, 0.21, 0.494))
        m.cushion(fabric, (x, y + a * 1.441, z + 0.632), (0.481, 0.114, 0.078), sides=19)
    m.box("vinyl", (x, y, z + 0.212), (0.936, 2.76, 0.223))
    m.box(fabric, (x + side * 0.39, y, z + 0.554), (0.231, 2.96, 0.749))
    for i in (-1, 0, 1):
        v = y + 0.884 * i
        m.box(fabric, (x - 0.031 * side, v, z + 0.347), (0.831, 0.867, 0.17))
        m.cushion(fabric, (x - 0.049 * side, v, z + 0.393), (0.436, 0.49, 0.096), sides=23)
        m.cushion(fabric, (x + 0.242 * side, v, z + 0.674), (0.143, 0.516, 0.394), sides=19)
        for a in (-1, 1):
            m.cushion(
                "bronze", (x + 0.109 * side, v + a * 0.161, z + 0.737), (0.009, 0.012, 0.012), loops=4, sides=7
            )


def arch(m, y, centre, opening, z):
    for s in (-1, 1):
        x = centre + s * opening
        width = 5.49 - s * x
        m.box("panel", (x + s * width / 2, y, z + 1.761), (width, 0.24, 3.53))
        m.box("ink", (x + s * 0.117, y, z + 1.357), (0.249, 0.521, 2.714))
        for k in (-1, 1):
            m.box("silver", (x + s * 0.121, y + 0.272 * k, z + 1.361), (0.154, 0.021, 2.723))
            m.box("blueglass", (x + s * 0.039, y + 0.292 * k, z + 2.237), (0.012, 0.018, 0.74))
            m.box("vinyl", (x + s * 0.423, y + 0.148 * k, z + 1.29), (0.186, 0.137, 0.28))
            m.box("slateGlass", (x + s * 0.423, y + 0.221 * k, z + 1.342), (0.163, 0.032, 0.087))
            m.box("luminous", (x + s * 0.424, y + 0.239 * k, z + 1.375), (0.139, 0.014, 0.008))
            for row in range(3):
                for col in range(3):
                    m.box(
                        "silver",
                        (x + s * 0.424 + 0.044 * (col - 1), y + 0.224 * k, z + 1.192 + 0.036 * row),
                        (0.033, 0.024, 0.019),
                    )
        m.box("cement", (x + s * 0.968, y, z + 1.24), (1.53, 0.324, 2.45))
        for h in (0.254, 2.24):
            m.box("concrete", (x + s * 0.947, y - 0.164, z + h), (1.476, 0.022, 0.063))
        for h in range(7):
            m.box("vinyl", (x + s * 1.04, y - 0.19, z + 0.651 + 0.051 * h), (0.81, 0.049, 0.015))
    m.box("vinyl", (centre, y, z + 3.04), (2 * opening + 0.49, 0.487, 0.731))
    m.box("office", (centre, y, z + 2.679), (2 * opening - 0.27, 0.301, 0.054))
    # Zero on the lintel, formed from a continuous bent light tube.
    m.rim("office", (centre, y - 0.255, z + 3.095), 0.123, 0.0143, width=1.41, sides=27)
    light("Spill from lintel", (centre, y - 0.34, z + 2.483), 2.26)


def benches(m, side, lo, hi, z, rng):
    y = (lo + hi) / 2
    span = hi - lo
    x = side * 4.7
    m.box("vinyl", (x, y, z + 1.541), (1.067, span, 3.081))
    m.box("cement", (x, y, z + 0.309), (1.14, span + 0.02, 0.594))
    for i in range(7):
        h = z + 0.531 + i * 0.424
        m.box("concrete", (x, y, h), (1.149, span, 0.043))
        for j in range(int(span / 0.371)):
            pos = lo + (j + 0.53) * 0.371
            v = rng.choice(("panel", "carton", "fibre", "indigo", "cement"))
            m.box(v, (x - side * 0.311, pos, h + 0.195), (0.541, 0.34, 0.351))
            m.box("vinyl", (x - side * 0.596, pos, h + 0.256), (0.046, 0.157, 0.047))
            m.box("plasterwork", (x - side * 0.591, pos, h + 0.126), (0.038, 0.236, 0.087))
            for k in range(4):
                m.box("ink", (x - side * 0.611, pos - 0.076 + 0.017 * k, h + 0.127), (0.009, 0.008, 0.059))
            if rng.random() < 0.31:
                m.box("amberglass", (x - side * 0.62, pos + 0.073, h + 0.113), (0.014, 0.046, 0.032))


def terminal(m, x, y, z, rng, burnt, *, powered=True):
    # Display, separated keys, mouse, hinged case and rear looms. The monitor
    # faces the entry; the tower extends the footprint only to the left.
    m.box("vinyl", (x, y, z + 0.804), (1.91, 0.843, 0.084))
    m.panel("cedar", (x, y, z + 0.841), (1.936, 0.867, 0.037), spacing=0.038)
    for a in (-1, 1):
        m.box("cement", (x + a * 0.831, y, z + 0.381), (0.127, 0.737, 0.747))
    m.box("vinyl", (x, y + 0.171, z + 0.873), (0.34, 0.26, 0.023))
    m.box("ink", (x, y + 0.208, z + 1.032), (0.08, 0.073, 0.35))
    m.box("vinyl", (x, y + 0.156, z + 1.233), (0.758, 0.087, 0.463))
    m.box("blueglass" if powered and not burnt else "slateGlass", (x, y + 0.107, z + 1.242), (0.722, 0.02, 0.408))
    m.box("ink", (x, y - 0.181, z + 0.873), (0.561, 0.19, 0.022))
    for row in range(5):
        for i in range(16):
            m.box(
                "concrete" if i != 15 else "teal",
                (x - 0.244 + 0.032 * i, y - 0.241 + 0.031 * row, z + 0.888),
                (0.029, 0.027, 0.013),
            )
    m.cushion("ink", (x + 0.356, y - 0.156, z + 0.873), (0.034, 0.058, 0.027))
    m.box("jet" if burnt else "vinyl", (x - 0.681, y + 0.18, z + 1.141), (0.294, 0.484, 0.557))
    for i in range(5):
        m.box("ink", (x - 0.681, y - 0.073, z + 1.253 + 0.022 * i), (0.241, 0.028, 0.012))
    for rr in (0.043, 0.064, 0.094, 0.102):
        m.rim("iron", (x - 0.681, y - 0.072, z + 1.043), rr, 0.0047, sides=18)
    for i in range(4):
        u = x - 0.168 + i * 0.11
        m.cable(
            "ink",
            [
                (u, y + 0.21, z + 1.162),
                (u + 0.06, y + 0.41, z + 1.066),
                (u - 0.01, y + 0.56, z + 0.819),
                (u - 0.09, y + 0.618, z + 0.313),
                (x - 0.671 + 0.027 * i, y + 0.48, z + 0.091),
                (x - 0.708 + 0.012 * i, y + 0.455, z + 1.046),
            ],
            0.0073,
        )
    if not burnt and not powered:
        return
    if not burnt:
        for j in range(12):
            w = rng.uniform(0.09, 0.61)
            m.box(
                "office" if j % 5 else "amberglass",
                (x - 0.312 + 0.5 * w, y + 0.094, z + 1.079 + 0.031 * j),
                (w, 0.008, 0.008),
            )
        return
    # A fan of cracks ends at the unlit bezel. Stripped wire tips and
    # a trail of carbon on the wall distinguish the ruined machine.
    for n in range(11):
        a = n * 2.4
        m.cable(
            "concrete",
            [
                (x - 0.143 + sin(a) * r + 0.01 * sin(i * 7), y + 0.091, z + 1.255 + cos(a) * r * 0.72)
                for i, r in enumerate((0, 0.04, 0.058, 0.093, 0.162, 0.193))
            ],
            0.00139,
            sides=4,
            end_radius=0.00061,
        )
    for i in range(119):
        spread = rng.uniform(0.012, 0.182)
        m.cushion(
            rng.choice(("ink", "coal", "vinyl")),
            (x + rng.uniform(-0.874, -0.36), y + rng.uniform(-0.376, 0.116), z + 0.863),
            (0.279 * spread, 0.348 * spread, 0.073 * spread),
            loops=3,
            sides=5,
        )
    for i in range(13):
        a = i * 2.411
        m.cable(
            "ink",
            [
                (x - 0.691, y + 0.031, z + 1.394),
                (x - 0.712 + cos(a) * 0.081, y + sin(a) * 0.056, z + 1.52),
                (x - 0.71 + cos(a) * 0.172, y + sin(a) * 0.143, z + 1.432),
            ],
            0.009,
            end_radius=0.003,
        )


def orchid(x, y, z, rng):
    """A living flower-pot spirit. The beard emerges just above the soil."""
    m = Model("Orchid | celadon foot and night soil")
    m.lathe(
        "celadon",
        (x, y, z),
        [
            (0.17, 0),
            (0.17, 0.029),
            (0.146, 0.048),
            (0.173, 0.162),
            (0.234, 0.29),
            (0.25, 0.299),
            (0.25, 0.324),
            (0.221, 0.327),
            (0.194, 0.262),
            (0.141, 0.064),
        ],
        sides=41,
    )
    for h, r in ((0.027, 0.17), (0.189, 0.191), (0.265, 0.223), (0.313, 0.25)):
        m.hoop("gold", (x, y, z + h), r, 0.00371, sides=43)
    for i in range(22):
        a = tau * i / 22
        m.cable(
            "verdigris",
            [
                (x + r * sin(a + t), y - r * cos(a + t), z + h)
                for r, h, t in (
                    (0.198, 0.207, 0),
                    (0.214, 0.239, 0.077),
                    (0.221, 0.254, 0.134),
                    (0.214, 0.239, 0.181),
                    (0.199, 0.207, 0.267),
                )
            ],
            0.0037,
            end_radius=0.0019,
        )
    m.cushion("earth", (x, y, z + 0.27), (0.214, 0.214, 0.076), sides=28)
    for i in range(90):
        a = i * 2.4
        r = rng.uniform(0.131, 0.199)
        m.cushion(
            rng.choice(("ochre", "cement", "coal")),
            (x + r * sin(a), y - r * cos(a), z + 0.316 - 0.19 * (r - 0.131)),
            (rng.uniform(0.004, 0.015), 0.013, 0.008),
            loops=4,
            sides=7,
        )
    m.build()

    beard = Model("Orchid | sideburns, brows and whiskers")
    mask = Model("Orchid | spirit")
    face(beard, "porter", mask, 0, rng, topknot=False)
    for side in (-1, 1):
        for i in range(39):
            f = (i + 0.5) / 39
            u = 0.065 * side * (1 - f**1.63)
            v = -0.038 - 0.086 * f**0.53
            h = -0.017 - 0.061 * f
            beard.cable(
                "hair" if i % 5 else "brocade",
                [
                    (u, v, h),
                    (1.015 * u, v - 0.006, h - 0.021),
                    (u * 0.91, v - 0.013, h - 0.044),
                    (u * 0.82, v - 0.019, h - rng.uniform(0.057, 0.077)),
                ],
                0.0031,
                end_radius=0.00064,
                sides=5,
            )
        for i in range(14):
            dz = 0.006 * i / 14
            beard.cable(
                "hair",
                [
                    (0.001 * side, -0.126, -0.043 - dz),
                    (0.018 * side, -0.125, -0.047 - dz),
                    (0.036 * side, -0.116, -0.055 - dz),
                    (0.038 * side, -0.115, -0.067 - dz),
                ],
                0.0013,
                end_radius=0.00047,
                sides=4,
            )
    for part in (beard, mask):
        obj = part.build()
        obj.scale = (1.39,) * 3
        obj.location = x, y, z + 0.475
        obj.rotation_euler.z = 0.329

    m = Model("Nine turn orchid | crown leaves and whorled florets")
    tip = z + 0.637
    for i in range(17):
        a = i * 2.4
        h = rng.uniform(0.207, 0.426)
        reach = rng.uniform(0.163, 0.294)
        prev = None
        for j in range(13):
            f = j / 12
            width = (0.057 * sin(pi * f) ** 0.7 + 0.004) * (1 - 0.46 * f)
            r = 0.009 + f**1.61 * reach
            u = x + r * cos(a)
            v = y + r * sin(a)
            b = tip + h * sin(2.61 * f)
            row = [
                m.point((u + s * width * sin(a), v - s * width * cos(a), b - 0.012 * abs(s) * sin(pi * f)))
                for s in (-1, 0, 1)
            ]
            if prev:
                m.band("willow" if i % 2 else "spruce", prev, row, smooth=True)
            prev = row
    m.cable(
        "reed",
        [(x + 0.071 * sin(0.38 * i), y + 0.041 * sin(0.451 * i), tip + 0.051 * i) for i in range(16)],
        0.01,
        end_radius=0.0028,
    )
    for i in range(9):
        f = i / 8
        a = i * 2.4
        u = x + 0.071 * sin(0.38 * (7 + i))
        v = y + 0.041 * sin(0.451 * (7 + i))
        h = tip + 0.051 * (7 + i)
        r = 0.212 - 0.173 * f
        c, d = u + cos(a) * r, v + sin(a) * r
        m.cable(
            "willow",
            [(u, v, h), (u + 0.63 * r * cos(a), v + 0.63 * r * sin(a), h + 0.019), (c, d, h + 0.079)],
            0.0038,
            end_radius=0.0021,
        )
        for k in range(5):
            b = tau * k / 5
            m.cushion(
                "pearl" if k % 2 else "luminous",
                (c + 0.041 * cos(b), d + 0.041 * sin(b), h + 0.086),
                (0.047, 0.024, 0.014),
                yaw=b,
                loops=5,
                sides=9,
            )
        m.cushion("gold", (c, d, h + 0.098), (0.023, 0.024, 0.018))
    light("Orchid | pale anthers", (x, y - 0.381, z + 0.801), 0.369)
    m.build()


def shelter(p, rng):
    quarters(p, rng, staffed=True)


def quarters(p, rng, *, staffed):
    """Keep the service corridor, walls and furniture in all three visits."""
    z = p.z[0]
    m = Model("Zero | ceramic module, service chase and panel seams")
    m.box("vinyl", (0, -4, z - 0.143), (11.11, 44, 0.219))
    m.box("concrete", (0, -4, 4.15), (11.11, 44, 0.24))
    for i in range(11):
        for j in range(44):
            key = "ceramic" if j < 29 else rng.choice(("elm", "elm", "cedar"))
            m.panel(key, (i - 5, j - 25.5, z - 0.061), (0.994, 0.994, 0.121), spacing=0.116)
    for side in (-1, 1):
        for j in range(22):
            y = j * 2 - 25
            m.box("panel" if y > 2 else "cement", (side * 5.424, y, z + 1.751), (0.21, 1.993, 3.519))
            m.box("vinyl", (side * 5.289, y, z + 0.16), (0.074, 1.998, 0.263))
            m.box("ink", (side * 5.286, y, z + 3.24), (0.161, 2, 0.23))
            m.box("slateGlass", (side * 5.317, y, z + 1.69), (0.129, 1.82, 1.96))
            for n in range(12):
                m.box(
                    "fibre" if y > 2 else "concrete", (side * 5.214, y, z + 0.836 + n * 0.155), (0.09, 1.816, 0.103)
                )
            if y > 3:
                m.box("studio", (side * 5.249, y, z + 1.66), (0.035, 1.773, 1.828))
        m.box("cement", (0, -4 + 21.931 * side, z + 1.761), (11.1, 0.219, 3.52))
        for i in range(9):
            y = i * 4.85 - 23.51
            m.box("vinyl", (side * 1.794, y, 3.98), (0.471, 2.672, 0.086))
            m.box("studio" if y > 3 else "office", (side * 1.794, y, 3.929), (0.391, 2.591, 0.026))
            for j in range(9):
                m.box("silver", (side * 1.794, y - 1.05 + 0.276 * j, 3.911), (0.391, 0.026, 0.021))
            light(
                "Track | bounced strip",
                (side * 1.794, y, 3.664),
                1.727 if y > 3 else 2.133,
                color=(1.14, 0.658, 0.327) if y > 3 else (0.714, 0.822, 1.1),
            )
        m.box("vinyl", (side * 0.743, -4, 4.017), (0.033, 43.93, 0.056))
        m.box("office", (side * 1.39, -20.797, z + 0.002), (0.042, 9.13, 0.005))
    for y, c, r in ((-18.98, 0, 2.073), (-8.971, 0, 1.96), (3.078, 0, 1.986)):
        arch(m, y, c, r, z)
    m.build()

    m = Model("Archive | cabinets and two consoles")
    for s in (-1, 1):
        for a, b in ((-25.86, -20.01), (-18.476, -9.75), (-8.085, 2.576)):
            benches(m, s, a, b, z, rng)
    terminal(m, -2.731, -14.45, z, rng, False)
    terminal(m, -1.904, -3.709, z, rng, True)
    m.box("vinyl", (-2.779, -15.317, z + 0.886), (1.984, 0.65, 0.061))
    m.box("cement", (-2.779, -15.239, z + 0.42), (1.96, 0.239, 0.842))
    for i in range(6):
        theta = rng.uniform(-0.06, 0.06)
        m.box("plasterwork", (-2.53, -15.316, z + 0.919 + i * 0.0041), (0.29, 0.436, 0.004), theta)
    for i in range(3):
        v = -15.161 - 0.101 * i
        m.box("cerise", (-2.527, v, z + 0.948), (0.227, 0.011, 0.003))
        for j in range(4):
            w = rng.uniform(0.15, 0.247)
            m.box("ink", (-2.653 + w * 0.5, v - 0.019 - 0.014 * j, z + 0.949), (w, 0.005, 0.003))
    m.build()
    if staffed:
        person("Archive | Zhao Ying", (-2.686, -2.431, z), -0.533, rng, role="dyer", pose="writing")
        person("Entry | duty officer", (2.769, -13.71, z), -0.698, rng, coat="teal")

    m = Model("Drawing room | sofa, tea service and talisman")
    sofa(m, 2.313, 14.627, z, 1)
    sofa(m, -3.03, 9.37, z, -1, "vinyl")
    m.box("elm", (0, 17.556, z + 0.37), (9, 0.48, 0.72))
    for j in range(3):
        y = 13.119 + j * 1.147
        m.box("elm", (-3.71, y, z + 1.63), (0.419, 1.137, 3.26))
        for h in range(6):
            m.box("cedar", (-3.572, y, z + 0.351 + h * 0.46), (0.529, 1.103, 0.063))
            for a in range(8):
                m.box(
                    rng.choice(("carton", "fibre", "indigo", "teal", "ochre")),
                    (-3.445, y - 0.352 + 0.1 * a, z + 0.567 + h * 0.46),
                    (0.219, 0.091, rng.uniform(0.29, 0.377)),
                )
    m.panel("cedar", (0.164, 14.952, z + 0.55), (1.56, 1.066, 0.124), spacing=0.023)
    for s in (-1, 1):
        for k in (-1, 1):
            m.pole(
                "ebony",
                (0.164 + s * 0.694, 14.952 + k * 0.414, z),
                (0.164 + s * 0.59, 14.952 + k * 0.381, z + 0.541),
                0.028,
                0.048,
            )
    if staffed:
        ward_in_hand(z)
    for x, y in ((-0.372, 14.775), (-0.434, 15.012)):
        m.lathe("pearl", (x, y, z + 0.613), [(0.046, 0), (0.067, 0.108), (0.059, 0.109), (0.04, 0.01)], sides=17)
        m.pole("sienna", (x, y, z + 0.676), (x, y, z + 0.696), 0.054, sides=17)
    m.build()
    drawing_room(z, rng)
    if staffed:
        orchid(0.079, 14.88, z + 0.613, rng)
        person("Sofa | Chen Huaian", (2.274, 14.672, z), -1.657, rng, seated=True, pose="raised", height=1.761)


def ward_in_hand(z):
    # A ward in the hand, held between the bent thumb and fingers.
    # Body-space Z follows the same seated offset and scale as the elbows.
    talisman = Model("Sofa | thunder and flame talisman")
    talisman.box("carton", (0.093, -0.393, 0.82), (0.103, 0.013, 0.228))
    for s in (-1, 1):
        talisman.cable(
            "vermillion",
            [
                (0.095 + 0.031 * s, -0.403, 0.898),
                (0.094, -0.403, 0.863),
                (0.093 + 0.021 * s, -0.403, 0.798),
                (0.093 - 0.029 * s, -0.403, 0.77),
            ],
            0.0027,
            sides=4,
        )
    talisman.box("cerise", (0.093, -0.404, 0.73), (0.042, 0.002, 0.017))
    for h in (0.89, 0.871, 0.832, 0.766):
        talisman.box("vermillion", (0.093, -0.404, h), (0.075, 0.003, 0.004))
    obj = talisman.build()
    obj.location = (2.274, 14.672, z)
    obj.rotation_euler.z = -1.657
    obj.scale = (1.761 / 1.69,) * 3


def drawing_room(z, rng):
    m = Model("Living quarters | slatted wall, brass wall lamps and recessed ink scroll")
    for i in range(84):
        x = (i - 41.5) * 0.125
        m.box("elm" if i % 4 else "ebony", (x, 17.69, z + 2.139), (0.096, 0.086, 2.749))
    for s in (-1, 1):
        m.box("ebony", (s * 2.767, 17.541, z + 2.093), (0.321, 0.181, 1.898))
        m.pole("studio", (s * 2.767, 17.387, z + 1.412), (s * 2.767, 17.387, z + 2.802), 0.073, 0.073, 14)
        for h in (1.421, 1.519, 2.679, 2.787):
            m.hoop("gold", (s * 2.767, 17.387, z + h), 0.076, 0.013)
        light("Sconce | reading light", (s * 2.767, 17.011, z + 2.09), 1.769, color=(1.41, 0.557, 0.151))
        m.box("bronze", (s * 1.932, 17.547, z + 2.09), (0.045, 0.131, 1.986))
        m.box("bronze", (0, 17.547, z + 2.09 + s * 0.983), (3.874, 0.131, 0.043))
    m.box("putty", (0, 17.561, z + 2.09), (3.862, 0.095, 1.965))
    m.cushion("vermillion", (0.833, 17.488, z + 2.53), (0.193, 0.007, 0.193), sides=36, loops=19)
    for row in range(4):
        depth = 17.466 - row * 0.009
        key = ["concrete", "cement", "vinyl", "ink"][row]
        prev = None
        for j in range(197):
            x = 3.751 * (j / 196 - 0.5)
            h = (
                z
                + 2.13
                - row * 0.219
                + 0.159 * sin(3.1 * x + row)
                + 0.129 * cos(5.8 * x + row)
                + 0.084 * sin(14 * x + 2.11 * row)
            )
            h += 0.041 * sin(37 * x) + rng.uniform(0.004, 0.062)
            indices = [m.point((x, depth, z + 1.17)), m.point((x, depth, max(z + 1.188, h)))]
            if prev:
                m.face(key, *prev, *reversed(indices))
            prev = indices
    for x in (-1.73, -1.52, -1.26, 0.3, 1.51):
        m.lathe(
            "pearl",
            (x, 17.38, z + 0.74),
            [(0.084, 0), (0.094, 0.059), (0.073, 0.197), (0.031, 0.234), (0.039, 0.28)],
            sides=17,
        )
    for s in (-1, 1):
        for y in (5, 8, 10, 13, 16):
            light("Behind the blinds", (s * 4.817, y, z + 1.628), 1.141, color=(1.16, 0.71, 0.293))
    m.build()


def city_lights(m, p, rng):
    from geometry import track
    from lettering import lettering

    for s in (-1, 1):
        for i in range(5):
            block(
                m,
                s * rng.uniform(20, 28),
                14 - i * 14,
                -1.2,
                13.14,
                11.6,
                rng.randint(7, 18),
                rng,
                frontage_distance=33,
            )
        for i in range(4):
            block(m, (-1.5 + i) * 17, s * 51, -1.2, 14.8, 11.67, rng.randint(5, 17), rng, frontage_distance=33)
    m.box("wet", (0, -30, 0.031), (51, 30, 0.171))
    track(
        m,
        p,
        -36,
        -18,
        apron=1.381,
        span=1.07,
        columns=5,
        keys=("wet",),
        bed="jet",
        bevel=0.009,
        split=0.008,
        rng=rng,
    )
    # The wet ramp bridges the curb under the marquee.
    for s in (-1, 1):
        for a, b in p.bands(-36, -18, 0.8):
            lip = [(p.edge(y, s) + s * 1.304, y, p.elevation(y) - 0.021) for y in (a, b)]
            if s > 0:
                lip.reverse()
            m.slab("wet", [*lip, *[(s * 8, t, h) for _, t, h in lip[::-1]]], -0.173)
        x = s * 7.23
        for i in range(6):
            y = -21.86 - i * 2.574
            m.lathe(
                "vinyl",
                (x, y, 0.067),
                [(0.179, 0.013), (0.19, 0.093), (0.116, 0.217), (0.085, 1.017), (0.043, 1.061)],
            )
            m.hoop("gold", (x, y, 1.044), 0.089, 0.017)
            if i:
                m.cable(
                    "silver", [(x, y + 2.574 * j / 12, 0.967 - 0.431 * sin(pi * j / 12)) for j in range(13)], 0.02
                )
        m.box("vinyl", (s * 15.145, -5, 10.81), (13.91, 28.36, 22.18))
        m.box("slateGlass", (s * 6.942, -19.371, 2.841), (9.748, 0.427, 4.718))
        for i in range(11):
            m.box("bronze", (s * (2.016 + 0.891 * i), -19.617, 2.833), (0.127, 0.114, 4.643))
            m.box(
                "neon" if i % 4 == 2 else "laserBlue",
                (s * (2.017 + 0.891 * i), -19.676, 2.829),
                (0.016, 0.032, 4.547),
            )
        for i in range(4):
            m.box("ink", (s * (2.39 + i * 2.471), -19.791, 7.371), (2.207, 0.481, 3.66))
            for j in range(12):
                m.box(
                    "amberglass" if (i + j) % 5 else "neon",
                    (s * (2.39 + i * 2.471), -20.031, 5.91 + 0.236 * j),
                    (2.07, 0.031, 0.069),
                )
        m.pole("lamp", (s * 1.79, -19.372, 0.693), (s * 1.79, -19.372, 4.974), 0.053)
        m.box("gold", (s * 1.903, -19.27, 2.795), (0.194, 0.21, 4.35))
        # Tubular lighting reflected in the pavement, alternating warm and cool.
        for i in range(4):
            y = -20.51 - i * 3.897
            x = s * (3.98 if i == 0 else 5.163)
            if i > 0:
                m.pole("vinyl", (x, y, 0.171), (x, y, 4.01), 0.051, 0.039)
                m.pole("gold", (x, y, 3.937), (x - 0.87 * s, y, 3.937), 0.047)
                m.box("studio", (x - 0.811 * s, y, 3.826), (0.571, 0.24, 0.137))
                light("Night | walkway", (x - 0.911 * s, y, 3.411), 3.917, color=(1.0, 0.433, 0.161))
                m.lathe("ink", (x - 0.14 * s, y, 0.171), [(0.32, 0.014), (0.43, 0.581), (0.42, 0.678)])
                blades(m, (x - 0.14 * s, y, 0.797), 0.83, rng, stems=44)
            light(
                "Night | shop tint",
                (x * 0.63, y, 2.014),
                5.71,
                color=(0.068, 0.451, 1.61) if s > 0 else (1.516, 0.056, 0.219),
            )
        person("Night | arrival", (s * 4.711, -21.317, 0.406), 0.37 * s, rng, role="porter")
    m.box("vinyl", (0, -5, 13.744), (16.57, 28.36, 16.03))
    m.box("slateGlass", (0, -19.61, 4.94), (9.489, 2.386, 0.46))
    m.box("ink", (0, -19.97, 6.261), (7.641, 0.526, 2.481))
    for i in range(3):
        m.box("laserBlue" if i == 0 else "neon", (0, -20.897, 4.876 + i * 0.097), (9.419, 0.126, 0.041))
    lettering(m, "夜总会", (0, -20.307, 6.247), 1.621, key="neon")
    for i in (-1, 1):
        m.rim("gold", (i * 3.24, -20.324, 6.219), 0.351, 0.013)
        m.rim("neon", (i * 3.24, -20.34, 6.219), 0.283, 0.019)
    light("Night | sign", (0, -21.42, 4.497), 7.38, color=(1.348, 0.038, 0.217))


def decanter(m, x, y, z, key, scale):
    profile = [
        (0.047, 0.002),
        (0.051, 0.019),
        (0.051, 0.191),
        (0.047, 0.232),
        (0.026, 0.262),
        (0.017, 0.278),
        (0.014, 0.342),
        (0.018, 0.349),
        (0.017, 0.359),
    ]
    m.lathe(key, (x, y, z), [(r * scale, h * scale) for r, h in profile], sides=10)
    m.pole("gold", (x, y, z + 0.343 * scale), (x, y, z + 0.377 * scale), 0.018 * scale, sides=8)
    m.pole("linen", (x, y, z + 0.069 * scale), (x, y, z + 0.151 * scale), 0.052 * scale, sides=10)


def nightclub(p, rng):
    m = Model("Neon | high street and marquee")
    city_lights(m, p, rng)
    m.build()
    m = Model("Cellar | mirrored brass ribs and coved light")
    z = 0.74
    m.box("ink", (0, 0.48, z - 0.213), (16.4, 37.51, 0.376))
    m.box("ink", (0, -0.51, 5.57), (16.39, 38.73, 0.784))
    m.box("midnight", (0, 18, 2.793), (16.291, 0.36, 5.42))
    for j in range(36):
        for i in range(13):
            m.panel("waxed", ((i - 6) * 1.246, j - 17.5, z - 0.063), (1.241, 0.994, 0.126), spacing=0.183)
    for s in (-1, 1):
        m.box("midnight", (s * 7.881, 0, 3.07), (1.0, 36.94, 5.27))
        m.box("vinyl", (s * 3.277, -17.964, 2.743), (2.297, 3.061, 5.11))
        m.box("ink", (s * 5.397, -18.636, 2.731), (6.817, 1.446, 4.78))
        for i in range(8):
            y = -15.79 + i * 4.214
            m.box("bronze", (s * 6.77, y, 2.83), (0.982, 0.386, 4.881))
            m.box("gold", (s * 6.24, y, 2.911), (0.173, 0.741, 4.734))
            m.box("neon", (s * 6.117, y, 2.91), (0.091, 0.126, 4.731))
            for k in range(3):
                m.box(("laserBlue", "ink", "neon")[k], (s * 3.13, y + 0.117 * k, 5.164), (6.24, 0.068, 0.041))
            light(
                "Blue and crimson cove",
                (s * 2.241, y, 4.949),
                5.701,
                color=(1.561, 0.033, 0.089) if (i + s) % 3 == 0 else (0.133, 0.151, 1.23),
            )
            for k in range(3):
                m.box("velvet" if k == 2 else "ink", (s * 7.121, y + 0.423 + 1.19 * k, 2.88), (0.497, 1.12, 4.61))
            m.pole("bronze", (s * 3.751, y, 4.371), (s * 3.751, y, 5.291), 0.014)
            m.lathe("ink", (s * 3.751, y, 4.314), [(0.296, 0.031), (0.277, 0.114), (0.083, 0.347), (0.042, 0.413)])
            m.hoop("studio", (s * 3.751, y, 4.353), 0.286, 0.031)
            light("Pendant", (s * 3.711, y, 4.123), 3.216, color=(1.17, 0.56, 0.116))
        sofa(m, s * 4.061, 12.723, z, s, "velvet")
        sofa(m, s * 4.59, -12.1, z, s, "velvet")
        m.box("neon", (s * 3.181, 17.58, 2.83), (0.131, 0.164, 4.57))
    m.build()

    m = Model("Cellar | backlit bottle niches and brass footrest")
    for j in range(6):
        y = -8.25 + j * 2.48
        m.box("vinyl", (4.782, y, z + 0.541), (1.731, 2.471, 1.082))
        m.panel("wet", (4.734, y, z + 1.102), (1.941, 2.474, 0.108), spacing=0.137)
        m.box("bronze", (3.89, y, z + 0.94), (0.082, 2.472, 0.183))
        m.box("laserBlue", (3.834, y, z + 0.867), (0.051, 2.46, 0.052))
        m.pole("gold", (3.627, y - 1.24, z + 0.23), (3.627, y + 1.24, z + 0.23), 0.033)
        m.pole("gold", (3.627, y, z), (3.627, y, z + 0.236), 0.026)
        light("Cellar | floor strip", (3.501, y, z + 0.674), 1.473, color=(0.069, 0.629, 1.94))
        if j != 4:
            m.lathe(
                "bronze",
                (3.517, y + 0.671, z),
                [(0.29, 0.012), (0.247, 0.047), (0.047, 0.116), (0.033, 0.541), (0.137, 0.63)],
            )
            m.cushion("velvet", (3.517, y + 0.671, z + 0.696), (0.291, 0.291, 0.102), sides=21)
            m.hoop("gold", (3.517, y + 0.671, z + 0.677), 0.289, 0.011)
        for i in range(3):
            decanter(
                m,
                4.14,
                y - 0.53 + i * 0.172,
                z + 1.161,
                rng.choice(("jade", "silver", "gold")),
                rng.uniform(0.61, 1.36),
            )
        for h in range(4):
            level = z + 0.253 + 0.874 * h
            m.box("ink", (6.714, y, level), (0.753, 2.474, 0.117))
            m.box("neon" if h % 2 else "laserBlue", (6.379, y, level + 0.029), (0.067, 2.477, 0.069))
            for i in range(8):
                decanter(
                    m,
                    6.539,
                    y - 0.916 + 0.26 * i,
                    level + 0.062,
                    rng.choice(("jade", "tile", "silver", "gold", "blueglass")),
                    rng.uniform(0.67, 1.58),
                )
    for j in range(4):
        y = -8.621 + j * 4.332
        sofa(m, -4.023, y, z, -1, "velvet")
        m.lathe(
            "bronze",
            (-3.041, y, z),
            [(0.366, 0.012), (0.327, 0.076), (0.046, 0.127), (0.06, 0.642), (0.331, 0.731)],
        )
        m.pole("slateGlass", (-3.041, y, z + 0.724), (-3.041, y, z + 0.781), 0.631, sides=26)
        decanter(m, -3.026, y, z + 0.782, "jade", 1.323)
    for i in range(6):
        m.rim(
            "laserBlue" if i % 2 else "neon",
            (0, 17.581 - 0.061 * i, 3.012),
            0.68 + 0.287 * i,
            0.013 + 0.003 * i,
            sides=69,
        )
    for s in (-1, 1):
        light("Back booth | skin light", (s * 0.913, 15.54, z + 2.867), 2.561, color=(1.18, 0.736, 0.438))
    m.build()
    person(
        "Cellar | Gu Changsheng",
        (0.391, 16.68, z),
        -0.367,
        rng,
        finery=True,
        coat="plasterwork",
        trim="ink",
        height=1.807,
    )
    person("Cellar | Chen Huaian", (-0.471, 16.583, z), 1.769, rng, pose="raised", coat="indigo", height=1.761)
    person("Cellar | bartender", (5.952, -5.631, z), -1.561, rng, role="dyer", coat="mulberry", pose="raised")
    for j in range(3):
        person(
            "Cellar | guests",
            (-4.046, -8.591 + j * 4.332, z),
            1.607,
            rng,
            role="porter" if j != 1 else "dyer",
            seated=True,
            coat=("teal", "brocade", "fibre")[j],
        )
