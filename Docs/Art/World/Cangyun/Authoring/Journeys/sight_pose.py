"""Qingran's grip closes before she addresses Chen and loosens after his reply."""

from math import pi, sin

from arm_ik import elbow
from book import ASSETS
from closed_hand import Fist
from garment import smooth
from mathutils import Quaternion, Vector
from native_performance import author
from palm_fit import sample
from quiet_nods import turn
from sight_marks import END, QINGRAN


def tension(t):
    close = smooth(0.973, 2.713, t)
    thought = smooth(5.87, 7.417, t) - smooth(11.71, 13.137, t)
    soften = smooth(15.721, 18.947, t)
    return close * (1.0 - 0.141 * thought) * (1.0 - soften)


def warning_pose(rest, t):
    lift = smooth(0.713, 2.371, t) - smooth(15.537, 18.81, t)
    b = smooth(7.241, 8.673, t) - smooth(11.79, 13.413, t)
    return_ = smooth(13.817, 14.713, t) - smooth(14.731, 15.673, t)
    nod = smooth(3.731, 4.171, t) - smooth(4.191, 4.631, t)
    breath = 0.011 * sin(t * 2.1)
    torso = turn(breath - 0.043 * lift + 0.019 * b, 0.347 * b, 0.031 * lift)
    tilt = turn(
        -0.027 - 0.037 * lift - 0.081 * nod + 0.061 * b + 0.087 * return_ + breath,
        0.043 + 1.31 * b,
        -0.047 * lift + 0.047 * b,
    )
    poses = {
        "offset": Vector(),
        "spine": turn(0.71 * breath - 0.017 * lift, 0.203 * b),
        "chest": torso,
        "neck": turn(-0.019 * lift - 0.039 * nod + 0.041 * return_, 0.73 * b, 0.017 * nod),
        "head": tilt,
        "shoulder_L": torso,
        "upperarm_L": turn(0.057, 0.613 * b, 0.17),
        "forearm_L": turn(0.17 + 0.039 * lift, 0.49 * b, 0.133),
        "hand_L": turn(0.071, 0.411 * b, 0.033),
        "shoulder_R": turn(-0.041 * lift, 0.247 * lift + 0.191 * b, 0.047 * lift),
    }
    for i in range(3):
        lag = t - 0.173 * i
        away = smooth(7.291, 8.713, lag) - smooth(11.91, 13.513, lag)
        poses["hair_" + str(i)] = turn(
            -0.121 - 0.061 * sin(1.9 * lag), 0.347 * away, -0.491 + 0.071 * i + 0.061 * sin(2.31 * lag)
        )

    p = rest["root"].translation.copy()
    prior = "root"
    for name in ("spine", "chest", "shoulder_R", "upperarm_R"):
        p += poses.get(prior, turn()) @ (rest[name].translation - rest[prior].translation)
        prior = name
    upper = rest["forearm_R"].translation - rest["upperarm_R"].translation
    lower = rest["hand_R"].translation - rest["forearm_R"].translation
    home = rest["hand_R"].translation + (p - rest["upperarm_R"].translation)
    rest_hand = (home, turn())
    middle = (Vector((0.367, 1.061, -0.281)), turn(0.47, 0.223, 0.11))
    target = Vector((-0.491, 0.411, -0.711)).normalized()
    grip = Quaternion(target, -0.871) @ Vector((-0.013, -0.113, -0.041)).rotation_difference(target)
    raised = (Vector((0.219, 1.197 + breath, -0.337)), grip)
    hear = (Vector((0.197, 1.213 + breath, -0.317)), turn(0.037, 0.013, -0.041) @ grip)
    watch = (Vector((0.271, 1.177 + breath, -0.307)), turn(0.017, 0.191, 0.031) @ grip)
    wrist, palm = sample(
        [
            (0.0, rest_hand),
            (0.477, rest_hand),
            (1.193, middle),
            (2.413, raised),
            (4.171, hear),
            (6.59, raised),
            (8.761, watch),
            (11.713, watch),
            (13.731, hear),
            (15.437, raised),
            (17.417, middle),
            (19.017, rest_hand),
            (END, rest_hand),
        ],
        t,
    )
    pole = Vector((0.717, -0.679, 0.571)).lerp(Vector((1.031, -0.911, 0.173)), lift)
    bend = elbow(p, wrist, pole, upper.length, lower.length)
    line = wrist - bend
    poses["upperarm_R"] = upper.rotation_difference(bend - p)
    poses["forearm_R"] = Quaternion(line, -0.741 * lift) @ lower.rotation_difference(line)
    poses["hand_R"] = palm
    return poses


def remind():
    fist = Fist(ASSETS)
    return author(
        QINGRAN, pi, END, warning_pose, name="spirit_sight", articulate=lambda t: fist.offsets(tension(t))
    )
