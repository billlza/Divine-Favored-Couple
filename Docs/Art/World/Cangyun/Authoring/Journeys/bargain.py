"""One account, three eyelines. The two hands settle before the bow.
The reply follows Mei's last closed syllable, with the elder still pointing.
"""

from functools import partial
from math import sin

from mathutils import Quaternion, Vector

from chen_portrait import portrait as young
from clasp import gather
from company import fittings, gaze_at
from court_dress import lashes
from garment import smooth
from geometry import Model
from jiange_house import hand_pose, lowered, portrait
from office_cast import stand
from palm_fit import blend
from plum_dress import embroidery, hair
from standing_cast import close_face, standing

END = 20
BREAK = 12
FLOOR = 14.67
CHEN = Vector((4.021, -9.237, FLOOR))
MEI = Vector((4.373, -6.971, FLOOR - 0.00371))
LIU = Vector((5.441, -8.941, FLOOR - 0.00371))


def phase(t, a, b, c, d):
    return smooth(a, b, t) - smooth(c, d, t)


def answer(t):
    lift = phase(t, 1.61, 2.917, 5.711, 7.417)
    lower = phase(t, 3.13, 4.11, 5.417, 6.713)
    hear = phase(t, 6.731, 8.117, 9.91, 11.31)
    shake = 0.013 * sin(t * 21.31) * hear
    return (
        0.057 + 0.043 * lift + 0.399 * lower + 0.013 * sin(2.713 * t) + shake,
        -0.011 * lift,
        0.041 * lift + 0.071 * hear,
    ), (
        0.13 * lower + 0.091 * lift + 0.027 * sin(3.17 * t) - 0.071 * hear + shake,
        0.071 * lift - 0.113 * hear,
        0.317 * hear - 0.04 * lift,
    )


def station(s):
    return Vector((-0.085, -0.324, 1.17)) if s < 0 else Vector((0.109, -0.355048, 1.177))


def palms(name, s, role):
    spec = fittings(role)
    wrist = station(s)
    arm = Vector((0.268 * s, -0.117 - 0.023 * s, 1.118))
    pose = gather(spec, s, 0.441 if s < 0 else 0.323, wrist, (wrist - arm).normalized())
    m = Model(name + " | palm")
    for v in pose:
        m.point(Vector(v) - wrist)
    for quad in spec["fingers"]:
        m.smooth.append(len(m.faces))
        m.face("skin", *(quad if s > 0 else quad[::-1]))
    return m


def join(s, t):
    # Both wrists pivot as a unit once the palm has reached the other hand.
    up = phase(t, 0.771, 2.521, 6.71, 9.117)
    cover = phase(t, 1.773, 2.917, 6.617, 7.871)
    bend = phase(t, 3.11, 4.211, 5.381, 6.731)
    p = station(s)
    # Fit the palm to this smaller fist, with the tips lying across it
    # before the weight of the upper body moves forward.
    if s > 0:
        p += Vector((-0.056, 0.004717, -0.01)) * cover
        p.y -= 0.121 * cover * (1 - cover)
    p += Vector(
        (
            s * (0.143 * (1 - cover) + 0.051 * (1 - up)),
            0.107 * (1 - up) - 0.071 * bend,
            -0.277 * (1 - up) + 0.069 * bend,
        )
    )
    q = Quaternion((1, 0, 0), 0.43 * (1 - up))
    return p, q


def objection(t):
    start = phase(t, 5.947, 7.173, 8.771, 10.431)
    shout = phase(t, 7.273, 7.757, 8.041, 8.477)
    stop = phase(t, 8.91, 9.373, 9.71, 10.173)
    glance = phase(t, 9.93, 10.711, 11.717, 13.131)
    return (
        0.049 + 0.093 * start + 0.077 * shout + 0.051 * stop + 0.014 * sin(2.17 * t),
        -0.039 * start,
        0.113 * start + 0.183 * glance,
    ), (-0.063 * start + 0.061 * shout + 0.131 * stop, 0.091 * start, -0.077 * start + 0.837 * glance)


def point(s, t):
    pose = lowered(s)
    up = phase(t, 6.31, 7.247, 9.697, 11.17)
    if s < 0:
        return blend(pose, hand_pose(s, 0.291, -0.237, 1.037, (0.337, -0.63, -0.071)), up)
    hand = hand_pose(s, 0.141, -0.517, 1.487, (-0.17, -1, 0.191), (-0.73, 0.17, -0.411))
    press = phase(t, 7.347, 7.813, 8.137, 8.631) + phase(t, 8.913, 9.247, 9.47, 9.91)
    gesture = hand_pose(s, 0.137, -0.559, 1.397, (-0.211, -1, 0.077), (-0.63, 0.037, -0.21))
    return blend(pose, blend(hand, gesture, press), up)


def listen(t):
    speaker = phase(t, 6.213, 7.777, 9.93, 11.717)
    tilt = phase(t, 1.37, 3.371, 5.317, 6.731)
    return (0.047 + 0.017 * sin(2.1 * t) + 0.043 * tilt, -0.017 * tilt, -0.19 * speaker), (
        -0.031 + 0.147 * tilt + 0.017 * sin(2.373 * t),
        0.117 * tilt,
        -0.757 * speaker + 0.031 * sin(t * 1.137),
    )


def narrow(name, origin, neck):
    head = young(name, origin, 1.568)
    timing = (
        (0, 0),
        (0.913, 0.113),
        (1.31, 0.479),
        (2.313, 0.473),
        (2.871, 0.51),
        (3.417, 0.121),
        (3.571, 1),
        (3.71, 0.053),
        (5.917, 0),
        (6.031, 0.983),
        (6.237, 0.061),
        (8.133, 0.17),
        (8.417, 0.731),
        (8.571, 0.091),
        (11.317, 0.091),
        (11.457, 1),
        (11.593, 0.067),
        (16.731, 0.017),
        (16.917, 0.983),
        (17.113, 0.047),
        (END, 0),
    )
    head.attach(neck, timing)
    lashes(head)


def wait(s, t):
    arm = hand_pose(s, 0.263, -0.139, 0.871, (-0.119 * s, -0.31, -1))
    if s < 0:
        return arm
    return blend(
        arm,
        hand_pose(s, 0.187, -0.371, 1.167, (-0.271, -0.63, 0.217), (-0.118, 0.213, 0.91)),
        phase(t, 0.37, 1.771, 2.317, 3.91),
    )


def cast():
    words = (
        (2.671, 0.223, 0.51),
        (3.13, 0.137, 0.373),
        (3.61, 0.193, 0.687),
        (4.17, 0.191, 0.371),
        (4.5, 0.241, 1),
        (4.77, 0.191, 0.67),
        (5.17, 0.177, 0.431),
        (5.431, 0.139, 0.717),
        (5.917, 0.211, 0.423),
        (6.25, 0.219, 0),
    )
    brows = (
        (0, 0.147),
        (2.33, -0.433),
        (3.143, 0.617),
        (4.57, 0.871),
        (6.33, 0.397),
        (7.717, 0.89),
        (10.413, 0.313),
        (END, 0.117),
    )
    mei = close_face(
        END,
        (0.317, 2.31, 3.711, 5.47, 6.93, 7.937, 10.717, 13.13, 17.139),
        skin=(0.671, 0.423, 0.321),
        words=words,
        brows=brows,
        open_mouth=True,
        hairstyle=partial(hair, end=END, reaction=answer),
    )
    standing(
        "Mei",
        MEI,
        gaze_at(*MEI.xy, CHEN),
        END,
        answer,
        join,
        "plumGauze",
        "plumBorder",
        "dyer",
        mei,
        belt="deepBand",
        adornments=embroidery,
        hand_fit=palms,
    )

    def scold(name, role, origin, neck, h):
        beats = (
            (6.917, 0.191, 0.41),
            (7.25, 0.227, 0.74),
            (7.625, 0.231, 1),
            (7.94, 0.191, 0.67),
            (8.217, 0.191, 0.417),
            (8.577, 0.231, 0.831),
            (8.913, 0.211, 0.537),
            (9.37, 0.247, 0.817),
            (9.711, 0.231, 0.57),
            (10, 0.137, 0),
        )
        arches = (
            (0, 0),
            (5.971, 0.147),
            (6.73, 1),
            (7.67, 0.71),
            (8.13, 0.97),
            (9.413, 0.67),
            (11.71, 0.117),
            (END, 0),
        )
        portrait(
            neck,
            origin,
            END,
            (0.917, 3.37, 5.431, 7.27, 8.781, 10.11, 12.37, 15.717, 19.07),
            beats,
            arches,
            True,
            name,
            close=True,
        )

    standing(
        "Liu", LIU, gaze_at(*LIU.xy, MEI), END, objection, point, "indigo", "gold", "porter", scold, pointing=1
    )
    stand(
        "Chen",
        CHEN,
        gaze_at(*CHEN.xy, MEI),
        END,
        role="porter",
        coat="litCoat",
        pose=listen,
        hands=wait,
        hood=True,
        portrait=narrow,
    )
