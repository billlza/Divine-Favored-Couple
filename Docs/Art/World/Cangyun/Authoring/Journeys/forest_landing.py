"""The descent and the hunter's home on the outskirts of Pingxi."""

from math import cos, pi, sin

import bpy
from company import attendant
from garden import blades, fringe, tree, valley
from geometry import Model, weather
from mountains import distant_grove, mesa, watershed
from stonework import boulder, eroded_ground
from voyage import field
from white_cranes import crane, wing


def carrier(rng):
    """Polished flats carry both pairs of shoes. The edge and fuller lie below them."""
    m = Model("Southbound | a single blade with a recessed fuller")
    previous = None
    for y, width in (
        (-0.82, 0.279),
        (-0.69, 0.316),
        (-0.47, 0.328),
        (0.27, 0.32),
        (0.86, 0.306),
        (1.34, 0.293),
        (1.69, 0.24),
        (2.127, 0.161),
        (2.616, 0.0031),
    ):
        section = (
            (-1, -0.041),
            (-0.86, -0.011),
            (-0.697, 0),
            (-0.087, 0),
            (-0.059, -0.0021),
            (0.059, -0.0021),
            (0.087, 0),
            (0.697, 0),
            (0.86, -0.011),
            (1, -0.041),
            (0, -0.106),
        )
        ring = [m.point((x * width, y, z)) for x, z in section]
        if previous is None:
            m.face("silver", *reversed(ring))
        else:
            for j, key in enumerate(
                (
                    "blade",
                    "silver",
                    "edge",
                    "blade",
                    "bronze",
                    "silver",
                    "bronze",
                    "blade",
                    "edge",
                    "silver",
                    "blade",
                )
            ):
                m.face(key, previous[j - 1], previous[j], ring[j], ring[j - 1])
        previous = ring
    m.face("silver", *previous)
    for s in (-1, 1):
        m.cable(
            "bronze",
            [
                (s * 0.04, -0.831, -0.041),
                (s * 0.213, -0.703, -0.03),
                (s * 0.39, -0.75, -0.091),
                (s * 0.49, -0.96, -0.081),
                (s * 0.457, -1.101, -0.051),
            ],
            0.064,
            end_radius=0.023,
            sides=10,
        )
        m.cushion("jade", (s * 0.382, -0.81, -0.063), (0.053, 0.083, 0.061), yaw=s * 0.311)
        m.cable(
            "edge",
            [
                (s * x, y, z)
                for x, y, z in (
                    (0.209, 1.67, -0.09),
                    (0.343, 0.541, -0.078),
                    (0.426, -0.651, -0.083),
                    (0.513, -1.496, -0.121),
                    (0.639, -2.129, -0.15),
                    (0.744, -3.547, -0.231),
                )
            ],
            0.012,
            end_radius=0.0019,
        )
    m.pole("ink", (0, -1.791, -0.061), (0, -0.743, -0.046), 0.081, sides=16)
    m.cable(
        "jade",
        [(0.079 * cos(0.59 * j), -0.823 - 0.0074 * j, -0.061 + 0.079 * sin(0.59 * j)) for j in range(119)],
        0.013,
        sides=5,
    )
    for y in (-1.774, -1.714, -0.864, -0.791):
        m.pole("bronze", (0, y, -0.061), (0, y + 0.038, -0.061), 0.092, sides=14)
    m.cushion("jade", (0, -1.831, -0.062), (0.089, 0.13, 0.091))
    m.build()["anchor"] = "flyingSword"
    # Chen is in his own moving frame so that he can leave the sword.
    attendant(
        "Chen Huaian | plain travelling clothes",
        (0, 0, 0),
        pi,
        rng,
        coat="hemp",
        trim="indigo",
        role="porter",
        height=1.81,
        anchor="escort",
        together=False,
    )


def formation():
    """The vertex stage banks around the valley, including on a return trip."""
    remap = {
        "craneWing": "flightQuill",
        "ink": "flightTail",
        "bronze": "flightBeak",
        "vermillion": "flightCap",
        "gold": "flightBeak",
    }
    for i, (angle, r, h, size) in enumerate(
        (
            (-0.11, 28, 16.88, 0.691),
            (-0.263, 31, 17.84, 0.594),
            (-0.47, 33.71, 18.97, 0.63),
            (-0.31, 25.1, 17.701, 0.487),
        )
    ):
        m = Model(f"Valley thermals | white crane {i + 1}")
        crane(m)
        torso = len(m.points)
        for side in (-1, 1):
            wing(m, side)
        for j, (x, _, _) in enumerate(m.points):
            distance = max(0.0, abs(x) - 0.154) * size
            m.chart[j] = (0 if j < torso else (distance if x >= 0 else -distance), angle)
        m.keys = [remap[key] for key in m.keys]
        o = m.build()
        o.location = (r * sin(angle), -r * cos(angle), h)
        o.rotation_euler.z = pi / 2 + angle
        o.scale = (size,) * 3


def pine_stand(m, xyz, height, rng, count, *, wintry=False):
    """Mid-distance cedar whorls with real openings between split tips.

    The leading shoots sweep upward. Older shoots droop, exposing the
    branches below. Each fork has a ridge, two planes and a broken edge.
    """
    from mathutils import Vector

    x, y, z = xyz
    up = Vector((0, 0, 1))
    for k in range(count):
        size = height * rng.uniform(0.739, 1.21)
        bearing = 2.399 * k + 0.31
        root = Vector((x + 0.241 * height * sin(bearing), y + 0.241 * height * cos(bearing), z - 0.103 * size))
        lean = Vector((rng.uniform(-0.116, 0.103), rng.uniform(-0.076, 0.121), 1))

        def trunk(t):
            bend = Vector((0.053 * sin(3.1 * t), -0.028 * sin(4.3 * t), 0))
            return root + size * (lean * t + bend)

        m.cable("bark", [trunk(v) for v in (0, 0.41, 0.84, 1)], 0.021 * size, end_radius=0.0026 * size, sides=6)
        crowns = rng.randrange(17, 23)
        for j in range(crowns):
            a = 2.399 * j + bearing + rng.uniform(-0.17, 0.17)
            radial = Vector((cos(a), sin(a), 0))
            side = Vector((-sin(a), cos(a), 0))
            t = j / (crowns - 1)
            stem = trunk(0.223 + 0.75 * t)
            reach = (0.264 - 0.188 * t) * size * rng.uniform(0.739, 1.16)
            shoulder = stem + reach * (0.47 * radial + (0.226 * t - 0.117) * up)
            tip = stem + reach * (radial + (0.59 * t - 0.093) * up)
            m.cable("bark", (stem, shoulder, tip), 0.021 * reach, end_radius=0.004 * reach, sides=4)
            # A folded axis shared by the needle fans leaves the trunk
            # legible from below without an opaque cushion in the middle.
            for i in range(5):
                q = 0.05 + i * 0.139
                at = stem.lerp(shoulder, q * 2) if q < 0.5 else shoulder.lerp(tip, (q - 0.5) * 2)
                tipward = radial * 0.47 + up * (0.178 + 0.16 * t)
                for s in (-1, 1):
                    # One local UV chart and one smooth outer face for the
                    # five serrations of a fan. Keep the midrib sharp and do
                    # not average the normals across the underside.
                    mid = m.mapped(at, 0.0, 0.0)
                    end = m.mapped(at + reach * tipward, 1.0, 0.0)
                    half = rng.uniform(0.198, 0.379) * (1 - 0.41 * q)
                    tuft = side * s * half + radial * 0.259 + up * rng.uniform(-0.04, 0.138)
                    ridge = m.mapped(at + reach * (tuft * 0.49 + 0.27 * tipward + up * 0.107), 0.48, 0.37)
                    shade = rng.choice(("spruce", "pine", "pine", "willow" if i == 4 else "spruce"))
                    top = "snowNeedles" if wintry and rng.random() < (0.32 + 0.43*t) else shade
                    edge = mid
                    m.smooth.extend(range(len(m.faces), len(m.faces)+6))
                    for f, spread in ((0.12, 0.69), (0.33, 1.18), (0.53, 0.763), (0.714, 1.07), (0.86, 0.681)):
                        leaf = m.mapped(
                            at
                            + reach
                            * (tipward * f + tuft * spread * (1.13 - f * 0.56) - up * rng.uniform(0.019, 0.104)),
                            f, spread,
                        )
                        m.face(top, ridge, edge, leaf)
                        edge = leaf
                    m.face(top, ridge, edge, end)
                    m.face(shade, ridge, end, mid)


def forest_edge(m, p, rng, a, b, *, density=1.0):
    fringe(m, p, a, b, rng, left=0.219, right=3.193, density=4.17 * density, scale=0.62)
    for s in (-1, 1):
        for j in range(round((b - a) * 0.41 * density)):
            y = rng.uniform(a, b)
            x = p.edge(y, s) + s * rng.uniform(2.179, 5.736)
            z = p.elevation(y) - 0.526
            tree(
                m,
                (x, y, z),
                rng.uniform(4.89, 10.31),
                rng,
                species=rng.choice(("pine", "maple", "pine", "willow")),
                full=j % 3 == 0,
                fine=j % 4 == 0,
            )
        for j in range(round(1.53 * (b - a) * density)):
            y = rng.uniform(a, b)
            x = p.edge(y, s) + s * rng.uniform(0.573, 3.719)
            h = rng.uniform(0.131, 0.542)
            boulder(
                m,
                rng.choice(("moss", "stone", "shale")),
                (x, y, p.elevation(y) - 0.137),
                (h * 0.887, h * 1.431, h * 0.63),
                rng,
                sides=7,
            )
        for j in range(round(2.41 * (b - a) * density)):
            y = rng.uniform(a, b)
            x = p.edge(y, s) + s * rng.uniform(0.14, 0.496)
            blades(m, (x, y, p.elevation(y) - 0.090), rng.uniform(0.147, 0.314), rng, stems=7)
        for j in range(round(0.34 * (b - a))):
            y = rng.uniform(a, b)
            x = p.edge(y, s) + s * rng.uniform(7.76, 19.19)
            pine_stand(m, (x, y, p.elevation(y) - 1.371), rng.uniform(6.3, 10.41), rng, 3)


def pingxi_flight(p, rng):
    carrier(rng)
    formation()
    bpy.context.scene["mist_bank"] = [-58.1, -12.36, 9.216, 0.0127]
    watershed(rng, base=-28.3, heights=(32.4, 68.9, 129.31), radii=(83, 159, 284), window=0.231)
    back = Model("Cloud terraces | foothills and stream below")
    field(back, "cloudSea", 282, 254, 94, 92, -13.6)
    for s in (-1, 1):
        for j in range(16):
            x = s * rng.uniform(32.8, 83.71)
            y = rng.uniform(-91, 78)
            width = rng.uniform(6.71, 17.81)
            top = rng.uniform(-12.37, 13.54) + 0.227 * (abs(x) - 31.0)
            mesa(back, (x, y, top), (width, width * 1.371, top + 36.0), rng, key="ridge", resolution=24)
            if j % 2 == 0:
                distant_grove(back, (x, y, top - 0.23), rng.uniform(2.57, 4.31), rng, 4)
    # The valley is below the flight path. It rises to the edge of a forest
    # clearing, independently of the passage which the motor samples.
    for j in range(128):
        y = rng.uniform(-61, 2)
        x = rng.uniform(-29, 27)
        height = -13.64 + 0.23 * (y + 61) + 2.83 * cos(0.21 * x + 0.173 * y)
        if abs(x) < 4.3:
            height = min(-1.31, height)
        size = rng.uniform(2.28, 6.19)
        mesa(back, (x, y, height), (size, size * 1.35, 18.22), rng, key="moss" if j % 3 else "rock", resolution=14)
        if abs(x) > 7.1 and j % 2 == 0:
            pine_stand(back, (x, y, height - 0.31), rng.uniform(3.17, 6.71), rng, 2)
    # The branch-covered slopes join a continuous valley floor, rather than
    # ending in empty sky between isolated foothills. A river threads between.
    last = None
    for j in range(121):
        y = -102 + j * 0.961
        river = 8.73 * sin(y * 0.087) + 12.31
        row = []
        for i in range(115):
            x = (i - 57) * 1.108
            shore = max(0.0, abs(x - river) - 1.473)
            rise = min(9.81, 0.463 * shore)
            detail = sin(0.423 * x + 0.172 * y) + 0.71 * cos(0.274 * x - 0.319 * y)
            h = -13.17 + rise * (0.68 + 0.219 * detail) + 0.37 * sin(0.161 * y)
            row.append(back.point((x, y, h)))
        if last:
            back.band("moss", last, row, smooth=True)
        last = row
    back.build()
    woods = Model("Clearing | cedar and maple shade")
    valley(woods, p, 5, 76, rng, width=47.0, rise=9.61)
    # The hilt projects behind the rider. Recess the bank under the
    # tail until both travellers have fully stepped onto the path.
    prev = None
    for i in range(84):
        y = -18 + i * 25.61 / 83
        row = []
        for j in range(59):
            x = (j - 29) * 1.031
            detail = 0.716 * sin(x * 0.74 - y * 0.291) + 0.212 * sin(x * 1.43 + y * 0.58)
            z = 1.218 - 0.46 * max(0.0, 5.75 - y) + min(1, max(0, abs(x) - 2.84) * 0.193) * (detail + 0.12 * abs(x))
            row.append(woods.point((x, y, z)))
        if prev:
            woods.band("fern", prev, row, smooth=True)
        prev = row
    eroded_ground(woods, p, 5.79, 59, rng, surface="earth", apron=1.59)
    forest_edge(woods, p, rng, 6.69, 36.1)
    for s in (-1, 1):
        for j in range(16):
            y = rng.uniform(-19, 6)
            x = s * rng.uniform(8.17, 17.06)
            h = 0.513 - 0.445 * (5.75 - y)
            pine_stand(woods, (x, y, h), rng.uniform(7.16, 10.71), rng, 3)
        for j in range(9):
            x = s * rng.uniform(3.74, 17.91)
            y = rng.uniform(37, 57)
            pine_stand(woods, (x, y, 0.864), rng.uniform(6.31, 10.37), rng, 3)
    weather(woods, "petals", ((-8, 8), (-2.7, 36), (2.4, 12.7)), 286, 0.067, rng)
    woods.build()


def timber(m, x, y, z, rng):
    """Split logs with pale ends; the thin pieces sit between the large ones."""
    for level in range(6):
        for j in range(8 - level // 2):
            a = y - 0.761 + (0.099 if level % 2 else 0) + j * 0.216
            h = z + 0.101 + level * 0.167 + rng.uniform(-0.009, 0.014)
            left = x - rng.uniform(0.421, 0.511)
            right = x + rng.uniform(0.519, 0.63)
            r = rng.uniform(0.087, 0.104)
            m.pole("bark", (left, a, h), (right, a + 0.021, h + 0.021), r, 0.941 * r, 8)
            for s, (x1, y1, z1) in enumerate(((left, a, h), (right, a + 0.021, h + 0.021))):
                off = 0.004 if s else -0.004
                m.pole("cedar", (x1, y1, z1), (x1 + off, y1, z1), r * 0.879, sides=9)
                m.pole("elm", (x1 + off, y1, z1), (x1 + 2 * off, y1, z1), r * rng.uniform(0.226, 0.47), sides=6)


def window(m, x, y, z):
    """Open lattice with a sill. A wooden pin passes through the centre rails."""
    for v in (-1, 1):
        m.box("elm", (x, y + v * 1.25, z), (0.217, 0.157, 1.74))
        m.box("elm", (x, y, z + v * 0.809), (0.248, 2.63, 0.117))
    for i in range(-8, 9):
        m.box("cedar", (x, y + i * 0.148, z), (0.077, 0.033, 1.55))
    for i in (-1, 0, 1):
        m.box("cedar", (x, y, z + i * 0.41), (0.083, 2.37, 0.035))
    m.box("elm", (x, y, z - 0.863), (0.663, 2.83, 0.091))


def cottage(m, z, rng):
    from geometry import light
    from craft import roof

    # The entrance is aligned with the narrowest part of the authored road.
    for j in range(19):
        x = -4.32 + 0.48 * j
        m.box("elm" if j % 3 else "cedar", (x, 8.38, z - 0.082), (0.477, 20.76, 0.164))
    m.box("ebony", (0, 8.38, z - 0.241), (9.34, 20.83, 0.191))
    for s in (-1, 1):
        x = s * 4.47
        for y in (-2, 2.8, 7.6, 12.4, 17.2, 18.7):
            m.pole("elm", (x, y, z - 0.19), (x, y, z + 3.89), 0.153, 0.141, sides=9)
            m.box("ebony", (x, y, z + 0.214), (0.34, 0.347, 0.441))
        for y in (0.4, 5.2, 10, 14.8):
            low = 0.976
            m.box("putty", (x, y, z + 0.5 * low), (0.211, 4.8, low))
            m.box("putty", (x, y, z + 3.311), (0.211, 4.8, 1.47))
            for side in (-1, 1):
                m.box("putty", (x, y + side * 1.86, z + 1.814), (0.211, 1.096, 1.694))
            window(m, x, y, z + 1.783)
            light("Cloud light | lattice", (x - s * 0.46, y, z + 2.33), 1.58, color=(0.609, 0.791, 1))
        m.box("putty", (x, 17.94, z + 1.87), (0.211, 1.49, 3.83))
        m.box("putty", (s * 2.875, -2, z + 1.96), (3.233, 0.219, 4.022))
        m.box("ebony", (s * 1.23, -2, z + 1.77), (0.137, 0.264, 3.564))
        # The door leaves stand open, their ends on the courtyard side of the threshold.
        for j in range(5):
            m.box("cedar" if j % 3 else "elm", (s * 1.316, -2.178 - j * 0.238, z + 1.594), (0.097, 0.234, 3.137))
        for h in (0.427, 1.153, 2.71):
            m.box("elm", (s * 1.379, -2.658, z + h), (0.081, 1.19, 0.133))
        m.box("ebony", (x, 8.35, z + 3.62), (0.226, 21.416, 0.263))
        m.box("ebony", (s * 2.26, 8.35, z + 3.814), (0.174, 21.416, 0.163))
    m.box("putty", (0, 18.84, z + 1.89), (9.07, 0.263, 3.79))
    m.box("elm", (0, -2, z + 3.674), (9.52, 0.317, 0.177))
    m.box("putty", (0, -2, z + 4.037), (9.13, 0.207, 0.583))
    for y in (-1.93, 1.074, 4.1, 7.14, 10.17, 13.18, 16.1, 18.77):
        m.box("elm", (0, y, z + 3.733), (9.576, 0.22, 0.235))
        for s in (-1, 1):
            m.pole("elm", (s * 4.386, y, z + 2.883), (s * 3.367, y, z + 3.789), 0.078, sides=7)
    m.box("bark", (0, 8.34, z + 4.087), (9.53, 21.677, 0.109))
    roof(m, (0, 8.41, z + 4.2), 10.787, 23.75, 1.571, colour="tile", frame="elm", accent="cedar", pitch=0.32)
    # Ropes, a folded drying cloth and a rain cape on the wall.
    for j in range(4):
        m.box("elm", (-3.61, 8.78, z + 0.421 + j * 0.658), (1.221, 3.86, 0.083))
    for s in (-1, 1):
        for t in (-1, 1):
            m.box("ebony", (-3.61 + s * 0.536, 8.78 + 1.771 * t, z + 1.229), (0.13, 0.133, 2.571))
    for j in range(14):
        x = -3.46 + rng.uniform(-0.276, 0.237)
        y = 7.28 + (j % 5) * 0.736
        h = z + 0.464 + (j // 5) * 0.658
        m.lathe(
            rng.choice(("celadon", "iron", "ochre")),
            (x, y, h),
            [
                (0.117, 0),
                (0.163, 0.028),
                (0.201, 0.253),
                (0.176, 0.358),
                (0.087, 0.381),
                (0.082, 0.408),
                (0.094, 0.423),
                (0.069, 0.435),
                (0.067, 0.401),
            ],
            sides=14,
        )
    m.pole("cedar", (2.81, 10.77, z + 2.746), (4.07, 10.77, z + 2.746), 0.042)
    for i in range(31):
        x = 3 + i * 0.027
        m.cable(
            rng.choice(("wheat", "hemp", "ochre")),
            [
                (x, 10.737, z + 2.673),
                (x, 10.791, z + 2.343),
                (x + 0.109 * sin(i), 10.839, z + 1.47 + rng.uniform(0, 0.264)),
            ],
            0.021,
            end_radius=0.012,
        )
    m.cable("elm", [(3.01, 10.771, z + 2.73), (3.098, 10.793, z + 3.73)], 0.012)


def hunter_house(p, rng):
    from geometry import light
    from kitchen import provision_basket, kitchen, lived_in
    from inspections import examine
    from craft import roof

    watershed(rng, base=-4, radii=(69, 128, 243), heights=(38, 76, 123))
    z = p.elevation(16)
    yard = Model("Hunter's clearing | old trail and cottage")
    valley(yard, p, -54, 41, rng, apron=5.4, width=46, rise=11.38)
    eroded_ground(yard, p, -53, -1.77, rng, surface="earth")
    # A weathered stone threshold has the same grade as the path.
    for a, b in p.bands(-4, -1.86, 0.273):
        v = [(s * 1.157, y, p.elevation(y) + 0.022) for s, y in ((-1, a), (1, a), (1, b), (-1, b))]
        yard.slab("shale", v, p.elevation(a) - 0.13, bevel=0.016)
    forest_edge(yard, p, rng, -41, -18.5, density=0.639)
    for s in (-1, 1):
        for j in range(8):
            x = s * rng.uniform(9.81, 19.86)
            y = rng.uniform(-18, 27)
            pine_stand(yard, (x, y, 0.079), rng.uniform(5.31, 9.833), rng, 3)
        # Uprights lean slightly. The fence follows the downhill approach.
        last = None
        for j in range(17):
            y = -22 + j * 1.111
            x = s * 5.33 + p.centre(y)
            h = p.elevation(y) - 0.296
            tip = (x + 0.063 * sin(y * 11), y + 0.027 * cos(y), h + 1.14)
            yard.pole("bark", (x, y, h - 0.221), tip, 0.062, 0.04, sides=7)
            if last:
                for drop in (0.211, 0.636):
                    yard.pole("elm", (*last[:2], last[2] - drop), (*tip[:2], tip[2] - drop), 0.038, sides=6)
            last = tip
    yard.box("stone", (-3.39, -11.087, 0.49), (2.083, 4.091, 0.382))
    for s in (-1, 1):
        for t in (-1, 1):
            yard.pole(
                "elm",
                (-3.51 + 0.71 * s, -11.067 + 1.83 * t, 0.58),
                (-3.51 + 0.71 * s, -11.067 + 1.83 * t, 2.71),
                0.071,
                sides=8,
            )
    roof(yard, (-3.51, -11.06, 2.584), 2.717, 4.84, 0.616, colour="elm", accent="elm")
    for off in (-0.986, 0.927):
        timber(yard, -3.313, -11.022 + off, 0.681, rng)
    yard.build()
    wall = Model("Liu | clay walls, raised sill and open lattice")
    cottage(wall, z, rng)
    wall.box("stone", (0, 8.329, z - 0.751), (9.132, 20.738, 1.047))
    wall.build()
    stores = Model("Liu | larder and last two eggs")
    kitchen(stores, z, rng)
    lived_in(stores, z, rng)
    examine("basket", (-1.396, 1.783, 2.533), (-2.132, 2.457, 1.899), 38.7)
    examine("meal", (-0.491, 15.937, 2.267), (-0.249, 16.463, 1.651), 38.1)
    stores.panel("elm", (-2.241, 2.617, z + 0.807), (1.283, 1.109, 0.081), spacing=0.096)
    for s in (-1, 1):
        for t in (-1, 1):
            stores.box("elm", (-2.241 + s * 0.462, 2.617 + t * 0.38, z + 0.386), (0.089, 0.094, 0.784))
    provision_basket(stores, (-2.126, 2.498, z + 0.848), rng)
    # The guests share the room, without duplicating the playable character.
    attendant(
        "Chen Huaian | waiting",
        (2.59, 13.447, z),
        0.89 * pi,
        rng,
        coat="hemp",
        trim="indigo",
        role="porter",
        height=1.81,
        together=True,
    )
    light("Door | daylight", (0.06, -0.776, z + 2.37), 2.473, color=(0.759, 0.859, 1))
    light("Pantry | skylight", (-2.304, 2.27, z + 2.347), 1.121, color=(0.841, 0.904, 1))
    weather(stores, "stars", ((-3.817, 3.817), (-1.414, 17.423), (1.31, 4.032)), 211, 0.009, rng)
    stores.build()
