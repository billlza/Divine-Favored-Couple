"""Qingran lowers her head, nods twice and cuts off Mei's next word.

Directions are in the shipped rig's Y-up space. The hand follows a
world target during the hold. A moving torso cannot pull it off the lip.
"""

from math import sin

from arm_ik import elbow
from garment import smooth
from mathutils import Matrix, Quaternion, Vector
from native_performance import METRES, author
from palm_fit import sample

ZERO = Vector((0.0, 0.0, 0.0))


def turn(x=0.0, y=0.0, z=0.0):
    return Quaternion((0, 1, 0), y) @ Quaternion((1, 0, 0), x) @ Quaternion((0, 0, 1), z)


def cover():
    # Basis of the fitted, relaxed hand. The distal axis is local -Y.
    # Turn the fingers across the mouth, thumb tucked beneath the chin.
    y = Vector((1.0, -0.6205, 0.5591)).normalized()
    z = Vector((0.1786, 0.4043, 1.0)).cross(y).normalized()
    return Matrix((y.cross(z), y, z)).transposed().to_quaternion()


def intercept(t, home):
    # Both women withdraw as Mei finishes the syllable. The wrist
    # follows the lips until the hold, then rolls away before it drops.
    grab = cover()
    begin = (home, turn())
    first = Vector((0.2363, 1.4513, -0.4347)) / METRES
    hold = Vector((0.2398, 1.4554, -0.4636)) / METRES
    high = Vector((0.266, 1.279, -0.301))
    lift = turn(0.361, 0.247, 0.19).slerp(grab, 0.391)
    return sample(
        [
            (0, begin),
            (4.141, begin),
            (4.716, (Vector((0.386, 1.077, -0.222)), turn(0.167, 0.237, 0.103))),
            (4.974, (high, lift)),
            (5.221, (Vector((0.241, 1.408, -0.377)), grab)),
            (5.31, (first, grab)),
            (5.62, (hold, grab)),
            (7.251, (hold, grab)),
            (7.843, (Vector((0.274, 1.387, -0.344)), lift.slerp(grab, 0.71))),
            (8.471, (Vector((0.317, 1.129, -0.321)), lift)),
            (9.723, begin),
        ],
        t,
    )


def solve(rest, t):
    def pulse(start, low, end):
        return smooth(start, low, t) * (1.0 - smooth(low, end, t))

    dip = smooth(1.023, 1.94, t) * (1.0 - smooth(3.286, 4.263, t))
    first = pulse(1.911, 2.228, 2.534)
    second = pulse(2.534, 2.834, 3.221)
    lift = pulse(3.617, 4.255, 5.14)
    hurry = smooth(4.091, 5.37, t) * (1.0 - smooth(7.47, 9.539, t))
    reach = smooth(4.56, 5.277, t) * (1.0 - smooth(7.217, 8.79, t))
    lean = 0.028 * dip + 0.014 * (first + second) + 0.119 * hurry + 0.015 * sin(2.43 * t)
    head = -0.268 * dip - 0.117 * first - 0.093 * second + 0.049 * lift - 0.013 * hurry
    poses = {"offset": ZERO.copy()}
    locations = {"root": rest["root"].translation}
    rotation = {"root": turn()}

    def add(name, parent, q):
        offset = rest[name].translation - rest[parent].translation
        locations[name] = locations[parent] + rotation[parent] @ offset
        rotation[name] = q
        poses[name] = q

    add("spine", "root", turn(-lean * 0.51, 0.051 * reach, 0.019 * hurry))
    add("chest", "spine", turn(-lean, 0.127 * reach, 0.041 * hurry))
    add("neck", "chest", turn(0.43 * head - 0.58 * lean, -0.089, 0.039 * dip))
    add("head", "neck", turn(head, -0.147 + 0.049 * dip, 0.061 * dip - 0.049 * hurry))
    for j, key in enumerate(("hair_0", "hair_1", "hair_2")):
        lag = 0.113 * j
        drift = pulse(1.37 + lag, 2.13 + lag, 3.714 + lag)
        rise = pulse(4.09 + lag, 5.493 + lag, 7.314 + lag)
        echo = pulse(7.318 + lag, 8.926 + lag, 9.714 + lag)
        poses[key] = turn(
            -0.061 - 0.103 * drift - 0.119 * rise + 0.023 * echo,
            0,
            -0.439 + 0.061 * j - 0.091 * rise + 0.043 * echo,
        )

    # Her near arm counterbalances the quick reach without moving her feet.
    add("shoulder_L", "chest", turn(-lean, -0.041 * reach, 0.013 * reach))
    add("upperarm_L", "shoulder_L", turn(0.091 * dip + 0.039 * hurry, -0.181 * reach, 0.123 - 0.106 * hurry))
    add("forearm_L", "upperarm_L", turn(0.127 * dip + 0.224 * hurry, -0.186 * reach, 0.141))
    add("hand_L", "forearm_L", turn(0.077 + 0.163 * hurry, 0.043, -0.016))

    add("shoulder_R", "chest", turn(-lean, 0.271 * reach, 0.119 * reach))
    shoulder = locations["shoulder_R"] + rotation["shoulder_R"] @ (
        rest["upperarm_R"].translation - rest["shoulder_R"].translation
    )
    upper = rest["forearm_R"].translation - rest["upperarm_R"].translation
    lower = rest["hand_R"].translation - rest["forearm_R"].translation
    wrist, palm = intercept(t, rest["hand_R"].translation)
    # Let the arm breathe with the ribcage until the lift.
    home = 1.0 - smooth(4.14, 4.731, t) + smooth(8.629, 9.723, t)
    wrist += home * (shoulder - rest["upperarm_R"].translation)
    pole = Vector((0.717, -0.679, 0.571))
    bend = elbow(shoulder, wrist, pole, upper.length, lower.length)
    poses["upperarm_R"] = upper.rotation_difference(bend - shoulder)
    # Turn the sleeve outboard as the hand rises. Pronation rotates
    # about the elbow-to-wrist line, leaving the planted fingers still.
    roll = -0.947 * smooth(4.257, 5.181, t) * (1.0 - smooth(7.864, 8.977, t))
    poses["forearm_R"] = Quaternion(wrist - bend, roll) @ lower.rotation_difference(wrist - bend)
    poses["hand_R"] = palm
    return poses


def interrupt(origin, end):
    return author(origin, 0.0, end, solve, name="quiet_reply")
