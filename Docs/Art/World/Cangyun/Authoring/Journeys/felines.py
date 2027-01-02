"""The mountainside family and the black-cat vessel. Local animals look down -Y."""

from math import sin, cos, tau, pi
from random import Random
from mathutils import Vector
from geometry import Model
from surfaces import PALETTE
from movement import bind, joint


ZERO = (0, 0, 0)


def rigid(m, xyz, yaw, scale, bone=None):
    obj = m.build()
    obj.location = xyz
    obj.rotation_euler.z = yaw
    obj.scale = (scale,) * 3
    if bone:
        bind(obj, bone)
    return obj


def world(xyz, yaw, scale, point):
    a, b, c = point
    return Vector(xyz) + Vector((a * cos(yaw) - b * sin(yaw), b * cos(yaw) + a * sin(yaw), c)) * scale


def groom(m, density, length, *, facial=False):
    """Place guard hairs by polygon area. Roots follow the parent's joint."""
    rng = Random(m.name)
    fur = {"sable", "slateFur", "ivoryFur", "ochreFur", "stripe"}
    for face, index in list(zip(m.faces, m.slots, strict=True)):
        pigment = m.keys[index]
        if pigment not in fur:
            continue
        a = Vector(m.points[face[0]])
        for j in range(2, len(face)):
            b, c = (Vector(m.points[v]) - a for v in face[j - 1 : j + 1])
            normal = b.cross(c)
            count = int(0.5 * normal.length * density + rng.random())
            if not count:
                continue
            normal.normalize()
            for _ in range(count):
                u, v = rng.random(), rng.random()
                if u + v > 1:
                    u, v = 1 - u, 1 - v
                root = a + u * b + v * c
                if facial and root.y < -0.222 and abs(root.x) < 0.244:
                    continue
                direction = Vector((0.69 * normal.x if facial else 0.23 * normal.x, 0.853, -0.541))
                tangent = direction - normal * normal.dot(direction)
                tangent += Vector(tuple(rng.uniform(-0.19, 0.19) for k in range(3)))
                axis = (tangent.normalized() + normal * rng.uniform(0.263, 0.774)).normalized()
                across = normal.cross(axis).normalized()
                scale = length * rng.uniform(0.53, 1.41)
                start = root - normal * 0.072 * scale
                tip = root + axis * scale
                half = across * scale * rng.uniform(0.05, 0.114)
                tip_id = m.point(tip)
                band = [m.point(start - half), m.point(start + half), m.point(start + normal * scale * 0.174)]
                pigment_value = rng.uniform(0.489, 1.0)
                colour = Vector(PALETTE[pigment].pigment) * pigment_value
                for item in band:
                    m.paint[item] = tuple(colour * 0.731)
                m.paint[tip_id] = tuple(colour)
                for k in range(3):
                    m.smooth.append(len(m.faces))
                    m.face(pigment, band[k - 1], band[k], tip_id)


def paw(m, x, y, z, r, key):
    m.cushion(key, (x, y, z + 0.38 * r), (r, 0.95 * r, 0.46 * r), sides=16, loops=8)
    for k in range(4):
        u = (k - 1.5) * 0.459
        m.cushion(
            key,
            (x + u * r, y - (0.79 - 0.271 * u * u) * r, z + 0.287 * r),
            (0.318 * r, 0.531 * r, 0.294 * r),
            sides=9,
            loops=6,
            yaw=-u * 0.16,
        )
        m.cable(
            "bone",
            [
                (x + u * r, y - 0.956 * r, z + 0.31 * r),
                (x + u * r, y - 1.18 * r, z + 0.18 * r),
                (x + u * r, y - 1.33 * r, z + 0.077 * r),
            ],
            0.061 * r,
            end_radius=0.007 * r,
            sides=5,
        )


def skull(m, *, onyx=False, young=False, ears=None):
    fur = "sable" if onyx else "ochreFur"
    cheek = "slateFur" if onyx else "ivoryFur"
    m.cushion(fur, (0, 0.011, 0.047), (0.371, 0.347, 0.349), loops=17, sides=35)
    m.cushion(fur, (0, -0.267, -0.023), (0.191, 0.213, 0.164), loops=11, sides=25)
    # Lower supraorbital plane and a tapered bridge, broadest at the root.
    for s in (-1, 1):
        m.cable(
            fur,
            [
                (s * 0.036, -0.31, 0.101),
                (s * 0.087, -0.327, 0.102),
                (s * 0.196, -0.297, 0.167),
                (s * 0.316, -0.134, 0.157),
            ],
            0.063,
            end_radius=0.093,
            sides=13,
        )
        m.cable(
            "stripe",
            [
                (s * 0.089, -0.35, 0.068),
                (s * 0.137, -0.357, 0.101),
                (s * 0.237, -0.311, 0.149),
                (s * 0.336, -0.217, 0.181),
            ],
            0.0137,
            end_radius=0.0241,
            sides=7,
        )
        m.cable(
            cheek,
            [
                (s * 0.057, -0.361, -0.011),
                (s * 0.161, -0.342, -0.041),
                (s * 0.238, -0.289, -0.019),
                (s * 0.327, -0.213, 0.054),
            ],
            0.021,
            end_radius=0.061,
            sides=11,
        )
        m.cushion(cheek, (s * 0.089, -0.389, -0.114), (0.133, 0.101, 0.098), loops=11, sides=21)
        m.cushion(cheek, (s * 0.253, -0.15, -0.104), (0.137, 0.166, 0.159), loops=12, sides=19)
        m.cushion(fur, (s * 0.279, -0.117, 0.061), (0.119, 0.154, 0.149), loops=10, sides=19)
        for i in range(19):
            a = 0.239 + i * 0.113
            u = s * (0.279 + 0.039 * sin(a))
            v = -0.207 + 0.103 * cos(a)
            z = -0.033 - 0.107 * sin(a)
            m.pole(
                cheek,
                (u, v, z),
                (u + s * (0.118 + 0.067 * sin(a * 4)), v + 0.116, z - 0.026 - 0.128 * sin(a)),
                0.036,
                0.003,
                5,
            )
        # Ear cups have a recessed concha, a dark edge and a pale posterior spot.
        high = 0.561 if onyx else 0.417
        start = (s * 0.231, 0.018, 0.237)
        m.cushion(fur, start, (0.113, 0.093, 0.113), sides=14, loops=10)
        if onyx:
            shell = ears[s] if ears is not None else m
            shell.pole("sable", start, (s * 0.344, 0.027, high), 0.124, 0.019, 13)
            shell.cable(
                "mulberry",
                [(s * 0.18, -0.073, 0.297), (s * 0.329, -0.01, 0.521), (s * 0.372, -0.013, 0.301)],
                0.024,
            )
        else:
            m.cushion("ink", (s * 0.292, 0.04, 0.301), (0.123, 0.087, 0.141), loops=11, sides=19)
            m.cushion("ivoryFur", (s * 0.298, 0.116, 0.326), (0.074, 0.023, 0.067), loops=7, sides=13)
            m.cushion("blushFur", (s * 0.302, -0.031, 0.319), (0.084, 0.019, 0.093), loops=8, sides=17)
        # The eyelid spans an oblique plane; the catchlight sits on its own cornea.
        eye = 0.161 if not young else 0.168
        size = 0.051 if not young else 0.064
        m.cushion(
            "sable", (s * eye, -0.302, 0.044), (size * 1.34, 0.051, size * 1.07), yaw=s * 0.314, loops=9, sides=17
        )
        m.cushion(
            "irisAmber", (s * eye, -0.329, 0.046), (size, 0.036, size * 0.91), yaw=s * 0.314, loops=11, sides=18
        )
        m.cushion(
            "ink",
            (s * (eye - 0.006), -0.361, 0.043),
            (size * (0.33 if onyx else 0.58), 0.016, size * 0.781),
            loops=9,
            sides=15,
        )
        m.cushion("pearl", (s * eye - 0.011, -0.376, 0.059), (0.009, 0.006, 0.009), loops=5, sides=8)
        for sign in (-1, 1):
            rim = []
            for j in range(13):
                f = j / 12
                rim.append(
                    (
                        s * (eye + size * (f * 2.48 - 1.21)),
                        -0.327 - 0.029 * sin(pi * f) + 0.024 * (f - 0.5),
                        0.036 + 0.019 * f + size * (0.771 if sign > 0 else -0.69) * sin(pi * f),
                    )
                )
            m.cable("sable", rim, 0.0087, end_radius=0.0041, sides=5)
        m.cable(
            cheek,
            [
                (s * 0.091, -0.314, 0.114),
                (s * 0.154, -0.314, 0.136),
                (s * 0.21, -0.286, 0.174),
                (s * 0.309, -0.191, 0.167),
            ],
            0.021,
            end_radius=0.0061,
        )
        for j in range(4):
            m.cable(
                cheek,
                [
                    (s * 0.133, -0.44, -0.123 + 0.018 * j),
                    (s * 0.217, -0.491, -0.104 + 0.02 * j),
                    (s * 0.381, -0.527, -0.107 + 0.019 * j),
                    (s * (0.46 + j * 0.04), -0.531, -0.151 + 0.037 * j),
                ],
                0.003,
                end_radius=0.00091,
                sides=4,
            )

        if not onyx:
            for i in range(4):
                a = 0.073 + i * 0.079
                m.cable(
                    "stripe",
                    [
                        (s * (0.213 - 0.012 * i), -0.226 + 0.076 * i, 0.231),
                        (s * (0.331 + 0.009 * i), -0.137 + 0.09 * i, 0.199),
                        (s * 0.384, -0.074 + 0.057 * i, 0.066),
                        (s * 0.364, -0.129 + 0.067 * i, -0.054),
                    ],
                    0.023,
                    end_radius=0.0037,
                )
    for s in (-1, 1):
        for i in range(3):
            for j in range(4 - i):
                x = 0.071 + 0.031 * j + 0.009 * i
                m.cushion(
                    "ink",
                    (s * x, -0.488 + 0.002 * j * j, -0.094 - 0.023 * i),
                    (0.006, 0.007, 0.005),
                    sides=6,
                    loops=4,
                )
        for i in range(9):
            u = (i - 4) / 9
            m.cable(
                "silver",
                [
                    (s * 0.123, -0.483, -0.093 + 0.083 * u),
                    (s * 0.229, -0.537, -0.091 + 0.151 * u),
                    (s * 0.391, -0.557, -0.087 + 0.197 * u),
                    (s * (0.61 + 0.113 * sin(i * 9)), -0.507 + 0.09 * u, -0.139 + 0.271 * u),
                ],
                0.0026,
                end_radius=0.00087,
                sides=4,
            )
    nose = "sable" if onyx else "blushFur"
    m.cable(
        nose,
        [
            (-0.089, -0.459, -0.038),
            (-0.037, -0.476, -0.061),
            (0, -0.48, -0.064),
            (0.037, -0.476, -0.061),
            (0.089, -0.459, -0.038),
        ],
        0.03,
        sides=15,
    )
    for s in (-1, 1):
        m.cushion("ink", (s * 0.047, -0.498, -0.059), (0.022, 0.014, 0.013), sides=9)
        m.cable(
            "sable",
            [(0, -0.478, -0.086), (0, -0.482, -0.14), (s * 0.081, -0.472, -0.178), (s * 0.181, -0.412, -0.154)],
            0.0069,
        )
        m.pole("ivoryFur", (s * 0.114, -0.387, -0.157), (s * 0.121, -0.391, -0.247), 0.026, 0.004, 9)
    if not onyx:
        for j, (v, h, width) in enumerate(((-0.305, 0.213, 0.109), (-0.26, 0.271, 0.145), (-0.151, 0.349, 0.162))):
            m.cable(
                "stripe",
                [
                    (width * t, v + 0.031 * t * t, h - 0.022 * abs(t))
                    for t in (-1.0, -0.7, -0.31, 0, 0.31, 0.7, 1.0)
                ],
                0.0192,
                end_radius=0.013,
            )
        m.cable("stripe", [(0, -0.324, 0.17), (0, -0.274, 0.258), (0, -0.209, 0.312), (0, -0.139, 0.366)], 0.018)


def mandible(m, onyx):
    key = "slateFur" if onyx else "ivoryFur"
    m.cushion(key, (0, -0.275, -0.193), (0.163, 0.18, 0.086), sides=23, loops=10)
    m.cushion("mulberry", (0, -0.298, -0.182), (0.157, 0.141, 0.067), sides=20, loops=8)
    m.cushion("blushFur", (0, -0.349, -0.158), (0.116, 0.13, 0.031), sides=14, loops=7)
    for s in (-1, 1):
        m.pole("ivoryFur", (s * 0.103, -0.39, -0.186), (s * 0.114, -0.399, -0.134), 0.014, 0.004, 7)


def torso(m, onyx):
    fur = "sable" if onyx else "ochreFur"
    cream = "slateFur" if onyx else "ivoryFur"
    stripes = "slateFur" if onyx else "stripe"
    rings = 36
    t = 0
    previous = None
    for j in range(71):
        t = j / 70
        h = 0.861 + 0.121 * cos(4.731 * t) - 0.038 * sin(7.686 * t)
        w = 0.364 * (0.27 + 0.719 * sin(pi * t) ** 0.447) + 0.086 * cos(2 * pi * t) ** 2
        r = 0.323 + 0.061 * cos(t * 4.81)
        row = []
        for i in range(rings):
            a = tau * i / rings
            y = -0.947 + 1.984 * t + 0.129 * sin(pi * t) * cos(a * 2.617 + 0.47 * sin(t * 16.89))
            row.append(m.point((w * cos(a), y, h - r * sin(a))))
        if previous:
            for i in range(rings):
                dist = abs(i - rings * 0.25)
                stripe = j in (5, 6, 12, 13, 20, 21, 23, 30, 31, 39, 40, 47, 48, 56, 57, 62, 64) and not onyx
                tone = cream if dist < 5 else stripes if stripe and dist > 8 - j % 4 else fur
                m.smooth.append(len(m.faces))
                m.face(tone, previous[i - 1], previous[i], row[i], row[i - 1])
        else:
            m.face(fur, *reversed(row))
        previous = row
    m.face(fur, *previous)
    m.cushion(fur, (0, -0.749, 1.037), (0.361, 0.39, 0.394), loops=13, sides=23)
    m.cushion(cream, (0, -0.841, 0.876), (0.268, 0.321, 0.31), loops=11, sides=17)
    for j in range(12):
        u = j * 0.49
        m.cable(
            cream,
            [
                (0.184 * cos(u), -0.993, 0.911),
                (0.186 * cos(u), -1.076, 0.749),
                (0.171 * cos(u), -1.036, 0.527 + 0.066 * sin(7 * u)),
            ],
            0.051,
            end_radius=0.0013,
            sides=8,
        )
    for s in (-1, 1):
        x = 0.238 * s
        # Foreleg, carpus and the four raised toes of the front paw.
        m.cushion(fur, (x, -0.67, 0.757), (0.184, 0.243, 0.364), loops=10, sides=23)
        m.cable(
            fur,
            [(x, -0.61, 0.714), (x, -0.552, 0.487), (x, -0.644, 0.284), (x, -0.679, 0.118)],
            0.144,
            end_radius=0.096,
            sides=14,
        )
        paw(m, x, -0.719, 0, 0.149, cream)
        # The rear hock breaks in the opposite direction below the knee.
        m.cushion(fur, (x, 0.676, 0.77), (0.246, 0.321, 0.391), loops=12, sides=21)
        m.cable(
            fur,
            [(x, 0.662, 0.713), (x, 0.473, 0.568), (x, 0.787, 0.307), (x, 0.732, 0.111)],
            0.154,
            end_radius=0.083,
            sides=16,
        )
        paw(m, x, 0.676, 0, 0.143, cream)
        for i in range(4):
            h = 0.531 + i * 0.126
            m.cable(
                stripes,
                [
                    (s * (0.329 + 0.064 * sin(i)), 0.451, h),
                    (s * 0.474, 0.639, h + 0.043),
                    (s * 0.447, 0.817, h + 0.061),
                ],
                0.031,
                end_radius=0.004,
            )
        if not onyx:
            for i in range(3):
                m.hoop("stripe", (x, -0.671 + i * 0.039, 0.216 + 0.089 * i), 0.097 + 0.017 * i, 0.017)


def young_cat(name, xyz, yaw, scale, *, call=False, onyx=False):
    m = Model(name + " | trunk, legs, hocks and toe pads")
    torso(m, onyx)
    groom(m, 811 if onyx else 449, 0.049 if onyx else 0.041)
    rigid(m, xyz, yaw, scale)
    m = Model(name + " | ringed tail")
    path = []
    for i in range(39):
        t = i / 38
        path.append((0.51 * sin(2.617 * t), 0.873 + 1.216 * t, 0.923 - 0.587 * sin(pi * t) + 0.19 * t))
    m.cable("sable" if onyx else "ochreFur", path, 0.129, end_radius=0.047, sides=11)
    if not onyx:
        for i in range(0, 37, 4):
            m.cable("stripe", path[i : i + 3], 0.133 - 0.00213 * i, end_radius=0.131 - 0.00223 * i, sides=9)
    m.cushion("sable", path[-1], (0.052, 0.067, 0.051))
    tail = joint(
        name + " | tail",
        world(xyz, yaw, scale, path[0]),
        [
            (0, ZERO, (0, 0, -0.221)),
            (1.31, ZERO, (0, 0, 0.761)),
            (2.186, ZERO, (0, 0, 0.31)),
            (3.349, ZERO, (0, 0, 0.736)),
            (5.471, ZERO, (0, 0, -0.57)),
            (7.11, ZERO, (0, 0, 0.197)),
        ],
    )
    rigid(m, xyz, yaw, scale, tail)
    at = world(xyz, yaw, scale, (0, -0.993, 1.197))
    neck = world(xyz, yaw, scale, (0, -0.812, 1.143))
    # Negative rotation about local X raises a head facing down the Y axis.
    up = 0.614 if call else 0.49
    sign = 1.0 if call else -1.0
    keys = []
    for t, elev, az in (
        (0, 0.116, 0),
        (0.461, 0.053, -0.14),
        (1.173, up, sign * 0.147),
        (2.11, up * 0.72, sign * 0.279),
        (3.16, up, -sign * 0.31),
        (4.397, 0.139, -sign * 0.41),
        (5.38, 0.57, sign * 0.214),
        (7.08, 0.38, sign * 0.41),
    ):
        if onyx:
            # Keep the gape towards the oncoming stream. The head may strain
            # before and after the pull, but the prey can't follow a turn.
            elev, az = (0.319, 0.017 * az) if 1.8 < t < 4.4 else (elev * 0.784, az)
        else:
            # They look up at their father, then hear the visitors.
            if 3.1 < t < 4.69:
                az = sign * (1.349 if t < 4 else 1.216)
                elev = 0.139
            elif t >= 5.0:
                az = sign * 0.724
        keys.append((t, ZERO, (-elev * cos(yaw), -elev * sin(yaw), az)))
    look = joint(name + " | attention", neck, keys)
    m = Model(name + " | skull, cheek and cornea")
    skull(m, onyx=onyx, young=not onyx)
    groom(m, 1661 if onyx else 1211, 0.041, facial=True)
    rigid(m, at, yaw, scale, look)
    hinge = world(at, yaw, scale, (0, -0.127, -0.124))
    opening = 1.01 if onyx else 0.719 if call else 0.297
    times = (0, 0.379, 0.967, 1.941, 2.136, 2.431, 3.176, 4.169, 4.693, 5.731, 7.071)
    weights = (
        (0, 0.04, 0.37, 0.033, 0.14, 0.76, 1.0, 0.091, 0.113, 0.591, 0.03)
        if call
        else (0, 0.3, 1, 0.14, 0.653, 0.04, 0.16, 0.021, 0.49, 0.074, 0.021)
    )
    lower = joint(
        name + " | lower jaw",
        hinge,
        [
            (t, ZERO, (w * opening * cos(yaw), w * opening * sin(yaw), 0))
            for t, w in zip(times, weights, strict=True)
        ],
        parent=look,
    )
    m = Model(name + " | jaw and teeth")
    mandible(m, onyx)
    rigid(m, at, yaw, scale, lower)
