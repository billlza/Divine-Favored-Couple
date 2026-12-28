"""A hand at the temple, widening distance from the cheek as she looks up."""

from math import pi, sin

from arm_ik import elbow
from garment import smooth
from mathutils import Quaternion, Vector
from moon_marks import END, QINGRAN
from native_performance import author
from palm_fit import sample
from quiet_nods import turn


def breeze(t):
    return 1.0 - smooth(8.317, 10.531, t)


def gesture(start, t, aim_head):
    relax = (start, turn())
    # The fingernails point above the cheek. Draw the wrist forward
    # before lifting, then take it away from the cheek before lowering.
    aim = Vector((-1.96, 1.0, 1.5674)).normalized()
    hand = aim_head @ Quaternion(aim, -2.765) @ Vector((-0.0241, -0.1502, -0.0596)).rotation_difference(aim)
    ready = turn(0.84, -0.21, 0.13).slerp(hand, 0.43)
    return sample(
        [
            (0.0, relax),
            (0.437, (Vector((0.354, 1.123, -0.247)), turn(0.697, 0.337, 0.071))),
            (0.817, (Vector((0.301, 1.267, -0.329)), ready)),
            (1.237, (Vector((0.241, 1.419, -0.245)), ready.slerp(hand, 0.831))),
            (1.567, (Vector((0.195, 1.451, -0.201)), hand)),
            (4.367, (Vector((0.195, 1.451, -0.201)), hand)),
            (4.697, (Vector((0.241, 1.419, -0.245)), hand)),
            (5.117, (Vector((0.301, 1.267, -0.329)), ready)),
            (5.497, (Vector((0.354, 1.123, -0.247)), turn(0.697, 0.337, 0.071))),
            (5.934, relax),
        ],
        t,
    )


def pose(rest, t):
    cast = smooth(8.173, 10.63, t)
    listen = smooth(2.311, 3.17, t) * (1.0 - smooth(5.331, 6.841, t))
    beat = 0.011 * sin(2.14 * t)
    rest_yaw = 0.613 * cast
    spine = turn(beat - 0.031 * listen, 0.237 * cast)
    torso = turn(beat - 0.071 * listen, rest_yaw, 0.041 * cast)
    up = smooth(8.313, 9.877, t)
    glance = -0.083 + 0.315 * smooth(5.317, 6.471, t)
    head = turn(
        0.014 + 0.339 * up - 0.063 * listen + 0.009 * sin(2.077 * t),
        glance + (1.568 - glance) * up,
        -0.071 * listen + 0.031 * up,
    )
    neck = turn(0.191 * up - 0.063 * listen, 0.971 * up, -0.043 * listen)
    poses = {
        "offset": Vector(),
        "spine": spine,
        "chest": torso,
        "neck": neck,
        "head": head,
        "shoulder_L": torso,
        "upperarm_L": turn(0.031, 0.651 * cast, 0.189),
        "forearm_L": turn(0.219 * listen + 0.169, 0.627 * cast, 0.194),
        "hand_L": turn(0.143, 0.63 * cast, 0.031),
        "shoulder_R": torso,
    }
    for i in range(3):
        lag = t - 0.091 * i
        air = breeze(lag)
        sweep = smooth(8.491, 10.817, lag)
        poses["hair_" + str(i)] = turn(
            -0.128 - 0.049 * air * sin(3.14 * lag),
            0.593 * sweep,
            -0.53 + 0.087 * i + 0.087 * sin(2.71 * lag) * air,
        )

    def joint(child, name):
        parent = "root"
        position = rest[parent].translation.copy()
        for bone in ("spine", "chest", child, name):
            d = rest[bone].translation - rest[parent].translation
            position += poses[parent] @ d if parent in poses else d
            parent = bone
        return position

    p = joint("shoulder_R", "upperarm_R")
    # The hand returns to its parent before both shoulders turn towards
    # the figure above the valley. Carry the pole with the chest as well.
    wrist, palm = gesture(rest["hand_R"].translation, t, head)
    carry = turn(0, rest_yaw)
    wrist = p + carry @ (wrist - rest["upperarm_R"].translation)
    relative = joint("neck", "head")
    # Keep a small space for the lashes as the head moves.
    touch = smooth(0.89, 1.547, t) * (1.0 - smooth(4.387, 5.044, t))
    target = Vector((0.051, 1.538 + 0.003 * sin(t * 3.11), -0.117))
    point = relative + head @ (target - rest["head"].translation)
    offset = palm @ (rest["hand_R"].translation - Vector((0.4129, 0.8698, -0.2296)))
    wrist = wrist.lerp(point + offset, touch)
    upper = rest["forearm_R"].translation - rest["upperarm_R"].translation
    lower = rest["hand_R"].translation - rest["forearm_R"].translation
    reach = smooth(0.04, 1.31, t) * (1.0 - smooth(4.624, 5.894, t))
    pole = carry @ Vector((0.717, -0.679, 0.571)).lerp(Vector((2.6726, -1.0, 0.7339)), reach)
    bend = elbow(p, wrist, pole, upper.length, lower.length)
    poses["upperarm_R"] = Quaternion(bend - p, 0.0922 * reach) @ upper.rotation_difference(bend - p)
    poses["hand_R"] = carry @ palm
    roll = -0.9349 * reach
    axis = wrist - bend
    poses["forearm_R"] = Quaternion(axis, roll) @ lower.rotation_difference(axis)
    return poses


def watch():
    return author(QINGRAN, pi, END, pose, name="silent_peak")
