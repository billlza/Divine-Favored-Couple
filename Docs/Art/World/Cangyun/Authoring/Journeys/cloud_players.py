"""A line of sight through the bank of cloud. Neither actor mimes a
killing stroke. The next chapter opens with the news at Yaochi.
"""

from math import cos, sin

from mathutils import Vector

from chen_portrait import portrait as young
from company import gaze_at
from court_dress import lip_colour
from garment import smooth
from jade_players import moment, posted
from jasmine import jasmine
from jiange_house import eyes, hand_pose, lowered
from office_cast import stand
from palm_fit import blend
from quiet_portrait import lids
from seated_portrait import Portrait, heads
from speaking import act

END = 16
ALTITUDE = 24.131
# A straight ray between eyes has a 0.68 rad depression. Torso and neck
# share the angle. Both levels remain visible from the shoulder dolly.
NING = Vector((4.071, -2.311, ALTITUDE))
CHEN = Vector((9.831, 1.713, 18.473))
UP = Vector((0, 0, 1))


def sure(t):
    stare = smooth(0.571, 2.413, t)
    dip = moment(t, 2.737, 3.217, 3.43, 4.11)
    hush = smooth(4.63, 6.37, t)
    lean = moment(t, 7.93, 9.37, 11.671, 13.131)
    return (
        0.063 + 0.099 * stare + 0.033 * dip + 0.014 * sin(2.411 * t) + 0.039 * lean,
        0.027 * hush,
        0.201 * (1 - stare),
    ), (
        0.257 + 0.196 * stare - 0.093 * dip + 0.037 * hush - 0.034 * lean + 0.013 * cos(3.13 * t),
        -0.107 * dip + 0.031 * hush,
        0.227 * (1 - stare) - 0.067 * dip + 0.017 * sin(1.13 * t),
    )


def dismiss(s, t):
    rest = lowered(s)
    if s < 0:
        target = hand_pose(s, 0.239, -0.291, 1.073, (0.37, -0.717, -0.37))
        return blend(rest, target, moment(t, 0.91, 2.137, 7.13, 9.71))
    point = moment(t, 2.91, 3.717, 4.13, 5.13)
    sweep = moment(t, 1.717, 3.117, 5.113, 7.917)
    target = hand_pose(
        s,
        0.23 + 0.071 * point,
        -0.417 - 0.049 * point,
        1.217 - 0.071 * point,
        (0.131, -0.731, -0.417 - 0.173 * point),
        (-0.731, 0.117, 0.817),
    )
    return blend(rest, target, sweep)


def smile(name, role, origin, neck, h):
    head = Portrait(name, role, origin, h, iris="irisGlaze")
    heads.build(head, beard=False, headwear=False)
    lip_colour(head)
    jasmine(head, neck, formal=False)
    words = (
        (1.77, 0.177, 0.33),
        (2.07, 0.159, 0.719),
        (2.371, 0.173, 0.533),
        (2.743, 0.207, 0.371),
        (3, 0.171, 1),
        (3.23, 0.197, 0.71),
        (3.63, 0.217, 0.31),
        (4, 0.257, 0),
        (4.47, 0.373, 0.071),
        (4.911, 0.397, 0.091),
        (5.373, 0.371, 0.071),
        (5.857, 0.41, 0.113),
        (6.31, 0.397, 0.217),
    )
    arches = (
        (0, 0),
        (1.47, 0.131),
        (2.67, 0.51),
        (3.417, 0.817),
        (4.13, 1),
        (6.31, 0.417),
        (9.137, 0.37),
        (13.91, 0.109),
        (END, 0),
    )
    act(head, neck, END, name, words, arches, smile=True, astonished=True)
    head.attach(neck, eyes((0.627, 2.437, 4.67, 6.917, 8.717, 11.37, 13.637), END))
    lids(head)


def search(t):
    find = smooth(7.71, 10.13, t)
    scan = moment(t, 4.317, 6.237, 7.113, 8.917)
    turn = moment(t, 10.617, 11.331, 12.413, 14.671)
    return (0.057 - 0.151 * find + 0.013 * sin(2.09 * t), -0.071 * scan, 0.193 * scan), (
        -0.037 - 0.443 * find - 0.133 * turn + 0.011 * cos(t * 2.43),
        0.057 * turn,
        0.493 * scan - 0.067 * turn + 0.011 * cos(t * 1.37),
    )


def ready(s, t):
    rest = hand_pose(s, 0.291, -0.171, 0.867, (0.23 * s, -0.29, -1))
    reach = hand_pose(s, 0.311, -0.371, 1.217, (-0.29 * s, -0.751, 0.41))
    return blend(rest, reach, moment(t, 6.43, 8.113, 11.761, 13.117) * (0.83 if s > 0 else 0.37))


def watch(name, origin, neck):
    young(name, origin, 1.568).attach(neck, eyes((1.137, 3.411, 5.31, 7.717, 10.41, 12.93, 15.711), END))


def cast():
    posted(
        "Yuning", NING, gaze_at(*NING.xy, CHEN), sure, END, "dyer", "peacockCloth", "silver", smile, dismiss
    )
    stand(
        "Chen",
        CHEN,
        gaze_at(*CHEN.xy, NING),
        END,
        role="porter",
        coat="litCoat",
        pose=search,
        portrait=watch,
        hands=ready,
        hood=True,
    )
