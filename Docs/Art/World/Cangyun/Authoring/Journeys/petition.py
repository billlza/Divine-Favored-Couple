"""A kneeling request outside the hall (chapter 270).
Place the student nearest the path so his fist and the eyes above it
remain visible from the same side of the argument as the master.
"""

from math import pi, sin
from random import Random
from mathutils import Vector
from jiange_house import master, Bearing, arm_path, hand_pose, eyes
from movement import joint, FPS
from garment import smooth
from arm_ik import free_hand
from palm_fit import glove, frame, blend
from tailoring import KNEEL_DROP
from company import attendant
from civilian import person
from clench import curl
from disciple_groom import downcast, tied_knot
from seated_portrait import Portrait, heads

HALL = 2.171
BREAK = 7.375
END = 20
SU = Vector((-4.613, -21.236, HALL))
CHEN = Vector((-6.107, -21.497, HALL))
DUAN = Vector((-3.854, -23.216, HALL))
PUPILS = (
    ("Duan Feng", DUAN, pi + 0.441, "sectSilk", "silver"),
    ("Xu An", Vector((-5.123, -23.914, HALL)), pi - 0.063, "moonFlax", "deepBand"),
    ("Zhen He", Vector((-6.532, -23.56, HALL)), pi - 0.391, "fadedIndigo", "linen"),
)
ZERO = (0, 0, 0)


def reprove(t):
    refuse = smooth(1.967, 2.717, t) * (1 - smooth(4.531, 6.311, t))
    stress = smooth(2.697, 2.971, t) * (1 - smooth(3.123, 3.419, t))
    speak = smooth(1.934, 2.697, t) * (1 - smooth(5.741, 6.319, t))
    yaw = 0.251 - 0.674 * smooth(2.381, 3.629, t) + 0.619 * smooth(4.641, 5.639, t)
    return Bearing(
        yaw=-0.139,
        chest=(0.069 + 0.159 * refuse - 0.094 * stress + 0.013 * sin(2.67 * t), 0.016 * sin(t * 1.63), 0.233 * yaw),
        head=(
            0.196 - 0.114 * refuse + 0.114 * stress + 0.051 * sin(6.79 * t) * speak,
            -0.046 * refuse,
            yaw + 0.091 * sin(9.771 * t) * speak,
        ),
    )


def warn(s, t, palm):
    limit = hand_pose(s, 0.324, -0.404, 1.353, (-s * 0.181, -0.421, 0.841), (-s * 0.119, -1, 0.199))
    lower = hand_pose(s, 0.381, -0.313, 1.041, (-s * 0.164, -0.718, -0.741))
    push = hand_pose(s, 0.283, -0.533, 1.278, (-s * 0.417, -0.873, -0.214), (0.117, 0.146, -1))
    rest = hand_pose(s, 0.399, -0.222, 0.914, (s * 0.17, -0.317, -1))
    return arm_path(
        s,
        t,
        [
            (1.277, lower),
            (2.573, limit if s > 0 else lower),
            (3.214, push if s > 0 else lower),
            (3.719, lower),
            (4.877, limit if s < 0 else lower),
            (5.517, push if s < 0 else lower),
            (6.814, rest),
            (END, rest),
        ],
    )


def plead(index):
    label, mark, yaw, dye, edge = PUPILS[index]
    base = mark - Vector((0, 0, KNEEL_DROP))
    stationary = joint(label + " | knees", base, [(t, ZERO, (0, 0, yaw)) for t in (0, END)])
    chest = []
    gaze = []
    for i in range(1 + round(END * FPS)):
        t = i / FPS
        a = t - 0.114 * index
        bow = smooth(0.173, 1.217, a) * (1 - smooth(1.504, 2.296, a))
        fall = smooth(3.811, 5.437, t) if index == 0 else smooth(5.311, 6.64, a)
        chest.append(
            (
                t,
                ZERO,
                (
                    0.013 + 0.231 * bow + 0.071 * fall + 0.011 * sin(t * 2.173 + index),
                    0.014 * sin(t * 0.96),
                    -0.061 * fall,
                ),
            )
        )
        gaze.append(
            (
                t,
                ZERO,
                (
                    -0.227 + 0.071 * bow + (0.653 if index == 0 else 0.273) * fall + 0.013 * sin(t * 3.711),
                    0,
                    0.131 * sin(1.717 * t + index),
                ),
            )
        )
    body = joint(label + " | chest", base + Vector((0, 0, 0.983)), chest, parent=stationary)
    neck = joint(label + " | neck", base + Vector((0, -0.013, 1.444)), gaze, parent=body)

    def face(name, role, origin, collar, h):
        head = Portrait(name, role, origin, h)
        heads.build(head, beard=False, headwear=False)
        tied_knot(head, collar)
        head.attach(collar, downcast(head, eyes([1.417, 3.976, 5.661, 8.773], END), END))

    attendant(
        label,
        base,
        0,
        Random(label),
        role="porter",
        height=1.69,
        coat=dye,
        trim=edge,
        belt="deepBand",
        kneeling=True,
        waist=body,
        neck=neck,
        hem=stationary,
        feet={s: stationary for s in (-1, 1)},
        portrait=face if not index else None,
        separate_arms=index == 0,
        together=index != 0,
    )
    if index == 0:
        curl(base, body, END, dye, edge)
        hand = label + " | far"
        initial = Vector((0.196, -0.347, 1.139)), frame((-0.681, -0.61, -0.467), (-0.531, 0.091, -0.917))
        raised = Vector((0.117, -0.414, 1.279)), frame((-0.831, -0.439, 0.227), (-0.417, 0.047, -0.741))
        post = []
        for t, *_ in chest:
            weight = smooth(0.13, 1.491, t) * (1 - smooth(3.457, 4.93, t))
            post.append(blend(initial, raised, weight))
        free_hand(
            hand,
            base,
            1,
            post,
            dye,
            edge,
            body,
            palm=glove(hand, 1, role="porter"),
            tied=True,
            layered=True,
            outward=1.143,
            setback=0.082,
        )


def courtyard():
    for i in range(3):
        plead(i)
    head = joint(
        "Chen | consider",
        CHEN + Vector((0, 0, 1.437)),
        [
            (0, ZERO, (0.173, 0, 0.131)),
            (1.91, ZERO, (0.221, 0, 0.181)),
            (3.19, ZERO, (0.117, 0, 0.417)),
            (5.83, ZERO, (0.151, 0, -0.131)),
            (BREAK, ZERO, (0.173, 0, 0.071)),
            (END, ZERO, (0.169, 0, 0.067)),
        ],
    )
    person(
        "Chen | outside hall",
        CHEN,
        0.137,
        Random("Chen at the gate"),
        coat="charcoal",
        trim="silver",
        role="porter",
        eased=True,
        hood=True,
        neck=head,
    )
    words = (
        (2.417, 0.271, 1),
        (2.733, 0.222, 0.017),
        (3.004, 0.211, 0.713),
        (3.271, 0.267, 0.341),
        (3.667, 0.203, 0.791),
        (3.944, 0.261, 0.011),
        (4.241, 0.219, 0.83),
        (4.547, 0.196, 0.371),
        (4.789, 0.194, 0.811),
        (5.021, 0.209, 0.317),
        (5.261, 0.169, 0.596),
        (5.473, 0.217, 0.16),
        (5.739, 0.191, 0.777),
        (5.994, 0.237, 0.077),
    )
    brows = (
        (0, -0.173),
        (1.416, 0.114),
        (2.527, 0.33),
        (3.163, -0.645),
        (4.761, -0.196),
        (5.691, -0.759),
        (6.917, -0.341),
        (END, -0.217),
    )
    master(
        SU,
        END,
        reprove,
        warn,
        blinks=[0.724, 1.717, 3.631, 6.181, 11.211, 15.741, 18.397],
        words=words,
        brows=brows,
    )
