"""The four witnesses of the breakthrough, chapters 316–318.

The fifth participant is the game heroine. Her mark and the performance
clock are checked on both sides of the asset boundary.
"""

from dataclasses import replace
from math import sin
from random import Random

from mathutils import Euler, Vector, Quaternion
from arm_ik import free_hand, UP
from company import attendant
from disciple_groom import tied_knot
from garment import smooth
from jade_bottle import flask
from jasmine import jasmine
from jiange_house import Bearing, eyes, master, hand_pose, arm_path, lowered
from movement import bind, clip, FPS, joint
from palm_fit import frame, glove, sample
from seated_portrait import Portrait, heads
from speaking import act
from street_actor import gesture, head_and_torso, trousers
from street_portrait import contemporary

END = 18.75
INTERVAL = 8.25
BURST = 12.125
HEIGHT = 8.462
SU = Vector((4.697, 5.176, HEIGHT - 0.006))
DAN = Vector((6.347, 7.648, HEIGHT - 0.006))
ZHANG = Vector((7.343, 10.371, HEIGHT - 0.006))
CHEN = Vector((3.731, 10.791, HEIGHT))
QINGRAN = Vector((4.216, 15.719, HEIGHT))
FOCUS = QINGRAN + Vector((0, 0, 1))
ZERO = (0, 0, 0)
HIPS = Vector((0, 0, 0.983))
NECK = Vector((0, -0.011, 1.447))
TIMES = tuple(i / FPS for i in range(1 + round(END * FPS)))
WORDS = (
    (0.396, 0.361, 0.47),
    (0.79, 0.247, 0.313),
    (1.167, 0.337, 0.58),
    (1.598, 0.316, 0),
    (1.938, 0.213, 0.68),
    (2.307, 0.301, 0.29),
    (2.617, 0.34, 0.868),
    (5.931, 0.214, 0.93),
    (6.318, 0.32, 0.07),
    (6.71, 0.241, 0.684),
    (12.671, 0.488, 0.928),
    (13.17, 0.47, 1),
    (13.591, 0.491, 0.931),
    (14.03, 0.37, 0.951),
    (14.381, 0.264, 1),
    (14.716, 0.298, 0.211),
    (15.04, 0.241, 0.781),
    (15.359, 0.301, 0.197),
)
ARCHES = (
    (0, 0),
    (0.93, -0.19),
    (2.416, 0.437),
    (3.162, 0.067),
    (4.333, -0.163),
    (5.832, 0.701),
    (7.461, 0.121),
    (11.631, 0.101),
    (12.254, 0.44),
    (12.62, 1.531),
    (13.811, 1.19),
    (14.506, 0.69),
    (15.721, 0.571),
    (16.114, -0.156),
    (END, 0),
)


def lift(t):
    return smooth(3.122, 5.794, t) * (1 - smooth(11.921, 13.738, t))


def recoil(t, delay=0):
    return smooth(12.077, 12.52, t - delay) * (1 - smooth(12.629, 13.737, t - delay))


def scholar_pose(t):
    """Turn towards the faint pressure first. Resolve it on the new speaker."""
    bottle = smooth(3.267, 5.091, t)
    look = smooth(10.256, 12.51, t)
    startle = recoil(t, 0.093)
    turn = smooth(12.123, 13.076, t)
    reply = smooth(15.841, 17.08, t)
    address = smooth(1.996, 2.691, t) * (1 - smooth(3.277, 4.323, t))
    pitch = 0.021 + 0.018 * bottle - 0.061 * turn - 0.154 * startle + 0.0097 * sin(2.617 * t)
    yaw = 0.394 + 0.124 * bottle - 0.047 * address - 0.989 * turn + 0.372 * reply
    head = (
        0.01 + 0.016 * bottle - 0.039 * look - 0.145 * startle + 0.03 * reply + 0.018 * sin(t * 3.117),
        -0.031 - 0.097 * address + 0.107 * startle - 0.027 * sin(t * 2.12),
        0.482 - 0.153 * bottle - 1.103 * look + 0.491 * reply - 0.887 * address + 0.019 * sin(t * 1.747),
    )
    return Euler((pitch, 0.024 - 0.057 * startle, yaw)), Euler(head)


def scholar_hands(s, t):
    if s > 0:
        rest = hand_pose(s, 0.281, -0.217, 0.887, (0.04, -0.451, -1))
        toward = hand_pose(s, 0.121, -0.463, 1.237, (-0.481, -0.941, 0.311), (0.153, 0.291, 1))
        stop = hand_pose(s, 0.304, -0.412, 1.273, (-0.151, -0.84, 0.583), (-0.91, -0.614, -0.147))
        return arm_path(
            s,
            t,
            [
                (0.617, rest),
                (1.41, toward),
                (1.991, toward),
                (3.411, rest),
                (11.812, rest),
                (12.713, stop),
                (13.625, stop),
                (16.471, rest),
            ],
        )
    touch = hand_pose(s, 0.041, -0.306, 1.264, (0.974, 0.437, 0.594), (0.117, 0.971, -0.316))
    ask = hand_pose(s, 0.147, -0.37, 1.116, (0.417, -1, 0.132), (0.719, 0.071, 0.981))
    return arm_path(
        s,
        t,
        [
            (0.911, lowered(s)),
            (2.481, touch),
            (3.198, touch),
            (5.276, ask),
            (6.313, ask),
            (7.764, lowered(s)),
            (12.331, lowered(s)),
            (13.576, ask),
            (15.274, ask),
            (17.384, lowered(s)),
        ],
    )


def zhang_portrait(head, neck, lids, *, speaking=False):
    """Share the same features and hairpin between the two visits."""
    head.pattern = replace(head.pattern, skin=(0.541, 0.315, 0.218), hair=(0.038, 0.031, 0.029))
    heads.build(head, beard=False, headwear=False)
    tied_knot(head, neck)
    if speaking:
        act(head, neck, END, head.name, WORDS, ARCHES, astonished=True)
    head.attach(neck, lids)


def dan_pose(t):
    show = lift(t)
    hear = smooth(11.712, 13.129, t)
    back = recoil(t, 0.133)
    pitch = 0.061 - 0.067 * show + 0.034 * hear - 0.173 * back + 0.0091 * sin(2.317 * t)
    # With her right hand in front, the neck is aimed into the circle.
    turn = -0.271 - 0.298 * show - 0.727 * hear
    attn = smooth(2.251, 4.29, t) * (1 - smooth(6.092, 7.747, t))
    head = (
        0.064 + 0.193 * attn - 0.157 * hear - 0.091 * back + 0.033 * sin(1.531 * t),
        0.051 * show - 0.137 * hear,
        0.84 + 0.592 * attn - 1.397 * hear - 1.403 * show + 0.037 * sin(1.917 * t),
    )
    return Euler((pitch, 0.037 * show - 0.017, turn)), Euler(head)


def dan_hands(s, t):
    if s < 0:
        invite = hand_pose(s, 0.167, -0.417, 1.184, (0.277, -0.963, 0.127), (0.621, 0.041, 0.867))
        return arm_path(s, t, [(2.691, lowered(s)), (4.12, invite), (5.278, invite), (7.674, lowered(s))])
    show = lift(t)
    lean = smooth(4.411, 6.317, t) * (1 - smooth(10.023, 11.657, t))
    # Counter-rotate the torso so the bottle stays up as she turns away.
    up = Euler(
        (-0.017 + 0.051 * lean, 0.024 - 0.07 * lean, dan_pose(t)[0].z + 0.201 - 0.087 * show)
    ).to_quaternion() @ frame((-0.459, -0.991, 0), UP)
    rotation = dan_pose(t)[0].to_quaternion().inverted() @ up
    return Vector(
        (0.223 - 0.084 * show, -0.292 - 0.123 * show, 1.069 + 0.247 * show + 0.011 * sin(t * 2.718))
    ), rotation


def witness(name, origin, yaw, pose, blinks, arms, coat, edge, role):
    station = joint(name + " | feet", origin, [(t, ZERO, (0, 0, yaw)) for t in (0, END)])
    rotations = [(t, *pose(t)) for t in TIMES]
    torso = joint(name + " | chest", origin + HIPS, [(t, ZERO, r) for t, r, _ in rotations], parent=station)
    neck = joint(name + " | neck", origin + NECK, [(t, ZERO, r) for t, _, r in rotations], parent=torso)

    def likeness(label, kind, base, hinge, height):
        head = Portrait(label, kind, base, height)
        timing = eyes(blinks, END)
        if name == "Zhang":
            # Lids widen before the astonished mouth closes.
            snap = [(11.64, 0.168), (12.242, 0.207), (12.637, -0.168), (13.571, -0.13), (14.761, 0.061)]
            zhang_portrait(head, hinge, sorted([*timing, *snap]), speaking=True)
        else:
            head.pattern = replace(head.pattern, skin=(0.722, 0.453, 0.343))
            heads.build(head, beard=False, headwear=False)
            jasmine(head, hinge)
            head.attach(hinge, timing)

    pieces = attendant(
        name,
        origin,
        0,
        Random(name),
        height=1.69,
        role=role,
        coat=coat,
        trim=edge,
        belt="deepBand",
        ranked=True,
        brocade=True,
        portrait=likeness,
        neck=neck,
        waist=torso,
        hem=station,
        feet={s: station for s in (-1, 1)},
        separate_arms=True,
        together=False,
    )
    for s in (-1, 1):
        boot = next(o for o in pieces if o.name == f"{name} | boot {s}")
        boot["sole_marks"] = (0.107 * s, -0.052 + 0.046 * s, 0.006, 0.133 * s)
        label = f"{name} | arm {s:+}"
        palm = glove(label, s, role=role)
        free_hand(
            label,
            origin,
            s,
            [arms(s, t) for t in TIMES],
            coat,
            edge,
            torso,
            role=role,
            palm=palm,
            held=flask(palm) if s == 1 and name == "Dan Bai" else None,
            tied=True,
            layered=True,
            outward=1.281,
            setback=0.078,
            phase=0.933 + s,
        )


def elder(t):
    listen = smooth(2.017, 3.081, t) * (1 - smooth(3.547, 4.411, t))
    study = smooth(3.561, 5.477, t) * (1 - smooth(11.81, 12.607, t))
    surprise = recoil(t, 0.049)
    release = smooth(11.818, 13.092, t)
    return Bearing(
        yaw=2.764,
        chest=(0.021 + 0.046 * study - 0.117 * surprise, 0.027 * sin(2.21 * t), 0.019 * study + 0.246 * release),
        head=(
            0.003 * study - 0.081 * surprise + 0.021 * sin(2.211 * t),
            -0.074 * listen,
            -0.091 + 0.643 * listen - 0.04 * study + 0.308 * release + 0.021 * sin(1.841 * t),
        ),
    )


def objection(s, t, palm):
    rest = hand_pose(s, 0.393, -0.17, 0.894, (0.151 * s, -0.283, -1))
    if s < 0:
        return rest
    hand = hand_pose(s, 0.231, -0.383, 1.234, (-0.077, -0.581, 0.887), (-0.489, -0.787, -0.19))
    return sample([(0, rest), (0.49, rest), (1.393, hand), (2.313, hand), (4.093, rest)], t)


def chen_portrait(name, origin, neck):
    head = contemporary(name, origin, 1.568)
    head.attach(neck, eyes((1.918, 4.011, 7.417, 11.16, 12.282, 15.817, 18.127), END))


def wave(s, t):
    rest = hand_pose(s, 0.308, -0.164, 0.848, (-0.017, -0.187, -1))
    if s > 0:
        return arm_path(s, t, [(0.741, rest)])

    # One loose, low wave followed by a smaller return at the wrist.
    def lifted(x, z, aim):
        return hand_pose(s, x, -0.376, z, (aim, -0.48, 0.851), (0.019, -1, -0.467))

    return arm_path(
        s,
        t,
        [
            (0.636, rest),
            (13.727, rest),
            (14.596, lifted(0.173, 1.336, 0.781)),
            (15.046, lifted(0.404, 1.296, -0.91)),
            (15.571, lifted(0.128, 1.314, 0.639)),
            (15.997, lifted(0.326, 1.219, -0.726)),
            (16.928, rest),
        ],
    )


def visitor():
    name = "Chen"
    yaw = 1.47
    root = joint(name + " | stance", CHEN, [(t, ZERO, (0, 0, yaw)) for t in (0, END)])
    posture = []
    looks = []
    hips = []
    for t in TIMES:
        rueful = smooth(1.691, 2.629, t) * (1 - smooth(3.196, 4.368, t))
        show = lift(t)
        watch = smooth(11.431, 12.609, t) * (1 - smooth(13.836, 14.727, t))
        check = recoil(t, 0.031)
        dismiss = smooth(13.836, 14.719, t) * (1 - smooth(15.858, 17.501, t))
        angle = 0.021 - 0.104 * show + 0.66 * watch + 0.147 * dismiss
        offset = Vector((0.019 * sin(1.38 * t), 0.018 * check, -0.012 * check))
        hips.append((offset, Quaternion(UP, angle * 0.317)))
        posture.append(
            (offset, Euler((0.012 - 0.112 * rueful - 0.096 * check + 0.0093 * sin(2.417 * t), 0.017, angle)))
        )
        looks.append(
            (
                -0.717 * rueful + 0.077 * show - 0.073 * check + 0.016 * sin(2.123 * t),
                0.109 * rueful - 0.056 * dismiss,
                -0.014 - 0.766 * show + 1.033 * watch - 0.184 * dismiss + 0.017 * sin(1.413 * t),
            )
        )
    waist = head_and_torso(
        name, CHEN, posture, looks, Random(name), "porter", "nightWool", "vinyl", portrait_fit=chen_portrait
    )
    bind(waist, root)
    for side in (-1, 1):
        offset = Vector((side * 0.041, side * 0.084, 0))
        trousers(f"{name} | leg {side}", CHEN, side, hips, [offset] * len(TIMES), station=root, laced=True)
        gesture(
            f"{name} | arm {side:+}",
            CHEN,
            side,
            [wave(side, t) for t in TIMES],
            "porter",
            waist,
            "nightWool",
            ribbed=True,
        )


def council():
    clip(END, FOCUS, 25.77, still=INTERVAL)
    master(SU, END, elder, objection, blinks=(1.067, 3.146, 5.16, 8.672, 11.311, 12.22, 16.743))
    witness(
        "Zhang",
        ZHANG,
        -1.372,
        scholar_pose,
        (1.343, 3.124, 5.769, 8.476, 10.472, 15.761, 18.296),
        scholar_hands,
        "indigo",
        "linen",
        "porter",
    )
    witness(
        "Dan Bai",
        DAN,
        -1.23,
        dan_pose,
        (0.492, 2.614, 5.169, 7.297, 10.132, 12.239, 15.547, 17.841),
        dan_hands,
        "riverFlax",
        "silkHem",
        "dyer",
    )
    visitor()
