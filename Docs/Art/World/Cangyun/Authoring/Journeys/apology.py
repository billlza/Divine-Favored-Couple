"""Two unfinished answers in the same courtyard. A single clock for the
native armature, the master's two interruptions and the waiting guests.
"""

from math import sin

from mathutils import Vector

from garment import smooth
from jade_players import moment
from jasmine import jasmine
from jiange_house import Bearing, hand_pose, lowered, master
from native_performance import author
from palm_fit import blend
from quiet_nods import turn
from standing_cast import close_face, standing

END = 20.0
Z = 9.855
LI = Vector((3.73, 13.417, Z))
SU = Vector((4.513, 15.617, Z))
YUE = Vector((6.673, 13.917, Z))
YUN = Vector((6.413, 16.517, Z))


def answer(rest, t):
    """Head leads the chest on each change of direction. When she is
    asked to look up, the shoulders and hands hardly move at first."""
    meet = moment(t, 3.631, 4.73, 5.171, 5.917)
    dip = moment(t, 5.371, 6.553, 10.317, 16.933)
    chest = moment(t, 5.937, 7.13, 10.71, 17.371)
    breath = 0.011 * sin(2.631 * t) + 0.009 * sin(5.17 * t) * chest
    hold = moment(t, 4.921, 5.21, 5.417, 5.831)
    listen = smooth(11.71, 16.93, t)
    head = -0.057 + 0.091 * meet - 0.071 * hold - 0.27 * dip - 0.023 * chest + breath
    gaze = -0.217 - 0.113 * meet + 0.121 * dip - 0.517 * listen
    lean = 0.017 + 0.093 * chest - 0.017 * meet - 0.53 * breath
    torso = turn(-lean, -0.091 - 0.117 * listen, 0.017 * dip)
    poses = {
        "offset": Vector(),
        "spine": turn(-0.51 * lean, -0.047 - 0.037 * listen),
        "chest": torso,
        "neck": turn(0.47 * head - 0.37 * lean, 0.57 * gaze, 0.031 * dip),
        "head": turn(head, gaze, 0.039 * dip - 0.021 * meet),
    }
    for side, key in ((1, "L"), (-1, "R")):
        gather = moment(t, 4.571 + 0.083 * side, 6.347, 10.417, 14.83)
        draw = 0.033 * sin(2.61 * t + side * 0.73)
        poses["shoulder_" + key] = torso
        poses["upperarm_" + key] = turn(
            0.071 + 0.031 * chest, -0.053 * side * gather, 0.143 * side - 0.027 * listen
        )
        poses["forearm_" + key] = turn(
            0.173 + 0.117 * gather + draw, -0.117 * side * gather, 0.137 * side - 0.031 * listen
        )
        poses["hand_" + key] = turn(
            0.113 + 0.073 * gather, -0.087 * side, 0.079 * side + 0.031 * sin(3.07 * t)
        )
    for i in range(3):
        lag = t - 0.113 * i
        settle = moment(lag, 5.63, 6.937, 10.73, 17.31)
        glide = moment(lag, 3.93, 4.87, 5.171, 5.917)
        poses[f"hair_{i}"] = turn(
            -0.057 - 0.097 * settle + 0.031 * glide,
            0,
            -0.413 + 0.051 * i + 0.041 * settle + 0.019 * sin(lag * 2.43),
        )
    return poses


def question(t):
    insist = moment(t, 2.17, 3.611, 4.317, 5.117)
    wait = moment(t, 5.17, 7.67, 9.71, 11.31)
    call = moment(t, 12.91, 13.71, 14.371, 15.171)
    hear = smooth(11.73, 13.657, t)
    chest = (
        0.047 + 0.073 * insist - 0.039 * wait + 0.097 * call + 0.009 * sin(1.73 * t),
        0.031 * call,
        0.071 + 0.037 * insist + 0.551 * hear,
    )
    head = (
        0.061 - 0.057 * insist + 0.091 * wait - 0.069 * call,
        0.047 * wait,
        0.031 - 0.061 * insist + 0.673 * hear - 0.093 * call,
    )
    return Bearing(yaw=-0.381, chest=chest, head=head)


def demand(side, t, palm):
    del palm
    if side < 0:
        rest = blend(
            lowered(side),
            hand_pose(side, 0.411, -0.239, 0.981, (-0.22, -0.273, -1.0)),
            smooth(10.537, 11.93, t),
        )
        return blend(
            rest,
            hand_pose(side, 0.317, -0.283, 1.171, (-0.037, -0.89, -0.217)),
            moment(t, 1.61, 2.71, 4.413, 6.11),
        )
    aim = hand_pose(side, 0.253, -0.391, 1.317, (-0.317, -0.871, 0.37))
    return blend(lowered(side), aim, moment(t, 12.71, 13.771, 14.117, 15.73))


def call():
    words = (
        (0.471, 0.171, 0.43),
        (0.731, 0.131, 0.617),
        (1.0, 0.213, 1.0),
        (1.371, 0.171, 0.431),
        (1.71, 0.193, 0.317),
        (1.971, 0.113, 0.517),
        (2.19, 0.163, 0.741),
        (2.571, 0.137, 0.53),
        (2.83, 0.171, 0.314),
        (3.11, 0.191, 0.817),
        (3.37, 0.177, 0.33),
        (3.73, 0.17, 0.617),
        (4.09, 0.217, 0.0),
        (4.31, 0.151, 0.77),
        (4.47, 0.121, 0.43),
        (13.61, 0.117, 0.51),
        (13.87, 0.151, 0.83),
        (14.173, 0.171, 0.641),
        (14.51, 0.197, 0.41),
    )
    brows = (
        (0, 0.11),
        (0.87, -0.53),
        (2.31, -0.73),
        (3.71, -0.61),
        (4.117, 0.97),
        (4.411, 0.413),
        (5.33, 0.073),
        (7.91, 0.23),
        (10.171, 0.19),
        (13.671, 0.751),
        (14.37, -0.731),
        (15.47, -0.17),
        (END, 0.17),
    )
    master(
        SU,
        END,
        question,
        demand,
        blinks=(1.317, 3.19, 4.83, 6.37, 9.37, 11.931, 13.37, 14.89, 16.11, 19.31),
        words=words,
        brows=brows,
        close=True,
    )


def falter(t):
    shadows = moment(t, 10.17, 11.317, 12.73, 15.913)
    glance = moment(t, 14.23, 14.831, 15.137, 15.87)
    breath = moment(t, 15.27, 15.73, 15.89, 16.731)
    speak = smooth(16.31, 17.171, t)
    body = (
        0.017 + 0.037 * shadows - 0.071 * breath + 0.067 * speak + 0.011 * sin(2.13 * t),
        0.017 - 0.043 * glance,
        -0.161 + 0.173 * glance + 0.037 * speak,
    )
    tilt = (
        0.071 + 0.217 * shadows - 0.093 * glance + 0.131 * breath - 0.051 * speak,
        0.031 - 0.073 * breath,
        0.177 + 0.733 * glance + 0.041 * sin(3.1 * t),
    )
    return body, tilt


def expect_news(t):
    hear = smooth(9.731, 11.713, t)
    settle = smooth(16.713, 18.37, t)
    throat = moment(t, 11.731, 12.23, 12.417, 13.73)
    body = (
        0.031 + 0.087 * hear - 0.077 * settle + 0.007 * sin(t * 2.17),
        -0.031 * settle,
        -0.177 + 0.137 * hear,
    )
    eyes = (
        0.137 - 0.231 * hear + 0.143 * settle + 0.039 * throat,
        0.087 * throat,
        -0.271 + 0.341 * hear + 0.031 * sin(1.73 * t),
    )
    return body, eyes


def waiting(side, t):
    hand = hand_pose(side, 0.241, -0.331, 1.147, (-0.77 * side, -0.531, -0.171))
    return blend(lowered(side), hand, moment(t, 9.71, 11.17, 17.31, 19.71))


def hear():
    words = (
        (16.471, 0.17, 0.37),
        (16.73, 0.137, 0.517),
        (16.97, 0.137, 0.71),
        (17.31, 0.17, 0.271),
        (17.61, 0.193, 0.37),
        (17.791, 0.137, 0.51),
        (18.0, 0.173, 1.0),
        (18.37, 0.23, 0.0),
        (18.731, 0.193, 0.43),
        (18.93, 0.151, 0.31),
        (19.31, 0.231, 0.53),
    )
    brows = (
        (0, 0.19),
        (10.17, 0.37),
        (11.41, -0.251),
        (13.71, 0.031),
        (14.731, -0.917),
        (15.731, 0.43),
        (16.731, 0.317),
        (18.131, 0.573),
        (END, 0.21),
    )
    face = close_face(
        END,
        (1.47, 3.617, 6.731, 9.71, 10.673, 12.17, 14.41, 15.71, 17.93, 19.37),
        skin=(0.617, 0.351, 0.243),
        words=words,
        brows=brows,
        open_mouth=True,
        hairstyle=lambda head, neck: jasmine(head, neck, formal=True, tucked=1),
    )
    standing(
        "Yue",
        YUE,
        -3.037,
        END,
        falter,
        lambda s, t: lowered(s),
        "tideWeave",
        "oldLinen",
        "dyer",
        face,
        belt="indigo",
    )
    expect = close_face(
        END,
        (1.71, 4.71, 7.171, 9.317, 11.37, 12.77, 15.47, 17.371, 19.17),
        skin=(0.53, 0.317, 0.237),
        formal=True,
    )
    standing("Baiyu", YUN, 0.087, END, expect_news, waiting, "peacockCloth", "tideWeave", "dyer", expect)


def debate():
    call()
    hear()
    return author(LI, 0.0, END, answer, name="held_answer")
