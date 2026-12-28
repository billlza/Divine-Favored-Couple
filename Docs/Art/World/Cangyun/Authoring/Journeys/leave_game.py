"""A glance down and a squint precede the one deliberate touch.
The cuff follows the same wrist as the pressed fingertip.
"""

from math import sin

from mathutils import Euler, Vector

from chen_portrait import portrait
from court_dress import lashes
from jade_players import moment
from jiange_house import hand_pose
from night_desk import BASE, END, START, TAP, UP
from office_cast import stand
from palm_fit import frame, glove, sample
from street_actor import HIP, gesture


def puzzled(t):
    squint = moment(t, 1.711, 2.917, 4.17, 4.931)
    read = moment(t, 4.63, 6.231, 6.59, 7.971)
    back = moment(t, 6.57, 7.29, 7.911, 8.77)
    notice = moment(t, 10.373, 11.413, 13.917, 16.591)
    return (
        0.217 + 0.071 * squint + 0.151 * read - 0.091 * back + 0.031 * notice + 0.011 * sin(2.11 * t),
        -0.041 * squint + 0.017 * notice,
        0.051 * read,
    ), (
        0.473 + 0.079 * squint - 0.117 * read - 0.163 * back + 0.031 * notice + 0.021 * sin(t * 2.83),
        -0.127 * squint + 0.047 * notice,
        0.097 + 0.037 * squint - 0.051 * read + 0.013 * sin(1.41 * t),
    )


def eyes(name, base, neck):
    head = portrait(name, base, 1.568)
    lids = (
        (0, 0.09),
        (0.517, 0.097),
        (0.673, 1),
        (0.779, 0.113),
        (1.711, 0.137),
        (2.431, 0.513),
        (3.171, 0.61),
        (4.117, 0.531),
        (4.671, 0.131),
        (5.371, 0.071),
        (5.513, 1),
        (5.617, 0.071),
        (6.717, 0.017),
        (7.117, 0.033),
        (8.231, 0.071),
        (8.37, 1),
        (8.49, 0.097),
        (10.371, 0.117),
        (11.37, 0.013),
        (13.113, 0.071),
        (13.291, 1),
        (13.417, 0.097),
        (END, 0.13),
    )
    head.attach(neck, lids)
    lashes(head)


def touch(t, pad, q):
    # World position of the lowest vertex. Keep it on the exit control
    # for four ticks, then withdraw vertically before moving to the side.
    ease = moment(t, 5.813, START, START + 0.125, 7.273)
    point = TAP - BASE + UP * (0.00297 + 0.00037 + 0.113 * (1 - ease)) - pad
    cancel = Euler(puzzled(t)[0]).to_quaternion().inverted()
    return HIP + cancel @ (point - HIP), cancel @ q


def animate(label, base, parent, times, s):
    hand = glove(label, s, role="porter", gesture="indicate" if s > 0 else "rest")
    relaxed = hand_pose(s, 0.269, -0.081, 0.877, (-s * 0.091, -0.19, -1))
    arc = hand_pose(s, 0.317, -0.047, 1.207, (-s * 0.117, -0.631, -0.713))
    if s > 0:
        q = frame((-0.271, -0.61, -0.837), (-0.817, 0.031, -0.273))
        pad = min((q @ Vector(p) for p in hand.points), key=lambda v: v.z)
        ready = hand_pose(s, 0.267, -0.271, 1.217, (-0.311, -0.713, -0.273))

        def wrist(t):
            value = touch(t, pad, q)
            return sample(
                [
                    (0, relaxed),
                    (3.731, relaxed),
                    (4.337, arc),
                    (4.973, ready),
                    (5.791, value),
                    (7.31, value),
                    (7.971, ready),
                    (8.53, arc),
                    (9.173, relaxed),
                ],
                t,
            )
    else:
        half = hand_pose(s, 0.341, -0.217, 1.241, (0.217, -0.741, -0.131))

        def wrist(t):
            return sample(
                [
                    (0, relaxed),
                    (1.87, relaxed),
                    (2.553, arc),
                    (3.137, half),
                    (4.113, half),
                    (4.797, arc),
                    (5.617, relaxed),
                ],
                t,
            )

    gesture(
        label,
        base,
        s,
        [wrist(t) for t in times],
        "porter",
        parent,
        "litCoat",
        ribbed=True,
        palm=hand,
    )


def leave():
    stand(
        "Chen",
        BASE,
        0,
        END,
        role="porter",
        coat="litCoat",
        pose=puzzled,
        hood=True,
        portrait=eyes,
        animate=animate,
    )
