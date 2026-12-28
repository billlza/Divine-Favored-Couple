"""Yuyao hears the alarm, recognises the loss, and asks about Dan Bai.

The knee joint of the elder stays planted throughout. Her shaking is
confined to the trunk, jaw and folded hands at the end of the reply.
"""

from math import cos, sin

from mathutils import Vector

from company import gaze_at
from garment import smooth
from jade_players import moment, posted
from jiange_house import hand_pose
from palm_fit import sample
from phoenix_exit import FLOOR, X, Y
from procession import ProcessionPath
from quiet_seat import attend, recover, witness
from standing_cast import close_face

END = 15
ALERT = ProcessionPath(X, Y, Y - 0.669, 185, 2, 10)
MARK = Vector((4.477, 15.23, FLOOR))
FIRST = 6.673
UPRIGHT = 7.563


def seated(t):
    return 1 - smooth(FIRST, UPRIGHT, t)


def respond(t):
    hear = smooth(1.451, 2.291, t)
    frown = moment(t, 2.171, 2.933, 3.627, 4.371)
    gasp = moment(t, 5.977, 6.471, 6.553, 6.971)
    lift = moment(t, 6.337, 6.841, 6.941, 7.731)
    stop = moment(t, 8.317, 8.741, 8.933, 9.551)
    ask = moment(t, 9.213, 10.471, 11.137, 12.571)
    wait = smooth(12.923, 14.671, t)
    step = ALERT.swing(t)
    breathe = 0.011 * sin(1.87 * t)
    return (
        0.051 + 0.061 * frown - 0.097 * gasp + 0.261 * lift + 0.047 * stop + 0.099 * ask + breathe,
        -0.027 * frown + 0.051 * gasp + 0.027 * step - 0.021 * ask,
        -0.061 * hear - 0.063 * step - 0.087 * ask,
    ), (
        0.089
        - 0.004 * hear
        - 0.081 * frown
        - 0.103 * gasp
        - 0.177 * lift
        + 0.124 * (1 - seated(t))
        + 0.053 * ask
        + 0.041 * wait
        + 0.011 * cos(2.47 * t),
        -0.047 * hear + 0.097 * gasp + 0.047 * ask - 0.081 * wait,
        0.03 - 0.139 * hear + 0.057 * step - 0.048 * wait + 0.017 * sin(2.717 * t),
    )


def call(s, t):
    rest = attend(s, 0)
    query = attend(s, 0.73)
    balance = hand_pose(s, 0.399, -0.237, 0.997, (0.071 * s, -0.67, -0.71))
    beat = ALERT.swing(t) * s
    walk = hand_pose(
        s, 0.364, -0.137 + 0.111 * beat, 0.862 + 0.084 * abs(beat), (-0.094 * s, -0.371 + 0.421 * beat, -1)
    )
    raised = hand_pose(s, 0.276, -0.483, 1.311, (-0.093 * s, -0.8, 0.19), (0.67 * s, -0.21, -0.77))
    beat_away = hand_pose(s, 0.313, -0.429, 1.157, (-0.377 * s, -0.821, -0.167), (0.433 * s, -0.37, -0.671))
    keys = [(0, rest)]
    if s < 0:
        keys.extend([(2.313, rest), (2.971, query), (3.347, query), (4.273, rest)])
    keys.extend([(6.299, rest), (6.849, balance), (7.813, walk), (8.733, walk)])
    if s < 0:
        keys.extend(
            [
                (9.33, query),
                (9.913, raised),
                (10.37, raised),
                (10.97, beat_away),
                (11.41, raised),
                (11.571, raised),
                (12.37, query),
                (13.37, query),
                (14.771, balance),
            ]
        )
    return sample(keys, t)


def shiver(t):
    return moment(t, 10.711, 11.831, 13.737, 14.831)


def reply(t):
    announce = moment(t, 0.19, 0.711, 1.39, 2.49)
    names = moment(t, 3.79, 4.39, 6.117, 7.137)
    flinch = moment(t, 6.721, 7.423, 8.113, 9.171)
    failure = smooth(10.961, 12.231, t)
    tremor = shiver(t) * 0.019 * sin(24.71 * t + cos(4.31 * t))
    return (
        0.073 + 0.087 * announce + 0.091 * names - 0.053 * flinch + 0.211 * failure + 0.013 * sin(2.561 * t),
        tremor + 0.017 * flinch,
        -0.011 * announce + 0.023 * failure,
    ), (
        -0.161 - 0.011 * announce + 0.081 * names - 0.137 * flinch + 0.137 * failure + 0.017 * cos(2.441 * t),
        -0.071 * names + 0.041 * flinch + tremor,
        0.021 + 0.017 * sin(3.31 * t) - tremor,
    )


def fold(s, t):
    height = moment(t, 0.113, 0.791, 1.417, 2.37) + moment(t, 3.89, 4.69, 6.211, 7.891)
    flutter = shiver(t)
    return hand_pose(
        s,
        0.137 - 0.029 * height + 0.0041 * flutter * sin(23.113 * t),
        -0.37 - 0.047 * height,
        1.081 + 0.141 * height + 0.007 * flutter * cos(24.91 * t + s * 0.211),
        (-s * 0.31, -0.41, 0.571 + 0.113 * height),
        (-s, 0.371, -0.291),
    )


def cast():
    query = (
        (2.541, 0.181, 0.371),
        (2.833, 0.193, 0.81),
        (3.167, 0.19, 0.431),
        (3.531, 0.211, 0.713),
        (6.542, 0.147, 0.431),
        (7.073, 0.143, 0.17),
        (9.583, 0.241, 0.39),
        (9.917, 0.183, 1),
        (10.17, 0.137, 0.471),
        (10.41, 0.157, 0.737),
        (10.727, 0.21, 0.311),
        (11, 0.173, 0),
        (11.291, 0.211, 0.671),
        (11.517, 0.143, 0.411),
        (11.773, 0.157, 0.671),
        (12.073, 0.207, 0.831),
    )
    brows = (
        (0, 0),
        (1.531, 0),
        (1.917, 0.413),
        (2.541, -0.713),
        (4.137, -0.217),
        (5.971, -0.131),
        (6.411, 1),
        (7.131, 0.441),
        (8.713, 0.117),
        (9.937, -0.713),
        (11.531, -0.337),
        (12.417, -0.719),
        (13.377, 0.071),
        (END, -0.517),
    )
    lids = witness(2.011, (3.917, 5.719, 7.77, 9.311, 10.91, 13.817), END)
    recover(END, respond, lids, query, brows, call, path=ALERT, seated=seated)
    report = (
        (0.371, 0.147, 0.633),
        (0.627, 0.217, 0.417),
        (0.953, 0.191, 0.79),
        (1.25, 0.207, 0.63),
        (1.523, 0.137, 0.473),
        (4.011, 0.117, 0.531),
        (4.21, 0.153, 0.413),
        (4.457, 0.157, 0.771),
        (4.731, 0.133, 0.131),
        (4.971, 0.177, 0.673),
        (5.317, 0.181, 0.431),
        (5.569, 0.147, 0.771),
        (5.813, 0.143, 0.413),
        (6.053, 0.167, 0.731),
        (6.293, 0.147, 0.471),
        (6.541, 0.183, 0.619),
        (6.871, 0.207, 0),
        (12.881, 0.16, 0.373),
        (13.5, 0.181, 1),
        (13.783, 0.173, 0.191),
        (14.117, 0.199, 0.633),
    )
    arches = (
        (0, 0.131),
        (0.917, 0.817),
        (2.33, 0.27),
        (3.417, 0.133),
        (4.313, 0.471),
        (5.671, 0.713),
        (7.171, 0.071),
        (8.413, 0.531),
        (9.937, 0.371),
        (11.671, 1),
        (13.371, 0.417),
        (END, 0.311),
    )
    face = close_face(
        END,
        (1.737, 3.541, 6.717, 7.217, 9.471, 11.317, 11.711, 12.971, 14.371),
        skin=(0.613, 0.371, 0.299),
        words=report,
        brows=arches,
        formal=True,
        open_mouth=True,
    )
    posted(
        "Envoy",
        MARK,
        gaze_at(*MARK.xy, Vector((X, Y, FLOOR))),
        reply,
        END,
        "dyer",
        "plumGauze",
        "gold",
        face,
        fold,
        kneel=True,
    )
