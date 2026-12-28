"""One gift, two recipients of weight, and a shared pause between lines."""

from math import pi, sin

from chen_portrait import MOUTH, portrait
from court_dress import lashes
from garment import smooth
from jade_players import moment
from jiange_house import eyes, hand_pose
from lin_portrait import SCALE, lin_face
from office_cast import stand
from paired_slips import CHEN, END, LET_GO, LIN, STRIKE, Contact, tablets
from palm_fit import glove, sample
from speaking import act
from street_actor import gesture


def teach(t):
    push = moment(t, 2.27, 3.31, 3.63, 4.517)
    advice = moment(t, 5.931, 6.77, 8.117, 10.417)
    turn = moment(t, 7.43, 8.631, 9.73, 10.677)
    wave = moment(t, 12.213, 13.317, 14.477, 15.711)
    return (
        0.051 + 0.149 * push + 0.071 * advice + 0.011 * sin(2.39 * t),
        0.027 * wave,
        -0.079 * turn + 0.043 * push,
    ), (
        0.263 + 0.089 * push + 0.117 * advice - 0.13 * wave + 0.021 * sin(2.67 * t),
        0.031 * push - 0.079 * turn,
        -0.111 * advice + 0.331 * turn + 0.131 * wave,
    )


def listen(t):
    offer = moment(t, 0.37, 1.37, 2.47, 2.971)
    weight = moment(t, 3.13, 3.471, 3.627, 4.477)
    read = moment(t, 2.717, 4.113, 9.671, 11.517)
    second = moment(t, 7.371, 8.29, 9.731, 10.517)
    speak = moment(t, 10.971, 11.71, 12.241, 13.71)
    return (
        0.041 + 0.063 * offer + 0.063 * read + 0.037 * weight - 0.071 * speak + 0.007 * sin(3.73 * t),
        -0.057 * second,
        0.031 * weight,
    ), (
        -0.213 + 0.241 * offer + 0.473 * read - 0.137 * speak + 0.091 * weight + 0.013 * sin(2.11 * t),
        0.071 * read + 0.131 * speak - 0.089 * second,
        0.243 * read - 0.531 * second + 0.031 * sin(1.71 * t),
    )


def teacher(name, base, neck):
    head = portrait(name, base, 1.568)
    beats = (
        (0.437, 0.157, 0.37),
        (0.71, 0.173, 0.71),
        (1, 0.171, 1),
        (1.217, 0.137, 0.31),
        (1.531, 0.173, 0.781),
        (1.917, 0.223, 0.413),
        (2.193, 0.177, 0.531),
        (2.413, 0.163, 0.291),
        (2.713, 0.149, 0.617),
        (3.0, 0.157, 0.73),
        (3.327, 0.157, 0.431),
        (3.617, 0.137, 0.137),
        (3.947, 0.217, 0.731),
        (5.417, 0.147, 0.411),
        (5.637, 0.151, 0.871),
        (6, 0.181, 0.31),
        (6.37, 0.131, 0.671),
        (6.631, 0.177, 0.141),
        (6.917, 0.163, 0.731),
        (7.337, 0.211, 0.317),
        (7.671, 0.157, 0.637),
        (7.917, 0.163, 0.43),
        (8.231, 0.171, 0.819),
        (8.571, 0.147, 0.37),
        (8.931, 0.177, 0.771),
        (9.13, 0.141, 0.317),
        (9.47, 0.171, 0.571),
        (9.73, 0.171, 0.71),
        (10.0, 0.13, 0),
        (10.317, 0.197, 0.731),
    )
    arches = (
        (0, 0.103),
        (1.373, 0.41),
        (2.71, 0.117),
        (3.37, -0.37),
        (5.11, 0.31),
        (7.71, -0.217),
        (9.17, 0.71),
        (10.77, 0.171),
        (12.17, 0.517),
        (13.371, 0.071),
        (END, 0.13),
    )
    act(head, neck, END, name, beats, arches, astonished=True, mouth=MOUTH)
    head.attach(neck, eyes((1.531, 2.971, 4.773, 6.237, 7.713, 9.171, 11.137, 12.711, 15.17), END))
    lashes(head)


def learner(name, base, neck):
    words = (
        (11.317, 0.161, 0.53),
        (11.625, 0.193, 1),
        (12.0, 0.211, 0),
        (12.437, 0.179, 0.471),
        (12.67, 0.197, 0.191),
    )
    arches = (
        (0, 0.33),
        (1.53, 0.617),
        (3.47, 0.981),
        (4.671, 0.33),
        (7.71, 0.131),
        (9.131, 0.37),
        (11.137, 0.73),
        (11.717, 1),
        (13.27, 0.631),
        (14.31, 0.17),
        (END, 0.31),
    )
    lin_face(
        name,
        base,
        neck,
        END,
        (0.671, 1.373, 3.441, 4.71, 7.17, 9.671, 10.37, 11.917, 13.37, 15.13),
        words=words,
        brows=arches,
    )


def release(s, t, grip, body):
    if t <= LET_GO:
        return grip.pose(t, body)
    move = grip.pose(LET_GO, body, 0.081 * smooth(LET_GO, 4.269, t))
    rest = hand_pose(s, 0.257, -0.147, 0.871, (-0.137 * s, -0.231, -1))
    ready = hand_pose(s, 0.341, -0.173, 1.027, (-0.317 * s, -0.57, -0.071))
    lesson = hand_pose(s, 0.239, -0.351, 1.37, (-0.421 * s, -0.647, -0.031))
    turn = hand_pose(s, 0.291, -0.243, 1.301, (0.03, -0.71, 0.031), (-0.471 * s, 0.17, -0.57))
    keys = [(0, move), (4.247, move), (4.941, ready)]
    if s < 0:
        broad = hand_pose(s, 0.369, -0.291, 1.473, (-0.17, -0.21, 0.91), (-0.213, -0.83, -0.07))
        narrow = hand_pose(s, 0.177, -0.371, 1.473, (0.417, -0.31, 0.791), (0.117, -0.813, -0.371))
        keys.extend(
            [
                (5.741, lesson),
                (6.87, lesson),
                (7.41, ready),
                (8.217, rest),
                (11.713, rest),
                (12.51, turn),
                (13.071, narrow),
                (13.571, broad),
                (13.977, narrow),
                (14.47, broad),
                (15.137, turn),
                (END, rest),
            ]
        )
    else:
        keys.extend(
            [
                (5.717, rest),
                (7.231, rest),
                (8.417, lesson),
                (9.413, lesson),
                (10.43, ready),
                (11.37, rest),
                (END, rest),
            ]
        )
    return sample(keys, t)


def accept(s, t, grip, body):
    if t >= STRIKE:
        return grip.pose(t, body)
    rest = hand_pose(s, 0.257, -0.137, 0.871, (-0.131 * s, -0.53, -0.891))
    ready = hand_pose(s, 0.281, -0.231, 1.071, (-0.173 * s, -0.813, 0.113), (-s, 0.073, 0.731))
    hold = grip.pose(STRIKE, body)
    return sample([(0, rest), (0.373, rest), (1.27, ready), (2.713, hold)], t)


def sleeves(giving):
    role, coat = ("porter", "litCoat") if giving else ("dyer", "agencyBlue")
    body = teach if giving else listen
    pose = release if giving else accept

    def present(name, base, parent, times, s):
        hand = glove(name, s, role=role)
        grip = Contact(hand, s, giving)
        gesture(
            name,
            base,
            s,
            [pose(s, t, grip, body(t)[0]) for t in times],
            role,
            parent,
            coat,
            ribbed=True,
            palm=hand,
        )

    return present


def lessons():
    tablets()
    stand(
        "Chen",
        CHEN,
        0,
        END,
        role="porter",
        coat="litCoat",
        pose=teach,
        portrait=teacher,
        hood=True,
        animate=sleeves(True),
    )
    stand(
        "Lin",
        LIN,
        pi,
        END,
        role="dyer",
        coat="agencyBlue",
        scale=SCALE,
        pose=listen,
        portrait=learner,
        hood=True,
        animate=sleeves(False),
    )
