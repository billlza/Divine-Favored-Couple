"""After the lightning, the thirty-six generals, and Kunlun's underground shrine."""

from math import pi, tau, cos, sin
import bpy
from mathutils import Vector

from company import attendant, gaze_at
from felines import rigid
from geometry import Model, weather, light, track
from movement import bind, clip, joint
from mountains import mesa
from stonework import blade, boulder, ring_seal


STILL = (0, 0, 0)


def scorched(m, p, rng):
    """Melted rock, not masonry. Rills become glassier at the crater lip."""
    bed = [v for v, _ in p.bands(-53, 10, 0.241)] + [10.0, 10.971]
    prev = None
    for j, y in enumerate(bed):
        row = []
        for i in range(-64, 65):
            side = 1 if i >= 0 else -1
            x = p.centre(y) + (p.edge(y, side) - p.centre(y)) * abs(i / 15)
            x += side * max(0, abs(i) - 15) ** 2 * 0.021
            u = x + rng.uniform(-0.033, 0.033)
            v = y + rng.uniform(-0.046, 0.046) if 0 < j < len(bed) - 1 else y
            r = (u * u + (v - 25) ** 2) ** 0.5
            noise = (
                0.296 * sin(4.311 * r + 1.337 * u) + 0.216 * sin(1.381 * u + 3.612 * v) + rng.uniform(-0.28, 0.27)
            )
            h = p.elevation(v) + (0.063 + min(1.67, max(0.0, abs(i) - 16) * 0.072)) * noise
            row.append(m.point((u, v, h)))
        if prev:
            for i in range(128):
                x, v, z = m.points[row[i]]
                dist = 0.83 * cos(1.41 * x + 0.147 * v) + 0.52 * sin(0.893 * v - 0.41 * x)
                key = "slag" if 0.031 * (v + 1.2) + dist > 0.267 else "charcoal"
                m.smooth.append(len(m.faces))
                m.face(key, prev[i], prev[i + 1], row[i + 1], row[i])
        prev = row
    # Glancing highlights along radial cracks. Fractures terminate at the
    # burn, rather than suggesting a paved route through a pile of rock.
    for i in range(59):
        angle = rng.uniform(-1.87, -1.174)
        initial = rng.uniform(15.28, 57.8)
        length = rng.uniform(1.3, 6.9)
        line = []
        for j in range(27):
            r = initial + j * length / 26
            x = 1.234 + r * cos(angle) + 0.111 * sin(0.531 * j) + rng.uniform(-0.037, 0.037)
            y = 24.966 + r * sin(angle)
            h = p.elevation(y)
            line.append((x, y, h + 0.008))
            if j % 2 == 0:
                r = rng.uniform(0.037, 0.176)
                m.cushion(
                    "vitreous",
                    (x, y, h - 0.003),
                    (r * 0.481, r, 0.012),
                    yaw=angle + pi / 2 + rng.uniform(-0.49, 0.49),
                    sides=7,
                    loops=4,
                )
        m.cable("ink", line, 0.017, end_radius=0.003, sides=6)
    # Stay outside the walking strip even at the inside edge of the bend.
    for side in (-1, 1):
        for _ in range(211):
            y = rng.uniform(-47, 10.91)
            dx = 17 * rng.random() ** 1.71 + 1.37 + 1.17 * sin(0.367 * y * 0.837 + side)
            x = p.edge(y, side) + side * dx
            if abs(y - 8.69) < 1.4 and abs(x - 3.44) < 1.45:
                continue
            r = min(0.267 * dx, rng.uniform(0.058, 1.46) ** 1.421)
            boulder(
                m,
                rng.choice(("charcoal", "cinder", "slag", "charcoal")),
                (x, y, p.elevation(y) - 0.16 * r),
                (r * 0.913, r * 1.34, r * rng.uniform(0.542, 1.419)),
                rng,
            )
        for j in range(19):
            x = rng.uniform(23, 74) * side
            y = -41 + 6.09 * j
            mesa(
                m,
                (x, y, rng.uniform(3.7, 9.79)),
                (rng.uniform(4, 17), rng.uniform(5, 14), 33),
                rng,
                key="charcoal",
                resolution=19,
            )


def pit(m, rng):
    rim_z = 3.26
    prev = None
    n = 201
    for r, height, noise in (
        (5.0, -49.0, 0.13),
        (10.0, -20.0, 0.67),
        (13.0, -4.89, 0.771),
        (13.781, -0.89, 0.261),
        (14.11, -0.091, 0.167),
        (14.739, 0.213, 0.391),
        (15.742, 0.971, 1.214),
        (16.531, 0.534, 0.419),
        (24.3, -0.437, 1.32),
        (45.21, -0.647, 2.47),
        (73.67, -1.111, 3.21),
    ):
        row = []
        for j in range(n):
            a = tau * j / n
            u, v = cos(a), sin(a)
            y = 24.966 + r * v
            extent = min(1.0, max(0.0, (y - 10.071) * 0.497))
            rho = r + extent * noise * (sin(a * 11.13) + 0.631 * sin(a * 21.13) + rng.uniform(-0.693, 0.638))
            h = rim_z + min(0, height) + extent * (max(0, height) + noise * rng.uniform(-0.911, 1.317))
            # Underlap the approach. Its winding profile continues to the rim.
            if y < 11.14:
                h = min(h, rim_z - 1.841 * max(0.0, (11.16 - y)) - 0.278)
            row.append(m.point((1.234 + rho * u, 24.966 + rho * v, h)))
        if prev:
            for i in range(n):
                key = "obsidian" if height < -3 else "slag" if i % 4 else "charcoal"
                m.face(key, prev[i - 1], row[i - 1], row[i], prev[i])
        else:
            m.face("ink", *row)
        prev = row
    for i in range(67):
        a = rng.uniform(-1.043, 4.231)
        r = rng.uniform(14.67, 16.39)
        x = 1.234 + cos(a) * r
        y = 24.966 + sin(a) * r
        h = rng.uniform(0.213, 2.161) * (0.793 + 0.43 * sin(a * 8.633))
        boulder(
            m,
            "charcoal" if i % 3 else "slag",
            (x, y, 3.926),
            (rng.uniform(0.527, 1.931), rng.uniform(0.34, 1.57), h),
            rng,
            lean=0.56,
            fracture=0.347,
        )
        for _ in range(4):
            height = rng.uniform(0.163, 0.931)
            u = x + rng.uniform(-1.067, 1.067)
            v = y + rng.uniform(-1.067, 1.067)
            m.pole(
                "vitreous",
                (u, v, 3.49),
                (u + 0.733 * height * cos(a), v + 0.783 * height * sin(a), 3.967 + height),
                0.137,
                0.021,
                5,
            )
    for i in range(246):
        a = rng.uniform(-0.573, 3.67)
        z = rng.uniform(-16, 3.08)
        r = 13.446 + max(-2.0, z * 0.127)
        boulder(
            m,
            rng.choice(("charcoal", "slag", "obsidian")),
            (1.234 + r * cos(a), 24.966 + r * sin(a), z),
            (rng.uniform(0.671, 1.98), rng.uniform(0.767, 2.21), rng.uniform(0.593, 2.134)),
            rng,
        )


def petals_at_surface(m, people, ground, rng):
    """Triangulated peach petals settle at actual points on the white robe."""
    bpy.context.view_layer.update()
    samples = []
    weights = []
    for obj in people:
        mesh = obj.data
        mesh.calc_loop_triangles()
        for tri in mesh.loop_triangles:
            # Weight by physical area, not by facial topology density.
            samples.append((obj, tuple(tri.vertices)))
            weights.append(tri.area * obj.scale.x**2)
    for obj, ijk in rng.choices(samples, weights, k=2307):
        a, b, c = (obj.matrix_world @ obj.data.vertices[j].co for j in ijk)
        u, v = rng.random(), rng.random()
        if u + v > 1:
            u, v = 1 - u, 1 - v
        o = a + u * (b - a) + v * (c - a)
        rad = rng.uniform(0.014, 0.046)
        axis = Vector([rng.uniform(-1.0, 1.0) for _ in range(3)]).normalized()
        side = axis.orthogonal().normalized()
        normal = axis.cross(side)
        phase, layer = rng.random(), o.z - ground + rng.uniform(-0.092, 0.091)
        ids = [
            m.mapped(o + rad * (axis * x + side * y + normal * z), phase, layer)
            for x, y, z in (
                (-0.911, 0, 0.34),
                (-0.14, -0.583, 0.037),
                (0.73, -0.531, 0.17),
                (0.62, 0, 0.237),
                (0.79, 0.564, 0.21),
                (-0.129, 0.591, 0.078),
                (0, 0, -0.143),
            )
        ]
        for j in range(6):
            m.face("votive", ids[(j + 5) % 6], ids[j], ids[6])


def thunder_basin(p, rng):
    m = Model("Glass | after the lightning")
    scorched(m, p, rng)
    pit(m, rng)
    weather(m, "petals", ((-4.0, 13.0), (1.117, 16.0), (4.74, 13.62)), 621, 0.044, rng)
    m.build()
    x, y, z = 3.443, 8.69, 3.309
    m = Model("Glass | limestone at the lip")
    m.lathe("charcoal", (x, y, z), [(1.27, -0.591), (0.926, -0.024), (0.611, -0.007)], sides=17, irregular=0.043)
    m.build()
    clip(6.25, (x, y, z + 1.0), 2.84, still=5.16)
    turn = joint(
        "White swordsman | to the lip",
        (x, y, z),
        [
            (0, STILL, STILL),
            (3.29, STILL, STILL),
            (4.483, STILL, (0, 0.043, -0.937)),
            (5.71, STILL, (0, 0.049, -1.113)),
        ],
    )
    look = joint(
        "White swordsman | searches below",
        (x, y, z + 1.547),
        [
            (0, STILL, STILL),
            (3.241, STILL, STILL),
            (3.94, STILL, (0.016, -0.033, -0.336)),
            (4.844, STILL, (0.166, -0.231, -0.153)),
            (6.234, STILL, (0.152, -0.29, -0.067)),
        ],
        parent=turn,
    )
    actors = attendant(
        "White swordsman | after the storm",
        (x, y, z),
        -0.867,
        rng,
        height=1.832,
        role="porter",
        coat="whiteCloth",
        trim="grey",
        belt="silver",
        neck=look,
        weapon=True,
        together=False,
    )
    petals = Model("Blossoms | converge on the swordsman")
    # Sample in the initial pose, before the turn.
    bpy.context.scene.frame_set(1)
    petals_at_surface(petals, actors, z, rng)
    petals.build()
    for obj in actors:
        if not obj.parent:
            bind(obj, turn)
    light("Glass | refracted sun", (4.37, 7.437, 5.431), 3.13, color=(0.971, 0.561, 0.217))


def folded_figure(m, y, z):
    """The hollow is deliberately smooth. There is no nose, brow or mouth."""
    m.lathe(
        "obsidian",
        (0, y, z),
        [
            (6.577, 0.03),
            (6.574, 0.461),
            (6.193, 0.721),
            (6.239, 1.327),
            (5.293, 1.469),
            (5.633, 2.291),
            (4.491, 2.813),
        ],
        sides=24,
    )
    for h, r in ((0.41, 6.654), (0.873, 6.241), (1.283, 6.326), (1.81, 5.696), (2.649, 4.84)):
        m.hoop("bronze", (0, y, z + h), r, 0.069, sides=64)
    for ring in range(2):
        for j in range(23):
            a = (j + 0.5 * ring) * tau / 23
            prev = None
            for k in range(12):
                t = k / 11
                f = 5.418 - 1.131 * ring + t**1.87 * 1.46
                w = 0.676 * (0.071 + 0.823 * sin(pi * t) ** 0.741)
                row = []
                for i in range(-5, 6):
                    u = i / 5
                    r = f - 0.38 * u * u + 0.14 * cos(5 * u)
                    row.append(
                        m.point(
                            (
                                r * cos(a) - w * u * sin(a),
                                y + r * sin(a) + w * u * cos(a),
                                z + 1.44 + 0.53 * ring + 1.71 * t + 0.41 * t**3,
                            )
                        )
                    )
                if prev:
                    m.band("bronze" if k < 9 else "edge", prev, row, smooth=True)
                prev = row
    # The front silhouette is defined by overlapping carved pleats.
    cross = [
        (2.76, 4.571, 0.81),
        (3.37, 4.164, 0.78),
        (6.041, 3.814, 0.71),
        (9.381, 3.19, 0.72),
        (11.411, 2.731, 0.71),
        (13.667, 2.471, 0.79),
        (14.341, 2.476, 0.831),
        (16.937, 3.217, 0.731),
        (18.6, 3.647, 0.713),
        (19.676, 3.321, 0.67),
        (20.061, 1.689, 0.831),
        (21.377, 1.297, 0.94),
    ]
    n = 161
    prev = None
    for idx, (h, w, d) in enumerate(cross):
        row = []
        for j in range(n):
            a = tau * j / (n - 1)
            fold = 0.25 * cos(17 * a + 0.134 * h) + 0.114 * sin(31 * a - 0.17 * h) + 0.061 * cos(43 * a + 0.16 * h)
            r = w + fold
            row.append(m.point((r * sin(a), y - r * d * cos(a), z + h - 0.413 * cos(a) * sin(0.911 * h + a * 5))))
        if prev:
            m.band("bronze" if idx == 1 else "ceramic", prev, row, smooth=True)
        prev = row
    for h in (13.554, 13.785, 14.031, 14.237):
        m.hoop("bronze", (0, y, z + h), 2.871, 0.146, sides=73, oval=0.846)
    for s in (-1, 1):
        # Broad lapel and cascading ridges suspended between elbow and hip.
        line = [
            (s * 1.281, y - 0.86, z + 20.581),
            (s * 1.794, y - 2.357, z + 19.081),
            (s * 0.14, y - 2.64, z + 16.73),
            (-s * 1.692, y - 1.972, z + 14.068),
        ]
        m.cable("grey", line, 0.491, end_radius=0.389, sides=17)
        m.cable("bronze", [(x + 0.331 * s, d - 0.381, h) for x, d, h in line], 0.102, sides=11)
        m.cushion("ceramic", (s * 3.089, y, z + 18.34), (1.616, 1.749, 1.52), sides=29, loops=19)
        m.cable(
            "grey",
            [
                (s * 3.48, y, z + 18.446),
                (s * 4.736, y - 0.67, z + 15.641),
                (s * 4.199, y - 3.697, z + 14.569),
                (s * 1.273, y - 4.126, z + 17.166),
            ],
            1.573,
            end_radius=0.864,
            sides=33,
        )
        for i in range(18):
            v = i / 17
            m.cable(
                "bronze" if i in (0, 16) else "ceramic",
                [
                    (s * (3.23 + 2.127 * v), y + 1.19 - 1.517 * v, z + 16.318),
                    (s * (4.153 + 1.41 * v), y - 1.641 + 0.293 * sin(v * 23), z + 6.181 + 5.361 * v),
                    (s * (3.434 + 2.141 * v), y - 3.46 - 0.241 * sin(v * 31), z + 8.138 + 4.853 * v),
                    (s * (1.29 + 1.163 * v), y - 4.318 - 0.373 * sin(v * pi), z + 16.561 - 0.19 * v),
                ],
                0.399,
                end_radius=0.171,
                sides=11,
            )
        # Joined palms, five fingers, separate distal joints.
        m.cushion("pale", (s * 0.371, y - 4.217, z + 17.8), (0.491, 0.74, 1.17), sides=31, loops=19)
        for j, h in enumerate((0.943, 1.541, 1.73, 1.417, 1.179)):
            d = y - 4.816 + 0.276 * j
            root = z + (17.857 if j == 0 else 18.347)
            m.cable(
                "pale",
                [
                    (s * 0.39, d, root),
                    (s * 0.26, d + 0.056, root + 0.493 * h),
                    (s * 0.181, d + 0.143, root + h * 0.813),
                    (s * 0.134, d + 0.213, root + h),
                ],
                0.206,
                end_radius=0.107,
                sides=14,
            )
        for j in range(11):
            a = tau * j / 11
            m.cushion(
                "jade" if j % 3 else "bronze",
                (s * (1.321 + 0.851 * cos(a)), y - 4.127 + 0.977 * sin(a), z + 17.042 + 0.581 * cos(a)),
                (0.227, 0.218, 0.237),
                sides=13,
            )
    # Featureless concave mask framed by a stone hood.
    m.cushion("obsidian", (0, y + 0.932, z + 23.147), (2.607, 2.447, 3.746), sides=59, loops=37)
    prev = None
    for j in range(61):
        u = (j - 30) / 30
        w = 2.214 * (1.02 + 0.197 * u) * (0.021 + max(0.0, 1.0 - u * u)) ** 0.524
        row = []
        for i in range(57):
            a = (i / 56 - 0.5) * pi
            x = w * sin(a)
            d = y - 2.113 - 0.451 * (1 - u * u) * sin(a) ** 2 + 0.447 * u * u
            row.append(m.point((x, d, z + 22.666 + u * 2.847)))
        if prev:
            m.band("pale", prev, row, smooth=True)
        prev = row
    for s in (-1, 1):
        curve = [
            (s * 0.097, y - 2.54, z + 25.471),
            (s * 1.727, y - 2.73, z + 24.361),
            (s * 2.293, y - 2.82, z + 23.17),
            (s * 2.027, y - 2.93, z + 21.079),
            (s * 0.14, y - 2.02, z + 19.74),
        ]
        m.cable("bronze", curve, 0.206, end_radius=0.141, sides=14)
        for j in range(9):
            u = j / 8
            m.cable(
                "obsidian",
                [
                    (s * 0.29, y - 0.041, z + 26.847),
                    (s * (2.813 + 0.336 * u), y - 0.786 - 0.419 * u, z + 24.01),
                    (s * (2.31 + 0.728 * u), y - 0.984 - 1.131 * u, z + 21.113),
                    (s * (2.67 + 0.168 * u), y - 1.114 - u, z + 18.87),
                ],
                0.527,
                end_radius=0.391,
                sides=14,
            )
    ring_seal(m, (0, y + 3.691, z + 21.23), 10.421, key="bronze", vertical=True, count=31)
    for r in (9.81, 10.93, 11.141):
        m.rim("edge", (0, y + 3.62, z + 21.23), r, 0.079, sides=97)


def huajin(xyz, yaw, rng, *, neck=None, wrists=None):
    return attendant(
        "Hua Jin",
        xyz,
        yaw,
        rng,
        role="mender",
        coat="jade",
        trim="pearl",
        belt="ink",
        height=1.69,
        together=True,
        ranked=True,
        neck=neck,
        wrists=wrists,
    )


def inspection(x, y, z, rng):
    clip(5, (x, y, z + 0.94), 2.693, still=1.53)
    # Diminishing tremor as the presence passes, then one unsteady breath.
    knees = joint(
        "Hua Jin | under pressure",
        (x, y, z),
        [
            (
                t,
                (0.008 * sin(26 * t), 0.006 * sin(t * 11), 0),
                (0.016 * sin(26 * t), 0.083 * sin(0.891 * t) + 0.014 * cos(31 * t), 0.04 * sin(t * 2)),
            )
            for t in [j * 0.111 for j in range(29)]
        ]
        + [(3.581, STILL, (-0.073, -0.047, -0.081)), (4.731, STILL, (0.037, 0.019, 0.054))],
    )
    head = joint(
        "Hua Jin | lower the head",
        (x, y, z + 1.442),
        [
            (0, STILL, (0.411, -0.093, 0.019)),
            (0.84, STILL, (0.147, 0.096, -0.14)),
            (1.24, STILL, (-0.329, 0.019, -0.066)),
            (1.53, STILL, (-0.274, 0.133, -0.171)),
            (2.92, STILL, (-0.291, 0.181, -0.096)),
            (3.811, STILL, (-0.211, 0.063, -0.169)),
            (4.79, STILL, (0.247, -0.087, 0.131)),
        ],
        parent=knees,
    )
    arms = joint(
        "Hua Jin | hands tremble",
        (x, y, z + 1.041),
        [
            (j * 0.093, STILL, (0.103 * sin(23 * j * 0.093), 0.039 * cos(j * 3.01), 0.031 * sin(j * 2.43)))
            for j in range(35)
        ]
        + [(3.716, STILL, (-0.071, 0, 0.043)), (4.913, STILL, STILL)],
        parent=knees,
    )
    for obj in huajin((x, y, z), -2.561, rng, neck=head, wrists={-1: arms, 1: arms}):
        if not obj.parent:
            bind(obj, knees)
    m = Model("Hua Jin | the will withdraws")
    for strand in range(11):
        start = strand * tau / 11
        r = 0.397 + 0.137 * cos(2.417 * strand)
        m.cable(
            "divination",
            [
                (
                    x + r * cos(start + i * 0.079),
                    y + r * sin(start + i * 0.079),
                    z + 0.023 + 0.059 * sin(start + 3 * i * 0.079),
                )
                for i in range(29)
            ],
            0.0087,
            end_radius=0.0017,
            sides=5,
        )
    m.build()


def undercourt(p, rng):
    z = 2.47
    m = Model("Under Kunlun | descending aisle")
    track(
        m,
        p,
        -46,
        -8,
        keys=("coal", "obsidian", "jet", "coal", "obsidian"),
        span=0.73,
        columns=6,
        apron=0.827,
        bed="midnight",
        rng=rng,
    )
    for side in (-1, 1):
        m.box("obsidian", (side * 9.11, -34.861, 10.063), (2.0, 24.41, 21.271))
        m.box("obsidian", (side * 21.117, 11.013, 18.654), (3.0, 69.14, 43.811))
        m.box("midnight", (side * 14.109, -22.931, 17.31), (21.4, 1.089, 41.174))
        for y in (-41.71, -36.89, -32.08, -27.17, -22.51, -17.61, -12.71, -8.11):
            h = p.elevation(y)
            x = p.edge(y, side) + side * 0.631
            m.lathe(
                "obsidian",
                (x, y, h - 0.21),
                [(0.439, -8.991), (0.511, 0.347), (0.316, 0.547), (0.194, 0.731), (0.246, 1.191), (0.281, 1.419)],
                sides=12,
            )
            m.cushion("edge", (x, y, h + 1.237), (0.119, 0.117, 0.284), sides=13)
            if y < -23 or y > -12:
                light("Kunlun | descent", (x - side * 0.28, y, h + 1.47), 4.111, color=(0.071, 0.517, 0.811))
        for j in range(8):
            d = -15.111 + 7.333 * j
            x = side * (8.394 + max(0, d - 11) * 0.246)
            h = 35.117
            m.lathe(
                "obsidian",
                (x, d, 0),
                [
                    (2.46, 0),
                    (2.331, z + 0.883),
                    (2.139, z + 1.111),
                    (1.767, z + 1.617),
                    (1.574, z + 2.3),
                    (1.42, h - 2.338),
                    (2.617, h - 0.817),
                    (2.76, h),
                ],
                sides=21,
            )
            for k in range(13):
                a = tau * k / 13
                u = x + 1.514 * sin(a)
                v = d + 1.514 * cos(a)
                m.pole("bronze", (u, v, z + 2.164), (u, v, h - 2.216), 0.048, 0.071, 6)
            for b in (4.12, 4.311, 5.341, 14.253, 14.79, 25.241, 32.864):
                m.hoop("edge" if b == 5.341 else "bronze", (x, d, b), 1.64, 0.047, sides=37)
            for s in (-1, 1):
                m.pole("coal", (x, d, h - 2.78), (x + 3.971 * s, d, h - 0.176), 0.531, 0.977, 8)
            m.rim("bronze", (x - side * 1.917, d, z + 2.633), 0.744, 0.067, angle=pi / 2, sides=32)
            if j >= 2:
                light("Kunlun | side light", (x - side * 2.063, d, z + 3.117), 10.167, color=(0.121, 0.766, 1.247))
    m.box("midnight", (0, 43.313, 16.113), (41.117, 1.443, 46.868))
    m.box("midnight", (0, -47.673, 9.41), (25, 1.477, 22.93))
    m.box("obsidian", (0, -35.106, 16.331), (19, 24.38, 0.881))
    m.box("obsidian", (0, 8.891, 35.593), (43, 72.19, 1.417))
    m.box("ink", (0, -22.714, 25.611), (16.3, 1.611, 20.81))
    m.box("ink", (0, 0, 0), (53, 96, 4.247))
    for j in range(25):
        d = -6.97 + j * 2.064
        for i in range(-9, 10):
            m.panel(
                "wet" if abs(i) <= 1 else "obsidian",
                (2.061 * i, d, z - 0.147),
                (2.051, 2.056, 0.293),
                spacing=0.516,
            )
    for i in range(2):
        m.hoop("bronze", (0, 34.37, z - 0.023), 10.213 + 0.226 * i, 0.033, sides=77)
    weather(m, "stars", ((-11, 11), (-21, 34), (3.141, 20.71)), 1437, 0.023, rng)
    m.build()
    m = Model("Under Kunlun | faceless presence")
    folded_figure(m, 34.37, z)
    m.build()
    light("Kunlun | above the palms", (-2.83, 27.413, 26.359), 41.33, color=(0.417, 0.741, 1.513), landmark=True)
    light("Kunlun | carved hand", (3.513, 25.713, 19.647), 24.785, color=(0.943, 0.613, 0.291), landmark=True)
    light(
        "Kunlun | pleated limestone", (-3.941, 26.913, 12.467), 43.141, color=(0.261, 0.586, 0.883), landmark=True
    )
    light("Kunlun | around the foot", (1.331, 22.461, 5.941), 11.113, color=(0.981, 0.627, 0.283), landmark=True)
    inspection(0.662, 21.789, z, rng)


def general(rank, xyz, azimuth, power, rng):
    """Four material batches per figure. Armour and glaive move together."""
    m = Model(f"Thunder guard {rank:02d}")
    m.lathe(
        "obsidian",
        (0, 0, 0),
        [
            (0.31, 0.336),
            (0.314, 0.49),
            (0.234, 0.74),
            (0.193, 0.991),
            (0.291, 1.308),
            (0.237, 1.419),
            (0.129, 1.501),
        ],
        sides=15,
        oval=0.823,
    )
    for k in range(6):
        m.hoop("bronze", (0, 0, 0.913 + k * 0.033), 0.226 + 0.009 * k, 0.017, sides=13, oval=0.844)
    for s in (-1, 1):
        x = s * 0.167
        m.cable(
            "ink",
            [(s * 0.111, 0, 0.637), (x, -0.043, 0.456), (s * 0.198, 0, 0.113)],
            0.106,
            end_radius=0.071,
            sides=10,
        )
        m.cushion("ink", (s * 0.191, -0.057, 0.081), (0.093, 0.179, 0.078), yaw=s * 0.17, sides=13)
        m.cushion("bronze", (s * 0.169, -0.126, 0.439), (0.111, 0.041, 0.129), loops=5, sides=10)
        for k in range(4):
            a = (k + 0.5) * 0.341 * s
            for j in range(4):
                r = 0.24 + 0.016 * j
                m.box(
                    "bronze" if (j + k + rank) % 7 == 0 else "ink",
                    (r * sin(a), -0.847 * r * cos(a), 1.137 + 0.069 * j),
                    (0.093, 0.043, 0.081),
                    a,
                )
        m.cable(
            "obsidian",
            [(0.273 * s, 0, 1.314), (0.367 * s, -0.057, 1.034), (0.314 * s, -0.319, 1.051 + s * 0.103)],
            0.093,
            end_radius=0.059,
            sides=9,
        )
        m.cushion("ink", (0.314 * s, -0.331, 1.051 + s * 0.103), (0.069, 0.064, 0.091), sides=11)
        for i in range(4):
            m.cushion(
                "bronze" if i == 2 else "obsidian",
                (s * (0.271 + 0.031 * i), 0, 1.413 - 0.054 * i),
                (0.153, 0.171, 0.064),
                loops=4,
                sides=9,
            )
        m.pole("bronze", (s * 0.317, -0.077, 1.391), (s * 0.553, -0.131, 1.594), 0.049, 0.003, 7)
    m.cushion("ink", (0, -0.047, 1.61), (0.154, 0.146, 0.193), sides=13, loops=7)
    m.lathe(
        "bronze",
        (0, -0.031, 1.503),
        [(0.179, 0.119), (0.171, 0.193), (0.109, 0.267), (0.036, 0.307), (0.011, 0.443)],
        sides=11,
    )
    for s in (-1, 1):
        m.cable(
            "edge",
            [(0.021 * s, -0.188, 1.606), (0.063 * s, -0.191, 1.61), (0.113 * s, -0.151, 1.623)],
            0.012,
            end_radius=0.004,
        )
        m.cable(
            "bronze",
            [(s * 0.143, -0.121, 1.649), (s * 0.121, -0.153, 1.541), (s * 0.037, -0.127, 1.454)],
            0.033,
            end_radius=0.011,
            sides=7,
        )
    m.pole("ink", (0.341, -0.331, 0.037), (0.341, -0.331, 2.317), 0.033, 0.023, 9)
    m.pole("edge", (0.341, -0.331, 2.219), (0.341, -0.331, 2.659), 0.071, 0.003, 6)
    for s in (-1, 1):
        m.cable(
            "bronze",
            [(0.341, -0.331, 2.183), (0.341 + s * 0.147, -0.331, 2.261), (0.341 + s * 0.116, -0.331, 2.473)],
            0.034,
            end_radius=0.003,
        )
    # The shock arrives in order around the formation. Never move inward.
    delay = 0.819 + 0.62 * (rank % 18) / 17 + rng.uniform(0, 0.263)
    a = sin(azimuth)
    b = -cos(azimuth)
    away = Vector((-a, -b, 0))
    strength = rng.uniform(0.79, 1.47)
    keys = []
    for t, d, u, lift in (
        (0, 0, 0, 0),
        (delay, 0, 0, 0),
        (delay + 0.289, 0.421, -0.557, 0.167),
        (delay + 0.774, 0.816, -0.256, 0.473),
        (delay + 1.41, 1.0, 0.169, 0.011),
        (delay + 2.39, 1.08, 0.111, 0.0),
        (5.881, 1.19, 0.113, 0),
    ):
        keys.append(
            (
                t,
                (away.x * d * strength, away.y * d * strength, lift * strength),
                (u * cos(azimuth), u * sin(azimuth), d * 0.17 * sin(rank)),
            )
        )
    reaction = joint(f"Recoil {rank:02d}", xyz, keys)
    rigid(m, xyz, azimuth, power, reaction)


def bolt(m, origin, target, phase, rng, *, radius=0.046):
    a, b = Vector(origin), Vector(target)
    width = (a - b).length
    columns = max(7, round(width * 1.469))
    path = [a]
    for j in range(1, columns):
        u = j / columns
        jitter = min(1.0, width * 0.23) * sin(pi * u)
        path.append(a.lerp(b, u) + Vector([rng.uniform(-0.476, 0.471) for _ in range(3)]) * jitter)
    path.append(b)
    start = len(m.points)
    sides = 5
    m.cable("prisonArc", path, radius, end_radius=0.009, sides=sides)
    for i in range(start, len(m.points)):
        m.chart[i] = (((i - start) // sides) / columns, phase)


def break_circle(xyz, rng):
    x, y, z = xyz
    # Step past the line, catch weight, turn the head before the shoulder,
    # and only then let the blade rise.
    root = joint(
        "Chen Huai'an | one step",
        xyz,
        [
            (0, STILL, STILL),
            (0.431, (-0.069, -0.153, 0.039), (0.057, 0, -0.021)),
            (0.936, (-0.051, -0.577, 0.004), (0.03, -0.021, -0.016)),
            (1.467, (0, -0.713, 0.017), (0.013, -0.026, 0.029)),
            (2.313, (0, -0.747, 0), STILL),
            (3.273, (0, -0.753, 0.057), (0, 0.039, 0.849)),
            (4.413, (0, -0.739, 0.01), (0.017, 0.014, 2.717)),
            (5.489, (0, -0.743, 0), (0, 0.033, 2.887)),
        ],
    )
    head = joint(
        "Chen Huai'an | first glance",
        (x, y, z + 1.493),
        [
            (0, STILL, (0.113, 0, -0.101)),
            (1.177, STILL, (0.071, 0, 0.03)),
            (2.147, STILL, (-0.037, 0, 0.139)),
            (2.961, STILL, (-0.049, -0.03, 0.753)),
            (3.639, STILL, (-0.06, -0.033, 0.691)),
            (4.818, STILL, (-0.077, 0.036, 0.147)),
            (6.0, STILL, (0.011, 0, 0.013)),
        ],
        parent=root,
    )
    blade_arm = joint(
        "Chen Huai'an | raise sword",
        (x + 0.265, y - 0.077, z + 1.101),
        [
            (0, STILL, STILL),
            (0.914, STILL, (0.233, -0.169, 0.011)),
            (1.68, STILL, (0.084, -0.041, 0.029)),
            (3.337, STILL, (0.291, -0.114, 0.107)),
            (4.39, STILL, (-0.021, -0.131, 0.046)),
            (5.121, STILL, (-0.841, -0.171, 0.113)),
            (6.419, STILL, (-1.169, -0.19, 0.139)),
        ],
        parent=root,
    )
    feet = {}
    for s in (-1, 1):
        p = (x + s * 0.107, y, z)
        lag = 0.0 if s == 1 else 0.589
        feet[s] = joint(
            f"Chen Huai'an | pivot {s:+}",
            p,
            [
                (0, STILL, STILL),
                (0.19 + lag, STILL, STILL),
                (0.46 + lag, (s * 0.027, -0.469, 0.136), (-0.193, 0, 0)),
                (0.82 + lag, (0, -0.81 - 0.117 * s, 0), STILL),
                (2.68 + lag, (0, -0.81 - 0.117 * s, 0), STILL),
                (3.21 + lag, (-s * 0.093, -0.771, 0.096), (0, 0, 1.517)),
                (3.871 + lag, (-s * 0.203, -0.732 + 0.037 * s, 0), (0, 0, 2.951)),
            ],
        )
    for obj in attendant(
        "Chen Huai'an | torn blue robe",
        xyz,
        0,
        rng,
        role="porter",
        coat="indigo",
        trim="coal",
        height=1.69,
        together=False,
        neck=head,
        wrists={1: blade_arm},
        gesture="grip",
        feet=feet,
    ):
        if not obj.parent:
            bind(obj, root)
    m = Model("Chen Huai'an | bare sword")
    blade(m, (x + 0.283, y - 0.196, z + 0.719), (0.239, -1.0, -0.166), scale=1.129, guard="bronze")
    bind(m.build(), blade_arm)
    m = Model("Chen Huai'an | torn hem")
    for j in range(24):
        a = tau * j / 24
        r = rng.uniform(0.19, 0.437)
        row = []
        for i in range(13):
            t = i / 12
            x0 = x + (0.189 + 0.181 * t) * sin(a) - r * t * t
            d = y - (0.141 + 0.207 * t) * cos(a) + 0.19 * t * t
            h = z + 0.911 - 0.76 * t + 0.149 * t * t * sin(9 * t + a) + 0.176 * t * t
            this = [
                m.mapped(
                    (x0 + 0.067 * k * (1.0 - 0.93 * t) * cos(a), d + 0.037 * k * sin(a), h + 0.027 * k), t, j / 24
                )
                for k in (-1, 1)
            ]
            if row:
                m.band("tornBlue" if j % 7 else "indigo", row, this)
            row = this
    bind(m.build(), root)


def thunder_prison(p, rng):
    from voyage import field

    z = 2.10
    y = 5.217
    radius = 14.731
    m = Model("Thunder | the broken circle")
    field(m, "cloudSea", 256, 239, 137, 167, -13.041)
    track(
        m,
        p,
        -45,
        -19,
        keys=("obsidian", "coal", "jet", "coal"),
        columns=4,
        span=1.263,
        bed="midnight",
        apron=2.816,
        rng=rng,
    )
    for s in (-1, 1):
        for j in range(8):
            d = -41 + j * 2.941
            x = p.edge(d, s) + s * 2.471
            h = p.elevation(d)
            m.lathe("obsidian", (x, d, h), [(0.627, -13), (0.447, 0.034), (0.273, 0.379), (0.411, 0.569)], sides=8)
            m.rim("edge", (x, d, h + 0.976), 0.319, 0.021, angle=pi / 2)
            if j % 3 == 0:
                light("Thunder | bridge", (x, d, h + 1.081), 3.517, color=(0.314, 0.714, 1.813))
        for j in range(19):
            mesa(
                m,
                (s * rng.uniform(36, 93), rng.uniform(-57, 111), rng.uniform(4, 33)),
                (rng.uniform(3.119, 9.17), rng.uniform(4, 11), rng.uniform(11, 39)),
                rng,
                floating=True,
                resolution=16,
            )
    m.lathe(
        "midnight",
        (0, y, z),
        [(1.0, -21.31), (17.12, -9.071), (22.57, -3.43), (24.5, -0.321), (24.5, -0.159)],
        sides=113,
    )
    for i in range(-12, 13):
        for j in range(-12, 13):
            x, v = i * 2.027, j * 2.027
            if x * x + v * v > 23.541**2:
                continue
            d = y + v
            # Cover the join with the sloping bridge using a single course.
            if d < -19.011 and abs(x) < 6.18:
                continue
            m.panel(
                "obsidian" if (i + 3 * j) % 7 else "wet", (x, d, z - 0.084), (2.022, 2.021, 0.167), spacing=0.677
            )
    for r in (5.36, 5.491, 12.417, 12.567, 14.41, 15.057, 17.163):
        m.hoop("bronze" if r not in (12.567, 15.057) else "edge", (0, y, z - 0.017), r, 0.031, sides=131)
    for j in range(12):
        a = tau * j / 12
        x, d = 21.29 * cos(a), y + 21.29 * sin(a)
        if abs(x) < 4.0:
            continue
        m.lathe(
            "obsidian",
            (x, d, z),
            [(1.281, -0.134), (1.076, 1.18), (0.773, 1.79), (0.619, 11.46), (0.587, 12.88)],
            sides=9,
        )
        for h in (1.131, 1.463, 10.93, 11.091, 11.511):
            m.hoop("bronze", (x, d, z + h), 0.987, 0.074, sides=17)
        m.rim("bronze", (x, d, z + 14.373), 1.543, 0.129, angle=a + pi / 2)
        m.rim("edge", (x, d, z + 14.373), 1.291, 0.049, angle=a + pi / 2)
    clip(6.5, (-2.691, -6.913, z + 1.291), 9.617, still=1.814)
    tips = []
    for j in range(36):
        # Keep the two roads through the ring physically clear.
        a = 0.481 + (pi - 2 * 0.481) * (j % 18) / 17 + (j // 18) * pi
        x, d = radius * sin(a), y - radius * cos(a)
        yaw = gaze_at(x, d, (0, y))
        size = rng.uniform(1.297, 1.63)
        general(j, (x, d, z), yaw, size, rng)
        spear = (
            x + size * (0.341 * cos(yaw) + 0.331 * sin(yaw)),
            d + size * (0.341 * sin(yaw) - 0.331 * cos(yaw)),
            z + 2.659 * size,
        )
        tips.append(spear)
        tip = (x * 0.234, y + 0.234 * (d - y), 17.36)
        bolt(m, spear, tip, j / 36, rng)
        bolt(m, tip, (0.29, y + 0.11, 22.37), 1.0 - j / 36, rng, radius=0.074)
        if j % 3 == 2:
            light(
                "Thunder | blue fire",
                (x * 0.89, y + 0.89 * (d - y), z + 2.941),
                11.796,
                color=(0.184, 0.497, 1.373),
            )
    for i, v in enumerate(tips):
        bolt(m, tips[i - 1], v, (i % 18) / 18, rng, radius=0.037)
    weather(m, "stars", ((-31, 31), (-29, 31), (z + 0.121, z + 17.23)), 1134, 0.023, rng)
    m.build()
    light("Thunder | outer line", (-4.48, -11.143, 4.623), 5.613, color=(0.971, 0.581, 0.169), landmark=True)
    light("Thunder | eye", (0, y, 4.196), 11.13, color=(0.137, 0.673, 1.479), landmark=True)
    break_circle((-4.709, -8.466, z), rng)
