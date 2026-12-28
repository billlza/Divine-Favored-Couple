"""Liu pushes the two sliding lids, Chen hesitates, Su interrupts.
Dan Bai turns a shallow dish towards the window to inspect its contents.
"""

from math import cos, sin

from mathutils import Euler, Vector

from chen_portrait import portrait as young
from company import gaze_at
from court_dress import lashes
from garment import smooth
from jade_players import moment
from jiange_house import Bearing, eyes, hand_pose, lowered, master, portrait
from medicine_chests import DATES, END, LIU, X, Y, Z, saucer, tab
from office_cast import stand
from palm_fit import blend, frame, glove, sample
from standing_cast import HIPS, close_face, standing

SU = Vector((X + 1.277, Y - 1.657, Z - 0.00371))
CHEN = Vector((X + 1.531, Y + 0.493, Z))
BAI = Vector((X - 1.037, Y - 1.719, Z - 0.00371))
UP = Vector((0, 0, 1))


def observe(t):
    first = moment(t, 0.283, 1.17, 2.717, 3.57)
    second = moment(t, 3.973, 4.817, 6.437, 7.237)
    look = moment(t, 2.77, 3.571, 3.911, 4.651)
    aghast = moment(t, 6.239, 6.917, 7.591, 8.137)
    hear = moment(t, 7.597, 8.441, 11.617, 12.741)
    bow = moment(t, 11.931, 12.657, 12.713, 13.331)
    back = smooth(13.011, 14.431, t)
    return (
        0.073
        + 0.104 * first
        + 0.116 * second
        + 0.071 * back
        - 0.091 * aghast
        + 0.091 * bow
        + 0.011 * sin(2.331 * t),
        0.011 * first - 0.023 * second + 0.047 * look,
        -0.031 * first + 0.041 * second + 0.173 * aghast + 0.137 * hear,
    ), (
        0.347
        + 0.137 * first
        + 0.167 * second
        - 0.27 * look
        - 0.433 * aghast
        - 0.417 * hear
        + 0.147 * bow
        + 0.031 * sin(1.571 * t),
        -0.037 * first + 0.053 * second + 0.031 * hear,
        -0.317 * first + 0.261 * second + 0.771 * look + 0.977 * aghast + 0.371 * hear + 0.093 * back,
    )


class PushLid:
    """Match the front of each tab to its own fingertip in world space.
    The arm solver expects targets relative to the animated chest.
    """

    def __init__(self):
        self.pads = {}

    def glove(self, label, s, role):
        hand = glove(label, s, role=role, gesture="indicate")
        turn = frame((-0.113 * s, -0.931, -0.347), (-0.41 * s, 0.217, -0.721))
        pad = min((turn @ Vector(v) for v in hand.points), key=lambda v: v.y)
        self.pads[s] = turn, pad
        return hand

    def __call__(self, s, t):
        start, finish = DATES[s]
        q, pad = self.pads[s]
        p = tab(s, t) - LIU - pad + Vector((0, 0.00053, 0))
        lift = 1 - moment(t, start - 0.621, start - 0.137, finish + 0.113, finish + 0.567)
        p += Vector((s * 0.057, 0.083, 0.131)) * lift
        cancel = Euler(observe(t)[0]).to_quaternion().inverted()
        reach = (HIPS + cancel @ (p - HIPS), cancel @ q)
        ready = hand_pose(s, 0.369, -0.213, 1.191, (-0.071 * s, -0.71, -0.37))
        hold = moment(t, start - 1.137, start - 0.643, finish + 0.591, finish + 1.197)
        return blend(ready, reach, hold)


def astonished(name, role, base, neck, h):
    words = (
        (3.0, 0.217, 0.511),
        (3.317, 0.151, 0.71),
        (3.611, 0.237, 0.311),
        (4.0, 0.17, 0),
        (4.417, 0.211, 0.411),
        (4.71, 0.193, 0.613),
        (5.013, 0.187, 0.311),
        (5.317, 0.217, 0.513),
        (5.711, 0.177, 0.731),
        (6.037, 0.211, 0.411),
        (6.291, 0.159, 0.671),
        (6.541, 0.191, 0.47),
        (6.833, 0.211, 1),
        (7.137, 0.143, 0.419),
        (7.393, 0.177, 0.517),
    )
    brows = (
        (0, 0),
        (1.37, 0.11),
        (2.531, 0.677),
        (3.391, 0.41),
        (4.51, 0.143),
        (5.917, 0.497),
        (6.731, 1),
        (7.971, 0.247),
        (9.71, -0.317),
        (11.917, 0.37),
        (13.441, 0.231),
        (END, 0),
    )
    portrait(
        neck,
        base,
        END,
        (0.517, 2.673, 4.137, 5.877, 7.891, 9.17, 11.413, 12.771, 15.337),
        words,
        brows,
        False,
        name,
        close=True,
    )


def retort(t):
    question = moment(t, 2.331, 4.173, 6.471, 7.517)
    interrupt = moment(t, 7.119, 7.971, 10.741, 11.713)
    beat = moment(t, 8.373, 8.871, 9.011, 9.513) + moment(t, 10.13, 10.571, 10.713, 11.371)
    look = smooth(13.173, 14.517, t)
    return Bearing(
        yaw=gaze_at(*SU.xy, LIU),
        chest=(
            0.037 + 0.11 * interrupt + 0.061 * beat + 0.013 * sin(2.317 * t),
            -0.043 * beat,
            -0.117 * question + 0.091 * interrupt,
        ),
        head=(
            0.079 + 0.061 * beat - 0.11 * interrupt + 0.231 * look,
            -0.101 * question + 0.071 * interrupt,
            -0.351 * question + 0.131 * beat + 0.417 * look,
        ),
    )


def forbid(s, t, palm):
    start = lowered(s)
    if s < 0:
        return blend(
            start,
            hand_pose(s, 0.291, -0.271, 1.131, (0.273, -0.537, 0.071)),
            moment(t, 5.91, 7.711, 11.413, 12.917),
        )
    raised = hand_pose(s, 0.277, -0.37, 1.297, (-0.417, -0.71, 0.117))
    forward = hand_pose(s, 0.217, -0.511, 1.391, (-0.111, -0.917, 0.137), (-0.711, -0.121, -0.511))
    down = hand_pose(s, 0.261, -0.447, 1.211, (-0.317, -0.93, -0.047), (-0.617, -0.117, -0.731))
    return sample(
        [
            (0, start),
            (6.743, start),
            (7.71, raised),
            (8.791, forward),
            (9.317, down),
            (10.531, forward),
            (10.97, down),
            (11.47, raised),
            (12.413, start),
        ],
        t,
    )


def scold():
    phrases = (
        (7.941, 0.147, 0.391),
        (8.167, 0.211, 1),
        (8.51, 0.153, 0.37),
        (8.79, 0.147, 0.73),
        (9.031, 0.171, 0.41),
        (9.317, 0.191, 0.71),
        (9.541, 0.141, 0.27),
        (9.83, 0.213, 0.591),
        (10.131, 0.171, 0.331),
        (10.417, 0.179, 0.751),
        (10.731, 0.159, 0.341),
        (11, 0.137, 0),
        (11.231, 0.157, 0.51),
        (11.471, 0.163, 0.717),
    )
    brows = (
        (0, 0.11),
        (3.73, 0.113),
        (5.131, 0.37),
        (7.137, -0.47),
        (8.217, -0.771),
        (9.27, -0.137),
        (10.19, -0.711),
        (10.817, 0.477),
        (11.513, -0.31),
        (12.731, 0),
        (END, 0.117),
    )
    master(
        SU,
        END,
        retort,
        forbid,
        blinks=(0.913, 2.371, 4.17, 6.71, 7.47, 9.371, 11.83, 13.111, 15.537),
        words=phrases,
        brows=brows,
        close=True,
    )


def pause(t):
    consider = moment(t, 4.131, 6.71, 7.793, 9.71)
    speaker = moment(t, 7.731, 8.47, 11.713, 13.417)
    return (0.063 + 0.049 * consider + 0.013 * sin(2.513 * t), 0.037 * consider, 0.071 * speaker), (
        0.097 + 0.071 * consider - 0.117 * speaker,
        0.131 * consider,
        0.811 * speaker + 0.031 * cos(2.317 * t),
    )


def hesitate(s, t):
    wait = moment(t, 5.13, 7.17, 7.711, 8.977)
    return hand_pose(
        s,
        0.293 - 0.083 * wait,
        -0.139 - 0.147 * wait,
        0.871 + (0.31 if s < 0 else 0.083) * wait,
        (-0.139 * s, -0.31 - 0.37 * wait, -1 + wait * 0.83),
    )


def reflect(name, base, neck):
    head = young(name, base, 1.568)
    head.attach(neck, eyes((1.17, 2.791, 4.113, 6.37, 7.711, 8.177, 10.31, 12.73, 15.31), END))
    lashes(head)


def turn(t):
    listen = moment(t, 5.37, 6.71, 8.117, 9.713)
    lift = moment(t, 10.731, 12.317, 14.371, 16.31)
    return (0.079 - 0.077 * lift + 0.019 * cos(1.53 * t), -0.013 * listen, -0.071 * listen), (
        0.413 - 0.271 * listen - 0.137 * lift + 0.023 * sin(2.671 * t),
        0.097 * lift,
        -0.071 + 0.357 * listen - 0.113 * lift,
    )


def inspect(s, t):
    lift = moment(t, 10.171, 12.17, 14.713, 16.571)
    roll = moment(t, 12.317, 13.711, 13.951, 14.791)
    if s < 0:
        return blend(lowered(s), hand_pose(s, 0.137, -0.373, 1.317, (0.513, -0.711, 0.113)), 0.791 * lift)
    spot = Vector((0.197 - 0.057 * lift, -0.331 - 0.031 * lift, 1.071 + 0.257 * lift + 0.006 * sin(2.17 * t)))
    cancel = Euler(turn(t)[0]).to_quaternion().inverted()
    return spot, cancel @ frame((-0.231 - 0.51 * roll, -0.87, 0), UP)


def cast():
    contact = PushLid()
    standing(
        "Liu", LIU, 0, END, observe, contact, "indigo", "gold", "porter", astonished, hand_fit=contact.glove
    )
    scold()
    stand(
        "Chen",
        CHEN,
        gaze_at(*CHEN.xy, LIU),
        END,
        role="porter",
        coat="litCoat",
        pose=pause,
        hands=hesitate,
        hood=True,
        portrait=reflect,
    )
    face = close_face(END, (1.37, 3.57, 5.11, 7.431, 9.711, 11.917, 13.717, 15.13), skin=(0.721, 0.407, 0.317))
    standing(
        "Dan Bai",
        BAI,
        gaze_at(*BAI.xy, LIU),
        END,
        turn,
        inspect,
        "iceSilk",
        "deepBand",
        "dyer",
        face,
        prop=saucer,
    )
