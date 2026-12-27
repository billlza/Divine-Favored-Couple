"""Three different uses of a hall. A gathering at Zhenwu, the reliquary
at Fenjing and the very ordinary mortal school of the Dragon and Tiger.
"""

from math import sin, cos, pi, tau
from company import attendant, gaze_at
from craft import column, roof, lantern, hall, standard, stone_lamp, screen
from garden import valley, tree, fringe
from geometry import Model, track, light
from lettering import lettering
from mountains import watershed
from movement import bind, clip, joint
from stonework import blade, ring_seal, boulder


def rails(m, p, lo, hi, side, apron=1.067, key="white"):
    knots = list(p.bands(lo, hi, 2.473))
    prev = None
    for y in [knots[0][0]] + [b for _, b in knots]:
        x = p.edge(y, side) + side * apron
        z = p.elevation(y)
        m.lathe(
            key,
            (x, y, z),
            [
                (0.171, -0.21),
                (0.16, 0.146),
                (0.123, 0.198),
                (0.109, 0.859),
                (0.134, 0.937),
                (0.127, 1.062),
                (0.036, 1.249),
            ],
            sides=8,
        )
        m.hoop("bronze", (x, y, z + 0.847), 0.111, 0.018, sides=12)
        if prev:
            u, v, h = prev
            for a in (0.17, 0.672, 0.791):
                m.pole(key, (u, v, h + a), (x, y, z + a), 0.061, 0.061, 8)
            for j in range(1, 5):
                f = j / 5
                t = (u + (x - u) * f, v + (y - v) * f, h + (z - h) * f)
                m.pole(key, (*t[:2], t[2] + 0.17), (*t[:2], t[2] + 0.681), 0.042, sides=7)
        prev = x, y, z


def dais(m, z):
    """Raised, open-sided audience hall with a shadowed coffered roof."""
    m.box("jet", (0, 8.7, z - 0.612), (23.2, 36.6, 0.932))
    m.box("quartz", (0, 9.331, z - 0.103), (23.067, 36.396, 0.15))
    for i in range(12):
        for j in range(21):
            u = (i - 5.5) * 1.827
            y = -8.176 + j * 1.711
            m.panel("pale" if i not in (5, 6) else "white", (u, y, z - 0.044), (1.815, 1.699, 0.086), spacing=0.377)
    for s in (-1, 1):
        m.box("bronze", (s * 1.681, 8.81, z + 0.003), (0.071, 35.67, 0.009))
        for j in range(7):
            y = -7.868 + 5.531 * j
            for x in (s * 4.017, s * 9.93):
                column(m, x, y, z, 8.57, 0.344, "ebony", "gold")
                for h in (1.14, 6.749):
                    m.hoop("gold", (x, y, z + h), 0.348, 0.017, sides=22)
                for n in range(5):
                    m.box(
                        "lacquer" if n % 2 else "bronze",
                        (x, y, z + 7.361 + 0.184 * n),
                        (1.013 + 0.336 * n, 0.516, 0.166),
                        pi * 0.5 * (n % 2),
                    )
            if j < 6:
                screen(m, s * 10.103, y + 2.787, z, 5.279, 0.183, 4.27, pi * 0.5, key="elm")
                lantern(m, (s * 3.394, y, z + 4.71), 1.619, "lamp", frame="bronze", illuminated=True, fringe="teal")
            m.box("ebony", (s * 5.101, y, z + 8.383), (10.161, 0.654, 0.427))
            m.box("bronze", (s * 5.101, y, z + 8.173), (10.107, 0.702, 0.061))
        m.box("ebony", (s * 4.017, 9.021, z + 8.418), (0.771, 35.114, 0.472))
        for x in (2.44, 8.36):
            m.box("cedar", (s * x, 9.021, z + 8.57), (0.212, 34.294, 0.274))
        for j in range(11):
            y = -4.671 + j * 2.567
            m.box("ebony", (s * 6.541, y, z + 0.181), (1.437, 1.915, 0.341))
            m.box("teal", (s * 6.541, y, z + 0.371), (1.35, 1.72, 0.091))
            m.cushion("linen", (s * 6.541, y, z + 0.43), (0.728, 0.694, 0.139), sides=17)
    m.box("elm", (0, 26.38, z + 4.176), (22.47, 0.71, 8.579))
    for i in range(12):
        m.box("cedar", ((i - 5.5) * 1.524, 25.911, z + 4.29), (0.094, 0.24, 8.471))
    ring_seal(m, (0, 25.678, z + 4.241), 3.714, key="gold", count=24, vertical=True)
    for i in range(9):
        u = (i - 4) * 0.413
        blade(m, (u, 25.641, z + 5.43 - abs(u) * 0.56), (0, 0.001, -1), scale=2.147, guard="bronze")
    roof(m, (0, 8.107, z + 8.681), 25.467, 39.914, 5.448, colour="celadon", frame="elm", accent="gold")
    m.box("ebony", (0, -8.314, z + 6.961), (6.947, 0.381, 2.148))
    m.box("bronze", (0, -8.541, z + 6.961), (6.825, 0.167, 2.074))
    m.box("teal", (0, -8.657, z + 6.961), (6.693, 0.084, 1.941))
    lettering(m, "真武", (0, -8.727, z + 6.931), 1.536)


def presentation(rng, z):
    # Hands support the reverse and the grip of the same sword. Raising the
    # forearms by an equal angle preserves the two points of contact.
    clip(4.5, (0, 18.239, z + 1.46), 4.93, still=3.06)
    still = (0, 0, 0)
    y = 18.738
    arms = joint(
        "Black scales | both palms",
        (0, y - 0.123, z + 1.253),
        [
            (0, still, (0.91, 0, 0)),
            (0.43, still, (0.932, 0, 0)),
            (1.627, still, (-0.124, 0, 0)),
            (2.12, still, (0.014, 0, 0)),
            (3.28, still, (-0.037, 0, 0)),
            (4.5, still, still),
        ],
    )
    neck = joint(
        "Black scales | the speaker",
        (0, y, z + 1.46),
        [
            (0, still, (0.158, 0, 0.63)),
            (1.46, still, (0.134, 0, 0.034)),
            (2.17, still, (0.339, 0, -0.16)),
            (4.5, still, (0.081, 0, -0.72)),
        ],
    )
    attendant(
        "Chen Huaian | black scales",
        (0, y, z),
        0,
        rng,
        height=1.69,
        role="porter",
        coat="indigo",
        trim="gold",
        together=False,
        writing=True,
        ranked=True,
        wrists={-1: arms, 1: arms},
        neck=neck,
    )
    m = Model("Black scales | silver edge and black chevrons")
    h = z + 1.278
    v = y - 0.448
    blade(
        m, (-0.167, v, h), (1, -0.051, 0.063), scale=1.237, handle="ink", guard="gold", steel="blade", yaw=pi * 0.5
    )
    for j in range(31):
        f = j / 30
        u = -0.131 + 1.086 * f
        d = v - 0.051 * (u + 0.167) - 0.013
        a = h + 0.063 * (u + 0.167)
        w = 0.0351 - 0.0189 * f**1.8
        m.cable(
            "ink",
            [(u, d + 0.001, a - w), (u + 0.027, d - 0.003, a), (u, d + 0.001, a + w)],
            0.0071 - 0.0021 * f,
            sides=6,
        )
        m.cable(
            "silver",
            [(u + 0.004, d - 0.004, a - w), (u + 0.03, d - 0.006, a), (u + 0.004, d - 0.004, a + w)],
            0.00141,
            end_radius=0.00061,
            sides=4,
        )
    m.cushion("jade", (-0.174, v - 0.027, h), (0.033, 0.019, 0.032), sides=19)
    for k in (-1, 1):
        m.cable(
            "verdigris",
            [
                (-0.209, v, h),
                (-0.239, v - 0.002, h + 0.122 * k),
                (-0.191, v + 0.012, h + 0.174 * k),
                (-0.127, v - 0.003, h + 0.196 * k),
                (-0.102, v - 0.004, h + 0.161 * k),
            ],
            0.018,
            end_radius=0.002,
        )
    bind(m.build(), arms)
    light("Black scales | glancing light", (0.39, 17.421, z + 2.268), 2.971, color=(0.69, 1.07, 1.343))

    group = [
        (-2.27, 16.33),
        (-1.819, 17.811),
        (-1.912, 19.039),
        (-1.089, 20.124),
        (1.171, 20.131),
        (2.237, 18.931),
        (1.937, 17.612),
        (2.29, 16.257),
    ]
    for i, (x, y) in enumerate(group):
        height = rng.uniform(1.71, 1.84)
        k = rng.uniform(0.371, 1.24)
        dy = 1 if x < 0 else -1
        ctrl = joint(
            f"Council | reaction {i + 1}",
            (x, y, z + 1.422 * height / 1.69),
            [
                (0, still, (0, 0, dy * 0.367)),
                (k, still, (0, 0, dy * 0.263)),
                (k + 0.742, still, (0, -dy * 0.226, 0)),
                (k + 1.631, still, (0.041, -dy * 0.164, -dy * 0.149)),
                (4.5, still, (0.042, -dy * 0.264, dy * 0.053)),
            ],
        )
        attendant(
            f"Council | elder {i + 1}",
            (x, y, z),
            gaze_at(x, y, (0, 18.214)),
            rng,
            role="porter",
            trim="jade" if i % 2 else "bronze",
            coat=("teal", "brocade", "linen", "ebony")[i % 4],
            together=i % 3 != 0,
            tint="brocade" if i % 3 else "linen",
            ranked=True,
            height=height,
            neck=ctrl,
        )


def zhenwu(p, rng):
    watershed(rng, base=-7, radii=(63, 126, 223), heights=(44, 93, 181), rows=27)
    m = Model("Zhenwu | pine court and approach")
    valley(m, p, -58, 44, rng, apron=2.32)
    track(m, p, -38, -9.1, apron=1.514, columns=5, span=0.647, bed="jet", rng=rng)
    for s in (-1, 1):
        rails(m, p, -36, -9.1, s)
        for i in range(9):
            y = -41 + i * 4.09
            z = p.elevation(y)
            x = p.edge(y, s) + s * rng.uniform(2.67, 6.16)
            tree(
                m,
                (x, y, z - 0.831),
                rng.uniform(6.41, 12.817),
                rng,
                species="pine",
                full=i % 2 == 1,
                fine=i in (3, 6),
            )
            boulder(m, "moss", (x - s * 0.347, y, z - 0.746), (1.46, 1.63, 1.356), rng)
            if i % 2 == 0:
                standard(m, p.edge(y, s) + s * 1.47, y, z, s, height=5.7)
            stone_lamp(
                m, p.edge(y, s) + s * 1.68, y + 1.312, p.elevation(y + 1.312) - 0.186, size=1.423, lit=i % 2 == 0
            )
        hall(m, (s * 21, -21, 3.119), 12.937, 14.626, 5.33, timber="ebony", roof_key="celadon")
    fringe(m, p, -40, -10, rng, left=1.49, right=4.17)
    m.build()
    m = Model("Zhenwu | twin bays and bronze ceiling")
    dais(m, 4.79)
    m.build()
    presentation(rng, 4.79)


def reliquary(m, x, y, z, rng):
    m.lathe(
        "bronze",
        (x, y, z),
        [
            (0.391, 0.002),
            (0.418, 0.041),
            (0.38, 0.112),
            (0.31, 0.137),
            (0.274, 0.182),
            (0.271, 0.238),
            (0.377, 0.311),
            (0.353, 0.37),
        ],
        sides=29,
    )
    for i in range(16):
        a = tau * i / 16
        m.cushion(
            "gold",
            (x + 0.258 * sin(a), y + 0.258 * cos(a), z + 0.396),
            (0.168, 0.061, 0.047),
            yaw=pi * 0.5 - a,
            loops=5,
            sides=11,
        )
    m.lathe(
        "jade",
        (x, y, z + 0.417),
        [(0.219, 0.031), (0.296, 0.067), (0.311, 0.126), (0.341, 0.149), (0.311, 0.149), (0.137, 0.064)],
        sides=22,
    )
    for j in range(19):
        a = j * 2.401
        r = 0.047 * j**0.5
        h = z + 0.567 + 0.047 * (1 - j / 18)
        m.cushion(
            ("linen", "pearl", "gold", "pearl", "enamel")[j % 5],
            (x + sin(a) * r, y + cos(a) * r, h),
            (0.047, 0.051, 0.038 + rng.random() * 0.021),
            loops=5,
            sides=9,
        )
    for i in range(6):
        a = tau * i / 6
        u = x + 0.367 * sin(a)
        v = y + 0.367 * cos(a)
        m.pole("gold", (u, v, z + 0.426), (u, v, z + 1.047), 0.016, 0.024, 9)
    m.lathe(
        "bronze",
        (x, y, z + 1.021),
        [
            (0.45, 0),
            (0.489, 0.031),
            (0.319, 0.106),
            (0.266, 0.184),
            (0.224, 0.274),
            (0.111, 0.316),
            (0.072, 0.417),
            (0.013, 0.63),
        ],
        sides=18,
    )
    for h, r in ((1.048, 0.487), (1.161, 0.284), (1.29, 0.229), (1.443, 0.074)):
        m.hoop("gold", (x, y, z + h), r, 0.021, sides=21)


def kasaya(m, x, y, z):
    # Sew the rice-field pattern into the draped cloth. Every patch shares
    # its edge with the one on the other side of the gold braid.
    for s in (-1, 1):
        m.lathe(
            "bronze",
            (x + 1.127 * s, y, z),
            [(0.21, 0), (0.193, 0.05), (0.053, 0.219), (0.043, 2.437), (0.018, 2.571)],
        )
    m.pole("gold", (x - 1.31, y, z + 2.226), (x + 1.31, y, z + 2.226), 0.038, 0.038, 13)

    def stitch(u, v):
        f = v / 48
        a = u / 52
        wave = 0.051 * sin(37 * a + 0.84 * f) + 0.043 * sin(63 * a - 1.11 * f)
        return (
            x + 1.987 * (a - 0.5) * (1 + 0.071 * f),
            y - 0.123 - 0.147 * f + wave * (0.69 + 0.76 * f) - 0.044 * sin(f * 7.4),
            z + 2.248 - 1.941 * f + 0.151 * f * a + 0.034 * sin(19 * a) * f,
        )

    for j in range(48):
        upper = [m.point(stitch(i, j)) for i in range(53)]
        lower = [m.point(stitch(i, j + 1)) for i in range(53)]
        for i in range(52):
            key = "cerise" if ((i // 8) + (j // 12)) % 2 else "warmred"
            if i < 3 or i >= 49 or j < 2 or j > 44:
                key = "mulberry"
            m.smooth.append(len(m.faces))
            m.face(key, upper[i], lower[i], lower[i + 1], upper[i + 1])
    for j in (0, 1, 2, 12, 24, 36, 45, 46, 48):
        m.cable("gold", [stitch(i, j) for i in range(53)], 0.0088, sides=5)
    for i in (0, 2, 3, 8, 16, 24, 32, 40, 48, 50, 52):
        m.cable("bronze" if i % 8 else "gold", [stitch(i, j) for j in range(49)], 0.011, sides=5)
    for i in range(4, 49, 8):
        for j in range(6, 47, 12):
            u, v, h = stitch(i, j)
            m.rim("gold", (u, v - 0.023, h), 0.047, 0.006, sides=11)
            m.cushion("jade", (u, v - 0.038, h), (0.019, 0.01, 0.033))


def chest(x, y, z, rng, idx, controller=None):
    m = Model(f"Treasury | coffer {idx}")
    m.box("elm", (x, y, z + 0.113), (1.724, 1.079, 0.211))
    for s in (-1, 1):
        m.box("emberwood", (x, y + 0.521 * s, z + 0.435), (1.828, 0.093, 0.741))
        m.box("emberwood", (x + 0.854 * s, y, z + 0.435), (0.094, 0.996, 0.738))
        for k in (-1, 1):
            u = x + 0.842 * k
            m.box("bronze", (u, y + 0.546 * s, z + 0.441), (0.137, 0.147, 0.829))
            for j in range(4):
                m.cushion("gold", (u, y + 0.621 * s, z + 0.143 + 0.18 * j), (0.024, 0.015, 0.026), loops=4, sides=7)
        for h in (0.11, 0.782):
            m.box("gold", (x, y + 0.578 * s, z + h), (1.829, 0.038, 0.041))
        for u in (-0.513, 0.513):
            m.box("bronze", (x + u, y + 0.586 * s, z + 0.432), (0.119, 0.064, 0.713))
    m.rim("gold", (x, y - 0.671, z + 0.611), 0.094, 0.017, sides=17)
    m.box("bronze", (x, y - 0.598, z + 0.687), (0.163, 0.083, 0.274))
    m.box("ink", (x, y - 0.637, z + 0.607), (0.024, 0.013, 0.049))
    for i in range(8):
        for j in range(5):
            u = x + (i - 3.5) * 0.199 + rng.uniform(-0.04, 0.04)
            v = y + (j - 2) * 0.182 + rng.uniform(-0.02, 0.02)
            scale = rng.uniform(0.477, 0.715)
            m.put(
                rng.choice(("enamel", "edge", "jade", "luminous")),
                (u, v, z + 0.207),
                (rng.uniform(-0.26, 0.26), rng.uniform(-0.21, 0.21), 1),
                [(0.087, 0), (0.091, 0.59 * scale), (0.081, 0.84 * scale), (0.009, scale)],
                sides=6,
            )
    m.build()
    light("Spirit crystals", (x, y - 0.414, z + 1.106), 1.013, color=(0.12, 1.031, 1.617))
    cap = Model(f"Treasury | coffer lid {idx}")
    cap.box("elm", (x, y, z + 0.884), (1.823, 1.129, 0.137))
    for u in (-0.866, -0.513, 0.513, 0.866):
        cap.box("bronze", (x + u, y, z + 0.893), (0.117, 1.169, 0.192))
    for s in (-1, 1):
        cap.box("gold", (x, y + s * 0.568, z + 0.942), (1.824, 0.036, 0.038))
    ring_seal(cap, (x, y, z + 0.981), 0.391, count=9, key="bronze")
    m = cap.build()
    if controller:
        bind(m, controller)


def vault(p, rng):
    z = 1.17
    clip(3.75, (0, 23, z + 0.73), 4.11, still=3.1)
    m = Model("Fenjing | a descending passage and the amber treasury")
    track(m, p, -34, -16, apron=2.21, span=0.793, columns=5, keys=("old", "sand"), bed="ebony", rng=rng)
    m.box("midnight", (0, -4, 10.971), (26.147, 67.37, 1.66))
    m.box("jet", (0, -34.241, 5.917), (24.91, 0.32, 9.12))
    m.box("elm", (0, 27.713, 5.109), (23.871, 0.77, 10.432))
    for j in range(8):
        m.box("ebony", (-10.5 + 3 * j, 5.978, z - 0.273), (3.0, 44.1, 0.474))
        for k in range(24):
            m.panel(
                "old" if j not in (3, 4) else "sand",
                (-10.5 + 3 * j, -15.081 + 1.836 * k, z - 0.051),
                (2.991, 1.829, 0.094),
                spacing=0.313,
            )
    for s in (-1, 1):
        m.box("brick", (s * 10.641, -3.488, 5.314), (0.371, 66.734, 10.767))
        for i in range(12):
            y = -31.331 + i * 5.048
            base = p.elevation(y)
            x = s * 5.873
            column(m, x, y, base, 10.244 - base, radius=0.36, timber="emberwood")
            for j in range(4):
                h = 8.634 + 0.327 * j
                m.box("bronze" if j % 2 else "ebony", (x, y, h), (0.72 + 0.367 * j, 1.174 + 0.43 * j, 0.293))
            m.box("ebony", (s * 5.211, y, 9.811), (10.46, 0.547, 0.396))
            m.box("gold", (s * 5.211, y - 0.057, 9.597), (10.417, 0.447, 0.043))
            lantern(m, (s * 5.156, y, base + 3.546), 1.54, "lamp", illuminated=True)
            for j in range(4):
                h = base + 0.381 + j * 1.219
                m.box("elm", (s * 9.507, y, h), (1.374, 5.19, 0.187))
                for k in range(5):
                    u = y - 1.978 + 0.987 * k
                    m.lathe(
                        "bronze" if (i + j + k) % 4 else "gold",
                        (s * 9.361, u, h + 0.097),
                        [
                            (0.163, 0),
                            (0.213, 0.11),
                            (0.346, 0.317),
                            (0.316, 0.49),
                            (0.16, 0.611),
                            (0.091, 0.823),
                            (0.017, 0.921),
                        ],
                        sides=10,
                    )
        for j in range(8):
            y = -30.473 + j * 6.71
            stone_lamp(m, s * 4.192, y, p.elevation(y) - 0.134, lit=True)
        m.box("ink", (s * 5.567, -20.41, 4.881), (6.06, 0.681, 9.801))
        m.box("emberwood", (s * 2.73, -20.91, 5.641), (0.473, 1.331, 8.491))
        for i in range(17):
            m.box("bronze", (s * (2.783 + i * 0.427), -20.841, 5.512), (0.119, 0.293, 9.242))
        m.box("bronze", (s * 4.477, -21.08, 4.011), (0.651, 0.261, 0.627))
        m.rim("gold", (s * 4.477, -21.293, 3.88), 0.236, 0.051)
    m.box("gold", (0, -20.886, 8.877), (11.913, 0.611, 0.336))
    m.build()

    m = Model("Fenjing | saffron garment, reliquaries and lotus feet")
    for s in (-1, 1):
        for i in range(4):
            y = -14.63 + i * 2.311
            x = s * (3.94 if s > 0 else 4.794)
            m.box("ebony", (x, y, z + 0.423), (1.247, 1.861, 0.833))
            m.box("gold", (x, y, z + 0.813), (1.287, 1.899, 0.032))
            reliquary(m, x, y, z + 0.849, rng)
            light("Reliquary", (x - s * 0.523, y - 0.661, z + 1.676), 0.949, color=(1.091, 0.673, 0.139))
    for i in range(3):
        kasaya(m, -4.83, 0.327 + i * 1.839, z)
    for i in range(5):
        kasaya(m, 4.628, -4.181 + i * 2.192, z)
    for x in (-6.0, 0, 6.0):
        ring_seal(m, (x, 27.271, z + 4.311), 2.698, key="gold", vertical=True, count=18)
    m.build()
    for idx, (x, y) in enumerate(
        ((0.136, 23.037), (-3.64, 19.871), (3.741, 20.016), (-2.46, 24.441), (2.691, 24.637))
    ):
        delay = idx * 0.43
        zero = (0, 0, 0)
        lid = joint(
            f"Open coffer {idx}",
            (x, y + 0.574, z + 0.83),
            [
                (delay, zero, zero),
                (0.19 + delay, zero, (-0.056, 0, 0)),
                (0.86 + delay, zero, (-1.836, 0, 0)),
                (1.06 + delay, zero, (-1.637, 0, 0)),
                (1.46 + delay, zero, (-1.693, 0, 0)),
            ],
        )
        chest(x, y, z, rng, idx, lid)
    attendant(
        "Chen Huaian | search",
        (-1.09, 22.843, z),
        1.497,
        rng,
        role="porter",
        height=1.69,
        coat="indigo",
        trim="gold",
        ranked=True,
        writing=True,
    )


def practice_post(m, x, y, z, angle, rng):
    # A pegged elm post with straw ties, scars in the lacquer and uneven arms.
    m.lathe("grey", (x, y, z), [(0.267, 0), (0.292, 0.109), (0.244, 0.153), (0.16, 0.21)], sides=8)
    m.lathe(
        "cedar",
        (x, y, z),
        [(0.127, 0.11), (0.114, 0.79), (0.126, 1.087), (0.129, 1.701), (0.108, 1.763)],
        sides=12,
        irregular=0.031,
    )
    for a, h in ((-1.214, 0.581), (-0.74, 1.286), (0.58, 1.449)):
        u = x + 0.558 * sin(angle + a)
        v = y - 0.558 * cos(angle + a)
        m.pole("elm", (x, y, z + h), (u, v, z + h + 0.094), 0.042, 0.031, 10)
    for h in (0.27, 0.87, 1.098, 1.618):
        for i in range(6):
            m.hoop("hemp" if i else "ink", (x, y, z + h + 0.017 * i), 0.13, 0.011, sides=15)
    for j in range(20):
        a = rng.uniform(-1.03, 1.06)
        h = rng.uniform(0.81, 1.62)
        m.cable(
            "ink",
            [(x + 0.128 * sin(a + 0.076 * i), y - 0.128 * cos(a + 0.076 * i), z + h + 0.009 * i) for i in range(4)],
            0.00291,
            end_radius=0.00131,
            sides=4,
        )


def water_jars(m, x, y, z, rng):
    for j in range(3):
        v = y + 0.936 * j
        m.lathe(
            "ochre",
            (x, v, z),
            [
                (0.208, 0),
                (0.312, 0.134),
                (0.436, 0.539),
                (0.396, 0.711),
                (0.327, 0.854),
                (0.354, 0.914),
                (0.314, 0.923),
                (0.279, 0.871),
                (0.321, 0.68),
            ],
            sides=17,
        )
        m.hoop("bronze", (x, v, z + 0.862), 0.316, 0.014, sides=23)
        m.pole("pond", (x, v, z + 0.641), (x, v, z + 0.721), 0.318, sides=26)
        m.cushion("cedar", (x + 0.14, v + 0.011, z + 0.769), (0.159, 0.091, 0.054))
        m.cable(
            "cedar",
            [
                (x + 0.171, v, z + 0.772),
                (x + 0.351, v + 0.117, z + 0.917),
                (x + 0.469, v + 0.16, z + 0.96 + rng.uniform(0.02, 0.09)),
            ],
            0.031,
            end_radius=0.016,
        )


def training_yard(m, p, rng):
    z = 2.11
    valley(m, p, -59, 37, rng, rise=3.1, apron=9.1)
    track(m, p, -42, -15.11, columns=4, apron=1.071, span=0.866, bed="earth", keys=("old", "sand", "old"), rng=rng)
    m.box("earth", (0, 4.81, z - 0.637), (38.947, 40.3, 0.961))
    for i in range(21):
        for j in range(29):
            x = (i - 10) * 1.35
            y = -14.38 + 1.38 * j
            m.panel(rng.choice(("old", "old", "sand")), (x, y, z - 0.073), (1.336, 1.369, 0.144), spacing=0.271)
    for s in (-1, 1):
        for i in range(7):
            y = -46.15 + i * 4.149
            x = p.edge(y, s) + s * rng.uniform(1.416, 6.094)
            tree(
                m,
                (x, y, p.elevation(y) - 0.497),
                rng.uniform(4.893, 8.71),
                rng,
                species="maple" if i % 4 == 0 else "pine",
                full=i % 2 == 0,
                fine=i == 4,
            )
        fringe(m, p, -43, -21, rng, left=1.178, right=3.46, scale=0.357)
        for k in range(4):
            x = s * (7.329 + 1.74 * k)
            tree(
                m,
                (x, -17.69, p.elevation(-18) - 0.87),
                rng.uniform(5.491, 11.2),
                rng,
                species="maple" if k == 1 else "pine",
                full=False,
            )
        for i in range(5):
            y = -11.269 + i * 5.98
            hall(m, (s * 16.11, y, z), 6.71, 5.379, 3.241, aged=True, gate=True)
            if i % 2:
                tree(m, (s * 11.51, y + 2.169, z), rng.uniform(6.18, 8.94), rng, species="willow", fine=i == 1)
        m.box("putty", (s * 10, -18.109, z + 1.23), (14.0, 0.461, 2.923))
        roof(m, (s * 10, -18.109, z + 2.719), 14.636, 1.061, 0.44, frame="elm")
        for i in range(3):
            y = -11.671 + 5.906 * i
            for k in range(3):
                practice_post(m, s * (5.046 + 1.92 * k), y + 0.379 * k, z, s * 0.621, rng)
        standard(m, s * 3.911, -19.06, z - 0.147, s, cloth="scroll", height=3.923, span=1.31)
        for a in (-1, 1):
            x = s * 2.534
            v = -18 + a * 1.94
            column(m, x, v, z - 0.16, 4.851, 0.171, "cedar")
        water_jars(m, s * 8.916, 7.638, z, rng)
        m.box("elm", (s * 6.61, 12.477, z + 0.703), (5.017, 0.216, 0.194))
        for k in range(8):
            blade(
                m,
                (s * (4.561 + 0.587 * k), 12.223, z + 1.091),
                (0, 0.146, -1),
                scale=1.043,
                guard="ink",
                handle="hemp",
                steel="cedar" if k % 3 else "blade",
            )
        for k in (-1, 1):
            m.box("elm", (s * 6.61 + k * 2.116, 12.477, z + 0.544), (0.147, 0.14, 1.073))
            m.box("cedar", (s * 6.61 + k * 2.116, 12.477, z + 0.088), (0.153, 1.093, 0.169))
        for i in range(243):
            y = rng.uniform(-12, 14)
            x = s * rng.uniform(4.11, 13.01)
            m.cushion(
                rng.choice(("wheat", "autumn", "bud")),
                (x, y, z + 0.006),
                (0.064, 0.019, 0.006),
                yaw=rng.random() * pi,
                sides=5,
                loops=3,
            )
    for y in (-19.94, -16.06):
        m.box("ebony", (0, y, z + 4.544), (6.7, 0.297, 0.34))
        for i in range(23):
            m.box("cedar", ((i - 11) * 0.286, y, z + 4.369), (0.103, 0.364, 0.349))
    roof(m, (0, -18, z + 4.721), 8.911, 6.279, 1.76, frame="cedar")
    m.box("elm", (0, -20.136, z + 4.24), (4.273, 0.26, 1.276))
    m.box("ebony", (0, -20.294, z + 4.241), (4.143, 0.071, 1.158))
    lettering(m, "龙虎剑宗", (0, -20.363, z + 4.226), 0.849, key="linen")
    hall(m, (0, 22.182, z - 0.061), 18.873, 13.763, 4.819, gate=True, aged=True)
    for x in (-11.54, 0, 11.54):
        hall(m, (x, 32.187, z - 0.704), 10.643, 6.38, 4.11, aged=True)


def tiger_sword(p, rng):
    watershed(rng, centre=(0, -10), radii=(64, 134, 219), heights=(24, 51, 108), columns=279, rows=23)
    m = Model("Dragon and Tiger | scarred posts and practice swords")
    training_yard(m, p, rng)
    m.build()
    for i, (x, y) in enumerate(((1.507, 2.49), (2.829, 3.019), (1.823, 4.882))):
        attendant(
            f"Outer yard | menial {i + 1}",
            (x, y, 2.11),
            gaze_at(x, y, (-2.671, 1.87)),
            rng,
            role="porter",
            together=i == 2,
            coat=("fibre", "brocade", "linen")[i],
            height=1.721 + i * 0.042,
            trim="indigo",
        )
    for s in (-1, 1):
        light("Afternoon | reflected from paving", (s * 1.879, 24.934, 4.386), 1.614, color=(1.071, 0.831, 0.672))
    clip(5.25, (0, 26.416, 3.31), 2.08, still=4.66)
    z = 2.049
    static = (0, 0, 0)
    # She looks down at her hands, then back to the teacher. The two sleeves
    # rise a few frames apart, with enough slack for a restrained salute.
    x, y = 0.474, 26.237
    yaw = -0.591
    nod = joint(
        "Luo Chenxi | a question",
        (x, y, z + 1.442),
        [
            (0, static, (0.169, 0.151, 0.047)),
            (1.09, static, (0.237, 0.166, 0.04)),
            (1.87, static, (-0.071, -0.046, -0.31)),
            (2.737, static, (0.012, 0, -0.39)),
            (3.907, static, (0.331, 0.189, -0.267)),
            (5.25, static, (0.071, 0.023, -0.337)),
        ],
    )
    wrists = {}
    for side in (-1, 1):
        u = side * 0.265 * cos(yaw) + 0.077 * sin(yaw)
        v = side * 0.265 * sin(yaw) - 0.077 * cos(yaw)
        wrists[side] = joint(
            f"Luo Chenxi | salute {side}",
            (x + u, y + v, z + 1.101),
            [
                (0, static, (0.661, 0.339, 0)),
                (2.43 + side * 0.071, static, (0.637, 0.324, 0.019 * side)),
                (3.34 + side * 0.13, static, (-0.291, -0.123, 0)),
                (3.897, static, (-0.171, -0.084, 0.031 * side)),
                (5.25, static, (-0.143, -0.038, 0)),
            ],
        )
    attendant(
        "Luo Chenxi | at the bench",
        (x, y, z),
        yaw,
        rng,
        coat="linen",
        trim="teal",
        role="dyer",
        together=True,
        neck=nod,
        wrists=wrists,
        height=1.69,
    )
    neck = joint(
        "Visitor | reply",
        (-0.437, 26.377, z + 1.526),
        [
            (0, static, (0, 0.143, 0.357)),
            (1.39, static, (0.036, 0.104, 0.184)),
            (3.317, static, (-0.013, -0.069, 0.261)),
            (5.25, static, (0.038, 0.116, 0.31)),
        ],
    )
    attendant(
        "Chen Huaian | Zhang Mengchu's appearance",
        (-0.437, 26.377, z),
        0.867,
        rng,
        role="porter",
        height=1.79,
        coat="indigo",
        trim="linen",
        together=False,
        neck=neck,
    )
