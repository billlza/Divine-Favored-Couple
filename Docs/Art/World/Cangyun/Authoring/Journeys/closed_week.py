"""The room after a week. Chen narrows his eyes and flexes one hand."""

from math import sin

from chen_portrait import MOUTH, portrait
from court_dress import lashes
from garment import smooth
from geometry import light
from inspections import examine
from jiange_house import eyes, hand_pose, lowered
from movement import clip
from office_cast import stand
from palm_fit import blend
from replay_camera import dolly, moves
from speaking import act
from street_actor import gesture
from tide_voices import END, beat, say
from trial_punch import clenching_hand
from week_room import FLOOR, room

CHEN = (3.411, 8.713, FLOOR)
JACKET = "nightWool"


def survey(t):
    lower = beat(t, 2.41, 3.73, 5.73, 8.13)
    follow = beat(t, 7.17, 9.93, 12.17, 14.17)
    wait = beat(t, 13.13, 15.17, 16.71, 19.317)
    return (
        (0.021 + 0.047*lower + 0.079*follow + 0.013*sin(1.931*t), -0.03*follow, -0.071*lower),
        (0.011 - 0.077*lower + 0.417*follow - 0.117*wait + 0.017*sin(2.137*t),
         0.043*lower, -0.217*lower + 0.391*follow - 0.037*wait),
    )


def face(name, base, neck):
    head = portrait(name, base, 1.568, parted=True)
    words = say((24, (0.13, 0.67, 0.317, 0.931, 0.11, 0.43, 0.17, 0.0)),
                (334, (0.317, 0.61, 0.0, 1.0, 0.391, 0.117)), (388, (0.71, 0.33, 0.0)))
    brow = ((0, 0.13), (1.113, 0.73), (2.31, 0.13), (3.713, -0.41), (6.313, -0.31),
            (9.371, 0.17), (11.27, -0.37), (14.33, 0.31), (16.31, 0.87), (END, 0.11))
    act(head, neck, END, name, words, brow, astonished=True, mouth=MOUTH)
    timing = eyes((0.73, 2.413, 7.713, 10.17, 12.317, 15.171, 17.433, 19.13), END)
    timing.extend(((2.913, 0.0), (3.617, 0.327), (5.913, 0.277), (6.71, 0.0)))
    head.attach(neck, sorted(timing))
    lashes(head)


def raise_hand(s, t):
    rest = hand_pose(s, 0.277, -0.131, 0.851, (-0.17*s, -0.39, -1))
    half = hand_pose(s, 0.27, -0.377, 1.131, (-0.311, -0.917, 0.187), (-0.3, 0.51, 0.731))
    ready = hand_pose(s, 0.147, -0.359, 1.29, (-0.497, -0.553, 0.671), (-0.427, 0.79, 0.217))
    up = beat(t, 7.17, 8.917, 14.31, 17.713)
    curl = beat(t, 8.53, 10.73, 13.113, 15.171)
    return blend(rest, blend(half, ready, curl), up)


def flex(t):
    fingers = smooth(9.5, 10.25, t) - smooth(13.5, 14.25, t)
    fist = smooth(10.25, 11.25, t) - smooth(12.75, 13.5, t)
    return fingers - fist, fist


def arms(label, base, waist, times, s):
    if s > 0:
        clenching_hand(label, base, waist, times, s, JACKET, raise_hand, flex)
    else:
        gesture(label, base, s, [lowered(s)] * len(times), "porter", waist, JACKET, ribbed=True)


def studies():
    room_view = ((0.717, 6.413, 2.391), (3.317, 8.717, 1.817), 37.73)
    gaze = ((2.53, 8.213, 2.313), (3.331, 8.657, 2.113), 17.317)
    turn = ((2.313, 8.617, 2.191), (3.291, 8.713, 2.063), 23.71)
    finger = ((2.417, 7.817, 2.131), (3.117, 8.391, 1.813), 31.731)
    fist = ((2.617, 7.971, 2.013), (3.117, 8.373, 1.857), 21.713)
    respond = ((2.137, 8.417, 2.031), (3.327, 8.657, 2.087), 23.73)
    for note, lens in (
        ("week", room_view), ("narrow", gaze), ("barrier", turn), ("close", finger),
        ("grip", fist), ("decision", respond),
    ):
        examine(note, *lens)
    dolly("week", moves(
        (0, (-0.147, 4.971, 2.217), (3.417, 8.731, 1.61), 47.37),
        (1.47, *room_view),
        (2.713, (1.917, 8.171, 2.113), (3.37, 8.717, 2.071), 27.731),
        (3.913, *gaze),
        (5.17, (2.531, 8.571, 2.21), (3.313, 8.627, 2.131), 14.713),
        (6.913, *turn),
        (8.117, (1.73, 7.717, 2.313), (3.273, 8.611, 1.873), 33.17),
        (9.513, *finger),
        (11.25, *fist),
        (12.617, (2.391, 8.031, 1.89), (3.137, 8.417, 1.831), 20.71),
        (14.317, *respond),
        (15.713, (2.571, 8.073, 2.191), (3.291, 8.671, 2.071), 21.37),
        (17.731, (1.713, 8.337, 2.431), (3.113, 9.337, 1.591), 39.317),
        (18.917, (2.371, 9.373, 1.971), (3.313, 10.317, 1.373), 26.731),
        (END, (1.071, 9.317, 2.713), (2.971, 9.013, 1.591), 46.13),
        turn=True,
    ))


def closed_week(p, rng):
    clip(END, CHEN, 5.17, still=0)
    room(p, closed=False)
    light("Zero | return from the blinds", (1.517, 7.341, 2.913), 2.713,
          color=(1.093, 0.91, 0.731), landmark=True)
    stand("Chen", CHEN, -1.137, END, role="porter", coat=JACKET,
          pose=survey, portrait=face, animate=arms, hood=True)
    studies()
