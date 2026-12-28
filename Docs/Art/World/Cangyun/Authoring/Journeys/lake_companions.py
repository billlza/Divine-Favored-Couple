"""An uninterrupted approach to the nearest cave. The two actors
share the western bench and a clock, but take different strides.
"""

from math import pi, sin

from arm_ik import UP, carried
from company import hand
from court_dress import lashes
from felines import rigid
from garment import smooth
from geometry import Model
from jiange_house import eyes, hand_pose
from mathutils import Euler, Quaternion, Vector
from movement import FPS, bind, joint
from palm_fit import roll_wrist, sample
from street_actor import gesture, head_and_torso, jacket_arm, samples, trousers
from street_portrait import contemporary

END = 20
STEP_COUNT = 13
START, ARRIVE = 109 / FPS, 199 / FPS
TIMES = tuple(i / FPS for i in range(1 + END * FPS))
BASE = Vector((-6.094, -20.691, 12.31 - 0.00297))
COAT = "nightWool"
ZERO = (0, 0, 0)


def likeness(name, origin, neck):
    head = contemporary(name, origin, 1.568)
    head.attach(neck, eyes((1.92, 4.46, 8.35, 11.247, 14.629, 16.189), END))
    lashes(head)


def facing(t):
    lake = smooth(1.76, 2.73, t) * (1 - smooth(4.23, 4.674, t))
    arrival = smooth(7.273, 8.779, t)
    cave = smooth(10.31, 11.53, t) * (1 - smooth(12.71, 14.76, t))
    high = smooth(7.231, 8.69, t) * (1 - smooth(9.73, 11.31, t))
    sprint = smooth(4.426, 4.97, t) * (1 - smooth(7.347, 8.31, t))
    torso = Euler(
        (0.131 * sprint + 0.011 * sin(2.316 * t), -0.057 * lake, -0.341 * lake - 0.19 * arrival + 0.521 * cave)
    )
    looks = (
        -0.287 * high + 0.127 * lake + 0.156 * smooth(16.1, 17.7, t),
        -0.031 * cave,
        -0.726 * lake - 0.751 * arrival + 1.297 * cave,
    )
    return torso, looks


def arm(s, t):
    run = smooth(4.383, 4.79, t) * (1 - smooth(7.732, 8.36, t))
    swing = -s * sin((t - START) * pi * (STEP_COUNT + 1) / (ARRIVE - START))
    rest = hand_pose(
        s,
        0.337 + 0.019 * run,
        -0.143 - run * (0.157 + 0.133 * swing),
        0.863 + run * (0.255 + 0.083 * swing),
        (0.119 * s, -0.17 - run * 0.531, -1 + 0.837 * run),
    )
    if s < 0:
        return rest
    raise_hand = hand_pose(s, 0.391, -0.324, 1.162, (0.369, -0.589, 0.33))
    point = hand_pose(s, 0.457, -0.464, 1.372, (0.493, -0.91, 0.037))
    return sample(
        [
            (0, rest),
            (10.341, rest),
            (10.797, raise_hand),
            (11.357, point),
            (12.367, point),
            (12.907, raise_hand),
            (13.713, rest),
        ],
        t,
    )


def chen(rng):
    root, feet = samples("Chen", BASE, END, [(START, ARRIVE, -5.987, STEP_COUNT)])
    hips, eyesight, posture = [], [], []
    for t, (offset, sway) in zip(TIMES, root, strict=True):
        torso, looks = facing(t)
        posture.append((offset, Euler(tuple(x + y for x, y in zip(sway, torso, strict=True)))))
        hips.append((offset, Quaternion(UP, sway.z)))
        eyesight.append(looks)
    origin = joint("Chen | west bench", BASE, [(t, ZERO, (0, 0, pi)) for t in (0, END)])
    waist = head_and_torso("Chen", BASE, posture, eyesight, rng, "porter", COAT, "vinyl", portrait_fit=likeness)
    bind(waist, origin)
    for s in (-1, 1):
        trousers(f"Chen | leg {s}", BASE, s, hips, feet[s], station=origin, laced=True)
    gesture("Chen | far arm", BASE, -1, [arm(-1, t) for t in TIMES], "porter", waist, COAT, ribbed=True)
    path = [arm(1, t) for t in TIMES]
    palm = Model("Chen | point to the cave")
    hand(palm, "porter", Vector(), Vector((0, -1, 0)), UP, 1, gesture="indicate")
    roll_wrist(palm, Vector())
    movement = carried("Chen | wrist", BASE, path, parent=waist)
    position, rotation = path[0]
    palm.points = [tuple(position + rotation @ Vector(v)) for v in palm.points]
    rigid(palm, BASE, 0, 1, movement)
    jacket_arm("Chen | near arm", BASE, 1, [p for p, _ in path], waist, COAT, ribbed=True)
