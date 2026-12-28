"""Chapter 247. The two women do not trade places or share facial channels."""

from math import cos, sin
from random import Random

from mathutils import Vector

from arm_ik import free_hand
from company import attendant
from court_dress import lashes, lip_colour, mistress
from danyun import HIPS, NECK, ZERO
from garment import smooth
from jasmine import jasmine
from jiange_house import eyes, hand_pose, lowered
from movement import FPS, joint
from offering import finery
from palm_fit import blend, glove
from seated_portrait import Portrait, heads
from speaking import act
from tailoring import KNEEL_DROP

END = 15
LEVEL = 13.07
YU = Vector((5.137, 14.417, LEVEL + 0.037))
NING = Vector((4.237, 11.813, LEVEL + 0.037))
UP = Vector((0, 0, 1))


def moment(t, a, b, c, d):
    return smooth(a, b, t) * (1 - smooth(c, d, t))


def disbelieve(t):
    turn = smooth(0.217, 1.947, t)
    lift = moment(t, 2.631, 3.127, 3.371, 4.317)
    cold = moment(t, 4.91, 5.781, 6.17, 7.317)
    demand = moment(t, 6.17, 7.27, 7.411, 8.617)
    hear = smooth(8.19, 9.87, t)
    chest = (
        0.037
        + 0.077 * turn
        - 0.151 * lift
        - 0.107 * cold
        + 0.093 * demand
        - 0.067 * hear
        + 0.012 * sin(t * 2.03),
        -0.071 * lift + 0.043 * hear,
        0.397 * (1 - turn) - 0.079 * demand,
    )
    gaze = (
        0.137 + 0.061 * turn - 0.107 * cold + 0.061 * demand - 0.033 * hear + 0.014 * cos(t * 3.113),
        -0.137 * cold + 0.039 * demand + 0.033 * sin(t * 1.313),
        0.457 * (1 - turn) + 0.093 * lift - 0.147 * cold - 0.031 * hear,
    )
    return chest, gaze


def shiver(t):
    fear = moment(t, 1.87, 3.231, 8.717, 12.317)
    speak = moment(t, 7.57, 8.693, 10.113, 11.97)
    bow = smooth(10.23, 12.717, t)
    # Short irregular tremors on a slower breath. Their lag changes
    # across shoulders, neck and wrists, while knees stay planted.
    wobble = 0.014 * sin(t * 25.11 + sin(t * 7.63)) + 0.007 * cos(31.3 * t)
    chest = (
        0.167 + 0.049 * fear - 0.147 * speak + 0.181 * bow + 0.013 * sin(t * 3.77),
        fear * wobble + 0.017 * sin(t),
        -0.037 * speak + 0.057 * bow,
    )
    gaze = (
        -0.051 - 0.193 * speak + 0.171 * bow + 0.051 * fear + 0.029 * sin(2.41 * t),
        -0.023 * fear + 0.076 * speak - 0.67 * fear * wobble,
        0.047 * cos(1.13 * t) + 0.93 * wobble,
    )
    return chest, gaze


def receiving_hand(side, t):
    rest = lowered(side)
    if side > 0:
        wait = hand_pose(side, 0.227, -0.267, 1.01, (-0.81, -0.27, -0.71))
        return blend(rest, wait, moment(t, 0.73, 2.33, 9.771, 11.71))
    flick = moment(t, 3.913, 5.617, 7.571, 9.41)
    turn = moment(t, 5.417, 6.713, 7.071, 7.717)
    gesture = hand_pose(
        side,
        0.273,
        -0.411 - 0.041 * turn,
        1.19 + 0.117 * turn,
        (0.317, -0.889, -0.117 + 0.431 * turn),
        (0.531, 0.137, 0.783),
    )
    return blend(rest, gesture, flick)


def clasp(side, t):
    weight = moment(t, 7.57, 8.971, 10.01, 11.67)
    flutter = moment(t, 1.91, 2.91, 10.37, 12.71)
    x = 0.151 - 0.041 * weight + 0.0051 * flutter * sin(27.317 * t)
    h = 1.079 + 0.161 * weight + 0.007 * flutter * cos(25.17 * t + 0.267 * side)
    return hand_pose(
        side,
        x,
        -0.373 - 0.051 * weight,
        h,
        (-side * 0.31, -0.413, 0.573 + 0.131 * weight),
        (-side, 0.37, -0.29),
    )


def posted(name, mark, yaw, pose, end, role, coat, edge, portrait, arms, *, kneel=False):
    origin = mark - UP * KNEEL_DROP if kneel else mark
    times = tuple(i / FPS for i in range(1 + round(end * FPS)))
    lower = joint(
        name + (" | knees" if kneel else " | soles"), origin, [(t, ZERO, (0, 0, yaw)) for t in (0, end)]
    )
    body = joint(name + " | chest", origin + HIPS, [(t, ZERO, pose(t)[0]) for t in times], parent=lower)
    neck = joint(name + " | neck", origin + NECK, [(t, ZERO, pose(t)[1]) for t in times], parent=body)
    pieces = attendant(
        name,
        origin,
        0,
        Random(name + " | audience"),
        role=role,
        height=1.69,
        coat=coat,
        trim=edge,
        belt="deepBand" if kneel else "teal",
        ranked=not kneel,
        kneeling=kneel,
        train=kneel,
        waist=body,
        hem=lower,
        feet={s: lower for s in (-1, 1)},
        neck=neck,
        portrait=portrait,
        brocade=not kneel,
        separate_arms=True,
        adornments=None if kneel else finery,
    )
    for s in (-1, 1):
        boot = next(o for o in pieces if o.name == f"{name} | boot {s}")
        if kneel:
            boot["sole_marks"] = (
                0.107 * s,
                0.276,
                KNEEL_DROP + 0.003,
                -0.117 * s,
                0.107 * s,
                -0.191,
                KNEEL_DROP + 0.021,
                0.0,
            )
        else:
            boot["sole_marks"] = (0.107 * s, -0.052 + 0.046 * s, 0.006, 0.133 * s)
        label = f"{name} | arm {s:+}"
        free_hand(
            label,
            origin,
            s,
            [arms(s, t) for t in times],
            coat,
            edge,
            body,
            palm=glove(label, s, role=role),
            tied=True,
            outward=1.137 if kneel else 1.33,
            setback=0.067,
            phase=0.731 + s,
            layered=True,
        )


def witness(name, role, base, neck, h):
    head = Portrait(name, role, base, h, iris="irisGlaze")
    heads.build(head, beard=False, headwear=False)
    lip_colour(head)
    jasmine(head, neck, formal=False)
    words = (
        (8.371, 0.129, 0.311),
        (8.671, 0.221, 0.79),
        (9.171, 0.2, 0.326),
        (227 / FPS, 0.219, 1),
        (9.871, 0.159, 0.51),
        (10.313, 0.227, 0.831),
        (10.731, 0.193, 0.447),
        (268 / FPS, 0.219, 0),
    )
    brows = (
        (0, 0.13),
        (3.27, 0.341),
        (7.47, 0.53),
        (8.37, 1),
        (9.47, 0.317),
        (10.37, 0.71),
        (11.671, 0.17),
        (END, 0),
    )
    act(head, neck, END, name, words, brows, astonished=True)
    head.attach(neck, eyes((1.136, 3.47, 4.311, 6.31, 7.517, 9.913, 11.741, 13.771), END))
    lashes(head)


def audience():
    lines = (
        (1.39, 0.226, 0.46),
        (1.81, 0.219, 0.87),
        (2.213, 0.176, 0.671),
        (2.511, 0.217, 0.29),
        (72 / FPS, 0.236, 1),
        (3.411, 0.213, 0.571),
        (3.713, 0.247, 0.711),
        (4.17, 0.183, 0.391),
        (4.773, 0.151, 0.57),
        (130 / FPS, 0.187, 0),
        (6.19, 0.223, 0.36),
        (6.531, 0.147, 0.671),
        (6.731, 0.209, 0.47),
        (7.017, 0.191, 0.91),
        (7.371, 0.229, 0.31),
    )
    brows = (
        (0, 0),
        (1.713, 0.191),
        (2.97, 1),
        (4.317, 0.371),
        (5.871, -0.61),
        (6.813, 0.71),
        (7.317, 0.57),
        (9.411, 0.17),
        (12.117, -0.147),
        (END, 0),
    )
    face = mistress(
        eyes((0.437, 2.713, 4.911, 6.677, 8.717, 11.17, 14.141), END),
        END,
        lambda t: disbelieve(t)[1],
        words=lines,
        brows=brows,
    )
    posted("Yuyao", YU, -0.34, disbelieve, END, "mender", "keeperSilk", "gold", face, receiving_hand)
    posted("Yuning", NING, 2.811, shiver, END, "dyer", "peacockCloth", "silver", witness, clasp, kneel=True)
