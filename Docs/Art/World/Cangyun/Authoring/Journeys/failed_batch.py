"""Wang misses the change in colour while his attention is on Chen."""

from math import pi, sin

from brief_chart import FLOOR
from chen_portrait import MOUTH, portrait
from court_dress import lashes
from jiange_house import arm_path, eyes, hand_pose, lowered
from office_cast import stand
from palm_fit import sample
from speaking import act
from standing_cast import close_face, standing
from tide_voices import END, beat, say

X, Y = 4.37, 10.13
WANG = (X + 0.179, Y + 1.117, FLOOR - 0.00571)
CHEN = (X - 0.117, Y - 0.993, FLOOR)


def distracted(t):
    away = beat(t, 0.73, 2.171, 6.37, 6.973)
    alarm = beat(t, 6.43, 6.83, 7.13, 8.071)
    over = beat(t, 7.031, 7.83, 9.137, 10.77)
    reply = beat(t, 13.31, 14.71, 15.913, 18.71)
    return (
        (0.073 - 0.063 * away - 0.117 * alarm + 0.119 * over + 0.013 * sin(2.17*t),
         0.043 * alarm, -0.031 * over),
        (0.313 - 0.339 * away + 0.037 * over - 0.31 * reply,
         -0.047 * away + 0.119 * reply, -0.083 + 0.117 * over + 0.073 * alarm),
    )


def falter(s, t):
    ready = hand_pose(s, 0.313, -0.361, 1.217, (-s * 0.47, -0.91, 0.17), (-s, 0, -0.37))
    pause = hand_pose(s, 0.357, -0.291, 1.031, (-s * 0.131, -0.917, -0.417))
    pull = hand_pose(s, 0.291, -0.317, 1.417, (-s * 0.47, -0.537, 0.711), (-s, 0, -0.47))
    rush = hand_pose(s, 0.171, -0.401, 1.227, (-s * 0.33, -0.93, -0.171), (-s, 0, -1))
    check = hand_pose(s, 0.231, -0.411, 1.337, (-s * 0.31, -0.717, 0.393), (-s, 0, -0.371))
    return sample((
        (0, ready), (1.131, ready), (3.11, pause), (6.43, pause), (6.941 + 0.073 * s, pull),
        (7.573 + 0.093 * s, rush), (8.413 + 0.131 * s, check), (9.43, rush),
        (10.73, ready), (13.117, pause), (17.71, lowered(s)),
    ), t)


def lean(t):
    watch = beat(t, 1.313, 2.73, 5.717, 7.41)
    inspect = beat(t, 8.371, 10.913, 12.317, 14.937)
    smile = beat(t, 11.731, 13.37, 17.713, 19.317)
    return (
        (0.041 + 0.411 * inspect + 0.077 * smile + 0.013 * sin(2.193*t),
         0.071 * inspect, 0.113 * watch - 0.079 * inspect),
        (0.117 + 0.087 * watch + 0.143 * inspect - 0.193 * smile + 0.017 * sin(2.171*t),
         -0.071 * watch + 0.071 * smile, -0.113 - 0.061 * smile),
    )


def remark(s, t):
    explain = hand_pose(s, 0.217, -0.371, 1.173, (-s * 0.517, -0.813, 0.311), (-s, 0, 1.117))
    if s < 0:
        return lowered(s)
    return arm_path(s, t, ((12.73, lowered(s)), (14.33, explain), (16.71, explain), (19.13, lowered(s))))


def visitors():
    wang = close_face(
        END, (0.47, 1.671, 3.173, 6.413, 7.73, 9.913, 11.317, 14.311, 16.73, 18.717),
        skin=(0.497, 0.29, 0.181), open_mouth=True,
        words=say((162, (0.31, 1.0, 0.731, 0.17, 0.0)), (231, (0.197, 0.0))),
        brows=((0, 0.13), (2.37, 0.67), (5.91, 0.313), (6.77, 1.217),
               (7.77, 0.873), (9.331, -0.117), (13.37, 0.313), (15.37, 0.713), (END, -0.117)),
    )
    standing("Wang Shouyi", WANG, -0.111, END, distracted, falter, "teal", "gold", "porter", wang,
             belt="inkSatin")

    def tease(name, base, neck):
        head = portrait(name, base, 1.568)
        words = say((298, (0.17, 0.71, 0.317, 0.1)), (331, (0.613, 1.0, 0.33, 0.57, 0.231, 0.0)),
                    (383, (0.37, 0.91, 0.31, 0.13, 0.731, 0.31, 0.0)))
        brows = ((0, 0.11), (3.13, 0.73), (7.61, 0), (10.317, 0.13), (12.937, 0.81),
                 (15.13, 0.33), (17.17, 1.0), (18.731, 0.37), (END, 0.113))
        act(head, neck, END, name, words, brows, astonished=True, mouth=MOUTH, smile=True)
        head.attach(neck, eyes((0.71, 3.713, 6.137, 7.71, 10.17, 12.33, 14.73, 17.13, 19.73), END))
        lashes(head)

    stand("Chen", CHEN, pi - 0.091, END, role="porter", coat="litCoat",
          pose=lean, portrait=tease, hands=remark, hood=True)
