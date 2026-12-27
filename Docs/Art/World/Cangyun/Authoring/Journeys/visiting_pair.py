"""Travel in two measured walks. Chen reaches under the delivery tray,
lifts it without a cut, then turns its contents towards Qingran.
"""

from math import pi, sin
from random import Random

from arm_ik import UP, carried
from court_dress import lashes
from felines import rigid
from garment import smooth
from geometry import Model
from jiange_house import eyes, hand_pose
from mathutils import Euler, Quaternion, Vector
from movement import FPS, bind, joint
from palm_fit import frame, glove, sample
from provisions import pouch
from street_actor import HIP, gesture, head_and_torso, jacket_arm, samples, trousers
from street_portrait import contemporary

END = 17.25
PAUSE = 8
PICKUP = 13.25
H = 0.54
ZERO = (0, 0, 0)
BASE = Vector((4.94, 4.617, H - 0.00297))
TURN = Quaternion(UP, pi)
COAT = "nightWool"
ARM = "Chen | arm -1"
TRAY = "Chen | warm dishes"
CONTACT = "Serving stand | brass slides"
TIMES = tuple(i / FPS for i in range(1 + round(END * FPS)))


def likeness(name, origin, neck):
    head = contemporary(name, origin, 1.568)
    head.attach(neck, eyes((1.318, 3.817, 6.121, 9.612, 11.59, 14.137, 16.313), END))
    lashes(head)


def foot_angle(side, t):
    # There are nine half steps in the second approach. Turn in the air
    # and keep the entire sole still in the intervening stance phases.
    beat = (t - 207 / FPS) * 9 / (72 / FPS)
    first = 6 if side > 0 else 5
    return 0.357 * smooth(first + 0.07, first + 0.93, beat) + 0.941 * smooth(
        first + 2.07, first + 2.93, beat
    )


def stride(s, t):
    gait = smooth(0.414, 1.031, t) * (1 - smooth(6.131, 7.017, t))
    gait += smooth(8.611, 9.014, t) * (1 - smooth(10.791, 11.511, t))
    swing = sin((t - 0.47) * 7.396) * gait
    r = hand_pose(
        s,
        0.316,
        -0.157 - 0.118 * swing * s,
        0.878 + 0.023 * swing,
        (0.09 * s, -0.19 - 0.176 * swing * s, -1),
    )
    # A wary rubbing gesture. The hands approach without a clap.
    rub = hand_pose(
        s,
        0.05897,
        -0.307 + 0.027 * s * sin(14.7 * t),
        1.141 + 0.018 * s * sin(12 * t),
        (-0.063 * s, -0.79, 0.329),
        (-s, 0.071, 0.14),
    )
    return sample([(0, r), (3.367, r), (4.427, rub), (5.516, rub), (6.347, r)], t)


def left(t):
    rest = stride(-1, t)

    def support(x, y, z, tilt=0):
        return Vector((x, y, z)), frame((0.043, -1, tilt), (0, 0, 1))

    wait = support(-0.223, -0.419, 0.971)
    grip = support(-0.223, -0.419, 1.032)
    return sample(
        [
            (0, rest),
            (11.26, rest),
            (11.817, support(-0.217, -0.167, 0.943, -0.04)),
            (12.217, support(-0.223, -0.291, 0.963, -0.029)),
            (12.837, wait),
            (PICKUP, grip),
            (13.431, grip),
            (14.476, support(-0.197, -0.382, 1.261, 0.043)),
            (15.713, support(0.043, -0.461, 1.237, -0.077)),
            (END, support(-0.021, -0.399, 1.053, -0.016)),
        ],
        t,
    )


def right(t):
    rest = stride(1, t)
    sign = hand_pose(
        1, 0.346, -0.336, 1.396, (-0.401, -0.877, -0.411), (-1, -0.073, -0.056)
    )
    offer = hand_pose(
        1, 0.339, -0.414, 1.427, (-0.623, -0.817, -0.296), (-1, 0.137, -0.714)
    )
    return sample(
        [
            (0, rest),
            (12.013, rest),
            (13.679, sign),
            (14.859, offer),
            (15.411, sign),
            (16.963, rest),
        ],
        t,
    )


def pose_data():
    root, feet = samples(
        "Chen",
        BASE,
        END,
        [(13 / FPS, 166 / FPS, -7.448, 16), (207 / FPS, 279 / FPS, -3.146, 8)],
    )
    poses, looks, hips = [], [], []
    for t, (offset, sway) in zip(TIMES, root, strict=True):
        respond = smooth(1.616, 2.946, t) * (1 - smooth(5.478, 6.541, t))
        turn = smooth(10.173, 11.872, t)
        lean = smooth(11.641, 12.477, t) * (1 - smooth(13.719, 14.682, t))
        give = smooth(13.671, 15.187, t) * (1 - 0.31 * smooth(15.951, 17.231, t))
        breathing = (1 - lean) * 0.013 * sin(t * 2.461)
        yaw = sway.z + 0.249 * respond + 1.378 * turn + 0.587 * give
        poses.append(
            (
                offset,
                Euler(
                    (sway.x + 0.061 * respond + 0.065 * lean + breathing, sway.y, yaw)
                ),
            )
        )
        hips.append(
            (
                offset,
                Quaternion(UP, sway.z + 0.071 * respond + 1.3 * turn + 0.081 * give),
            )
        )
        nod = smooth(4.274, 4.641, t) * (1 - smooth(4.641, 5.117, t))
        looks.append(
            (
                0.057 * respond
                + 0.139 * nod
                + 0.376 * lean
                + 0.124 * give
                + 0.017 * sin(2.194 * t),
                -0.094 * respond + 0.061 * lean,
                0.941 * respond
                + 0.551 * turn
                - 0.646 * lean
                - 0.467 * give
                + 0.014 * sin(1.84 * t),
            )
        )
    return poses, looks, hips, feet


def rattan(m, origin):
    x, y, z = origin
    m.box("walnut", (x, y, z - 0.013), (0.371, 0.294, 0.026))
    for s in (-1, 1):
        m.box("bronze", (x + s * 0.182, y, z + 0.014), (0.008, 0.303, 0.041))
        m.box("walnut", (x, y + s * 0.148, z + 0.012), (0.372, 0.009, 0.041))
        m.box("gold", (x, y + s * 0.152, z + 0.016), (0.361, 0.0021, 0.003))
    pouch(m, (x + 0.073, y + 0.011, z), noodles=True, yaw=-0.073)
    for i in range(2):
        u, v = x - 0.082, y - 0.063 + i * 0.131
        m.lathe(
            "pearlGlaze",
            (u, v, z),
            [
                (0.043, 0),
                (0.046, 0.004),
                (0.061, 0.047),
                (0.061, 0.053),
                (0.057, 0.053),
                (0.046, 0.016),
            ],
            sides=28,
        )
        for k in range(4):
            a, b = sin(4.41 * k) * 0.027, sin(0.5 + 1.914 * k) * 0.021
            m.cushion(
                "creamShell", (u + a, v + b, z + 0.042), (0.021, 0.023, 0.027), sides=12
            )
        m.hoop("gold", (u, v, z + 0.048), 0.061, 0.0013, sides=32)
        m.lathe(
            "porcelain",
            (u, v, z + 0.052),
            [
                (0.062, 0),
                (0.063, 0.006),
                (0.041, 0.012),
                (0.011, 0.019),
                (0.009, 0.026),
            ],
            sides=26,
        )


def bracket(centre, axes):
    # The service stand supports two edges. Its centre stays clear for
    # the entering hand, which raises the tray before turning.
    m = Model(CONTACT)
    for s in (-1, 1):
        m.box("silver", (s * 0.153, 0, -0.036), (0.024, 0.263, 0.018))
        for k in (-1, 1):
            m.pole(
                "walnut",
                (s * 0.153, k * 0.108, -0.041),
                (s * 0.153, k * 0.108, -0.254),
                0.011,
                sides=9,
            )
    m.panel("walnut", (0, 0, -0.283), (0.412, 0.311, 0.063), spacing=0.041)
    for s in (-1, 1):
        m.box("ink", (0, s * 0.138, -0.28), (0.436, 0.027, 0.076))
    m.points = [tuple(centre + axes @ Vector(p)) for p in m.points]
    top = centre.z - 0.314
    x, y, _ = centre
    m.lathe(
        "silver",
        (x, y, H),
        [
            (0.193, 0),
            (0.207, 0.017),
            (0.183, 0.041),
            (0.064, 0.069),
            (0.041, 0.113),
            (0.031, top - H - 0.079),
            (0.089, top - H),
        ],
        sides=21,
    )
    m.hoop("bronze", (x, y, H + 0.026), 0.192, 0.007, sides=26)
    m.build()


def serve(waist, posture):
    manual = glove(ARM, -1, role="porter", gesture="clap")
    wrist = [left(t) for t in TIMES]
    hanger = carried(ARM + " | wrist", BASE, wrist, parent=waist)
    point, rotation = wrist[0]
    highest = max(x for x, _, _ in manual.points)
    manual.points = [tuple(point + rotation @ Vector(v)) for v in manual.points]
    rigid(manual, BASE, 0, 1, hanger)
    jacket_arm(ARM, BASE, -1, [p for p, q in wrist], waist, COAT, ribbed=True)
    # Solve world wrist position including the hip and the chest pivot.
    # Tray axes are across the palm, along the fingers, and palm normal.
    axes = Quaternion((0, 1, 0), pi / 2)
    local = Vector((highest + 0.02655, -0.127, 0))
    world = []
    for (offset, angle), (p, q) in zip(posture, wrist, strict=True):
        r = TURN @ angle.to_quaternion()
        centre = BASE + TURN @ (HIP + offset) + r @ (p - HIP + q @ local)
        world.append((centre, r @ q @ axes))
    at = round(PICKUP * FPS)
    start, rotate = world[at]
    world[:at] = [world[at]] * at
    support = carried("Serving stand | handover", Vector(), world)
    m = Model(TRAY)
    rattan(m, ZERO)
    m.points = [tuple(start + rotate @ Vector(v)) for v in m.points]
    bind(m.build(), support)
    bracket(start, rotate)


def escort():
    posture, looks, hips, feet = pose_data()
    origin = joint("Chen | forward", BASE, [(t, ZERO, (0, 0, pi)) for t in (0, END)])
    waist = head_and_torso(
        "Chen",
        BASE,
        posture,
        looks,
        Random("Chen"),
        "porter",
        COAT,
        "vinyl",
        portrait_fit=likeness,
    )
    bind(waist, origin)
    for s in (-1, 1):
        trousers(
            f"Chen | leg {s}",
            BASE,
            s,
            hips,
            feet[s],
            station=origin,
            laced=True,
            turns=[foot_angle(s, t) for t in TIMES],
        )
    gesture(
        "Chen | arm +1",
        BASE,
        1,
        [right(t) for t in TIMES],
        "porter",
        waist,
        COAT,
        ribbed=True,
    )
    serve(waist, posture)
