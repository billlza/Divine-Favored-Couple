"""A failing internet cafe on Earth, from the sign to the broken wall upstairs."""

from math import cos, sin, tau
from bureau import terminal
from earth import block
from geometry import Model, light
from lettering import lettering


def chair(m, x, y, z, a):
    def at(u, v, h):
        return (x + u * cos(a) - v * sin(a), y + u * sin(a) + v * cos(a), z + h)

    m.cushion("vinyl", at(0, 0, 0.447), (0.329, 0.283, 0.066), loops=5, sides=13, yaw=a)
    m.pole("iron", at(0, 0, 0.121), at(0, 0, 0.423), 0.045)
    m.box("slateGlass", at(0, -0.276, 0.818), (0.61, 0.088, 0.724), a)
    m.cushion("vinyl", at(0, -0.213, 0.941), (0.263, 0.061, 0.281), loops=6, sides=12, yaw=a)
    for s in (-1, 1):
        m.pole("iron", at(s * 0.29, -0.13, 0.384), at(s * 0.29, -0.09, 0.682), 0.022)
        m.box("vinyl", at(0.29 * s, 0, 0.676), (0.047, 0.341, 0.049), a)
    for j in range(5):
        b = tau * j / 5 + a
        u, v = 0.283 * cos(b), 0.283 * sin(b)
        m.pole("jet", at(0, 0, 0.153), at(u, v, 0.093), 0.027)
        m.cushion("ink", at(u, v, 0.052), (0.061, 0.046, 0.053), loops=4, sides=7)


def cafe_front(m, p, rng):
    m.panel("wet", (0, -35, -0.021), (73, 28, 0.308), spacing=1.041)
    for side in (-1, 1):
        m.box("vinyl", (side * 5.721, -26.636, 2.043), (8.267, 0.271, 3.962))
        m.box("slateGlass", (side * 5.621, -26.827, 2.13), (7.931, 0.16, 2.61))
        for j in range(8):
            m.box("iron", (side * (1.733 + 1.116 * j), -26.947, 2.127), (0.074, 0.093, 2.716))
        for h in (0.847, 1.796, 3.391):
            m.box("ink", (side * 5.709, -26.924, h), (7.96, 0.071, 0.094))
        m.box("ink", (side * 1.462, -26.83, 1.706), (0.146, 0.33, 2.93))
        m.pole("iron", (side * 1.371, -27.001, 1.179), (side * 1.371, -27.001, 1.885), 0.029, sides=8)
        m.box("ink", (side * 1.458, -26.124, 1.703), (0.092, 1.543, 2.939))
        for j in range(6):
            block(
                m,
                side * (23.91 + 17.746 * (j % 2)),
                -31 + 19.41 * (j // 2),
                -0.247,
                13.741,
                14.913,
                6 + j % 4,
                rng,
                frontage_distance=19,
            )
        for j in range(7):
            m.box("linen", (side * (1.631 + 2.083 * j), -38, 0.141), (0.371, 5.346, 0.013))
    for j in range(4):
        block(m, -31 + j * 18.67, -56, -0.279, 15.2, 14.541, 7, rng, frontage_distance=18)
    for a, b in p.bands(-28.23, -24, 0.319):
        corners = [(side * 1.591, y, p.elevation(y)) for side, y in ((-1, a), (1, a), (1, b), (-1, b))]
        m.slab("wornWall", corners, 0.019, bevel=0.009)
    m.box("vinyl", (0, -26.83, 3.931), (19.69, 0.393, 1.604))
    m.box("indigo", (0, -27.09, 3.794), (5.317, 0.138, 1.19))
    lettering(m, "龙腾网吧", (0, -27.217, 3.809), 0.904, key="neon")
    for h in (3.189, 4.404):
        m.box("laserBlue", (0, -27.141, h), (7.116, 0.037, 0.036))
    for j in range(11):
        m.box("wornWall", (-9.8 + j * 1.968, -26.62, 7.777), (1.958, 0.53, 6.331))
    for x in (-1.793, 1.793):
        light("Sign | pavement reflection", (x, -27.379, 3.7), 3.416, color=(1.0, 0.044, 0.136))


def downstairs(m, rng):
    z = 0.524
    m.panel("carpetTile", (0, -16.42, z - 0.147), (19.47, 15.61, 0.294), spacing=0.671)
    m.box("wornWall", (0, -17.94, 4.061), (19.53, 17.611, 0.189))
    for s in (-1, 1):
        m.box("wornWall", (s * 9.623, -10.49, 2.31), (0.197, 33.31, 5.641))
        m.box("wornWall", (s * 5.931 - 0.437, -9.164, 2.283), (7.851, 0.191, 3.649))
        for j in range(6):
            x = s * 4.351
            y = -24 + j * 2.667
            m.box("iron", (x, y, 3.673), (4.527, 0.23, 0.147))
            if (j + s) % 3 == 0:
                m.box("office", (x, y, 3.584), (3.12, 0.16, 0.051))
                light("Ceiling | fluorescent", (x, y, 3.363), 1.031, color=(0.476, 0.657, 0.934))
    active = 0
    for row in range(5):
        y = -23.143 + row * 2.634
        for j in range(6):
            # Leave the stair approach open. Keep desks, chairs and their
            # monitor lights in the same local frame on each side.
            x = (j - 2.5) * 2.186 + (1.53 if j >= 3 else -1.94)
            on = ((row * 6 + j) * 11) % 30 < 15
            if on:
                active += 1
            station = Model(f"Terminal {1 + row * 6 + j:02} | {'active' if on else 'off'}")
            terminal(station, x, y, z, rng, burnt=False, powered=on)
            chair(station, x + rng.uniform(-0.23, 0.231), y - rng.uniform(0.896, 1.28), z, rng.uniform(-0.44, 0.49))
            if on:
                light("Monitor | reflected blue", (x, y - 0.412, z + 1.13), 0.517, color=(0.196, 0.793, 1.0))
            # A curved headset, paired cups on the chair, and a coiled cord.
            if j % 2:
                station.cable(
                    "ink",
                    [
                        (
                            x + 0.39 + 0.147 * cos(a * 0.5 * tau / 21),
                            y - 0.264,
                            z + 0.917 + 0.243 * sin(a * 0.5 * tau / 21),
                        )
                        for a in range(22)
                    ],
                    0.014,
                )
                for side in (-1, 1):
                    station.cushion(
                        "vinyl",
                        (x + 0.391 + 0.133 * side, y - 0.264, z + 0.93),
                        (0.034, 0.067, 0.066),
                        loops=4,
                        sides=9,
                    )
                station.cable(
                    "ink",
                    [
                        (
                            x + 0.481 + 0.067 * cos(0.46 * i),
                            y - 0.189 + 0.071 * sin(0.46 * i),
                            z + 0.865 + 0.001 * i,
                        )
                        for i in range(29)
                    ],
                    0.0037,
                )
            station.build()
    if active != 15:
        raise ValueError(f"Expected 15 monitor lights, counted {active}")


def passage(m, p):
    for a, b in p.bands(-9, 2, 0.318):
        y = (a + b) / 2
        z = p.elevation(y)
        m.box("wornFloor", (-0.437, y, z - 0.171), (4.052, b - a + 0.005, 0.342))
        m.box("iron", (-0.437, a + 0.016, z - 0.015), (3.958, 0.033, 0.032))
    for s in (-1, 1):
        x = -0.437 + s * 1.914
        for j in range(15):
            d = -9 + j * 11 / 14
            h = p.elevation(d)
            m.pole("iron", (x, d, h - 0.061), (x, d, h + 1.197), 0.032, sides=7)
            if j:
                prev = -9 + (j - 1) * 11 / 14
                z0 = p.elevation(prev)
                for dz in (0.537, 1.156):
                    m.pole("iron", (x, prev, z0 + dz), (x, d, h + dz), 0.036, sides=7)
        m.box("wornWall", (x + s * 0.417, -3.39, 4.27), (0.391, 12.41, 9.487))
        for d in (-7.12, -3.9, -0.41):
            m.box("redlamp", (x + s * 0.181, d, p.elevation(d) + 0.471), (0.034, 0.226, 0.127))
        light("Stairwell | reflected red", (x, -4.17, p.elevation(-4.17) + 1.43), 0.671, color=(1.0, 0.23, 0.11))
    m.box("wornWall", (0, -3.68, 9.02), (8.31, 12.22, 0.143))


def spider(x, y, z, rng):
    """All eight tarsi have their own plant on the floor. The two feelers
    above them reach first. Leg segments meet at separate raised knees.
    """
    from mathutils import Vector
    from company import face
    from movement import joint, bind

    center = Vector((x, y, z + 1.164))
    rest = (0, 0, 0)
    a = 0.643

    def at(u, v, h):
        return center + Vector((u * cos(a) - v * sin(a), v * cos(a) + u * sin(a), h))

    chest = Model("Human-faced spider | carapace")
    chest.cushion("shellBlack", center, (0.771, 0.854, 0.667), yaw=a, loops=16, sides=29)
    chest.cushion("chitin", at(0, 0.865, 0.179), (0.946, 1.316, 0.998), yaw=a, loops=17, sides=33)
    for side in (-1, 1):
        for j in range(6):
            t = j / 5
            chest.cable(
                "lapis",
                [
                    at(side * (0.586 - 0.241 * t), 0.713 + 1.23 * t, 0.723),
                    at(side * (0.758 - 0.211 * t), 0.673 + 1.26 * t, 0.407),
                    at(side * (0.813 - 0.133 * t), 0.53 + 1.326 * t, 0.113),
                ],
                0.051,
                end_radius=0.006,
            )
        for j in range(4):
            root = at(side * 0.471, -0.507 + j * 0.319, -0.076)
            knee = at(
                side * (1.23 + 0.593 * sin(0.526 * tau * j / 3)), -1.268 + 0.913 * j, 0.817 + 0.425 * sin(j * 1.439)
            )
            ankle = at(side * (1.947 + 0.413 * sin(j)), -1.816 + 1.38 * j, -0.643)
            toe = at(side * (2.207 + 0.366 * sin(j)), -2.113 + 1.431 * j, -1.162)
            leg = Model(f"Spider | leg {side:+} {j}")
            for k, (u, v) in enumerate(((root, knee), (knee, ankle), (ankle, toe))):
                r = (0.141, 0.116, 0.061)[k]
                leg.cable(
                    "chitin",
                    (u, u.lerp(v, 0.157), u.lerp(v, 0.77), v),
                    r,
                    end_radius=(0.109, 0.059, 0.003)[k],
                    sides=12,
                )
                leg.cushion("shellBlack", u, (r * 1.229, r * 1.227, r * 1.149), loops=7, sides=13)
                if k < 2:
                    for step in (0.09, 0.742, 0.793):
                        leg.pole(
                            "lapis" if step < 0.78 else "obsidian",
                            u.lerp(v, step),
                            u.lerp(v, step + 0.041),
                            r * (1.06 - 0.21 * step),
                            sides=12,
                        )
                    for q in range(14):
                        t = rng.uniform(0.14, 0.81)
                        bristle = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized()
                        leg.pole(
                            "ink",
                            u.lerp(v, t),
                            u.lerp(v, t) + r * bristle * rng.uniform(1.21, 1.73),
                            0.008,
                            0.001,
                            sides=4,
                        )
            # Slight rotation about the planted toe flexes the proximal joint
            # inside the shell, without sliding the lower end of each leg.
            keys = []
            for k in range(19):
                t = k / 3
                angle = 0.038 * sin(t * 3.0 + 1.467 * j + side) * sin(t * 0.5) ** 2
                keys.append((t, rest, (0, 0, angle)))
            bind(leg.build(), joint(f"Tarsus {side:+} {j}", toe, keys))
        palp = Model(f"Spider | feeler {side:+}")
        base = at(0.373 * side, -0.563, -0.073)
        elbow = at(0.817 * side, -1.371, 0.259)
        palp.cable(
            "shellBlack",
            [base, elbow, at(0.671 * side, -1.73, 0.196), at(0.414 * side, -1.817, -0.134)],
            0.143,
            end_radius=0.016,
            sides=13,
        )
        sweep = joint(
            f"Palp {side:+}",
            base,
            [
                (0, rest, rest),
                (0.89, rest, (0.113, -0.083 * side, -0.04)),
                (1.713, rest, (-0.434, 0.441 * side, 0.139)),
                (2.64, rest, (-0.352, 0.413 * side, 0.106)),
                (3.638, rest, (0.184, -0.136 * side, 0.16)),
                (5.13, rest, (-0.185, 0.093 * side, 0.091)),
                (6, rest, rest),
            ],
        )
        bind(palp.build(), sweep)
    chest.build()
    throat = at(0, -0.628, 0.141)
    tilt = joint(
        "Spider | human face",
        throat,
        [
            (0, rest, (0.116, 0, 0)),
            (1.064, rest, (0.019, -0.064, 0.069)),
            (1.754, rest, (-0.237, 0.154, 0.131)),
            (3.29, rest, (-0.068, 0.01, 0.134)),
            (4.071, rest, (0.147, 0.119, -0.149)),
            (5.32, rest, (-0.12, 0.113, 0.071)),
            (6, rest, (0.038, 0.023, 0.047)),
        ],
    )
    cap = Model("Spider | crown")
    eyes = Model("Spider | gaze")
    face(cap, "dyer", eyes, 0, rng, topknot=False)
    for m in (cap, eyes):
        obj = m.build()
        obj.location = at(0, -0.727, 0.151)
        obj.rotation_euler.z = a
        obj.scale = (3.61,) * 3
        bind(obj, tilt)


def survivor(m, x, y, z, rng):
    from civilian import person
    from company import support_hand
    from movement import joint, bind

    rest = (0, 0, 0)
    yaw = -0.814

    def at(u, v, h):
        return (x + u * cos(yaw) - v * sin(yaw), y + u * sin(yaw) + v * cos(yaw), z + h)

    m.box("wornWall", at(0, 0.044, 0.196), (0.731, 0.697, 0.426), yaw)
    neck = joint(
        "Longteng | lift his head",
        at(0, 0, 1.019),
        [
            (0, rest, (0.34, 0.417, -0.031)),
            (0.69, rest, (0.369, 0.403, -0.12)),
            (1.735, rest, (0.083, 0.137, -0.123)),
            (2.57, rest, (-0.159, -0.138, -0.322)),
            (3.38, rest, (-0.173, -0.209, -0.274)),
            (4.483, rest, (-0.143, -0.109, -0.35)),
            (5.37, rest, (0.174, 0.21, -0.143)),
            (6, rest, (0.076, 0.113, -0.186)),
        ],
    )
    person(
        "Longteng | bearded man",
        (x, y, z),
        yaw,
        rng,
        role="porter",
        coat="mulberry",
        trim="vinyl",
        pose="brace",
        seated=True,
        neck=neck,
    )
    beard = Model("Longteng | whiskers")
    for i in range(253):
        u = rng.uniform(-0.079, 0.079)
        f = 1 - abs(u) / 0.079
        offset = 0.043 + 0.046 * f
        h = 1.162 - 0.081 * f + rng.uniform(-0.006, 0.022)
        beard.cable(
            rng.choice(("hair", "ink", "hair")),
            [
                at(u, -offset + 0.017, h),
                at(u * 0.986, -offset - 0.009, h - 0.024),
                at(u * 0.849 + rng.uniform(-0.003, 0.003), -offset - 0.012, h - 0.034 - 0.024 * f),
            ],
            0.0026,
            end_radius=0.00063,
            sides=4,
        )
    bind(beard.build(), neck)
    blade = Model("Longteng | checked machete")
    center = support_hand()[3]
    a, b = center.x, center.y
    blade.pole("ebony", at(a, b, 0.491), at(a, b, 0.803), 0.01446, sides=20)
    for gap in range(10):
        blade.pole("iron", at(a, b, 0.511 + gap * 0.027), at(a, b, 0.519 + gap * 0.027), 0.01455, sides=20)
    blade.pole("bronze", at(a - 0.079, b, 0.472), at(a + 0.126, b, 0.472), 0.019, sides=13)
    last = None
    for h, lo, hi in (
        (0.002, -0.04, -0.035),
        (0.073, -0.042, 0.089),
        (0.13, -0.042, 0.106),
        (0.371, -0.042, 0.093),
        (0.457, -0.042, 0.067),
    ):
        row = [
            blade.point(at(a + u, b + v, h))
            for u, v in ((lo, -0.011), (hi - 0.023, -0.011), (hi, -0.003), (hi - 0.026, 0.011), (lo, 0.011))
        ]
        if last:
            for k in range(5):
                blade.face("silver" if k == 2 else "blade", last[k - 1], last[k], row[k], row[k - 1])
        else:
            blade.face("iron", *reversed(row))
        last = row
    blade.face("blade", *last)
    # Two long fissures run in from the sharpened edge. Shorter branches
    # follow the grinding lines, thinning before they meet the spine.
    for i, h in enumerate((0.104, 0.145, 0.234, 0.262, 0.347, 0.398)):
        start = 0.069 if i in (0, 4, 5) else 0.083
        end = rng.uniform(-0.037, -0.006) if i in (1, 3) else rng.uniform(0.012, 0.04)
        slope = rng.uniform(-0.44, 0.516)
        # These lines sit on the broad, flat face, short of the bevel.
        crack = []
        for j in range(9):
            u = j / 8
            xx = 0.661 * start + (end - 0.661 * start) * u
            hh = h + (xx - 0.661 * start) * slope + 0.0071 * rng.uniform(-1, 1)
            crack.append((xx, hh))
        blade.cable(
            "ink",
            [at(a + xx, b - 0.0114, hh) for xx, hh in crack],
            0.0024 if i in (1, 3) else 0.0012,
            end_radius=0.00049,
            sides=5,
        )
        for j in (2, 5):
            xx, hh = crack[j]
            fork = 1 if (i + j) % 2 else -1
            path = [at(a + xx, b - 0.0115, hh)]
            for k in range(3):
                xx += rng.uniform(-0.011, 0.002)
                hh += fork * rng.uniform(0.002, 0.009)
                path.append(at(a + xx, b - 0.0117, hh))
            blade.cable("ink", path, 0.00111, end_radius=0.00029, sides=4)
    blade.build()
    # The camera studies the fractured edge and the gripping hand.
    from inspections import examine

    examine("blade", at(0.719, -1.479, 0.783), at(a, -0.3339, 0.237), 53.41)
    light("Wall | reflected light", at(0.47, -1.18, 1.22), 1.463, color=(0.421, 0.671, 1.0))


def conduit(m, z, rng):
    # Broken rails, exposed runs, wall plates and a partly displaced
    # computer row leave the observer a clear way to the torn wall.
    for s in (-1, 1):
        x = 4.271 * s
        for k in range(4):
            off = 0.12 * k
            m.pole(
                "iron", (x + s * off, 3.46, z + 4.831), (x + s * off, 25.61, z + 4.831), 0.038 + 0.004 * k, sides=8
            )
        for j in range(7):
            d = 4.0 + 3.31 * j
            for q in (-1, 1):
                m.pole("iron", (x + 0.57 * q, d, z + 4.71), (x + 0.57 * q, d, z + 6.217), 0.021)
            m.box("ink", (x, d, z + 4.731), (1.197, 0.117, 0.091))
            if j < 5:
                m.box("ink", (s * 9.233, d, z + 1.39), (0.07, 3.281, 0.133))
                m.box("wornFloor", (s * 9.19, d, z + 0.527), (0.2, 3.281, 1.04))
        for k in range(10):
            a = 0.75 + 1.917 * k
            m.cable(
                "vinyl",
                [
                    (
                        x + s * 0.14 * sin(a + 0.63 * i),
                        25.531 + 0.22 * i,
                        z + 4.831 - (i / 9) ** 2 * (1.677 + 0.837 * cos(a)) + 0.141 * sin(i * 0.67),
                    )
                    for i in range(10)
                ],
                0.015,
            )
        for j in range(6):
            d = rng.uniform(12.31, 22.17)
            u = s * rng.uniform(3.327, 5.811)
            m.box("vinyl", (u, d, z + 0.044), (0.616, 0.391, 0.069), rng.uniform(-0.94, 0.631))
            m.box("ink", (u, d, z + 0.092), (0.477, 0.297, 0.038), rng.uniform(-0.143, 0.173))
            m.cable("ink", [(u + 0.11 * i, d + 0.137 * sin(i * 0.861), z + 0.021) for i in range(13)], 0.01)
        for j in range(93):
            d = rng.uniform(7, 29)
            u = s * rng.uniform(2.83, 8.637)
            r = rng.uniform(0.023, 0.13)
            m.box(
                "iron" if j % 4 else "concrete", (u, d, z + 0.013), (r, r * 0.671, 0.019), rng.uniform(-1.27, 1.3)
            )
        for j in range(15):
            d = 2.847 + j * 1.463
            m.box("ink", (s * 2.886, d, z + 0.003), (0.053, 1.446, 0.006))
            m.box("floorPaint", (s * 2.926, d, z + 0.004), (0.041, 1.446, 0.007))
        for j in range(6):
            d = rng.uniform(26.674, 30.139)
            u = s * rng.uniform(3.131, 5.227)
            m.box("wornFloor", (u, d, z + 0.163), (0.533, 1.23, 0.313), rng.uniform(-0.391, 0.341))
            m.cable(
                "ink",
                [(u - 0.317, d + 0.041, z + 0.096), (u, d + 0.224, z + 0.27), (u + 0.097, d + 0.167, z + 0.619)],
                0.013,
            )
    light("Upper | stair landing", (-0.271, 4.23, z + 3.219), 1.73, color=(0.281, 0.511, 1.0))


def upstairs(m, p, rng):
    from civilian import person
    from movement import clip
    from stonework import boulder

    z = p.elevation(7)
    conduit(m, z, rng)
    clip(6, (0.17, 27.92, z + 1.141), 8.64, still=2.695)
    m.panel("wornFloor", (0, 17.581, z - 0.192), (19.56, 31.17, 0.383), spacing=0.586)
    m.box("wornWall", (0, 17.524, z + 6.41), (19.63, 32.18, 0.433))
    for s in (-1, 1):
        m.box("wornWall", (9.617 * s, 17.411, z + 3.19), (0.31, 32.51, 6.446))
        for j in range(6):
            x = s * 8.034
            y = 4.161 + j * 4.511
            m.box("ink", (x, y, z + 2.74), (0.679, 0.687, 5.481))
            m.box("wornWall", (x, y, z + 5.788), (0.889, 0.916, 0.73))
            m.box("jet", (x, y, z + 0.396), (0.811, 0.826, 0.763))
            if j < 5:
                m.pole("iron", (x - 0.29 * s, y, z + 3.307), (x - 0.29 * s, y + 4.56, z + 3.307), 0.163, sides=12)
            if j < 4:
                m.box("elm", (x - 0.56 * s, y, z + 0.809), (2.43, 4.133, 0.139))
                for i in range(3):
                    chair(
                        m,
                        x - 2.436 * s + rng.uniform(-0.131, 0.193),
                        y - 1.114 + 1.071 * i,
                        z,
                        1.514 * s + rng.uniform(-0.716, 0.638),
                    )
                m.cushion("ink", (x - 0.37 * s, y, z + 0.923), (0.571, 0.279, 0.048))
        for j in range(8):
            y = 3.616 + 2.54 * j
            m.box("slateGlass", (s * 4.971, y, z + 5.664), (3.116, 0.21, 0.176))
            if j in (0, 2, 3, 7):
                m.box("office", (s * 4.971, y, z + 5.57), (2.671, 0.173, 0.043))
                light("Upper | ceiling", (s * 4.971, y, z + 5.336), 1.41, color=(0.667, 0.837, 1))
    # A genuine hole in the rear wall, with broken masonry visible in depth.
    for i in range(19):
        for j in range(21):
            x = -9.27 + j * 0.926
            d = x + 0.91
            h = 0.177 + 0.329 * i
            q = (d / 4.711) ** 2 + ((h - 2.341) / 2.914) ** 2
            if q < rng.uniform(0.71, 1.17):
                continue
            rough = q < 1.671
            m.box(
                "masonry" if rough else "wornWall",
                (x, 31.77 + rng.uniform(-0.163, 0.113) * rough, z + h),
                (0.921, 0.37, 0.324),
                rng.uniform(-0.153, 0.146) * rough,
            )
    for i in range(241):
        x = rng.uniform(-7.82, 8.13)
        y = rng.uniform(25.91, 33.014)
        if -4.81 < x < 3.121 and y < 30.44:
            continue
        r = rng.uniform(0.044, 0.413)
        boulder(
            m,
            "wornWall" if i % 4 else "charcoal",
            (x, y, z + 0.116 * r),
            (r, r * 0.811, 0.617 * r),
            rng,
            sides=5,
            fracture=0.153,
        )
    for i in range(19):
        x = rng.uniform(-5.61, 4.237)
        h = rng.uniform(4.7, 6.1)
        m.cable(
            "iron",
            [
                (x, 31.77, z + 6.187),
                (x + 0.087, 31.63, z + h),
                (x + 0.316, 31.446, z + h - 0.38),
                (x + rng.uniform(-0.11, 0.46), 31.179, z + h - 0.836),
            ],
            0.026,
            sides=7,
        )
    for j in range(6):
        block(
            m,
            -32 + 14.166 * j,
            51.77 + rng.uniform(0, 4.31),
            -0.211,
            12.334,
            12.66,
            rng.randrange(7, 13),
            rng,
            frontage_distance=18,
        )
    # The witness enters behind Chen and Lin. The pair leave the central
    # walk clear all the way to the man against the remains of the wall.
    person(
        "Chen | second storey",
        (3.261, 9.517, z),
        -2.817,
        rng,
        role="porter",
        height=1.81,
        coat="vinyl",
        trim="linen",
    )
    person("Lin Lingling", (-3.231, 10.419, z), 2.699, rng, role="dyer", height=1.62, coat="indigo", trim="hemp")
    m.box("wornWall", (3.326, 28.719, z + 0.843), (2.691, 0.698, 1.682), 0.314)
    m.box("wornWall", (3.896, 27.813, z + 0.688), (0.797, 2.63, 1.376), 0.227)
    survivor(m, 2.587, 27.96, z, rng)
    spider(-1.981, 29.474, z, rng)
    light("Outside | through the gap", (-0.83, 31.426, z + 3.619), 5.719, color=(0.307, 0.611, 1))
    light("Screen light | floor", (-3.81, 26.967, z + 0.816), 3.386, color=(1, 0.114, 0.074))
    light("Emergency light", (1.711, 25.76, z + 2.839), 3.238, color=(0.493, 0.674, 1))


def longteng(p, rng):
    from inspections import examine

    outside = Model("Longteng | wet street")
    cafe_front(outside, p, rng)
    outside.build()
    lower = Model("Longteng | worn floor and strip lights")
    downstairs(lower, rng)
    passage(lower, p)
    lower.build()
    room = Model("Longteng | second storey")
    upstairs(room, p, rng)
    room.build()
    examine("dim", (0.893, -25.611, 2.317), (3.211, -23.33, 1.461), 42.63)
