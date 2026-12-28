"""The same raised index finger brushes the outer eye, then names a bidder."""

from math import sin

import numpy as np
from arm_ik import UP
from auction_marks import CHEN, CLOCK, DEBIAO, END, POINT, TURN, WIPE
from chen_portrait import MOUTH, portrait
from court_dress import lashes
from garment import smooth
from jacket_pose import NECK, SHIFT, cuff, standing_jacket
from jiange_house import arm_path, eyes, hand_pose, lowered
from mathutils import Euler, Quaternion, Vector
from palm_fit import blend, fit, frame, glove, rest_surface
from speaking import act
from street_actor import HIP


def speaker(t):
    hall = smooth(0.31, 1.631, t) - smooth(4.23, 6.171, t)
    grins = smooth(2.917, 3.71, t) - smooth(4.37, 5.71, t)
    wipe = smooth(7.471, 8.673, t) - smooth(9.873, 10.773, t)
    point = smooth(10.1, 11.597, t) - smooth(13.48, 14.171, t)
    interrupt = smooth(13.717, 14.87, t)
    chest = Euler(
        (
            0.017 * sin(t * 2.71) - 0.057 * grins + 0.061 * point + 0.087 * wipe,
            0.031 * point + 0.039 * wipe,
            0.261 * hall + 0.123 * point - 0.397 * interrupt,
        )
    )
    gaze = Euler(
        (
            0.013 * sin(2.041 * t) + 0.117 * grins + 0.131 * wipe + 0.07 * point - 0.031 * interrupt,
            -0.039 * hall - 0.091 * wipe + 0.061 * interrupt,
            0.593 * hall - 0.081 * wipe - 0.117 * point - 0.671 * interrupt,
        )
    )
    return chest, gaze


def path_end(palm):
    """Find the terminal digit and the direction of its distal joint in
    the reference hand. Use the same patch for the projected line check."""
    h = np.asarray(palm.points)
    t = h[:, 1] - h[:, 1].min()
    tip = np.flatnonzero(t < 0.0061)
    base = np.flatnonzero((t > 0.026) & (t < 0.036))
    if len(tip) < 3 or len(base) < 3:
        raise ValueError("Missing distal phalanx")
    return tip, base


def indicate(t, points, tip, base):
    centre = Vector(points[tip].mean(axis=0))
    vector = (centre - Vector(points[base].mean(axis=0))).normalized()
    reach = smooth(11.671, 12.013, t) - smooth(12.789, 13.197, t)
    pivot = Vector((0.181, -0.491 - 0.041 * reach, 1.317 + 0.031 * reach))
    chest = speaker(t)[0].to_quaternion().inverted()
    # Solve in the jacket frame. The shoulder rises and turns before the
    # wrist reaches extension, then relaxes without changing the aim.
    goal = Quaternion(UP, -TURN) @ (DEBIAO + UP * 1.291 - CHEN)
    mark = HIP + chest @ (goal - SHIFT - HIP)
    q = frame((-0.139, -1, 0.041), (-0.973, 0.013, -0.173))
    for _ in range(3):
        d = mark - pivot - q @ centre
        q = (q @ vector).rotation_difference(d) @ q
    return pivot, q


def wipe_and_point(palm, face):
    tip, base = path_end(palm)
    finger = np.asarray(palm.points)
    ready = hand_pose(1, 0.289, -0.317, 1.183, (-0.371, -0.781, 0.243))
    near = hand_pose(1, 0.261, -0.253, 1.411, (-0.637, -0.073, 0.519), (-0.07, 0.81, -0.291))
    park = hand_pose(1, 0.321, -0.241, 1.113, (-0.61, -0.571, 0.19))
    rubbing = frame((-0.871, 0.217, 0.371), (-0.117, 0.87, -0.27))
    poses = []
    for t in CLOCK:
        opener = hand_pose(1, 0.373, -0.317, 1.101, (0.371, -0.537, 0.13), (-0.771, 0.071, 0.411))
        if t < 8.27:
            current = arm_path(
                1,
                t,
                [
                    (0.619, lowered(1)),
                    (1.391, ready),
                    (2.03, opener),
                    (2.961, opener),
                    (3.731, park),
                    (4.719, lowered(1)),
                    (7.413, lowered(1)),
                    (7.831, ready),
                    (8.27, near),
                ],
            )
        elif t <= 10.393:
            stroke = sin(7.471 * (t - 9.17))
            p, q = fit(palm, rubbing, 0.05771 + 0.0057 * stroke, 1.5621 + 0.0017 * stroke, face, clearance=0.00107)
            turn = speaker(t)[1].to_quaternion()
            contact = NECK + turn @ (p - NECK), turn @ q
            current = blend(near, contact, smooth(8.27, WIPE[0], t) - smooth(WIPE[1], 10.393, t))
        elif t < 13.913:
            amount = smooth(10.393, POINT[0], t) - smooth(POINT[1], 13.913, t)
            pivot = blend(near, ready, smooth(10.393, 10.94, t))
            current = blend(pivot, indicate(t, finger, tip, base), amount)
        else:
            current = arm_path(
                1, t, [(13.913, ready), (14.81, park), (17.31, park), (18.331, opener), (END, lowered(1))]
            )
        poses.append(current)
    return poses


def host():
    phrases = (
        (1.71, 0.169, 0.67),
        (1.971, 0.147, 0.213),
        (2.217, 0.213, 0.71),
        (2.46, 0.131, 0.461),
        (2.75, 0.21, 1.0),
        (3.031, 0.149, 0.43),
        (3.731, 0.571, 0.0),
        (4.231, 0.671, 0.0),
        (11.631, 0.197, 0.61),
        (11.917, 0.143, 0.31),
        (12.13, 0.171, 0.73),
        (12.51, 0.221, 1.0),
        (12.813, 0.147, 0.497),
        (13.041, 0.187, 0.87),
        (13.381, 0.163, 0.53),
        (13.61, 0.169, 0.817),
        (17.817, 0.16, 0.47),
        (18.131, 0.191, 0.817),
        (18.457, 0.231, 0.53),
        (18.743, 0.14, 0.917),
        (19.31, 0.51, 0.0),
    )
    brows = (
        (0.0, 0.17),
        (1.41, 0.57),
        (1.83, 1.0),
        (2.79, 0.33),
        (3.831, 0.71),
        (5.17, 0.31),
        (6.71, 0.13),
        (8.717, 0.091),
        (9.71, 0.0),
        (11.47, 0.61),
        (12.71, 0.763),
        (13.761, 0.319),
        (14.87, 0.93),
        (16.31, 0.531),
        (18.71, 0.297),
        (END, 0.43),
    )
    cheeks = []

    def head(name, origin, gaze):
        he = portrait(name, origin, 1.568, parted=True)
        face = act(he, gaze, END, name, phrases, brows, smile=True, astonished=True, mouth=MOUTH)
        he.attach(gaze, eyes((0.531, 2.91, 4.571, 7.147, 8.931, 9.641, 11.17, 13.957, 16.33, 18.317), END))
        lashes(he)
        cheeks.append(rest_surface(face, Vector()))

    waist = standing_jacket("Chen", CHEN, TURN, CLOCK, speaker, head, fabric="duskCoat", trouser="duskCoat")
    right = glove("Chen | index", 1, role="porter", gesture="indicate")
    cuff("Chen | right", CHEN, 1, waist, right, wipe_and_point(right, cheeks[0]), "duskCoat")
    palm = glove("Chen | aside", -1, role="porter")
    half = hand_pose(-1, 0.337, -0.293, 1.061, (0.21, -0.671, -0.39))
    shrug = hand_pose(-1, 0.451, -0.197, 1.179, (-0.637, -0.39, 0.147), (0.813, 0.027, 0.63))
    poses = [
        arm_path(
            -1,
            t,
            [
                (1.13, lowered(-1)),
                (1.631, half),
                (2.317, shrug),
                (3.671, shrug),
                (4.317, half),
                (5.13, lowered(-1)),
                (14.741, lowered(-1)),
                (16.31, half),
                (18.741, half),
                (END, lowered(-1)),
            ],
        )
        for t in CLOCK
    ]
    cuff("Chen | left", CHEN, -1, waist, palm, poses, "duskCoat")
