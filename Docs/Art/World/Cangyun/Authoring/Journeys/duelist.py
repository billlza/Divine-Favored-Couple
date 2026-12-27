"""Qingxuan draws with both hands before the gust reaches the edge of the court."""

from math import cos, pi, sin, tau
from mathutils import Quaternion, Vector

from arm_ik import grip, UP
from company import attendant
from felines import rigid
from geometry import Model
from movement import FPS, joint
from siege import hand_sword

REST = (0, 0, 0)
TURN = Vector((0, 1, 0))
ROLL = Vector((1, 0, 0))
DURATION = 7.25
DRAW_END = 2.125
HEIGHT = 9.56
ACTOR = Vector((-0.411, 14.379, HEIGHT))


def ease(a, b, x):
    q = max(0.0, min(1.0, (x - a) / (b - a)))
    return q * q * (3 - 2 * q)


def scabbard():
    """Model the bore and the wall separately. Never hide the blade in a solid rod."""
    m = Model("Qingxuan | case")

    def course(r, h):
        return [m.point((r * cos(i * tau / 32), r * sin(i * tau / 32), h)) for i in range(32)]

    # The centre of the retaining hand is the case origin. Its lacquered
    # collar begins 87 mm closer to the pommel, beyond the fingers.
    profile = [
        (0.01324, -0.087),
        (0.01432, -0.087),
        (0.01441, -0.079),
        (0.01441, 0.063),
        (0.0175, 0.079),
        (0.01783, 0.278),
        (0.01741, 0.797),
        (0.01634, 0.917),
        (0.01221, 0.941),
    ]
    wall = [course(r, h) for r, h in profile]
    for i, (a, b) in enumerate(zip(wall, wall[1:])):
        m.join("gold" if i in (0, 1, 3, 7) else "teal", a, b)
    m.face("gold", *wall[-1])
    end = course(0.01283, 0.915)
    m.join("ink", end, wall[0])
    m.face("ink", *reversed(end))
    for h in (0.082, 0.091, 0.286, 0.293, 0.815, 0.821, 0.877, 0.909):
        m.hoop("gold", (0, 0, h), 0.01787, 0.00173, sides=24)
    for side in (-1, 1):
        for j in range(7):
            h = 0.328 + j * 0.063
            m.cable(
                "jade",
                [
                    (0.01756 * sin(t), side * 0.01756 * cos(t), h + 0.031 * t)
                    for t in (-0.6, -0.25, 0.08, 0.36, 0.64)
                ],
                0.0011,
                sides=4,
            )
    return m


def draw(t):
    """Slide on one axis until the point passes the lip. Only then may
    the grip turn to present the edge or the sheath swing down."""
    draw = ease(0.858, DRAW_END, t)
    lift = ease(DRAW_END, 2.817, t)
    settle = ease(2.817, 4.62, t)
    tail = ease(4.62, 7.18, t)
    breath = 0.0048 * sin(4.1 * t)
    center = Vector((-0.041 + 0.641 * draw, -0.411 + 0.103 * draw, 1.081 + 0.206 * draw + breath))
    # The scabbard slides in the opposite direction. At full draw the
    # tip must be entirely beyond the collar before either wrist turns.
    parallel = Quaternion(TURN, -pi * 0.5)
    socket = center + parallel @ UP * (0.274 + draw * 0.935)
    hilt = center + Vector(
        (
            -0.188 * lift - 0.027 * settle,
            -0.232 * lift + 0.066 * settle,
            0.122 * lift - 0.137 * settle - 0.047 * tail,
        )
    )
    casing = socket + Vector(
        (0.191 * lift + 0.04 * settle, 0.065 * lift, -0.217 * lift - 0.137 * settle + 0.013 * tail)
    )
    sword = (
        Quaternion(ROLL, -0.347 * lift - 0.073 * settle + 0.132 * tail)
        @ Quaternion(TURN, -pi * 0.5 + 1.18 * lift + 0.253 * settle - 0.33 * tail)
        @ Quaternion(UP, 0.13 * lift - 0.085 * settle)
    )
    hide = Quaternion(ROLL, -0.256 * lift - 0.061 * settle) @ Quaternion(
        TURN, -pi * 0.5 - 1.05 * lift + 0.128 * settle
    )
    return (hilt, sword), (casing, hide)


def hat_mesh():
    m = Model("Qingxuan | cap")

    def course(r, h, warp, depth):
        return [
            m.point((r * cos(t), depth * sin(t), h + warp * cos(2 * t))) for t in (i * tau / 48 for i in range(48))
        ]

    prev = None
    for r, h, warp, d, key in (
        (0.078, 0.004, 0.002, 0.086, "ink"),
        (0.133, -0.008, 0.006, 0.145, "ink"),
        (0.134, -0.002, 0.006, 0.145, "gold"),
        (0.084, 0.017, 0.003, 0.097, "ink"),
        (0.084, 0.033, 0.002, 0.095, "indigo"),
        (0.082, 0.036, 0.002, 0.094, "bronze"),
        (0.081, 0.054, 0.0, 0.093, "teal"),
        (0.079, 0.115, 0, 0.069, "ink"),
        (0.063, 0.141, 0, 0.056, "indigo"),
        (0.034, 0.161, 0, 0.041, "ink"),
        (0.019, 0.164, 0, 0.022, "gold"),
    ):
        row = course(r, h, warp, d)
        if prev:
            m.join(key, prev, row)
        else:
            base = row
        prev = row
    m.face("gold", *row)
    inner = course(0.072, 0.097, 0, 0.071)
    m.join("ink", inner, base)
    m.face("ink", *reversed(inner))
    m.cushion("jade", (0, -0.097, 0.042), (0.017, 0.011, 0.017), sides=18)
    for i in range(12):
        a = tau * i / 12
        m.cable(
            "brocade",
            [
                (r * cos(a), d * sin(a), z)
                for r, d, z in (
                    (0.083, 0.094, 0.057),
                    (0.081, 0.07, 0.114),
                    (0.062, 0.056, 0.143),
                    (0.04, 0.041, 0.16),
                )
            ],
            0.00142,
            sides=4,
        )
    return m


def release_hat():
    m = hat_mesh()
    start = ACTOR + Vector((0, -0.009, 1.647))
    keys = [(0, REST, REST), (1.75, REST, REST)]
    # A lifting gust, followed by gravity and two short rocking contacts.
    for tick in range(1, 43):
        t = tick / FPS
        rock = ease(0.16, 0.89, t)
        turn = ease(0, 1.33, t)
        bounce = ease(0.87, 1.47, t)
        roll = pi * rock + 0.231 * sin(pi * bounce)
        rotation = (0.21 * turn - 0.16 * bounce, roll, 0.97 * turn)
        floor = (
            HEIGHT
            - start.z
            - min(
                (
                    Quaternion((0, 0, 1), rotation[2])
                    @ Quaternion(TURN, rotation[1])
                    @ Quaternion(ROLL, rotation[0])
                    @ Vector(v)
                ).z
                for v in m.points
            )
        )
        # Vertical velocity at release is 2.5 m/s. Stop descending only
        # when the actual tilted brim or finial meets the paving.
        free = 2.5 * t - 4.905 * t * t
        lift = 0.0
        for a, b, h in ((0.88, 1.126, 0.072), (1.126, 1.274, 0.024), (1.274, 1.369, 0.007)):
            if a < t < b:
                lift = 4 * h * (t - a) * (b - t) / (b - a) ** 2
        delta = (
            0.854 * ease(-0.06, 0.916, t) - 0.224 * ease(0.93, 1.61, t),
            0.201 * turn - 0.562 * bounce,
            max(free, floor + 0.00052 + lift),
        )
        keys.append((1.75 + t, delta, rotation))
    cap = joint("Qingxuan | hat release", start, keys)
    rigid(m, start, 0, 1, cap)


def wind(rng):
    """Separate locks and split robe tails respond with a delay at each tip."""
    for i in range(6):
        hair = i < 4
        side = 1 if i % 2 else -1
        origin = ACTOR + Vector(
            (side * (0.049 if hair else 0.143), 0.052 if hair else 0.073, 1.57 if hair else 0.968)
        )
        keys = []
        delay = 1.36 + 0.101 * i
        for frame in range(int(DURATION * FPS) + 1):
            t = frame / FPS
            f = ease(delay, delay + 0.814, t) * (1 - 0.91 * ease(3.01, 6.79, t))
            flick = 0.223 * sin(13.391 * t - i) + 0.108 * cos(18.63 * t + i)
            keys.append(
                (
                    t,
                    REST,
                    (
                        f * (1.272 + flick),
                        side * f * (0.57 + 0.24 * sin(i * 0.779 + 8.141 * t)),
                        0.17 * f * sin(5.817 * t),
                    ),
                )
            )
        bone = joint(f"Qingxuan | gust {i}", origin, keys)
        m = Model(f"Qingxuan | trailing {'lock' if hair else 'panel'} {i}")
        if hair:
            for j in range(14):
                phase = rng.random() * tau
                length = rng.uniform(0.397, 0.651)
                points = []
                for k in range(11):
                    s = k / 10
                    points.append(
                        (
                            side * (0.013 * (j % 3) + 0.026 * s + 0.056 * sin(phase + 2.3 * s) * s),
                            0.006 * j + 0.083 * s + 0.061 * sin(s * pi),
                            -s * length,
                        )
                    )
                m.cable("hair", points, 0.00393, end_radius=0.00061, sides=5)
        else:
            prev = None
            for j in range(22):
                u = j / 21
                path = []
                for k in range(15):
                    v = k / 14
                    x = side * (0.063 * u + 0.107 * (1 + u) * v)
                    y = 0.043 * u + 0.081 * sin(4.1 * u) + 0.033 * sin(12.61 * v + u)
                    z = -0.794 * u + 0.062 * u * sin(4 * v + u)
                    path.append(m.point((x, y, z)))
                if prev:
                    m.band("indigo" if j < 20 else "teal", prev, path, smooth=True)
                prev = path
        rigid(m, origin, 0, 1, bone)


def qingxuan(rng):
    neck = joint(
        "Qingxuan | attention",
        ACTOR + Vector((0, 0, 1.441)),
        [
            (0, REST, REST),
            (1.75, REST, REST),
            (2.871, REST, (-0.102, 0, 0.084)),
            (4.651, REST, (0.023, 0.013, 0.149)),
            (DURATION, REST, (0.01, 0, 0.039)),
        ],
    )
    attendant(
        "Qingxuan",
        ACTOR,
        0,
        rng,
        role="porter",
        coat="indigo",
        trim="teal",
        ranked=True,
        height=1.69,
        topknot=False,
        separate_arms=True,
        neck=neck,
        together=False,
    )
    hilt, sheath = zip(*(draw(i / FPS) for i in range(int(DURATION * FPS) + 1)))
    grip("Qingxuan | sword", ACTOR, 1, hilt, hand_sword("Qingxuan", REST, profile=(0.297, 0.571, 0.766)))
    grip("Qingxuan | sheath", ACTOR, -1, sheath, scabbard())
    wind(rng)
    release_hat()
