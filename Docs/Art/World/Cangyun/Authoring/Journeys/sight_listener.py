"""Chen follows her gaze, then reaches up to touch his nose."""

from math import sin

from chen_portrait import portrait
from company import gaze_at
from court_dress import lashes
from garment import smooth
from jacket_pose import NECK, cuff, standing_jacket
from jiange_house import arm_path, eyes, hand_pose, lowered
from mathutils import Euler, Vector
from palm_fit import blend, fit, frame, glove, rest_surface
from sight_marks import CHEN, CLOCK, END, QINGRAN

TOUCH = (15.613, 17.141)


def listen(t):
    first = smooth(1.417, 1.773, t) - smooth(2.01, 2.577, t)
    question = smooth(3.191, 4.313, t) - smooth(5.531, 6.817, t)
    turn = smooth(7.53, 9.17, t) - smooth(11.817, 13.577, t)
    react = smooth(14.13, 15.613, t) - smooth(17.313, 19.171, t)
    nod = smooth(18.431, 18.77, t) - smooth(18.77, 19.391, t)
    breath = 0.011 * sin(t * 2.137)
    chest = Euler(
        (
            breath + 0.031 * first - 0.031 * question + 0.047 * react,
            -0.049 * react,
            -0.43 * turn + 0.031 * question,
        )
    )
    head = Euler(
        (
            -0.017 + 0.049 * first + 0.017 * question - 0.079 * turn + 0.071 * react + 0.081 * nod + breath,
            -0.091 * question + 0.041 * turn + 0.047 * react,
            -0.717 * turn - 0.031 * question - 0.097 * react,
        )
    )
    return chest, head


def ponder(hand, face):
    wait = lowered(1)
    low = hand_pose(1, 0.297, -0.241, 1.037, (-0.411, -0.371, 0.031))
    ready = hand_pose(1, 0.217, -0.313, 1.33, (-0.613, -0.113, 0.441), (0.117, 0.913, -0.147))
    direction = frame((-0.63, 0.589, 0.53), (0.27, 0.741, -0.691))
    for t in CLOCK:
        if t < 14.931 or t > 17.817:
            yield arm_path(
                1,
                t,
                [(13.973, wait), (14.397, low), (14.931, ready), (17.817, ready), (18.391, low), (19.731, wait)],
            )
            continue
        sweep = sin(5.31 * (t - 15.47))
        p, q = fit(hand, direction, 0.00071 + 0.0049 * sweep, 1.5411 + 0.00071 * sweep, face, clearance=0.00103)
        glance = listen(t)[1].to_quaternion()
        gesture = (NECK + glance @ (p - NECK), glance @ q)
        yield blend(ready, gesture, smooth(14.931, TOUCH[0], t) - smooth(TOUCH[1], 17.817, t))


def listener():
    skin = []

    def face(name, base, neck):
        head = portrait(name, base, 1.568, parted=True)
        cheek = next(obj for obj in head.pieces if obj.name == name + " | visage")
        skin.append(rest_surface(cheek, Vector()))
        head.attach(neck, eyes((1.377, 4.113, 5.317, 7.71, 10.317, 13.11, 14.17, 16.83, 18.73), END))
        lashes(head)

    cloth = "duskCoat"
    chest = standing_jacket(
        "Chen", CHEN, gaze_at(*CHEN.xy, QINGRAN), CLOCK, listen, face, fabric=cloth, trouser=cloth
    )
    right = glove("Chen | nose", 1, role="porter", gesture="reflect")
    cuff("Chen | right", CHEN, 1, chest, right, list(ponder(right, skin[0])), cloth)
    aside = hand_pose(-1, 0.327, -0.307, 1.077, (-0.471, -0.479, 0.13))
    left = glove("Chen | wait", -1, role="porter")
    rest = lowered(-1)
    poses = [arm_path(-1, t, [(3.23, rest), (4.313, aside), (5.477, aside), (6.717, rest)]) for t in CLOCK]
    cuff("Chen | left", CHEN, -1, chest, left, poses, cloth)
