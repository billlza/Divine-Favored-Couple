"""A compliment makes its way through the group, in order rather than
with all three listeners nodding on the same frame.
"""

from math import pi, sin

from arm_ik import UP
from brief_chart import FLOOR
from chen_portrait import MOUTH, portrait
from court_dress import lashes
from jiange_house import arm_path, eyes, hand_pose, lowered
from mathutils import Euler, Vector
from office_cast import stand
from palm_fit import frame
from qingfeng_table import dish
from speaking import act
from standing_cast import close_face, standing
from tide_voices import END, beat, say

CHEN = Vector((3.641, 5.211, FLOOR))
GUEST = Vector((3.713, 7.113, FLOOR + 0.00371))
HOST = "Qingfeng guest"


def praise():
    def face(name, base, neck):
        head = portrait(name, base, 1.568)
        phrases = say(
            (27, (0.731, 0.437, 0.81, 0.71, 0.311, 0.813, 0.39, 0.737, 0)),
            (91, (0.31, 0.937, 0.171, 1.0, 0.31, 0.713, 0.441, 0.87, 0.17, 0.771, 0.19, 0.13)),
            (174, (0.37, 0.73, 0.51, 0.81, 0.17, 0.91, 0.413, 0.73, 0.09, 0.0)),
            (414, (0.71, 0.137, 0.77, 0.317, 0.417, 0.0)),
        )
        brow = ((0, 0.13), (1.31, 0.73), (2.31, 0.23), (4.53, 0.97), (5.87, 0.38),
                (7.713, 1.0), (8.931, 0.173), (12.17, 0.31), (16.47, 0.731), (18.93, 0.137), (END, 0.23))
        act(head, neck, END, name, phrases, brow, smile=True, astonished=True, mouth=MOUTH)
        head.attach(neck, eyes((0.913, 3.171, 6.131, 8.93, 10.731, 13.41, 15.317, 17.137, 19.71), END))
        lashes(head)

    def host(t):
        flatter = beat(t, 1.17, 2.57, 6.131, 8.17)
        room = beat(t, 4.713, 6.117, 7.917, 9.137)
        look = beat(t, 10.73, 13.71, 16.137, 17.313)
        nod = beat(t, 16.713, 17.713, 18.237, 19.737)
        return (
            (0.037 + 0.011 * sin(2.73 * t) + 0.077 * flatter + 0.091 * look + 0.181 * nod,
             0.017 * room, -0.31 * room),
            (-0.077 * flatter + 0.23 * look + 0.071 * nod, 0.031 * room, -0.437 * room - 0.117 * look),
        )

    def hands(s, t):
        rest = lowered(s)
        offer = hand_pose(s, 0.253, -0.359, 1.191, (0.173 * s, -1, 0.271), (0.173, 0.231, 1))
        wide = hand_pose(s, 0.451, -0.31, 1.117, (0.437 * s, -1, -0.091), (0, 0.19, 1))
        bow = hand_pose(s, 0.137, -0.371, 1.241, (-0.471 * s, -1, 0.473))
        return arm_path(s, t, [
            (0.71, rest), (2.07 + 0.21 * s, offer), (3.77, offer),
            (5.61 + 0.31 * s, wide), (7.113, wide), (9.417, rest),
            (15.731, rest), (17.273, bow), (18.237, bow), (END, rest),
        ])

    stand("Chen", CHEN, pi, END, role="porter", coat="litCoat", hood=True, pose=host, hands=hands, portrait=face)


def presentation(t):
    chuckle = beat(t, 3.713, 4.967, 8.913, 10.71)
    check = beat(t, 9.171, 10.931, 12.417, 14.317)
    show = beat(t, 11.731, 13.93, 16.313, 18.173)
    nod = beat(t, 16.17, 16.917, 17.17, 18.037)
    return (
        (0.017 - 0.087 * chuckle + 0.075 * check + 0.097 * show + 0.013 * sin(2.217 * t),
         -0.023 * show, 0.117 * chuckle),
        (-0.091 * chuckle + 0.317 * check + 0.097 * show + 0.131 * nod,
         0.053 * chuckle, 0.577 * chuckle + 0.213 * check - 0.173 * show),
    )


def dispense(s, t):
    if s < 0:
        wave = hand_pose(s, 0.291, -0.313, 1.217, (0.337, -0.971, 0.16))
        return arm_path(s, t, [(3.71, lowered(s)), (5.713, wave), (7.71, wave), (10.17, lowered(s))])
    inspect = beat(t, 9.37, 11.471, 12.227, 13.831)
    reach = beat(t, 11.973, 13.731, 16.013, 18.617)
    wrist = Vector((0.287 - 0.067 * inspect - 0.117 * reach, -0.271 - 0.061 * inspect - 0.157 * reach,
                    1.017 + 0.263 * inspect + 0.123 * reach + 0.009 * sin(1.937 * t)))
    # The palm rolls at the wrist, keeping the dish horizontal even
    # while he laughs and then leans forward over the table.
    world = frame((-0.437, -1.0, 0.0), UP)
    return wrist, Euler(presentation(t)[0]).to_quaternion().inverted() @ world


def recipients():
    face = close_face(
        END, (0.67, 2.113, 4.61, 6.91, 9.171, 11.173, 14.33, 16.831, 19.117),
        skin=(0.53, 0.339, 0.229), open_mouth=True, smile=True,
        words=say((119, (0.717, 0.117, 0.951, 0.073, 0.93, 0.311, 0.137)),
                  (234, (0.517, 0.871, 0.373, 1.0, 0.137, 0.737, 0.33, 0.09)),
                  (311, (0.391, 0.83, 0.131, 0.79, 0.41, 0.71, 0.273, 0.87, 0.0))),
        brows=((0, 0.113), (2.17, 0.137), (4.217, 1.0), (6.731, 0.63), (9.117, 0.179),
               (10.93, 0.831), (12.113, 0.417), (14.711, 0.731), (16.97, 0.137), (END, 0.47)),
    )
    standing(HOST, GUEST, 0, END, presentation, dispense, "seaThread", "bronze", "porter", face,
             belt="inkSatin", prop=dish)
    for i, (name, x, role, coat) in enumerate((
        ("Qingfeng attendant", 5.27, "dyer", "frostBrocade"),
        ("Qingfeng companion", 6.811, "porter", "tideWeave"),
    )):
        def nod(t, phase=i):
            a = beat(t, 3.117, 4.917, 8.137, 10.93)
            b = beat(t, 9.713, 11.313, 14.713, 17.113)
            humour = sin(5.131 * t - 1.671 * phase) * a
            return ((0.043 + 0.073 * b + 0.053 * humour, 0.019 * a, -0.113 * b),
                    (0.031 + 0.071 * humour + 0.093 * b, 0.037 * a, -0.277 * a - 0.343 * b))
        smile = close_face(END, tuple(t + 0.37 * i for t in (0.871, 3.137, 6.91, 10.317, 13.117, 16.73, 19.113)),
                           skin=(0.671, 0.423, 0.361) if i == 0 else (0.419, 0.231, 0.173))
        standing(name, (x, 7.417, GUEST.z), -0.713, END, nod, lambda s, t: lowered(s),
                 coat, "gold", role, smile)
