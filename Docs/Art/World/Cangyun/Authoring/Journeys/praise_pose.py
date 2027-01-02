"""After the fight Qingran shifts her weight, looks for a response and
asks a second time. Inverse knees keep both shoes on the paving stones.
"""

from math import pi, sin

from arm_ik import elbow
from chen_portrait import portrait
from court_dress import lashes
from garment import smooth
from jiange_house import eyes, lowered
from mathutils import Vector
from native_performance import author
from office_cast import stand
from quiet_nods import turn
from returning_pair import GROUND
from tide_voices import END, beat

LI = Vector((3.971, -41.313, GROUND))
MASTER = (4.147, -43.471, GROUND)


def sway(t):
    # Four unequal transfers. She waits longer on the second one,
    # catches his eye and comes forward a little on the question.
    return (beat(t, 2.97, 4.731, 5.113, 6.71) - 0.87 * beat(t, 5.417, 7.13, 8.31, 9.917)
            + 0.73 * beat(t, 8.713, 10.31, 10.91, 12.317)
            - 0.61 * beat(t, 11.713, 13.31, 14.731, 17.917))


def answer(rest, t):
    rocking = sway(t)
    shoulders = sway(t - 0.117)
    eyes_first = sway(t + 0.19)
    explain = beat(t, 4.71, 5.617, 8.117, 9.71)
    ask = beat(t, 10.713, 12.617, 15.31, 18.137)
    lift = beat(t, 14.13, 14.81, 15.373, 17.73)
    inhale = sin(t * 2.117) * 0.011
    offset = Vector((0.059 * rocking, -0.0113 * rocking**2 - 0.0067 * ask, -0.031 * ask))
    pitch = -0.071 * ask - 0.027 * explain + inhale
    roll = -0.119 * shoulders
    torso = turn(pitch, 0.037 - 0.079 * shoulders, roll)
    head = 0.041 + 0.069 * explain + 0.117 * ask - 0.051 * lift + inhale
    yaw = 0.083 + 0.113 * eyes_first
    poses = {
        "offset": offset,
        "spine": turn(0.53 * pitch, 0.017, roll * 0.57),
        "chest": torso,
        "neck": turn(0.53 * head, yaw * 0.51, 0.037 * eyes_first),
        "head": turn(head, yaw, 0.121 * eyes_first - 0.053 * ask),
    }
    for sign, label in ((-1, "L"), (1, "R")):
        thigh, calf, foot = "thigh_" + label, "calf_" + label, "foot_" + label
        hip = rest[thigh].translation + offset
        ankle = rest[foot].translation
        upper = rest[calf].translation - rest[thigh].translation
        lower = ankle - rest[calf].translation
        knee = elbow(hip, ankle, Vector((0, 0, -1)), upper.length, lower.length)
        poses[thigh] = upper.rotation_difference(knee - hip)
        poses[calf] = lower.rotation_difference(ankle - knee)
        poses[foot] = turn()
        lift_arm = explain if sign > 0 else 0.57 * ask
        follow = sway(t - 0.247)
        poses["shoulder_" + label] = torso
        poses["upperarm_" + label] = turn(
            0.079 + 0.131 * lift_arm, 0.057 * sign * lift_arm, -sign * (0.153 + 0.061 * lift_arm) + 0.049 * follow
        )
        poses["forearm_" + label] = turn(
            0.157 + 0.43 * lift_arm + inhale, 0.117 * sign * lift_arm, -sign * 0.151 + 0.067 * follow
        )
        poses["hand_" + label] = turn(
            0.119 + 0.357 * lift_arm, 0.157 * sign * lift_arm, -sign * 0.071 + 0.057 * follow
        )
    for i in range(3):
        delay = t - (0.1 + i * 0.117)
        drag = sway(delay) - sway(delay - 0.213)
        poses[f"hair_{i}"] = turn(
            -0.057 - 0.061 * ask + 0.013 * sin(delay * 2.117), 0.059 * drag,
            -0.417 + 0.053 * i + 0.137 * drag + 0.017 * sin(delay * 2.31),
        )
    return poses


def watch(t):
    glance = sway(t - 0.24)
    wait = smooth(9.71, 12.13, t)
    return ((0.027 + 0.011 * sin(2.13 * t), -0.011 * glance, 0.027 * glance),
            (0.039 + 0.013 * sin(2.117 * t) + 0.031 * wait, 0.021 * wait, 0.043 + 0.051 * glance))


def listener(name, base, neck):
    head = portrait(name, base, 1.568, parted=True)
    head.attach(neck, eyes((1.713, 4.13, 6.417, 8.713, 11.317, 13.713, 15.731, 18.117), END))
    lashes(head)


def asking():
    stand("Chen", MASTER, pi + 0.041, END, role="porter", coat="nightWool",
          pose=watch, portrait=listener, hood=True, trim="inkSatin", hands=lambda s, t: lowered(s))
    return author(LI, pi, END, answer, name="sword_praise")
