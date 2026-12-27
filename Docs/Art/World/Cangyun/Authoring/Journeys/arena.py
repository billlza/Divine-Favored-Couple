"""The black-stone stands, registration at the arch and the two arena days."""

from math import cos, sin, pi, tau
from mathutils import Vector

from company import attendant, gaze_at
from craft import lantern, standard
from geometry import Model, light, track, weather
from movement import bind, clip, joint
from stonework import ring_seal

REST = (0, 0, 0)
DUST = 1.17
BELL = 8.5
RING_TIMES = (10.713, 11.46, 12.371)


def number(m, x, y, z, h):
    """Carved 13 on the silver pass."""
    m.box("silver", (x, y, z), (1.43 * h, 0.13 * h, 1.41 * h))
    for line in (
        ((-0.516, 0.31), (-0.331, 0.5), (-0.331, -0.5)),
        ((-0.551, -0.491), (-0.116, -0.491)),
        (
            (0.09, 0.411),
            (0.256, 0.52),
            (0.473, 0.447),
            (0.538, 0.261),
            (0.419, 0.061),
            (0.211, 0.013),
            (0.443, -0.041),
            (0.561, -0.313),
            (0.437, -0.477),
            (0.164, -0.489),
            (0.071, -0.391),
        ),
    ):
        m.cable("ink", [(x + h * a, y - 0.073 * h, z + h * b) for a, b in line], 0.039 * h, sides=6)


def passage(m, p, rng):
    z = 6.28
    track(
        m,
        p,
        -45,
        -2,
        keys=("midnight", "coal", "jet", "coal"),
        span=0.731,
        columns=7,
        bed="ink",
        apron=1.411,
        rng=rng,
    )
    for s in (-1, 1):
        for i in range(16):
            y = -43.166 + i * 2.731
            x = s * (6.417 if y < -23 else 3.841)
            h = p.elevation(y)
            m.box("midnight", (x, y, h + 1.79), (1.347, 2.831, 8.531))
            m.lathe(
                "obsidian",
                (x - 0.637 * s, y, h),
                [(0.61, -1.27), (0.49, 0.61), (0.379, 0.714), (0.338, 4.541), (0.811, 5.31), (0.839, 6.291)],
                sides=9,
            )
            for k in range(3):
                m.hoop("bronze", (x - 0.637 * s, y, h + 0.521 + k * 0.147), 0.487, 0.044, sides=13)
            if i % 2:
                lantern(m, (x - 1.121 * s, y, h + 2.861), 1.28, "redlamp", illuminated=True, fringe="ink")
            if s == 1:
                m.box("obsidian", (0, y, h + 5.97), (2 * x, 3.011, 0.939))
                m.box("ebony", (0, y, h + 5.043), (2 * x, 0.616, 0.823))
        m.box("coal", (4.873 * s, -23.016, z + 2.11), (4.19, 0.779, 7.41))
        m.box("midnight", (4.671 * s, -33.337, z - 1.36), (4.961, 20.91, 2.617))
        m.box("elm", (4.581 * s, -33.416, z - 0.137), (4.77, 20.88, 0.271))
    m.box("coal", (0, -44.61, z + 2.173), (12.921, 0.979, 6.891))
    # The table, ledger, bell and clerk occupy the alcove, not the route.
    x, y = -3.821, -26.401
    m.box("ebony", (x, y, z + 0.463), (3.471, 0.983, 0.926))
    m.box("lacquer", (x, y, z + 0.981), (3.669, 1.091, 0.151))
    for j in range(9):
        m.box("bronze", (x + (j - 4) * 0.401, y - 0.497, z + 0.417), (0.027, 0.023, 0.711))
        if j % 2 == 0:
            m.rim("bronze", (x + (j - 4) * 0.401, y - 0.531, z + 0.486), 0.106, 0.016, sides=13)
    m.box("linen", (x + 0.47, y, z + 1.087), (0.597, 0.39, 0.061), 0.31)
    for j in range(7):
        m.box("ink", (x + 0.467, y + (j - 3) * 0.046, z + 1.121), (0.384, 0.007, 0.004))
    m.lathe("bronze", (x + 1.213, y, z + 1.057), [(0.117, 0.01), (0.131, 0.041), (0.081, 0.126), (0.011, 0.141)])
    number(m, x - 0.396, y - 0.14, z + 1.231, 0.226)
    for j in range(5):
        m.box("linen", (x - 0.997, y - 0.043, z + 1.083 + j * 0.052), (0.473, 0.383, 0.049), 0.031 * j)
    attendant(
        "Keeper | registration",
        (x + 0.294, y + 0.843, z),
        0.117,
        rng,
        role="porter",
        coat="indigo",
        trim="silver",
        ranked=True,
        together=True,
        lean=0.071,
    )
    attendant(
        "Registration | number thirteen",
        (x + 0.621, y - 1.146, z),
        -2.271,
        rng,
        coat="whiteCloth",
        trim="pearl",
        height=1.647,
        role="dyer",
        masked=True,
        together=True,
    )
    light("Pass counter", (x + 0.627, y - 0.669, z + 2.911), 4.179, color=(1.41, 0.661, 0.34), landmark=True)


def onlooker(m, x, y, z, az, rng, *, cheering=False):
    """Crowd silhouettes seated on the actual risers, in varied colours."""
    u = Vector((cos(az), sin(az), 0))
    v = Vector((sin(az), -cos(az), 0))
    seat = Vector((x, y, z))
    coat = rng.choice(("mulberry", "ink", "teal", "elm", "indigo", "jet", "cinder", "sienna"))
    h = rng.uniform(0.569, 0.734)
    lean = rng.uniform(-0.033, 0.206)
    base = seat + Vector((0, 0, 0.137))
    collar = seat + v * lean + Vector((0, 0, h))
    m.pole(coat, base, collar, 0.217, 0.157, 7)
    m.cushion("ink", collar + Vector((0, 0, 0.14)), (0.129, 0.139, 0.171), loops=4, sides=7)
    m.cushion("bone", collar + 0.071 * v + Vector((0, 0, 0.124)), (0.091, 0.089, 0.123), loops=4, sides=7)
    for s in (-1, 1):
        k = seat + s * 0.112 * u + 0.437 * v + Vector((0, 0, 0.126))
        m.pole("ink", base, k, 0.106, 0.093, 6)
        m.pole("ink", k, k + 0.131 * v + Vector((0, 0, -0.471)), 0.079, 0.047, 6)
        high = rng.random() < 0.161
        point = k + Vector((0, 0, 0.971 if high else 0.21))
        shoulder = collar + s * 0.171 * u
        if high and cheering:
            from surfaces import PALETTE

            phase = 2.31 * x + 0.371 * y + s * 0.419
            for key in (coat, "bone"):
                start = len(m.points)
                if key == coat:
                    m.pole("cheer", shoulder, point, 0.084, 0.047, 7)
                else:
                    m.cushion("cheer", point, (0.064, 0.067, 0.074), loops=4, sides=7)
                for j in range(start, len(m.points)):
                    w = max(0, min(1, (m.points[j][2] - shoulder.z) / (point.z - shoulder.z)))
                    m.chart[j] = (w, phase)
                    m.paint[j] = PALETTE[key].pigment
        else:
            m.pole(coat, shoulder, point, 0.084, 0.047, 7)
            if high:
                m.cushion("bone", point, (0.064, 0.067, 0.074), loops=3, sides=6)


def stands(m, rng, *, cy=13.39, portcullis=None):
    for row in range(10):
        w = 19.141 + 1.486 * row
        h = 2.49 + 1.136 * row
        for j in range(77):
            a = tau * j / 77
            if (abs(cos(a)) < 0.22 and sin(a) < 0) or abs(sin(a)) < 0.113:
                continue
            x, d = w * cos(a), cy + w * sin(a)
            m.box("midnight" if row % 3 else "cinder", (x, d, h - 1.393), (w * 0.087, 1.667, 2.817), a + pi / 2)
            m.box("ebony", (x, d, h + 0.063), (w * 0.086, 1.591, 0.111), a + pi / 2)
            if portcullis:
                # Stagger the audience along the actual curve of each riser.
                # The rest of the gallery stays motionless when arms come down.
                count = 2 if row < 4 else 3
                for k in range(count):
                    if rng.random() < 0.134:
                        continue
                    b = a + (k - 0.5 * (count - 1)) * 0.069 / count + rng.uniform(-0.002, 0.002)
                    r = w - rng.uniform(0.274, 0.537)
                    onlooker(m, r * cos(b), cy + r * sin(b), h + 0.123, b - 0.5 * pi, rng, cheering=True)
            elif row % 2 == 0 or rng.random() < 0.319:
                onlooker(m, x - 0.513 * cos(a), d - 0.513 * sin(a), h + 0.123, a - pi * 0.5, rng)
    for j in range(32):
        a = tau * j / 32
        x, d = 34.917 * cos(a), cy + 34.917 * sin(a)
        if j == 24:
            # The registration tunnel goes through the south perimeter at
            # its own grade. Only the lintel spans this bay.
            m.box("coal", (x, d, 15.394), (7.161, 3.497, 5.079), a + pi / 2)
            continue
        m.box("coal", (x, d, 8.167), (7.161, 3.497, 19.713), a + pi / 2)
        m.lathe("obsidian", (x, d, 1.0), [(2.0, 0), (1.76, 13.0), (1.264, 18.71), (1.41, 20.27)], sides=11)
        for h in (14.793, 15.12, 18.891, 19.161):
            m.hoop("bronze", (x, d, h), 1.669, 0.147, sides=21)
        if j % 2:
            standard(m, x, d, 20.911, 1 if j % 3 else -1, height=9.1, span=2.3)
    for s in (-1, 1):
        # Lift gates in opposite walls.
        x = 18.917 * s
        if portcullis:
            grate = Model(f"Final | grille {s:+}")
            rise = portcullis(m, grate, x, cy, s)
        else:
            m.box("ink", (x + s * 1.113, cy, 5.331), (1.0, 7.016, 10.653))
            grate = m
        for j in range(13):
            y = cy + (j - 6) * 0.412
            grate.pole("iron", (x, y, DUST), (x, y, 10.447), 0.083, 0.131, 8)
        for k in range(5):
            grate.box("bronze", (x, cy, 1.411 + k * 2.171), (0.413, 5.781, 0.219))
        if portcullis:
            bind(grate.build(), rise)
        for sign in (-1, 1):
            m.lathe(
                "obsidian",
                (x, cy + sign * 3.057, DUST),
                [(0.981, 0), (0.793, 0.971), (0.676, 8.671), (1.133, 9.167)],
                sides=9,
            )
        m.box("bronze", (x, cy, 10.676), (2.917, 8.71, 0.819))
        ring_seal(m, (x, cy, 11.876), 1.239, key="gilt", count=8, vertical=True, angle=pi / 2)
    for i in range(11):
        a = (i + 0.5) * tau / 11
        x, y = 15.17 * cos(a), cy + 15.17 * sin(a)
        # Reserve the southern aisle through both seating arrangements.
        if y < cy and abs(x) < 5:
            continue
        m.lathe("ebony", (x, y, DUST), [(0.44, 0), (0.317, 0.63), (0.14, 1.71), (0.453, 2.141)], sides=9)
        m.cushion("redlamp", (x, y, DUST + 2.411), (0.294, 0.271, 0.491), sides=11)
        light("Arena | torch", (x, y, DUST + 2.763), 8.417, color=(1.413, 0.361, 0.071))


def third_art(focus):
    m = Model("Qingran | third technique")
    x, y, z = focus
    for i, t in enumerate(RING_TIMES):
        r = 1.103 + 0.433 * i
        h = z + 0.324 + 0.411 * i
        start = len(m.points)
        m.hoop("thirdRing", (x, y, h), r, 0.021, sides=107)
        m.hoop("thirdRing", (x, y, h + 0.026), r + 0.094, 0.013, sides=107)
        for j in range(13):
            a = j * tau / 13
            line = []
            for k in range(25):
                u = k / 24
                b = a + 0.137 * sin(tau * u)
                v = r + 0.047 + 0.43 * sin(pi * u) ** 1.173
                line.append((x + v * cos(b), y + v * sin(b), h + 0.203 * sin(pi * u)))
            m.cable("thirdRing", line, 0.016, end_radius=0.004)
        for ix in range(start, len(m.points)):
            m.chart[ix] = (t, i / 2)
    m.build()


def step_path():
    """One continuous performance on the arena floor, independent of the aisle."""
    keys = [
        (0, REST, REST),
        (0.713, (0.071, 0, 0.011), (0, -0.033, -0.101)),
        (1.149, (0.181, 0, -0.061), (0.09, -0.14, 0.096)),
        (1.52, (0.916, 0, 0.031), (0, 0.29, 0.033)),
        (1.783, (1.116, 0, 0.009), (0.039, 0.141, 0.141)),
        (2.231, (0.961, 0, 0), (0, 0.011, 0.007)),
        (2.793, (0.711, 0, 0), (0, -0.017, 0.707)),
    ]
    # One footfall for each half-cycle across the floor.
    for j in range(41):
        v = j / 40
        keys.append(
            (
                3.0 + 5.0 * v,
                (0.657 - 0.434 * v + 0.051 * sin(10 * pi * v), 11.191 * v, 0.047 * sin(10 * pi * v) ** 2),
                (0.019, 0.051 * sin(pi * 10 * v), pi / 2 - 0.084 * cos(6.41 * v)),
            )
        )
    keys.extend(
        [
            (BELL, (0.213, 11.274, 0.0), (0.0, 0.0, 0.043)),
            (9.237, (0.369, 11.137, 0.007), (0.036, -0.061, 0.031)),
            (9.67, (-0.227, 11.473, 0.061), (-0.164, -0.173, 0.147)),
            (10.183, (0.173, 11.683, 0.017), (0.033, 0.144, -0.159)),
            (10.71, (0.314, 11.778, 0), (0.023, -0.043, -0.033)),
            (11.371, (0.457, 11.701, 0.117), (-0.071, 0.066, 0.137)),
            (12.163, (0.341, 11.737, 0.224), (0, -0.164, -0.61)),
            (12.761, (0.493, 11.867, 0.134), (0.16, 0.196, 0.291)),
            (13.193, (1.167, 11.813, 0.043), (0.006, 0.251, 0.193)),
            (14.1, (0.916, 11.826, 0.0), (0, 0.013, -0.091)),
            (16.0, (0.916, 11.826, 0.0), REST),
        ]
    )
    return keys


def contender(rng):
    x, y, z = 5.31, 10.061, DUST
    xyz = (x, y, z)
    keys = step_path()
    body = joint("Qingran | in the ring", xyz, keys)
    # Knee-length movement below the skirt, still on the same world path.
    feet = {}
    for s in (-1, 1):
        cycle = []
        for t, delta, rotation in keys:
            if 3 <= t <= 8:
                phase = (t - 3) * tau
                swing = 0.389 * s * cos(phase)
                lift = 0.166 * max(0, -s * sin(phase))
                delta = (delta[0], delta[1] + swing, lift)
            cycle.append((t, delta, rotation))
        feet[s] = joint(f"Qingran | foot {s:+}", xyz, cycle)
    neck = joint(
        "Qingran | gaze",
        (x, y, z + 1.431),
        [
            (0, REST, (0, 0, -0.17)),
            (0.841, REST, (0, 0.119, -0.067)),
            (1.523, REST, (0, -0.141, -0.153)),
            (2.71, REST, (0.11, 0.03, 0.569)),
            (3.19, REST, REST),
            (7.931, REST, (0, 0.07, -0.641)),
            (8.74, REST, REST),
            (10.743, REST, (0.17, 0.03, -0.193)),
            (12.664, REST, (0, 0.117, 0.134)),
            (15.167, REST, REST),
        ],
        parent=body,
    )
    wrist = joint(
        "Qingran | one strike",
        (x + 0.077, y + 0.265, z + 1.101),
        [
            (0, REST, (0, 0.083, 0.113)),
            (1.14, REST, (0.113, -0.374, -0.12)),
            (1.519, REST, (0.39, -1.746, -0.193)),
            (1.661, REST, (0.419, -1.777, -0.177)),
            (2.137, REST, (0.191, -0.619, 0.181)),
            (2.573, REST, REST),
            (BELL, REST, REST),
            (9.133, REST, (0.193, -1.019, -0.461)),
            (9.671, REST, (0.341, -1.419, 0.311)),
            (10.38, REST, (0.251, -0.921, -0.163)),
            (11.36, REST, (0.124, -0.191, 0.094)),
            (12.41, REST, (-0.23, -2.481, 0.169)),
            (13.032, REST, (0.137, -1.597, -0.084)),
            (14.151, REST, (0.111, -0.671, 0.019)),
            (15.321, REST, REST),
        ],
        parent=body,
    )
    for obj in attendant(
        "In the ring | silver mask",
        xyz,
        pi / 2,
        rng,
        role="dyer",
        coat="whiteCloth",
        trim="pearl",
        belt="jade",
        masked=True,
        height=1.647,
        together=False,
        neck=neck,
        wrists={1: wrist},
        feet=feet,
        gesture="tap",
    ):
        if not obj.parent:
            bind(obj, body)
    # The gathered lengths lie behind the shoulders, with a separate tied lock.
    m = Model("Qingran | windswept train")
    for j in range(23):
        u = (j - 11) / 11
        m.cable(
            "hair",
            [
                (x - 0.059, y + 0.047 * u, z + 1.573),
                (x - 0.137, y + 0.089 * u, z + 1.341),
                (x - 0.146, y + 0.13 * u, z + 1.044),
                (x - 0.361 + 0.077 * sin(j), y + 0.177 * u, z + 0.614 + 0.331 * u * u),
            ],
            0.018,
            end_radius=0.0031,
            sides=6,
        )
    bind(m.build(), body)
    third_art((5.711, 21.791, z))


def contestant(name, xyz, rng, *, eighth=False):
    x, y, z = xyz
    off = 8.5 if eighth else 0.0
    fall = 13.137 if eighth else 1.553
    approach = [(0, REST, REST)]
    if eighth:
        approach += [
            (off, REST, REST),
            (8.944, (-0.43, -0.13, 0.043), (0.21, -0.08, 0.091)),
            (9.571, (-1.531, 0.09, 0.019), (0.171, -0.37, -0.167)),
            (10.341, (-0.486, 0.143, 0.0), (0.134, 0.113, 0.319)),
            (11.31, (-0.937, 0.104, 0.041), (-0.191, 0.08, 0.047)),
            (12.161, (-0.819, 0.048, 0.074), (-0.141, -0.057, -0.037)),
        ]
    else:
        approach.extend(
            [
                (0.741, (-0.313, -0.083, 0.031), (0.094, -0.03, 0.021)),
                (1.131, (-0.583, 0.164, -0.073), (0, -0.331, 0.07)),
            ]
        )
    approach.extend(
        [
            (fall - 0.047, (-0.961, 0.033, -0.017), (0.083, -0.151, -0.161)),
            (fall + 0.183, (-0.463, 0.147, 0.251), (0.041, 0.404, 0.14)),
            (fall + 0.446, (0.54, 0.311, 0.313), (0.161, 0.911, 0.561)),
            (fall + 0.723, (1.573, 0.43, 0.257), (0.071, 1.43, 0.463)),
            (fall + 1.016, (1.981, 0.521, 0.229), (0.003, 1.541, 0.531)),
            (fall + 1.19, (2.111, 0.53, 0.237), (0.01, 1.496, 0.511)),
            (fall + 1.471, (2.132, 0.531, 0.223), (0.006, 1.54, 0.517)),
        ]
    )
    # Successive days occupy the same ring. The first opponent and his
    # shadow leave before the challenger of the following day appears.
    window = (6.871, 7.743, 16.0, 16.0) if eighth else (0.0, 0.0, 3.851, 4.61)
    body = joint(name + " | recoil", xyz, approach, appearance=window)
    block = joint(
        name + " | guard",
        (x - 0.077, y - 0.263, z + 1.101),
        [
            (0, REST, REST),
            (fall - 0.639, REST, (0.396, 0.643, 0.514)),
            (fall - 0.127, REST, (0.571, 1.733, 0.096)),
            (fall + 0.331, REST, (0.531, 2.219, 0.661)),
            (fall + 1.63, REST, (0.061, 0.071, 0.089)),
        ],
        parent=body,
    )
    for obj in attendant(
        name,
        xyz,
        -pi * 0.5,
        rng,
        role="porter",
        coat="mulberry" if eighth else "coal",
        trim="bronze",
        height=1.793 if eighth else 1.71,
        ranked=True,
        together=False,
        wrists={1: block},
    ):
        if not obj.parent:
            bind(obj, body)
    if eighth:
        m = Model("Eighth | scaled shoulders")
        for side in (-1, 1):
            m.cushion("bronze", (x, y + side * 0.217, z + 1.373), (0.194, 0.196, 0.119), sides=19, loops=11)
            for j in range(4):
                m.hoop("iron", (x, y + side * 0.247, z + 1.36 - 0.043 * j), 0.153 - 0.013 * j, 0.019, sides=17)
            m.pole(
                "bronze",
                (x, y + side * 0.217, z + 1.381),
                (x + 0.141, y + side * 0.419, z + 1.731),
                0.077,
                0.003,
                9,
            )
        bind(m.build(), body)
        number_plate = Model("Eighth | plaque")
        number_plate.rim("gold", (x - 0.187, y, z + 1.227), 0.043, 0.013, sides=15, angle=pi / 2)
        number_plate.rim("gold", (x - 0.204, y, z + 1.146), 0.051, 0.013, sides=15, angle=pi / 2)
        bind(number_plate.build(), body)


def coliseum(p, rng):
    m = Model("Magic Tower City | registration gallery")
    passage(m, p, rng)
    m.build()
    m = Model("Magic Tower City | black stone terraces")
    m.lathe("coal", (0, 13.39, 0), [(26.0, -1.88), (26.0, 0.931), (26.0, 1.041)], sides=91)
    for i in range(-11, 12):
        for j in range(-10, 12):
            x, y = i * 1.923, 13.39 + j * 1.924
            if (x * x + (y - 13.39) ** 2) > 21.19**2:
                continue
            if abs(x) < 3.97 and y < -2.37:
                continue
            key = "sand" if x > 4 else "coal" if i % 3 else "jet"
            m.panel(key, (x, y, DUST - 0.109), (1.919, 1.92, 0.216), spacing=0.48)
    track(m, p, -2, 4, keys=("coal", "jet", "coal"), span=0.571, columns=5, bed="coal", rng=rng)
    stands(m, rng)
    for s in (-1, 1):
        x = s * 4.179
        for j in range(14):
            y = 1.314 + j * 2.034
            m.lathe(
                "ink",
                (x, y, DUST),
                [(0.143, -0.137), (0.16, 0.087), (0.087, 0.174), (0.071, 0.737), (0.086, 0.791)],
                sides=8,
            )
            m.cushion("bronze", (x, y, DUST + 0.813), (0.109, 0.109, 0.087), sides=11)
            if j:
                for h in (0.37, 0.681):
                    m.pole("bronze", (x, y - 2.034, DUST + h), (x, y, DUST + h), 0.039, sides=7)
    # Scraped semicircles on the sand mark separate bouts.
    for d in (10.23, 21.7):
        for r in (3.167, 3.3, 5.178):
            line = []
            for i in range(73):
                a = (i / 72 - 0.5) * pi * 1.531
                line.append((8.731 + r * cos(a), d + r * sin(a), DUST - 0.017))
            m.cable("earth", line, 0.032, sides=7)
        light("Magic Tower | floor", (6.479, d, 5.713), 7.611, color=(1.041, 0.697, 0.41), landmark=True)
    weather(m, "embers", ((-17, 18), (1, 31), (2.761, 14.731)), 469, 0.024, rng)
    m.build()
    attendant(
        "Tang Er | watches the early bouts",
        (-5.591, 11.76, DUST),
        gaze_at(-5.591, 11.76, (7.63, 10.071)),
        rng,
        role="porter",
        coat="ink",
        trim="jade",
        masked=True,
        together=True,
        height=1.8,
    )
    clip(16.0, (7.0, 15.61, 2.371), 11.1, still=1.541)
    contender(rng)
    contestant("First bout", (7.989, 10.3, DUST), rng)
    contestant("Eighth", (8.417, 21.77, DUST), rng, eighth=True)
