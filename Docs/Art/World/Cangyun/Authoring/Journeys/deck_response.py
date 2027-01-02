"""Qingran keeps both feet on the deck. The gaze finds Wang before
she declines his suggestion. The lower hair follows the turn in waves.
"""

from math import sin

from deck_party import END, LI
from mathutils import Vector
from native_performance import author
from quiet_nods import turn
from tide_voices import beat

FACING = 0.241


def shake(t):
    hold = beat(t, 25.831, 26.271, 27.617, 28.217)
    return 0.173 * hold * sin((t - 25.831) * 6.317)


def bearing(t):
    question = beat(t, 22.17, 23.71, 28.71, 30.31)
    cloud = beat(t, 3.717, 5.37, 10.17, 13.73)
    leave = beat(t, 30.831, 31.713, 32.217, 33.73)
    return 0.097 + 0.147 * cloud - 0.31 * question + 0.413 * leave + shake(t)


def hold(rest, t):
    look = beat(t, 4.13, 5.417, 6.73, 8.417)
    gentle = beat(t, 25.417, 26.317, 27.831, 29.71)
    departure = beat(t, 31.131, 31.817, 32.131, 32.771)
    return_to_deck = beat(t, 32.31, 33.073, 33.417, 34.713)
    breath = 0.011 * sin(t * 1.91)
    pitch = -0.047 + 0.181 * look - 0.079 * gentle + 0.317 * departure - 0.217 * return_to_deck + breath
    yaw = bearing(t)
    lean = -0.031 - 0.053 * gentle + breath
    torso = turn(lean, 0.261 * bearing(t - 0.313), 0.031 * gentle)
    pose = {
        "offset": Vector(),
        "spine": turn(lean * 0.47, 0.11 * yaw),
        "chest": torso,
        "neck": turn(pitch * 0.49, 0.53 * yaw, 0.027 * gentle),
        "head": turn(pitch, yaw, 0.059 * gentle + 0.031 * departure),
    }
    for sign, side in ((1, "L"), (-1, "R")):
        slow = beat(t, 25.117, 26.351, 27.11, 29.873) if sign > 0 else 0
        pose["shoulder_" + side] = torso
        pose["upperarm_" + side] = turn(0.073 + 0.217 * slow, -0.037 * sign, sign * (0.151 + 0.093 * slow))
        pose["forearm_" + side] = turn(0.179 + 0.871 * slow, -0.21 * slow * sign, sign * 0.171)
        pose["hand_" + side] = turn(0.153 + 1.171 * slow, -0.21 * slow * sign, sign * 0.111)
    for j in range(3):
        age = t - 0.117 * (j + 1)
        delay = bearing(age) - bearing(age - 0.193)
        breeze = 0.053 * sin(1.913 * age) + 0.031 * sin(3.71 * age)
        pose[f"hair_{j}"] = turn(-0.109 - 0.043 * gentle, -0.119 * delay,
                                 -0.397 + 0.077 * j + 0.149 * delay + breeze)
    return pose


def refusal():
    return author(LI, FACING, END, hold, name="grey_omen")
