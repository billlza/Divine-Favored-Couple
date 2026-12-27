"""A three-footed bronze furnace with two load-bearing ears and a removable lid.

All dimensions refer to the same local frame at the centre of the handles.
The lid's crosspiece and the examiner's grip use the very same pose.
"""

from math import cos, sin, pi, tau
from mathutils import Vector, Quaternion
from arm_ik import UP
from garment import smooth
from geometry import Model
from palm_fit import frame

GRIP_HEIGHT = 0.168
GRIP_RADIUS = 0.01192
GRIP_OFFSET = Vector((0, 0.032, 0.043))
GRIP_FRAME = frame((0, -1, 0), (0, 0, -1))
PAD = 0.009
LIP = 0.074
SEAT = LIP + 0.00041
SEED_RADIUS = 0.0187
SEED_BED = 0.041
ORIGIN = Vector()


def foot(m, a):
    radial = Vector((cos(a), sin(a), 0))
    normal = UP.cross(radial)
    arch = [radial * r + UP * z for r, z in ((0.077, -0.047), (0.087, -0.061), (0.106, -0.107), (0.117, -0.114))]
    m.cable("bronze", arch, 0.021, sides=19, end_radius=0.012)
    m.cushion("gold", arch[-1], (0.019, 0.019, 0.005), sides=17, loops=6)
    for side in (-1, 1):
        scroll = []
        for i in range(25):
            theta = tau * i / 24
            r = 0.019 * (1.0 - 0.869 * i / 24)
            scroll.append(
                0.095 * radial + side * normal * (r * cos(theta) + 0.014) + UP * (-0.057 + r * sin(theta))
            )
        m.cable("gold", scroll, 0.0027, sides=7, end_radius=0.0011)


def handles(m):
    for side in (-1, 1):
        # A flat underside leaves room for the fingers to carry the load.
        m.slab(
            "bronze",
            [
                (x * side, y, PAD + 0.015)
                for x, y in (
                    (0.098, -0.042),
                    (0.222, -0.051),
                    (0.259, -0.031),
                    (0.263, 0.026),
                    (0.219, 0.056),
                    (0.098, 0.039),
                )[::side]
            ],
            PAD,
            bevel=0.003,
        )
        for s in (-1, 1):
            points = []
            for i in range(29):
                u = i / 28
                x = side * (0.099 + 0.134 * u)
                y = s * (0.026 + 0.009 * sin(tau * u))
                points.append((x, y, 0.026 + 0.017 * sin(pi * u)))
            m.cable("gold", points, 0.0041, sides=8, end_radius=0.0024)
        m.cushion("jade", (side * 0.208, 0, 0.026), (0.024, 0.014, 0.009), sides=15, loops=9)


def burner():
    m = Model("Danyun | bronze vessel")
    m.lathe(
        "bronze",
        ORIGIN,
        [
            (0.061, -0.069),
            (0.083, -0.062),
            (0.107, -0.043),
            (0.123, -0.013),
            (0.122, 0.017),
            (0.111, 0.043),
            (0.096, 0.057),
            (0.101, 0.063),
            (0.108, 0.065),
            (0.108, 0.071),
            (0.105, LIP),
            (0.092, LIP),
            (0.091, 0.062),
            (0.077, 0.047),
            (0.061, SEED_BED),
        ],
        sides=96,
    )
    for r, z in ((0.121, -0.022), (0.122, 0.014), (0.101, 0.063), (0.095, -0.054)):
        m.hoop("gold", (0, 0, z), r, 0.0027, sides=89)
    m.hoop("celadon", (0, 0, 0.024), 0.119, 0.0043, sides=89)
    for j in range(32):
        axis = j * tau / 32
        arc = []
        for k in range(21):
            a = k * tau / 20
            angle = axis + 0.063 * cos(a)
            z = -0.004 + 0.014 * sin(a)
            arc.append((0.124 * cos(angle), 0.124 * sin(angle), z))
        m.cable("gold", arc, 0.00133, sides=6, end_radius=0.00087)
        if j % 2:
            m.cushion(
                "jade", (0.124 * cos(axis), 0.124 * sin(axis), -0.004), (0.0039, 0.0039, 0.0057), sides=11, loops=7
            )
    for j in range(3):
        foot(m, 0.153 + j * tau / 3)
    handles(m)
    return m


def pill():
    m = Model("Danyun | Hunyuan")
    centre = UP * (SEED_BED + SEED_RADIUS + 0.00017)
    m.cushion("panacea", centre, (SEED_RADIUS,) * 3, sides=57, loops=34)
    # The fine striations belong to the glaze. Nothing here casts light,
    # forms a cloud, or grows into an apparition around the medicine.
    for j in range(4):
        w = 0.284 + j * 1.511
        line = []
        for i in range(43):
            t = i / 42
            a = w + 2.36 * t + 0.117 * sin(16.71 * t + j)
            b = 0.256 + t * 1.887
            line.append(centre + 0.01868 * Vector((cos(a) * sin(b), sin(a) * sin(b), cos(b))))
        m.cable("pillVein", line, 0.000271, sides=6, end_radius=0.000058)
    return m


def cover():
    m = Model("Danyun | lid")
    m.lathe(
        "bronze",
        ORIGIN,
        [
            (0.016, 0.106),
            (0.041, 0.101),
            (0.067, 0.094),
            (0.086, 0.081),
            (0.093, SEAT),
            (0.103, SEAT),
            (0.107, 0.077),
            (0.107, 0.081),
            (0.092, 0.086),
            (0.084, 0.097),
            (0.063, 0.108),
            (0.036, 0.114),
            (0.016, 0.116),
            (0.011, 0.117),
        ],
        sides=81,
    )
    m.hoop("gold", (0, 0, 0.082), 0.104, 0.0023, sides=74)
    m.hoop("jade", (0, 0, 0.106), 0.066, 0.0029, sides=69)
    for j in range(21):
        angle = tau * j / 21
        m.cushion(
            "gold", (0.087 * cos(angle), 0.087 * sin(angle), 0.094), (0.00391, 0.00391, 0.00391), sides=9, loops=6
        )
    for side in (-1, 1):
        x = 0.078 * side
        m.cable(
            "bronze", [(x, 0.0, 0.093), (x, 0.0, 0.132), (x, 0.0, GRIP_HEIGHT)], 0.0081, sides=13, end_radius=0.0059
        )
        m.cushion("gold", (x, 0, GRIP_HEIGHT), (0.0129, 0.0129, 0.0129), sides=16, loops=11)
    m.pole("jade", (-0.079, 0, GRIP_HEIGHT), (0.079, 0, GRIP_HEIGHT), GRIP_RADIUS, sides=52)
    return m


def support(palm, s):
    rotation = frame((-0.57 * s, -1, 0.093), (0, -0.17, 1))
    top = max((rotation @ Vector(v)).z for v in palm.points)
    return Vector((0.219 * s, 0.076, PAD - top - 0.00049)), rotation


def raise_lid(t):
    lift = smooth(14.417, 15.431, t)
    sweep = smooth(14.961, 16.814, t)
    low = smooth(16.213, 17.787, t)
    return Vector((0.304 * sweep, 0.041 * lift + 0.061 * low, 0.165 * lift - 0.111 * low)), Quaternion(
        (0, 1, 0), 0.221 * sweep
    )
