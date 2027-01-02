"""Dialogue with an unseen interlocutor, followed by Zhao Ying's report.
A voice in a passage is not a reason to add a third body to the street.
"""

from math import pi, sin

from chen_portrait import MOUTH, portrait
from court_dress import lashes
from garment import smooth
from jiange_house import arm_path, eyes, hand_pose, lowered
from mathutils import Vector
from office_cast import stand
from preparation import kitchen_portrait
from speaking import act

END = 20.0
DECK = 6.217
CHEN = Vector((3.637, 12.73, DECK))
ZHAO = Vector((4.761, 15.413, DECK))


def say(*lines):
    """A phrase is a stop time followed by the sequence of vowel apertures.
    Place extremes on actual samples so a seek always finds the closed lip."""
    return tuple(((tick + k * 6) / 24, 0.201, v) for tick, opening in lines for k, v in enumerate(opening))


def beat(t, a, b, c, d):
    return smooth(a, b, t) * (1.0 - smooth(c, d, t))


def glance(t):
    turn = smooth(6.63, 8.51, t)
    surprise = beat(t, 11.713, 12.171, 12.537, 13.167)
    question = beat(t, 13.73, 14.411, 15.37, 16.3)
    consider = smooth(16.713, 19.113, t)
    breath = 0.013 * sin(2.013 * t)
    return (
        (
            0.091 - 0.097 * turn + 0.091 * question + 0.077 * consider + breath,
            0.021 * question,
            0.271 * (1 - turn) - 0.037 * question,
        ),
        (
            0.107 + 0.031 * sin(t * 2.37) - 0.171 * surprise + 0.077 * consider,
            -0.051 * turn + 0.113 * question,
            0.83 * (1 - smooth(6.23, 7.831, t)) + 0.097 * question - 0.47 * consider,
        ),
    )


def chen_hand(side, t):
    rest = lowered(side)
    if side < 0:
        hold = hand_pose(side, 0.261, -0.341, 1.123, (0.71, -0.913, -0.37))
        return arm_path(side, t, [(1.73, rest), (4.713, hold), (5.93, hold), (7.31, rest)])
    open_hand = hand_pose(side, 0.193, -0.431, 1.173, (-0.317, -0.731, 0.041), (0.271, -0.117, 1))
    query = hand_pose(side, 0.327, -0.377, 1.227, (-0.091, -0.717, 0.571), (-0.831, -0.071, 0.54))
    return arm_path(
        side,
        t,
        [
            (10.71, rest),
            (12.217, open_hand),
            (12.73, open_hand),
            (13.37, hold_low(side)),
            (14.137, query),
            (15.337, query),
            (16.817, rest),
        ],
    )


def hold_low(side):
    return hand_pose(side, 0.283, -0.333, 1.101, (-0.773, -0.731, -0.517))


def report(t):
    hold = beat(t, 7.71, 8.917, 10.91, 12.317)
    nod = beat(t, 12.813, 13.137, 13.231, 13.531)
    deny = beat(t, 15.213, 15.719, 17.137, 17.913)
    shrug = beat(t, 16.971, 17.717, 18.313, 19.293)
    return (
        (
            0.027 + 0.073 * hold + 0.113 * nod - 0.057 * deny + 0.053 * shrug + 0.013 * sin(t * 1.713),
            -0.031 * hold + 0.057 * shrug,
            -0.071 * hold + 0.027 * deny,
        ),
        (
            0.113 + 0.031 * hold + 0.173 * nod + 0.053 * deny + 0.067 * shrug,
            0.097 * hold - 0.117 * shrug,
            -0.63 * (1.0 - smooth(5.71, 7.131, t)) - 0.173 * hold + 0.139 * deny * sin((t - 15.37) * 7.33),
        ),
    )


def officer_hand(s, t):
    rest = lowered(s)
    span = hand_pose(s, 0.359, -0.341, 1.03, (-0.137 * s, -0.811, -0.137), (-0.531 * s, -0.071, 1))
    if s > 0:
        wave = hand_pose(s, 0.419, -0.381, 1.217, (0.413, -0.817, 0.437), (-0.37, -0.37, 0.79))
        return arm_path(
            s,
            t,
            [
                (6.17, rest),
                (8.83, wave),
                (10.47, wave),
                (11.83, hold_low(s)),
                (13.37, rest),
                (15.27, rest),
                (16.83, span),
                (17.93, span),
                (19.87, rest),
            ],
        )
    return arm_path(s, t, [(14.91, rest), (16.417, span), (17.713, span), (19.113, rest)])


def exchange():
    def face(name, base, neck):
        head = portrait(name, base, 1.568)
        words = say(
            (106, (0.17, 0.53, 0.31, 0.83, 0.17, 0.71, 0.39, 0.81, 0)),
            (283, (0.33, 0.719, 1, 0.27, 0.11)),
            (332, (0.71, 0.31, 0.81, 0.47, 0.93, 0.31, 0)),
        )
        brow = (
            (0, 0.071),
            (1.97, 0.13),
            (3.17, -0.17),
            (5.317, 0.117),
            (6.717, 0.21),
            (11.27, 0.091),
            (12.071, 1.0),
            (13.17, 0.53),
            (14.41, 0.837),
            (16.71, 0.117),
            (18.93, -0.137),
            (END, 0.013),
        )
        act(head, neck, END, name, words, brow, astonished=True, mouth=MOUTH)
        head.attach(neck, eyes((1.71, 3.83, 6.47, 7.93, 10.17, 12.73, 15.53, 17.91, 19.317), END))
        lashes(head)

    stand(
        "Chen",
        CHEN,
        pi - 0.397,
        END,
        role="porter",
        coat="litCoat",
        hood=True,
        pose=glance,
        hands=chen_hand,
        portrait=face,
    )
    words = say(
        (195, (0.19, 0.83, 0.53, 0.77, 0.21, 0.67, 0.91, 0.31, 0.81, 0.13, 0.93, 0.37, 0.21, 0)),
        (316, (0.981, 0.17)),
        (370, (0.17, 0.81, 0.71, 1.0, 0.37, 0.41, 0.811, 0.617, 0.37, 0.83, 0.31, 0.73, 0.137, 0)),
    )
    brow = (
        (0, 0.057),
        (5.37, 0.27),
        (7.17, 0.91),
        (9.17, 0.41),
        (10.713, 0.71),
        (12.93, 0.137),
        (14.31, 0.73),
        (15.71, 0.91),
        (16.13, 0.137),
        (18.17, -0.13),
        (END, 0.21),
    )
    stand(
        "Zhao Ying",
        ZHAO,
        -0.397,
        END,
        role="dyer",
        coat="nightWool",
        hood=True,
        pose=report,
        hands=officer_hand,
        portrait=kitchen_portrait(END, False, delivery=(words, brow)),
    )
