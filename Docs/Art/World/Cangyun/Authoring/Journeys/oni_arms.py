"""Kinematic velvet-lined gauntlets. The pose is the same for a bone as
for its armour and light source. Finger joints are sampled in local space
so a turn of the upper arm carries both the fire and the fist with it."""

from math import cos, sin, tau

from garment import smooth
from mathutils import Quaternion, Vector
from oni_armour import GILT, IRON, LACQUER
from oni_rig import DIGITS, DROP, LOWER, PALM, UPPER, ZERO, model

BICEPS = 0.447
ULNA = 0.421
GLOVE = 0.151
BONE = (0.061, 0.043, 0.037)
Y = Vector((0.0, 1.0, 0.0))


def pauldron(m):
    m.put(
        "ravenCloth",
        ZERO,
        DROP,
        [
            (0.071, -0.091),
            (0.123, -0.003),
            (0.127, 0.097),
            (0.117, 0.201),
            (0.121, 0.287),
            (0.091, 0.411),
            (0.061, 0.49),
        ],
        sides=27,
    )
    m.cushion(IRON, (0.0, 0.0, -0.017), (0.159, 0.159, 0.147), sides=39, loops=19)
    for i, r in enumerate((0.161, 0.159, 0.151, 0.137, 0.129)):
        h = 0.011 + 0.071 * i
        m.put(
            LACQUER if i % 2 else IRON,
            (0.0, 0.0, -h),
            DROP,
            [(r * 0.871, -0.053), (r, -0.017), (r * 1.053, 0.041), (r * 1.03, 0.047), (r * 0.971, 0.051)],
            sides=37,
        )
        m.hoop(GILT, (0.0, 0.0, -h - 0.043), r * 1.047, 0.005, sides=37)
        for k in range(18):
            a = tau * (k + 0.5 * (i % 2)) / 18
            m.cushion(
                GILT, (r * 1.041 * cos(a), r * 1.041 * sin(a), -h - 0.023), (0.008, 0.008, 0.008), loops=5, sides=7
            )
    m.cushion(IRON, (0.0, 0.0, -BICEPS), (0.103, 0.103, 0.104), sides=21, loops=13)


def vambrace(m, s):
    m.put(
        "ravenCloth",
        ZERO,
        DROP,
        [(0.081, -0.073), (0.1, 0.077), (0.107, 0.161), (0.067, 0.351), (0.061, 0.453)],
        sides=27,
    )
    m.put(
        IRON,
        ZERO,
        DROP,
        [(0.111, 0.013), (0.119, 0.057), (0.127, 0.13), (0.113, 0.209), (0.083, 0.331), (0.079, 0.391)],
        sides=37,
    )
    for h, r in ((0.041, 0.119), (0.231, 0.113), (0.343, 0.089), (0.383, 0.083)):
        m.hoop(LACQUER, (0.0, 0.0, -h), r, 0.011, sides=33)
        for offset in (-0.013, 0.013):
            m.hoop(GILT, (0.0, 0.0, -h + offset), r, 0.004, sides=33)
    for i in range(5):
        a = (i - 2) * 0.427
        points = []
        for j in range(43):
            t = j / 42
            r = 0.117 + 0.027 * sin(4.91 * t) - 0.007 * t
            b = a + 0.17 * sin(4.31 * t)
            points.append((s * r * cos(b), r * sin(b), -0.061 - 0.291 * t))
        m.cable(GILT, points, 0.006, end_radius=0.0031, sides=8)
    m.cushion("jadePatina", (0.129 * s, 0.0, -0.149), (0.021, 0.051, 0.071), loops=9, sides=23)
    for i in range(3):
        m.hoop("charredBraid", (0.0, 0.0, -0.401 - 0.011 * i), 0.069, 0.007, sides=27)


def mitt(m, s):
    m.cushion("ravenCloth", (0.0, 0.0, -0.081), (0.053, 0.093, 0.109), loops=15, sides=21)
    for j in range(3):
        m.cushion(
            IRON if j != 1 else LACQUER,
            (s * 0.037, 0.0, -0.057 - 0.037 * j),
            (0.021, 0.087, 0.041),
            loops=12,
            sides=19,
        )
    for k in range(4):
        y = (k - 1.5) * 0.043
        m.cushion(GILT, (s * 0.043, y, -0.139), (0.019, 0.017, 0.019), loops=7, sides=10)


def curl(rig, t):
    if not rig.avatar:
        return 0.451 - 0.343 * smooth(0.73, 2.71, t) + 0.571 * smooth(8.91, 12.31, t)
    return 0.051 + 0.939 * (
        smooth(5.6, 6.773, t)
        - 0.641 * smooth(7.33, 8.411, t)
        + 0.641 * smooth(9.41, 10.91, t)
        - 0.91 * rig.impact(t)
    )


def digit(rig, palm, s, wrist, k):
    thumb = k == 4
    parent = palm
    offset = Vector((-0.045 * s, -0.087, -0.051)) if thumb else Vector((-0.004 * s, (k - 1.5) * 0.043, -GLOVE))
    lengths = (0.067, 0.053) if thumb else tuple(q * (1.01, 1.037, 0.99, 0.817)[k] for q in BONE)
    radius = 0.022 if thumb else 0.0189 - 0.0011 * (k == 3)
    pos = wrist + offset

    def rotation(t):
        c = curl(rig, t - 0.037 * (3 - k))
        if thumb:
            return (0.147 + 1.01 * c * c if i else -0.41 + 0.556 * c, s * (0.26 if i else 0.761 + 0.62 * c), 0.0)
        return (
            0.079 * (k - 1.5) * (1 - c) if not i else 0.0,
            s * ((0.071, 0.131, 0.091)[i] + c * (0.97, 1.04, 0.853)[i]),
            0.0,
        )

    for i, L in enumerate(lengths):
        token = f"{s} {k}.{i}"
        phase = (DIGITS[1] - DIGITS[0]) / len(lengths)
        growth = (DIGITS[0] + i * phase, DIGITS[0] + (i + 1.137) * phase)
        bone = rig.hinge("digit " + token, pos, parent, rotation, growth if s < 0 else None)
        m = model("claw " + token)
        r = radius * (1.0 - 0.061 * i)
        m.cushion(IRON, ZERO, (r, r, r), sides=11, loops=7)
        m.put(
            LACQUER if i == 0 else IRON,
            ZERO,
            DROP,
            [(r * 0.871, -0.013), (r, 0.007), (r * 0.851, L * 0.81), (r * 0.697, L + 0.006)],
            sides=13,
        )
        m.hoop(GILT, (0.0, 0.0, -L * 0.241), r, 0.0021, sides=14)
        if i == len(lengths) - 1:
            m.put(
                "antler",
                (0.007 * s, 0.0, -L * 0.61),
                (-0.17 * s, 0.0, -1.0),
                [(0.009, 0.0), (0.013, 0.013), (0.007, 0.029), (0.0017, 0.043)],
                sides=13,
            )
        rig.bind(m, bone, length=L if s < 0 else None)
        parent = bone
        pos = pos + DROP * L


def disposition(rig, t, s):
    """Shoulder and elbow targets before the ribcage tips and turns."""
    if not rig.avatar:
        inspect = smooth(0.47, 2.81, t) - smooth(7.63, 10.91, t) if s < 0 else 0.0
        return (
            (s * (0.277 + 0.34 * inspect), -0.173 - 0.413 * inspect, -0.91),
            (-s * (0.063 + 0.44 * inspect), -0.311 - 0.471 * inspect, -0.89 + 1.21 * inspect),
        )
    check = smooth(1.71, 4.31, t) - smooth(6.631, 8.313, t) if s < 0 else 0.0
    rear = smooth(9.37, 11.117, t) - smooth(12.417, 14.37, t)
    wait = smooth(13.117, 15.813, t)
    recoil = rig.impact(t)
    u = (
        s * (1.073 + 0.17 * rear + 0.63 * recoil),
        -0.447 - 0.167 * check + 0.631 * rear + 0.683 * recoil,
        -0.94 + 0.367 * rear + 0.67 * recoil,
    )
    v = (
        -s * (0.019 + 0.21 * check - 0.177 * rear - 0.377 * recoil),
        -0.813 + 0.451 * rear - 0.117 * wait,
        -0.319 + 1.091 * check + 1.063 * rear + 0.181 * wait - 0.53 * recoil,
    )
    return u, v


def limb(rig, torso, s):
    shoulder = Vector((s * 0.361, -0.047, 0.723))
    elbow = shoulder + DROP * BICEPS
    wrist = elbow + DROP * ULNA

    def attitude(t, k):
        target = Vector(disposition(rig, t, s)[k]).normalized()
        return DROP.rotation_difference(target)

    def upper(t):
        return attitude(t, 0)

    def lower(t):
        return upper(t).inverted() @ attitude(t, 1)

    def palm(t):
        return Quaternion((0.0, 0.0, 1.0), s * (0.23 + 0.13 * sin(1.61 * t))) @ Quaternion(
            Y, s * (0.071 + 0.147 * curl(rig, t))
        )

    last = torso
    controllers = []
    for label, p, pose, fn, duration, length in (
        ("upper", shoulder, upper, pauldron, UPPER, BICEPS),
        ("lower", elbow, lower, lambda m: vambrace(m, s), LOWER, ULNA),
        ("palm", wrist, palm, lambda m: mitt(m, s), PALM, GLOVE),
    ):
        token = label + f" {s}"
        bone = rig.hinge(token, p, last, pose, duration if s < 0 else None)
        m = model("plated " + token)
        fn(m)
        rig.bind(m, bone, length=length if s < 0 else None)
        last = bone
        controllers.append(bone)
    for k in range(5):
        digit(rig, last, s, wrist, k)
    return controllers
