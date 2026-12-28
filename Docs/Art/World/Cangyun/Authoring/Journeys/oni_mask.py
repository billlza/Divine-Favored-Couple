"""Carved mask and articulated lower jaw shared by the two visits."""

from math import cos, exp, pi, sin, tau
from random import Random

from company import sew
from fine_hair import strand
from garment import smooth
from mathutils import Vector
from oni_rig import model

NECK = Vector((0.0, -0.073, 0.873))
BITE = Vector((0.0, -0.081, 0.061))
GILT = "oldGilt"
RED = "oxblood"
IRON = "riverIron"


def horn(m, s):
    """Grooves run from the ferrule to the tip, diminishing with the
    taper. Fine growth ridges travel around the true curved cross-section.
    """

    def core(t):
        x = 0.123 + 0.131 * sin(2.41 * t) + 0.073 * t - 0.051 * t * t
        y = -0.043 - 0.179 * sin(2.57 * t) + 0.28 * t * t
        h = 0.243 + 0.447 * t + 0.071 * sin(3.17 * t)
        return Vector((s * x, y, h))

    lines = [[] for _ in range(9)]
    row = None
    across = Vector((1.0, 0.0, 0.0))
    for j in range(119):
        t = j / 118
        axis = (core(t + 0.001) - core(t - 0.001)).normalized()
        normal = axis.cross(across).normalized()
        across = normal.cross(axis)
        radius = 0.073 * (1.0 - 0.983 * t) ** 1.17
        width = radius * (1.0 + 0.041 * sin(117 * t + 0.47 * sin(13 * t)))
        ring = []
        for k in range(54):
            a = tau * k / 54 + 0.49 * t
            direction = across * cos(a) + normal * sin(a)
            r = width * (1.0 - 0.049 * cos(a * 9.0 - 4.41 * t) + 0.031 * sin(5 * a + 7.3 * t))
            p = core(t) + direction * r
            idx = m.point(p)
            ring.append(idx)
            if t > 0.19:
                g = (0.671 + 0.213 * smooth(0.173, 0.61, t)) * (1.0 + 0.117 * sin(17 * a + 7 * t))
                m.paint[idx] = (0.813 * g, 0.677 * g, 0.401 * g, 0.691)
            if k % 6 == 0 and 0.17 < t < 0.83:
                lines[k // 6].append(p)
        if row:
            m.smooth.extend(range(len(m.faces), len(m.faces) + 54))
            m.join(GILT if j in (9, 10, 16, 17, 18, 21) else IRON if j < 22 else "antler", row, ring)
        else:
            m.face(IRON, *reversed(ring))
        if j in (7, 13, 19):
            m.cable(GILT, [m.points[i] for i in ring], 0.0063 if j != 13 else 0.0033, sides=8, closed=True)
        row = ring
    m.face("antler", *row)
    for l in lines:
        m.cable("bone", l, 0.0013, sides=4, end_radius=0.00019)


def mask(m):
    # Bronze cheek ridges and an overhanging brow frame two deep sockets.
    # Longitudinal loops carry the brow, the bridge and the muzzle.
    def crown(a, t):
        x = 0.183 * cos(t) * sin(a)
        z = 0.157 + 0.207 * sin(t)
        y = -0.011 - 0.181 * cos(t) * cos(a)
        if cos(a) > 0:
            u = abs(x)
            nose = exp(-((x / 0.039) ** 2) - ((z - 0.137) / 0.069) ** 2)
            socket = exp(-(((u - 0.071) / 0.059) ** 2) - ((z - 0.164) / 0.031) ** 2)
            jaw = exp(-(((z - 0.061) / 0.057) ** 2) - ((x / 0.12) ** 2))
            malar = exp(-(((u - 0.119) / 0.031) ** 2) - ((z - 0.117) / 0.039) ** 2)
            brow = exp(-(((u - 0.071) / 0.079) ** 2) - ((z - 0.204 - 0.391 * (u - 0.07)) / 0.024) ** 2)
            y += cos(a) * (0.041 * socket - 0.049 * nose - 0.071 * jaw - 0.027 * malar - 0.027 * brow)
            # The lower rim tucks into the hinged plate.
            y += 0.044 * smooth(0.047, -0.037, z)
        return x, y, z

    sew(m, RED, [[crown(tau * k / 176, -1.54 + 3.08 * j / 96) for k in range(176)] for j in range(97)], ends=True)
    for s in (-1, 1):
        horn(m, s)
        m.cushion(RED, (s * 0.039, -0.203, 0.117), (0.043, 0.029, 0.027), sides=31, loops=19)
        m.cushion("charcoal", (s * 0.033, -0.231, 0.113), (0.0171, 0.0073, 0.0077), loops=11, sides=17)
        # Ear shields, suspended rings and a punched liner.
        m.cushion(IRON, (s * 0.173, -0.043, 0.141), (0.027, 0.071, 0.106), loops=17, sides=28)
        m.rim(GILT, (s * 0.181, -0.087, 0.089), 0.041, 0.0061, angle=s * 1.13, sides=38, width=1.37)
        for i in range(7):
            t = i / 6
            m.cushion(
                GILT,
                (s * (0.179 + 0.014 * sin(t * pi)), -0.101 + 0.053 * t, 0.111 + 0.087 * t),
                (0.009, 0.009, 0.009),
                loops=6,
                sides=11,
            )

        # Two hand-cut strokes beside the eye and a curling cheek stripe.
        for j in range(3):
            arc = []
            for k in range(43):
                t = k / 42
                x = s * (0.041 + 0.107 * t)
                z = 0.087 + 0.031 * t + 0.011 * sin(t * 1.57 * pi) + 0.009 * j
                arc.append((x, -0.213 + 0.101 * t**1.7 + 0.007 * j, z))
            m.cable(GILT if j == 1 else IRON, arc, 0.0041, sides=7, end_radius=0.0013)
        for j in range(3):
            arch = []
            for k in range(49):
                t = k / 48
                arch.append(
                    (
                        s * (0.009 + 0.149 * t),
                        -0.211 + 0.091 * t * t,
                        0.186 + 0.061 * t + 0.013 * sin(pi * t) + j * 0.009,
                    )
                )
            m.cable(IRON if j == 0 else (GILT if j == 1 else RED), arch, 0.011, sides=9, end_radius=0.0027)
    m.cushion(RED, (0.0, -0.213, 0.129), (0.049, 0.037, 0.033), loops=23, sides=33)
    m.cable(
        GILT,
        [(0.0, -0.204, 0.219), (0.0, -0.226, 0.187), (0.0, -0.241, 0.153), (0.0, -0.25, 0.131)],
        0.0053,
        sides=9,
        end_radius=0.0021,
    )
    m.cushion("jadePatina", (0.0, -0.198, 0.259), (0.023, 0.013, 0.049), loops=21, sides=27)
    m.rim(GILT, (0.0, -0.201, 0.259), 0.023, 0.0043, width=2.13, sides=41)
    for k in range(3):
        m.cable(
            GILT,
            [
                (0.167 * sin(a), -0.011 - 0.161 * cos(a), 0.266 + 0.017 * k - 0.026 * cos(a))
                for a in [tau * j / 81 for j in range(81)]
            ],
            0.0043,
            closed=True,
            sides=7,
        )


def socket(m, s):
    def edge(t, h, lift=0.0):
        eye = (1.0 - t * t) ** 0.71
        return Vector(
            (
                s * (0.079 + 0.057 * t),
                -0.192 + 0.031 * t + 0.016 * t * t - 0.017 * eye - lift,
                0.163 + 0.014 * t + 0.018 * h * eye,
            )
        )

    previous = None
    for j in range(55):
        t = -0.997 + j * 1.994 / 54
        band = []
        for k in range(13):
            v = (k - 6) / 6
            p = edge(t, v, 0.0047 * (1.0 - v * v))
            band.append(m.point(p))
        if previous:
            m.band("emberGaze", previous, band, smooth=True)
        previous = band
    for rim in (-1, 1):
        line = [edge(-1 + 2 * j / 54, rim) for j in range(55)]
        m.cable(IRON, line, 0.0061 if rim > 0 else 0.0047, sides=9, end_radius=0.0021)
    p = edge(-0.137, 0.0, 0.007)
    m.cushion("ink", p, (0.0047, 0.0047, 0.0147), loops=12, sides=17)
    m.cushion("silver", p + Vector((-0.004, -0.004, 0.006)), (0.0023, 0.0021, 0.0027), loops=7, sides=9)


def sockets(m):
    for s in (-1, 1):
        socket(m, s)


def maw(m, jaw):
    m.cushion("gullet", (0.0, -0.156, 0.027), (0.093, 0.064, 0.079), sides=37, loops=21)
    jaw.cushion(RED, (0.0, -0.059, -0.093), (0.117, 0.077, 0.061), sides=43, loops=21)
    jaw.cushion(IRON, (0.0, -0.079, -0.121), (0.087, 0.061, 0.039), sides=39, loops=19)
    for s in (-1, 1):
        m.cable(
            "demonIvory",
            [
                (s * 0.071, -0.209, 0.073),
                (s * 0.08, -0.231, 0.059),
                (s * 0.082, -0.239, 0.019),
                (s * 0.079, -0.24, -0.006),
            ],
            0.017,
            sides=13,
            end_radius=0.0019,
        )
        jaw.cable(
            "demonIvory",
            [
                (s * 0.087, -0.097, -0.093),
                (s * 0.106, -0.137, -0.053),
                (s * 0.121, -0.15, -0.017),
                (s * 0.141, -0.153, 0.039),
            ],
            0.021,
            sides=15,
            end_radius=0.0019,
        )
    for i in range(8):
        u = (i - 3.5) / 3.5
        x = 0.058 * u
        y = -0.23 + 0.01 * u * u
        m.pole("demonIvory", (x, y, 0.061), (x, y - 0.004, 0.034 + 0.006 * abs(u)), 0.0083, 0.005, sides=9)
        jaw.pole("bone", (x, y + 0.101, -0.091), (x, y + 0.091, -0.063), 0.008, 0.0043, sides=9)
    for j in range(3):
        path = []
        for k in range(47):
            u = (k - 23) / 23
            path.append((0.106 * u, -0.137 + 0.048 * u * u, -0.081 + 0.027 * u * u - 0.019 * j))
        jaw.cable(GILT if j == 1 else RED, path, 0.0041, sides=7)


def mane_path(a, height, length, wave, side):
    def lock(t):
        u = 0.119 * sin(a)
        x = u * (1.0 + 0.91 * t) + side * 0.053 * sin(3.31 * t + a) * t
        h = 0.297 + 0.037 * cos(a) + height * 0.43 * sin(3.71 * t) - length * t**1.81
        return Vector((x, 0.081 + 0.109 * cos(a) + 0.297 * t + 0.073 * sin(2.41 * t) + wave * t, h))

    return lock


def mane(m):
    rng = Random("Autumn iron")
    m.cushion("charcoal", (0.0, 0.077, 0.221), (0.199, 0.193, 0.177), loops=23, sides=47)
    for j in range(79):
        a = 2.399 * j
        height = rng.uniform(0.213, 0.417)
        length = rng.uniform(0.311, 0.657)
        wave = rng.uniform(-0.07, 0.11)
        side = 1 if sin(a) > 0 else -1
        lock = mane_path(a, height, length, wave, side)
        path = [lock(k / 34) for k in range(35)]
        m.cable("charcoal" if j % 4 else "riverIron", path, rng.uniform(0.021, 0.041), sides=8, end_radius=0.0011)
        for i in range(14):
            b = tau * i / 14
            phase = rng.uniform(0.0, tau)
            points = []
            for k in range(27):
                t = k / 26
                r = (0.041 + 0.0031 * sin(5.31 * t + phase)) * (1.0 - 0.73 * t * t)
                p = lock(t) + r * Vector((cos(b + 0.317 * t), 0.731 * sin(b), sin(b + 0.317 * t)))
                points.append(p)
            strand(
                m,
                points,
                rng.uniform(0.000317, 0.000837),
                0.00013,
                pigment="pewterHair" if i % 7 == 0 else "inkHair",
                density=0.913,
            )


def face(rig, torso):
    skull = rig.hinge("neck", NECK, torso, rig.regard)
    m = model("mask")
    mask(m)
    sockets(m)

    def shout(t):
        if rig.avatar:
            call = smooth(9.61, 10.53, t) - smooth(11.91, 13.227, t)
            pulse = smooth(7.671, 7.99, t) - smooth(8.113, 8.417, t)
            return (0.073 + 0.43 * call + 0.173 * pulse + 0.071 * rig.impact(t) + rig.breath(t), 0.0, 0.0)
        return (
            0.03 + 0.037 * (1.0 + sin(t * 2.41)) + 0.087 * (smooth(2.0, 2.31, t) - smooth(5.6, 7.13, t)),
            0.0,
            0.0,
        )

    jaw = rig.hinge("jaw", NECK + BITE, skull, shout)
    lower = model("mandible")
    maw(m, lower)
    rig.bind(m, skull)
    rig.bind(lower, jaw)
    hair = model("mane")
    mane(hair)
    fall = rig.hinge(
        "crown",
        NECK,
        skull,
        lambda t: (0.031 * sin(2.731 * t) + 0.11 * rig.impact(t), 0.061 * sin(t), 0.027 * sin(t * 1.713)),
    )
    rig.bind(hair, fall)
