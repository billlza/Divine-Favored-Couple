"""Dan Yun receives the request, salutes, then recognizes the fire."""

from math import pi, sin

from garment import smooth
from jiange_house import arm_path, eyes, hand_pose, lowered
from medicine_chests import Z
from offering import finery, restored
from palm_fit import glove
from silver_drape import silver_portrait
from speaking import act
from standing_cast import standing
from tide_voices import beat, say

X, Y = 4.837, 6.113
PAUSE, END = 13.0, 30.0
DANYUN = (X + 0.023, Y + 0.853, Z - 0.00571)
CHEN = (X - 0.041, Y - 1.031, Z - 0.00571)


def observe(t):
    doubt = beat(t, 0.17, 1.39, 2.31, 4.23)
    bow = beat(t, 9.313, 10.17, 10.59, 11.47)
    follow = smooth(11.731, 14.31, t)
    shock = beat(t, 15.57, 16.17, 16.61, 19.31)
    glance = beat(t, 20.17, 20.93, 23.37, 24.57)
    recoil = 0.067 * shock
    breath = 0.009 * sin(t * 1.973)
    return (
        (0.031 + 0.103 * bow + 0.047 * follow - recoil + breath, 0.017 * doubt, -0.013 - 0.041 * follow),
        (0.037 - 0.069 * doubt + 0.167 * bow + 0.247 * follow - 0.17 * shock - 0.291 * glance + breath,
         0.079 * doubt - 0.037 * shock + 0.021 * glance, -0.041 + 0.043 * glance + 0.011 * sin(1.67 * t)),
    )


def salute(s, t):
    # Both hands finish turning before contact. The second hand approaches
    # along the palm normal, rests against the fist and lifts off the same way.
    if s < 0:
        press = hand_pose(s, 0.091, -0.329, 1.231, (0.97, -0.357, 0.163), (0, 1, -0.171))
    else:
        press = hand_pose(s, 0.104, -0.3603014, 1.251, (-0.97, -0.331, -0.17), (-0.09, 1, -0.17))
    p, q = press
    outside = p.copy()
    outside.y -= 0.053 if s > 0 else -0.011
    gather = hand_pose(s, 0.19, -0.373 - s * 0.041, 1.117, (-s * 0.917, -0.61, 0.413), (-0.41 * s, 1, 0))
    lift = hand_pose(s, 0.267, -0.317, 1.103, (-0.47 * s, -0.73, 0.517), (-s, 0, -0.193))
    return arm_path(s, t, (
        (7.93 + 0.13 * s, lowered(s)), (8.673, gather), (9.17, (outside, q)),
        (9.51, press), (10.817, press), (11.21, (outside, q)), (11.731, gather),
        (12.913, lowered(s)), (15.671, lowered(s)), (16.57, lift if s < 0 else lowered(s)),
        (19.317, lift if s < 0 else lowered(s)), (22.371, lowered(s)),
    ))


def question(name, role, base, neck, h):
    blinks = eyes((0.337, 2.91, 5.43, 7.31, 10.11, 12.71, 14.317, 17.93,
                   18.331, 20.71, 24.217, 26.317, 28.731), END)
    words = say((24, (0.217, 0.73, 0.17, 1.0, 0.617, 0.0)), (196, (0.117, 0.39, 0.0)),
                (385, (0.11, 0.481, 0.317)), (491, (0.27, 0.371, 0.0)))
    brows = ((0, 0.03), (1.13, 0.97), (2.71, 0.33), (6.71, 0.1), (8.3, -0.361),
             (10.41, -0.197), (12.13, 0), (15.51, 0), (15.97, 1.23), (17.317, 0.873),
             (21.21, 1.07), (24.91, 0.53), (27.17, 0.27), (END, 0.21))

    def surprise(head, bone):
        act(head, bone, END, name, words, brows, astonished=True)
    restored(name, role, base, neck, h, timing=blinks, expression=surprise)


def practice(t):
    check = beat(t, 2.51, 3.17, 3.71, 4.11)
    nod = beat(t, 4.17, 4.59, 4.69, 5.297)
    explain = beat(t, 5.017, 6.71, 7.33, 8.31)
    lower = smooth(10.93, 13.71, t)
    raise_fire = beat(t, 14.41, 15.37, 16.137, 18.73)
    return (
        (0.017 + 0.051 * explain + 0.077 * lower - 0.043 * raise_fire + 0.011 * sin(1.717 * t),
         -0.011 * explain, -0.063 * check + 0.051 * lower),
        (0.039 + 0.317 * check + 0.173 * nod + 0.297 * lower - 0.191 * raise_fire + 0.011 * sin(2.31 * t),
         0.137 * check, -0.031 - 0.31 * check + 0.037 * explain),
    )


def conduct(s, t):
    reach = hand_pose(s, 0.313, -0.399, 1.103, (-s * 0.27, -0.913, 0.41), (-s, 0.13, -0.017))
    indicate = hand_pose(s, 0.239, -0.371, 1.189, (-s * 0.317, -0.89, 0.21), (-s, 0.317, 0.871))
    under = hand_pose(s, 0.197, -0.461, 1.227, (-s * 0.571, -0.91, -0.273), (-s, 0, -0.41))
    flare = hand_pose(s, 0.273, -0.471, 1.391 + 0.039 * s, (-s * 0.39, -0.87, 0.471), (-s, 0, 0.51))
    hold = hand_pose(s, 0.261, -0.463, 1.273 + 0.031 * s, (-s * 0.41, -0.831, 0.191), (-s, 0.13, -0.371))
    return arm_path(s, t, (
        (4.31, lowered(s)), (5.53, indicate if s < 0 else lowered(s)),
        (7.137, indicate if s < 0 else lowered(s)), (8.831, lowered(s)),
        (10.617 + s * 0.217, lowered(s)), (12.27, reach), (13.97 + s * 0.193, under),
        (14.893 + s * 0.097, under), (15.617 + s * 0.113, flare), (17.41, hold),
        (23.17, flare), (26.73, hold), (END, reach),
    ))


def lesson():
    standing("Danyun", DANYUN, 0, END, observe, salute, "iceSilk", "teal", "dyer", question,
             belt="pearlGlaze", adornments=finery,
             hand_fit=lambda name, s, role: glove(name, s, role=role, gesture="grip" if s < 0 else "rest"))
    reply = silver_portrait(
        END, (0.71, 3.317, 4.71, 7.117, 9.217, 12.37, 14.117, 18.37, 21.713, 23.617, 26.33, 28.731),
        wind=True, words=say((113, (0.51, 0.83, 0.0)), (134, (1.0, 0.317, 0.53, 0.19, 0.67, 0.0)),
                             (177, (0.517, 0.37, 0.773, 0.0))),
        brows=((0, 0.03), (3.17, -0.19), (4.11, 0.113), (4.617, -0.311), (6.371, 0.317),
               (8.31, 0.043), (13.717, -0.11), (15.17, 0.217), (17.31, -0.113), (END, 0.071)),
    )
    standing("Chen", CHEN, pi, END, practice, conduct, "inkSatin", "silver", "porter", reply, belt="night")
