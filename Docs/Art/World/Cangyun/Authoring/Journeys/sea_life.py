"""Whale and cephalopod meshes for the storm. The wake is shaded separately."""

from math import cos, sin, tau, pi
from mathutils import Vector
from movement import bind, joint
from geometry import Model


ZERO = (0.0, 0.0, 0.0)


def flipper(m, xyz, axis, width, camber):
    origin = Vector(xyz)
    along = Vector(axis)
    side = Vector(width)
    normal = along.cross(side).normalized()
    prev = None
    for t, r in (
        (0, 0.17),
        (0.167, 0.41),
        (0.291, 0.54),
        (0.411, 0.647),
        (0.62, 0.596),
        (0.826, 0.319),
        (0.939, 0.184),
        (1, 0.021),
    ):
        mid = origin + along * t + normal * camber * sin(t * pi) + side * (0.22 * t**2)
        ring = [
            m.point(mid + r * (side * cos(a) + normal * 0.341 * sin(a))) for a in (tau * i / 14 for i in range(14))
        ]
        if prev:
            m.smooth.extend(range(len(m.faces), len(m.faces) + 14))
            m.join("whaleback", prev, ring)
        else:
            m.face("whaleback", *reversed(ring))
        prev = ring
    m.face("whaleback", *prev)


def leviathan():
    # The blowhole sits on the highest section of the head. Separate pleats
    # converge from the jaw towards the narrow ventral surface of the tail.
    origin = Vector((-19.487, 14.79, 3.333))
    body = Model("Rorqual | head, pleated throat and dorsal fin")
    prev = None
    profile = [
        (-13.5, 0.58, -0.43),
        (-10.1, 0.763, -0.783),
        (-7.91, 1.48, -0.816),
        (-4.63, 2.567, -0.246),
        (-2.33, 3.221, -0.213),
        (-0.69, 3.668, 0.019),
        (1.971, 3.949, 0.177),
        (4.31, 3.847, 0.416),
        (6.814, 3.573, 0.397),
        (8.123, 3.022, 0.221),
        (9.697, 2.383, 0.179),
        (10.949, 1.517, 0.167),
        (11.68, 0.513, 0.027),
        (11.76, 0.172, 0),
    ]
    for x, r, lift in profile:
        ring = []
        for i in range(48):
            a = tau * i / 48
            v = origin + Vector((x, 1.03 * r * cos(a), lift + 0.78 * r * sin(a)))
            ring.append(body.point(v))
        if prev:
            for i in range(48):
                key = "whaleback" if i < 27 or i > 44 else "ventral"
                body.smooth.append(len(body.faces))
                body.face(key, prev[i], prev[(i + 1) % 48], ring[(i + 1) % 48], ring[i])
        else:
            body.face("whaleback", *reversed(ring))
        prev = ring
    body.face("whaleback", *prev)
    for i in range(19):
        a = tau * (27.3 + 0.902 * i) / 48
        path = [origin + Vector((x, r * 1.031 * cos(a), h + 0.781 * r * sin(a))) for x, r, h in profile[5:13]]
        body.cable("brocade", path, 0.041, sides=5, end_radius=0.017)
    for s in (-1, 1):
        jaw = [origin + Vector((x, 1.031 * s * r * cos(0.103), h - 0.08 * r)) for x, r, h in profile[7:]]
        body.cable("ink", jaw, 0.081, end_radius=0.039)
        at = origin + Vector((4.246, 3.938 * s, 0.721))
        body.cushion("ink", at, (0.472, 0.134, 0.283), loops=11, sides=21)
        body.cushion("gold", at + Vector((0.027, 0.09 * s, 0.011)), (0.226, 0.079, 0.211), loops=8, sides=13)
        body.cushion("ink", at + Vector((0.068, 0.143 * s, 0.011)), (0.11, 0.061, 0.167), loops=9, sides=13)
        body.cushion("pearl", at + Vector((0.097, 0.183 * s, 0.113)), (0.034, 0.028, 0.041))
        flipper(
            body,
            origin + Vector((0.381, 3.29 * s, -0.619)),
            (-5.831, 4.48 * s, -1.967),
            (2.591, 1.21 * s, 0.09),
            0.873,
        )
    flipper(body, origin + Vector((-4.251, 0, 1.749)), (-1.939, 0, 2.671), (2.221, 0.01, 0), 0.071)
    body.cushion("ink", origin + Vector((4.23, 0, 3.401)), (0.386, 0.149, 0.086))
    motion = joint(
        "Rorqual | surge and recoil",
        origin,
        [
            (0, (-6, 3, -6), (0, -0.06, 0.08)),
            (0.877, (-4.17, 1.43, -4.16), (0, -0.119, 0.09)),
            (2.441, (-0.861, 0, -0.28), (0.133, -0.37, 0.108)),
            (3.649, (0, -0.371, 0.142), (0.189, -0.199, 0.041)),
            (4.271, (-1.37, -1, -0.22), (0.33, -0.339, -0.041)),
            (5.61, (-2.753, -2.931, -1.89), (0.77, -0.104, -0.213)),
            (7.881, (-6.18, -5.441, -6.331), (1.32, 0.227, -0.371)),
            (9.5, (-8, -6, -8), (1.41, 0.061, -0.361)),
        ],
    )
    bind(body.build(), motion)
    m = Model("Rorqual | flukes")
    for s in (-1, 1):
        flipper(m, origin + Vector((-12.47, 0.12 * s, -0.319)), (-3.51, 5.74 * s, -0.481), (2.66, 0.13, 0), 0.413)
    tail = joint(
        "Rorqual | tail fan",
        origin + Vector((-12.29, 0, -0.627)),
        [
            (0, ZERO, (0, 0.27, 0)),
            (1.39, ZERO, (0, -0.351, 0)),
            (2.81, ZERO, (0, 0.18, 0)),
            (4.86, ZERO, (0, -0.63, 0)),
            (6.011, ZERO, (0, 0.918, 0)),
            (9.5, ZERO, (0, 0.14, 0)),
        ],
        parent=motion,
    )
    bind(m.build(), tail)


def kraken(rng):
    m = Model("Kraken | mantle and brow")
    m.cushion("tentacle", (14.881, 11.61, 1.39), (5.115, 6.167, 4.19), loops=22, sides=48)
    for k in (-1, 1):
        u = 10.491
        v = 11.61 + k * 2.139
        m.cushion("ink", (u, v, 2.731), (0.619, 0.813, 0.741), loops=11, sides=18)
        m.cushion("gold", (u - 0.43, v, 2.731), (0.179, 0.617, 0.477), sides=24, loops=14)
        m.cushion("ink", (u - 0.581, v, 2.731), (0.082, 0.567, 0.111), sides=23)
    m.build()
    for i in range(13):
        m = Model(f"Kraken | arm and suction cups {i + 1}")
        d = -4.717 + 2.257 * i
        root = Vector((rng.uniform(11.491, 15.327), d, -1.737))
        reach = rng.uniform(8.71, 14.52)
        phase = i * 2.413
        axis = rng.uniform(1.11, 3.074)
        prev = None
        for j in range(39):
            t = j / 38
            turn = t * t
            x = 1.341 * sin(5.721 * t + phase) * (1.0 - 0.546 * t) - 3.16 * t - 1.06 * turn
            v = axis * sin(2.71 * t + 0.17 * phase) + 0.371 * sin(11.0 * t + phase)
            h = reach * (t + 0.047 * sin(5.31 * t - 0.36 * phase)) - 0.47 * turn**9
            p = root + Vector((x, v, h))
            r = (1.0 - 0.967 * t**1.71) * rng.uniform(0.519, 0.741)
            ring = [
                m.point(p + r * Vector((cos(a), sin(a), 0.161 * sin(2 * a + phase))))
                for a in (tau * k / 16 for k in range(16))
            ]
            if prev:
                m.smooth.extend(range(len(m.faces), len(m.faces) + 16))
                m.join("tentacle", prev, ring)
            prev = ring
            if j % 2:
                for s in (-1, 1):
                    uv = p + r * Vector((-0.837, 0.369 * s, 0))
                    m.rim("sucker", uv, r * 0.27, r * 0.091, angle=pi / 2 - 0.11 * s, sides=10)
                    m.cushion("mulberry", uv, (r * 0.079, r * 0.218, r * 0.213), loops=4, sides=8)
        m.face("tentacle", *prev)
        wait = 0.057 * i
        bone = joint(
            f"Kraken | strike {i + 1}",
            root,
            [
                (0, (2.13, 0, -9.54), (0, 0.717, 0.016)),
                (0.61 + wait, (1.34, 0.41, -4.11), (-0.26, 0.471, 0.119)),
                (2.18 + wait, (0, 0, -0.31), (0.037, 0.149, -0.019)),
                (3.771 + wait, (0, 0, 1.091), (0.171, -0.021, 0.016)),
                (5.16 + wait, (0, 0, 0.631), (-0.11, 0.073, -0.147)),
                (6.29 + wait, (0, 0, 0.677), (0.031, 0.171, 0.091)),
                (7.71 + wait, (2.31, 2.116, -0.171), (0.013, 0.643, -0.21)),
                (9.5, (3.5, 0.27, -6.667), (0.12, 0.931, -0.21)),
            ],
        )
        bind(m.build(), bone)
