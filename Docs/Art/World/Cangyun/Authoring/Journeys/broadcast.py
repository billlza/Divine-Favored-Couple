"""Chapter 181. The camera and its gimbal stay on the actual end of the telescoping stick."""

from math import atan2, sin, cos, pi, hypot
from mathutils import Vector, Euler, Quaternion, Matrix

from arm_ik import UP, carried
from felines import rigid
from garment import smooth
from geometry import Model
from movement import FPS
from palm_fit import frame, sample
from street_actor import head_and_torso, trousers, fist, gesture
from street_portrait import contemporary
from broadcast_expression import animate

BASE = Vector((4.087, 3.677, 1.412))
END = 12.75
STILL = 4.25
LENGTH = 0.837
BRACKET = Vector((0, -0.015, -0.062))
WIDTH = 0.144
HEIGHT = 0.081
SENSOR = 0.045


def staff():
    """Segmented steel tubes, knurled grip, shutter release and ball swivel."""
    m = Model("Broadcast | telescopic staff")
    m.lathe(
        "ink",
        (0, 0, 0),
        [(0.013, -0.074), (0.015, -0.071), (0.0146, -0.066), (0.0143, 0.069), (0.015, 0.103), (0.009, 0.13)],
        sides=32,
    )
    for i in range(21):
        m.hoop("vinyl", (0, 0, -0.064 + i * 0.0061), 0.01441, 0.00054, sides=21)
    for i in range(4):
        bottom = 0.115 + i * 0.181
        r = 0.0097 - 0.00122 * i
        m.pole("silver", (0, 0, bottom), (0, 0, bottom + 0.181), r, sides=21)
        m.pole("iron", (0, 0, bottom + 0.17), (0, 0, bottom + 0.183), r + 0.0016, sides=21)
    m.pole("redlamp", (0, -0.009, 0.089), (0, -0.016, 0.089), 0.0046, sides=16)
    m.cushion("vinyl", (0, 0, LENGTH), (0.0171, 0.0171, 0.0171), sides=18, loops=13)
    return m


def handset():
    """Separate bezel, anodised rails, clamp, front sensor and camera stack."""
    m = Model("Broadcast | handset")
    rounds = [
        (0.076, 0.047, 0.0041, -0.006),
        (0.078, 0.049, 0.0061, -0.004),
        (0.078, 0.049, 0.0061, 0.004),
        (0.076, 0.047, 0.0041, 0.006),
    ]
    rings = []
    for w, h, r, depth in rounds:
        ring = []
        for j, (x, z) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            for i in range(8):
                a = pi / 2 * (j + i / 7)
                ring.append(m.point((x * (w - r) + r * cos(a), depth, z * (h - r) + r * sin(a))))
        rings.append(ring)
    for j in range(3):
        m.join("iron" if j == 1 else "silver", rings[j], rings[j + 1])
    m.face("shellBlack", *rings[0])
    m.face("shellBlack", *reversed(rings[-1]))
    for s in (-1, 1):
        m.box("vinyl", (s * 0.011, -0.010, -0.009), (0.007, 0.009, 0.085))
        m.box("iron", (s * 0.011, -0.005, -0.05), (0.009, 0.018, 0.005))
        m.pole("iron", BRACKET, (s * 0.011, -0.011, -0.043), 0.0043, sides=14)
    m.box("ink", (-0.054, -0.0071, 0.021), (0.036, 0.005, 0.043))
    for x, z in ((-0.059, 0.029), (-0.047, 0.017), (-0.062, 0.009)):
        m.pole("silver", (x, -0.008, z), (x, -0.011, z), 0.0071, sides=20)
        m.pole("slateGlass", (x, -0.010, z), (x, -0.012, z), 0.0063, sides=24)
        m.pole("ink", (x, -0.012, z), (x, -0.0123, z), 0.0031, sides=16)
    for s in (-1, 1):
        m.box("iron", (0.022 * s, 0, 0.049), (0.021, 0.003, 0.002))
    for x, r, key in ((0, 0.00263, "iron"), (0, 0.0017, "blueglass"), (0.0083, 0.0011, "redlamp")):
        m.pole(key, (x, 0.006, SENSOR), (x, 0.0072 if key == "blueglass" else 0.0068, SENSOR), r, sides=22)
    for j in range(7):
        x = -0.021 + j * 0.0019
        m.pole("iron", (x, 0.006, 0.0443), (x, 0.0066, 0.0443), 0.00069, sides=9)
    return m


def glass():
    """Front-facing landscape view, positive U on the holder's right."""
    m = Model("Broadcast | live monitor")
    corners = [
        m.mapped(((0.5 - u) * WIDTH, 0.00623, (v - 0.5) * HEIGHT), u, v)
        for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))
    ]
    m.face("handsetGlass", *corners)
    return m


def screen_axis(grip, tilt):
    """The cardan joint keeps the horizon level as the hand moves."""
    p, r = grip
    tip = p + (r @ UP) * LENGTH
    target = Vector((-0.071 + 0.039 * tilt, -0.073, 1.441 + 0.091 * tilt))
    forward = (target - tip).normalized()
    right = forward.cross(UP).normalized()
    plane = Matrix((right, forward, right.cross(forward))).transposed().to_quaternion()
    return tip - plane @ BRACKET, plane


def studio(base, poses, waist):
    pivot = carried("Broadcast | stabilizer", base, poses, parent=waist)
    centre, r = poses[0]
    for prop in (handset(), glass()):
        prop.points = [tuple(centre + r @ Vector(v)) for v in prop.points]
        rigid(prop, base, 0, 1, pivot)


def keys():
    def mark(x, y, z, direction):
        return Vector((x, y, z)), UP.rotation_difference(Vector(direction).normalized())

    return [
        (0, mark(0.312, -0.369, 1.179, (0.132, -1, 0.193))),
        (1.329, mark(0.274, -0.436, 1.283, (0.043, -1, 0.332))),
        (2.417, mark(0.293, -0.413, 1.294, (0.103, -1, 0.303))),
        (3.709, mark(0.369, -0.397, 1.33, (0.178, -1, 0.303))),
        (4.866, mark(0.313, -0.407, 1.337, (0.171, -1, 0.271))),
        (6.519, mark(0.476, -0.326, 1.273, (-0.321, -1, 0.313))),
        (7.534, mark(0.49, -0.312, 1.242, (-0.369, -1, 0.361))),
        (9.301, mark(0.307, -0.434, 1.279, (0.061, -1, 0.351))),
        (10.59, mark(0.299, -0.406, 1.24, (0.127, -1, 0.364))),
        (12.053, mark(0.344, -0.395, 1.23, (0.221, -1, 0.284))),
        (END, mark(0.319, -0.371, 1.24, (0.187, -1, 0.303))),
    ]


def host_head(name, base, gaze):
    head = contemporary(name, base, 1.568)
    timing = [(0, 0)]
    for t in (1.16, 3.61, 6.76, 7.27, 10.54, 12.17):
        timing.extend(((t - 0.093, 0), (t, 1), (t + 0.15, 0)))
    timing.append((END, 0))
    animate(head, gaze, END)
    head.attach(gaze, timing)


def presenter(rng):
    """Hips shift under the camera. The unoccupied hand points out the arch."""
    poses = []
    looks = []
    tool = []
    feed = []
    free = []
    coat = "seaThread"
    name = "Li Qingyang"
    keyframes = keys()
    for i in range(1 + round(END * FPS)):
        t = i / FPS
        aside = smooth(5.591, 6.85, t) * (1 - smooth(7.51, 8.813, t))
        emphasise = smooth(1.136, 1.857, t) * (1 - smooth(3.697, 4.651, t))
        beat = sin(7.36 * t) * smooth(0.327, 0.671, t) * (1 - smooth(11.611, 12.41, t))
        shift = 0.037 * sin(1.47 * t) - 0.028 * aside
        delta = Vector((shift, 0.009 * sin(1.967 * t), 0.008 * sin(2.31 * t)))
        yaw = -0.193 * aside + 0.043 * sin(1.853 * t)
        tilt = 0.024 + 0.018 * beat + 0.031 * emphasise
        poses.append((delta, Euler((tilt, 0.019 * sin(3.771 * t), yaw))))
        p, r = sample(keyframes, t)
        tip, screen = screen_axis((p, r), aside)
        tool.append((p, r))
        feed.append((tip, screen))
        # Account for the gaze pivot being below the eye line.
        see = tip + screen @ Vector((0, 0.0068, SENSOR)) - Vector((0, -0.093, 1.568))
        pitch = -atan2(see.z, hypot(see.x, see.y))
        turn = atan2(see.x, -see.y)
        looks.append((pitch + 0.032 * beat, 0.043 * sin(t * 3.011), turn - 0.266 * aside))

        def hand(x, y, z, u, v):
            return Vector((-x, y, z)), frame((-u, -0.711, v), (0.19, -1, -0.21))

        free.append(
            sample(
                [
                    (0, hand(0.303, -0.163, 0.921, 0.026, -1.71)),
                    (0.893, hand(0.372, -0.303, 1.195, 0.246, -0.04)),
                    (1.651, hand(0.271, -0.367, 1.419, 0.02, 0.721)),
                    (2.747, hand(0.317, -0.433, 1.34, 0.16, 0.374)),
                    (3.191, hand(0.273, -0.391, 1.452, 0.033, 0.663)),
                    (4.421, hand(0.209, -0.302, 1.211, -0.327, 0.078)),
                    (5.07, hand(0.231, -0.27, 1.142, -0.321, -0.336)),
                    (6.751, hand(0.646, -0.166, 1.447, 1.716, 0.693)),
                    (7.637, hand(0.667, -0.053, 1.393, 1.86, 0.391)),
                    (8.321, hand(0.549, -0.247, 1.273, 0.694, 0.284)),
                    (9.516, hand(0.353, -0.317, 1.291, 0.347, 0.297)),
                    (10.019, hand(0.376, -0.413, 1.37, 0.127, 0.439)),
                    (10.729, hand(0.291, -0.336, 1.267, 0.276, -0.085)),
                    (11.617, hand(0.291, -0.211, 1.171, -0.162, -0.267)),
                    (END, hand(0.291, -0.157, 0.928, 0.114, -1.417)),
                ],
                t,
            )
        )
    waist = head_and_torso(name, BASE, poses, looks, rng, "porter", coat, "tailoredWool", portrait_fit=host_head)
    lower = [(p, Quaternion(UP, q.z)) for p, q in poses]
    for s in (-1, 1):
        trousers(name + f" | leg {s:+}", BASE, s, lower, [Vector()] * len(poses), laced=True)
    fist(name, BASE, 1, tool, "porter", waist, coat, staff(), ribbed=True)
    gesture(name + " | free", BASE, -1, free, "porter", waist, coat, ribbed=True)
    studio(BASE, feed, waist)
