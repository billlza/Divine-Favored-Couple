"""Woven willow, field greens and a wood-fired iron stove."""

from math import sin, cos, tau
from geometry import Model, light
from movement import bind, clip, joint
from company import attendant


def woven(m, xyz, radius, height, *, handle=False):
    """Alternate the crossing of staves at every strand and close under a rolled rim."""
    x, y, z = xyz
    spokes = 28
    levels = max(5, round(height / 0.021))
    r0 = 0.729 * radius
    m.lathe("hemp", xyz, [(r0 - 0.019, 0), (r0, 0.014)], sides=spokes)
    for j in range(spokes):
        a = tau * j / spokes
        m.pole(
            "elm",
            (x + r0 * cos(a), y + r0 * sin(a), z + 0.008),
            (x + radius * cos(a), y + radius * sin(a), z + height),
            0.007,
            0.006,
            sides=5,
        )
    for j in range(levels):
        h = (j + 0.37) / levels
        ring = []
        for i in range(2 * spokes):
            r = r0 + (radius - r0) * h + 0.0091 * cos(0.25 * tau * i + 0.5 * tau * j)
            a = 0.5 * tau * i / spokes
            ring.append((x + r * cos(a), y + r * sin(a), z + h * height))
        m.cable("cedar" if j % 4 else "elm", ring, 0.0093, closed=True, sides=5)
    m.hoop("cedar", (x, y, z + height), radius, 0.0134, sides=42)
    if handle:
        for s in (-1, 1):
            path = []
            for i in range(65):
                a = tau * 0.5 * i / 64
                path.append(
                    (
                        x + radius * cos(a),
                        y + s * 0.009 * sin(a * 19),
                        z + height + 0.87 * radius * sin(a) + s * 0.009 * cos(a * 19),
                    )
                )
            m.cable("elm", path, 0.0094, sides=6)


def greens(m, xyz, rng, count):
    x, y, z = xyz
    for i in range(count):
        a = rng.uniform(0, tau)
        dx, dy = cos(a), sin(a)
        r = rng.uniform(0.116, 0.243)
        x0, y0 = x + dx * r * 0.27, y + dy * r * 0.27
        end = rng.uniform(0.093, 0.201)
        m.pole(
            "reed", (x0, y0, z - 0.028), (x0 + dx * r * 0.84, y0 + dy * r * 0.84, z + end), 0.004, 0.002, sides=5
        )
        last = None
        key = rng.choice(("spruce", "willow", "reed", "willow"))
        for j in range(10):
            t = j / 9
            width = r * (0.033 + 0.311 * sin(0.5 * tau * t) ** 0.713)
            row = []
            for q in (-1, 0, 1):
                edge = width * q * (1 + 0.14 * sin(29.6 * t))
                h = z + end * (0.45 * t + 1.89 * sin(t * 1.94) * 0.427) + abs(edge) * 0.312
                row.append(m.point((x0 + dx * r * t - dy * edge, y0 + dy * r * t + dx * edge, h)))
            if last:
                m.band(key, last, row, smooth=True)
            last = row


def mushroom(m, xyz, s):
    x, y, z = xyz
    m.lathe(
        "linen",
        xyz,
        [(0.013 * s, -0.009 * s), (0.017 * s, 0.014 * s), (0.009 * s, 0.047 * s), (0.015 * s, 0.063 * s)],
        sides=12,
    )
    m.lathe(
        "chestnut",
        (x, y, z + 0.056 * s),
        [
            (s * r, s * h)
            for r, h in (
                (0.011, 0.004),
                (0.047, -0.006),
                (0.051, 0.002),
                (0.048, 0.021),
                (0.032, 0.033),
                (0.009, 0.038),
            )
        ],
        sides=21,
    )
    for j in range(14):
        a = j * tau / 14
        m.pole(
            "hemp",
            (x, y, z + 0.058 * s),
            (x + cos(a) * 0.045 * s, y + sin(a) * 0.045 * s, z + 0.051 * s),
            0.0016 * s,
            sides=4,
        )


def provision_basket(m, xyz, rng):
    x, y, z = xyz
    woven(m, xyz, 0.356, 0.227, handle=True)
    # A coarse cloth lines the basket. Straw underneath the mushrooms holds
    # their stalks at the surface even when the player looks through the rim.
    m.lathe("hemp", xyz, [(0.23, 0.012), (0.276, 0.098), (0.291, 0.141), (0.286, 0.153)], sides=32)
    m.cushion("reed", (x, y, z + 0.146), (0.288, 0.282, 0.037), loops=6, sides=27)
    for j in range(83):
        a = 2.399 * j
        span = 0.271 * (0.91 + 0.067 * sin(j * 11))
        off = 0.216 * sin(0.21 * j)
        reach = (span * span - off * off) ** 0.5
        path = []
        for u in (-1, -0.36, 0.18, 0.64, 1):
            r = off + 0.016 * cos(u * 3 + j)
            path.append(
                (
                    x + r * cos(a) + reach * u * sin(a),
                    y + r * sin(a) - reach * u * cos(a),
                    z + 0.173 + 0.008 * cos(4.382 * j - 1.661 * u) + 0.019 * abs(u) ** 2,
                )
            )
        m.cable(("wheat", "reed", "hemp")[j % 3], path, 0.0029, end_radius=0.0013, sides=4)
    greens(m, (x - 0.094, y + 0.021, z + 0.148), rng, 26)
    for i, (dx, dy, r) in enumerate(
        (
            (0.194, 0.054, 0.91),
            (0.143, -0.022, 1.17),
            (0.148, 0.161, 0.812),
            (0.071, 0.094, 0.854),
            (0.256, -0.019, 0.686),
            (0.061, -0.106, 0.961),
            (0.168, -0.133, 0.727),
            (0.052, -0.006, 0.581),
            (0.232, -0.095, 0.531),
        )
    ):
        mushroom(m, (x + dx, y + dy, z + 0.179 + 0.007 * cos(i * 1.72)), r)


def serving(m, x, y, z):
    """The household has exactly two eggs. Keep both visible through the shot."""
    woven(m, (x, y, z), 0.152, 0.038)
    for i in range(9):
        m.hoop("willow" if i == 7 else "cedar", (x, y, z + 0.0121), 0.068 + i * 0.0054, 0.00271, sides=42)
    for j, (dx, dy) in enumerate(((-0.043, 0.013), (0.039, -0.006))):
        egg = Model(f"Last egg {j + 1}")
        egg.lathe(
            "shell" if j == 0 else "creamShell",
            (x + dx, y + dy, z + 0.014),
            [
                (0.006, 0),
                (0.015, 0.006),
                (0.021, 0.013),
                (0.023, 0.024),
                (0.0221, 0.033),
                (0.019, 0.042),
                (0.012, 0.052),
                (0.006, 0.056),
                (0.002, 0.057),
            ],
            sides=29,
        )
        egg.build()


def spoon_motion(x, y, z):
    """Liu stirs, looks up to her guests, then returns her attention to the fire."""
    clip(6.5, (x, y - 0.43, z + 1.166), 3.27, still=3.667)
    elbow = (x + 0.231, y - 0.123, z + 1.253)
    zero = (0, 0, 0)
    keys = []
    for i in range(53):
        t = i / 8
        a = t * 3.347
        pace = 0.39 + 0.61 * min(1.0, abs(t - 3.587) / 0.863)
        keys.append(
            (
                t,
                zero,
                (0.091 * sin(a) * pace - 0.078 * (1 - pace), 0.063 * cos(a) * pace, 0.174 * sin(a + 0.61) * pace),
            )
        )
    grip = joint("Liu | stir with the right hand", elbow, keys)
    glance = joint(
        "Liu | glance at the guests",
        (x, y, z + 1.422),
        [
            (0, zero, (0.199, 0, 0.117)),
            (2.43, zero, (0.237, 0.041, 0.137)),
            (2.81, zero, (0.159, -0.02, 0.083)),
            (3.627, zero, (-0.038, 0.031, -0.096)),
            (4.31, zero, (-0.017, 0.007, -0.071)),
            (4.787, zero, (0.18, -0.013, 0.039)),
            (5.5, zero, (0.246, 0.037, 0.124)),
            (6.5, zero, (0.199, 0, 0.117)),
        ],
    )
    tool = Model("Liu | carved ladle")
    tool.cable(
        "elm",
        [
            (x + dx, y + dy, z + h)
            for dx, dy, h in (
                (0.069, -0.408, 1.25),
                (0.119, -0.408, 1.25),
                (0.214, -0.408, 1.25),
                (0.28, -0.433, 1.24),
                (0.363, -0.518, 1.167),
                (0.419, -0.617, 1.038),
                (0.467, -0.706, 0.927),
            )
        ],
        0.01496,
        sides=15,
        end_radius=0.0136,
    )
    tool.lathe(
        "elm",
        (x + 0.483, y - 0.724, z + 0.898),
        [
            (0.024, 0),
            (0.055, 0.009),
            (0.071, 0.026),
            (0.074, 0.051),
            (0.067, 0.051),
            (0.062, 0.028),
            (0.026, 0.011),
        ],
        sides=22,
        oval=1.34,
    )
    bind(tool.build(), grip)
    return grip, glance


def hearth(m, x, y, z, rng):
    """A soot-dark mouth faces the visitor. The clay cheeks carry the iron pan."""
    m.box("masonry", (x, y + 0.217, z + 0.34), (0.987, 0.437, 0.68))
    for side in (-1, 1):
        for i in range(4):
            m.box("brick", (x + 0.347 * side, y - 0.121, z + 0.089 + i * 0.171), (0.324, 0.61, 0.168))
        m.pole("iron", (x + side * 0.392, y, z + 0.904), (x + side * 0.562, y, z + 0.941), 0.034, sides=11)
    m.panel("charcoal", (x, y, z + 0.709), (1.065, 0.876, 0.10), spacing=0.101)
    m.lathe(
        "iron",
        (x, y, z + 0.753),
        [
            (0.196, 0),
            (0.237, 0.017),
            (0.361, 0.071),
            (0.417, 0.142),
            (0.424, 0.216),
            (0.407, 0.217),
            (0.387, 0.137),
            (0.326, 0.082),
            (0.219, 0.026),
        ],
        sides=47,
    )
    m.lathe("broth", (x, y, z + 0.857), [(0.332, 0), (0.361, 0.018)], sides=41)
    for j in range(21):
        a = tau * j / 21
        r = rng.uniform(0.221, 0.344)
        m.cushion(
            "reed" if j % 3 else "ochre",
            (x + r * cos(a), y + r * sin(a), z + 0.874),
            (0.013, 0.019, 0.0031),
            loops=4,
            sides=6,
            yaw=a,
        )
    for i in range(6):
        off = (i - 2.5) * 0.056
        m.pole("emberwood", (x + off, y - 0.56, z + 0.064), (x + off * 0.69, y, z + 0.17), 0.031, sides=6)
        m.pole("sulphur", (x + off, y - 0.471, z + 0.093), (x + off * 0.87, y - 0.113, z + 0.149), 0.007, sides=5)
        old = None
        for j in range(9):
            t = j / 8
            r = 0.052 * (1 - 0.94 * t)
            row = []
            for k in range(7):
                a = k * tau / 7
                row.append(
                    m.mapped(
                        (
                            x + off * 0.79 + r * cos(a) + 0.031 * sin(7 * t + i) * t,
                            y - 0.305 + 0.081 * cos(i) + r * sin(a),
                            z + 0.097 + t * (0.217 + 0.117 * sin(i) ** 2),
                        ),
                        t,
                        i * 0.144,
                    )
                )
            if old:
                m.join("flame", old, row)
            old = row
    light("Stove | firebox", (x, y - 0.537, z + 0.328), 1.38, color=(1, 0.269, 0.047))
    light("Stove | reflected fire", (x + 0.109, y - 0.436, z + 1.41), 0.716, color=(1, 0.436, 0.115))


def kitchen(m, z, rng):
    x, y = 0.227, 17.513
    grip, glance = spoon_motion(x, y, z)
    attendant(
        "Liu",
        (x, y, z),
        0,
        rng,
        role="dyer",
        height=1.69,
        coat="indigo",
        trim="hemp",
        together=False,
        writing=True,
        gesture="grip",
        neck=glance,
        wrists={1: grip},
    )
    hearth(m, x + 0.491, y - 0.744, z, rng)
    m.panel("cedar", (-0.916, 16.746, z + 0.814), (2.044, 0.896, 0.097), spacing=0.087)
    for s in (-1, 1):
        for w in (-1, 1):
            m.box("elm", (-0.916 + 0.851 * s, 16.746 + 0.309 * w, z + 0.391), (0.083, 0.08, 0.786))
    serving(m, -0.333, 16.479, z + 0.863)
    m.lathe(
        "ceramic",
        (-0.761, 16.684, z + 0.863),
        [(0.056, 0), (0.061, 0.014), (0.141, 0.086), (0.146, 0.103), (0.139, 0.103), (0.13, 0.088), (0.051, 0.018)],
        sides=29,
    )
    m.hoop("celadon", (-0.761, 16.684, z + 0.961), 0.145, 0.0036, sides=26)
    provision_basket(m, (-1.397, 16.751, z + 0.863), rng)


def lived_in(m, z, rng):
    """Wattle partition, mended quilt, blackened hooks and smoke stains."""
    from geometry import light

    for s in (-1, 1):
        x = s * 3.21
        m.box("putty", (x, 6.004, z + 1.796), (2.51, 0.097, 3.631))
        m.box("elm", (s * 1.947, 6.004, z + 1.849), (0.108, 0.191, 3.702))
        m.box("elm", (s * 3.17, 6.004, z + 0.19), (2.512, 0.213, 0.322))
        for j in range(7):
            xx = s * (2.073 + 0.366 * j)
            m.box("elm", (xx, 5.936, z + 1.86), (0.034, 0.032, 2.983))
            for v in range(9):
                m.pole(
                    "cedar",
                    (xx, 5.904, z + 0.469 + v * 0.318),
                    (xx + 0.332 * s, 5.904, z + 0.771 + v * 0.318),
                    0.008,
                    sides=4,
                )
        m.box("elm", (x, 18.56, z + 1.84), (0.187, 0.173, 3.674))
    m.box("bark", (0, 6.004, z + 3.665), (9.07, 0.201, 0.171))
    # A raised bed, rolled bedding and a low bench break up the open floor.
    m.box("elm", (3.39, 2.571, z + 0.373), (1.701, 3.614, 0.157))
    for s in (-1, 1):
        for side in (-1, 1):
            m.box("bark", (3.39 + s * 0.739, 2.571 + side * 1.648, z + 0.248), (0.16, 0.17, 0.504))
        m.box("cedar", (3.39, 2.571 + s * 1.699, z + 0.589), (1.751, 0.073, 0.237))
    m.cushion("hemp", (3.389, 1.516, z + 0.558), (0.588, 0.29, 0.084), sides=19)
    prev = None
    for j in range(35):
        y = 1.04 + j * 0.095
        row = []
        for k in range(19):
            u = (k - 9) / 9
            h = 0.507 + 0.016 * sin(16 * u + 2.1 * y) + 0.011 * cos(u * 19 + 5 * y) - 0.146 * abs(u) ** 12
            row.append(m.point((3.39 + u * 0.911, y, z + h)))
        if prev:
            m.band("indigo" if j % 11 else "hemp", prev, row, smooth=True)
        prev = row
    for j in range(4):
        m.box("hemp" if j % 2 else "fibre", (3.48, 3.49, z + 0.579 + j * 0.071), (1.161, 0.916, 0.066))
    # Rough plaster stops above the stove. A few everyday implements hang
    # within reach on the rear beam. No extra provisions on the walls.
    m.box("ebony", (0.58, 18.457, z + 2.469), (4.393, 0.088, 0.109))
    for j in range(7):
        x = -1.144 + j * 0.56
        m.pole("iron", (x, 18.5, z + 2.449), (x, 18.251, z + 2.447), 0.016, sides=6)
        low = z + 1.98 + 0.077 * sin(j)
        m.cable("hemp", [(x - 0.077, 18.261, low), (x, 18.238, z + 2.464), (x + 0.096, 18.261, low)], 0.008)
        if j % 2 == 0:
            m.rim("elm", (x, 18.249, low - 0.069), 0.176, 0.026, sides=20)
            for k in range(-3, 4):
                m.box("cedar", (x + k * 0.043, 18.261, low - 0.069), (0.042, 0.038, 0.341 * (1 - k * k * 0.042)))
        else:
            m.pole("iron", (x, 18.241, low + 0.07), (x, 18.213, low - 0.29), 0.024, sides=9)
            m.cushion("iron", (x, 18.202, low - 0.303), (0.119, 0.046, 0.169))
    for j in range(6):
        xx = 2.28 + (j % 3) * 0.554
        yy = 17.473 - (j // 3) * 0.561
        m.lathe(
            "iron" if j % 2 else "ochre",
            (xx, yy, z),
            [
                (0.176, 0),
                (0.196, 0.041),
                (0.266, 0.321),
                (0.157, 0.527),
                (0.169, 0.563),
                (0.141, 0.561),
                (0.133, 0.517),
            ],
            sides=18,
        )
        m.hoop("hemp", (xx, yy, z + 0.461), 0.198, 0.018, sides=18)
    light("Western window | sky", (-1.94, 15.979, z + 2.63), 1.83, color=(0.634, 0.742, 1))
    light("Hearth | ember bounce", (0.566, 16.303, z + 1.91), 1.621, color=(1, 0.601, 0.317))
    light("Drying room | reflected sun", (1.341, 4.726, z + 2.516), 0.94, color=(1, 0.731, 0.43))
