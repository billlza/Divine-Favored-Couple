"""The disciple's short report precedes the first blink. Yuyao
holds the stare while the messenger's fingers start to shake.
"""

from math import cos, sin

from mathutils import Vector

from company import gaze_at
from garment import smooth
from jade_players import moment, posted
from jiange_house import hand_pose
from phoenix_exit import FLOOR, X, Y
from quiet_seat import attend, recover, witness
from standing_cast import close_face

END = 15
MARK = Vector((4.331, 16.731, FLOOR))
SEAT = Vector((X, Y, FLOOR))


def listen(t):
    focus = smooth(2.417, 3.313, t)
    stare = moment(t, 3.117, 4.177, 7.717, 9.713)
    insist = moment(t, 5.913, 6.573, 8.113, 9.371)
    still = smooth(9.31, 11.717, t)
    lift = 0.011 * sin(t * 1.73)
    return (0.047 + 0.059 * stare + 0.033 * insist + lift, -0.019 * insist, -0.061 * focus), (
        0.137 - 0.294 * focus - 0.093 * stare + 0.057 * still - 0.013 * cos(t * 1.411),
        -0.071 * stare + 0.031 * insist,
        -0.137 * focus - 0.027 * insist + 0.013 * sin(2.04 * t),
    )


def question(s, t):
    if s < 0:
        u = moment(t, 3.531, 4.671, 7.17, 8.937)
    else:
        u = 0.37 * moment(t, 5.571, 7.171, 8.317, 10.913)
    return attend(s, u)


def report(t):
    speak = moment(t, 0.113, 0.781, 1.711, 2.313)
    cold = moment(t, 3.713, 6.371, 11.413, 14.317)
    look = moment(t, 6.713, 8.37, 9.411, 10.731)
    back = smooth(9.517, 10.717, t)
    shake = 0.014 * cool(t) * sin(t * 19.3 + cos(3.77 * t))
    return (
        0.057 + 0.117 * speak - 0.059 * cold + 0.167 * back + 0.011 * sin(2.17 * t),
        shake,
        0.023 * cold,
    ), (
        0.071 - 0.117 * speak + 0.083 * cold - 0.157 * look + 0.073 * back + 0.017 * cos(2.77 * t),
        shake - 0.047 * look,
        -0.017 + 0.041 * back + 0.011 * sin(2.971 * t) - shake,
    )


def cool(t):
    return moment(t, 4.37, 7.13, 11.331, 13.771)


def fold(s, t):
    rise = moment(t, 0.117, 1.13, 2.171, 3.37)
    shiver = cool(t) * 0.0057 * sin(23.171 * t + s * 0.331)
    return hand_pose(
        s,
        0.119 - 0.017 * rise + shiver,
        -0.343 - 0.047 * rise,
        1.087 + 0.137 * rise + shiver,
        (-s * 0.271, -0.411, 0.617),
        (-s, 0.31, -0.273),
    )


def cast():
    lines = (
        (3.971, 0.181, 0.53),
        (4.271, 0.187, 0.87),
        (4.61, 0.211, 0.417),
        (5, 0.217, 1),
        (5.37, 0.193, 0.471),
        (5.717, 0.213, 0.171),
        (6.173, 0.119, 0.51),
        (6.441, 0.197, 0.731),
        (6.917, 0.147, 0.911),
        (7.171, 0.113, 0.371),
        (7.47, 0.17, 0.731),
        (7.811, 0.207, 0.317),
        (8.313, 0.211, 0.76),
        (8.671, 0.19, 0.31),
        (9, 0.237, 0),
        (9.371, 0.171, 0.739),
        (9.71, 0.193, 0.217),
    )
    brows = (
        (0, 0),
        (2.317, 0),
        (2.751, 0.731),
        (3.417, 0.137),
        (5.117, 0.47),
        (6.37, -0.561),
        (7.971, -0.131),
        (8.413, 0.97),
        (9.717, 0.147),
        (12.317, 0.011),
        (END, 0),
    )
    recover(END, listen, witness(2.491, (4.937, 7.717, 10.77, 13.417), END), lines, brows, question)
    tidings = (
        (0.417, 0.137, 0.49),
        (0.711, 0.149, 0.319),
        (1, 0.181, 1),
        (1.337, 0.193, 0.51),
        (1.571, 0.171, 0.77),
        (1.917, 0.203, 0.317),
        (2.171, 0.187, 0.439),
        (2.5, 0.211, 0),
    )
    worry = (
        (0, 0.221),
        (0.731, 0.371),
        (1.33, 0.791),
        (2.317, 0.37),
        (4.717, 0.317),
        (6.117, 1),
        (8.313, 0.317),
        (9.571, 0.713),
        (11.131, 0.431),
        (END, 0.173),
    )
    face = close_face(
        END,
        (0.771, 2.77, 4.317, 6.13, 6.717, 8.113, 9.711, 11.171, 13.371),
        skin=(0.697, 0.433, 0.387),
        words=tidings,
        brows=worry,
        open_mouth=True,
    )
    posted("Herald", MARK, gaze_at(*MARK.xy, SEAT), report, END, "dyer", "plumGauze", "silver", face, fold)
