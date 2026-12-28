"""At the Lingxi threshold. One knee takes the weight after a short step.
The guides track the moving upper sleeves, then straighten the front lapel.
"""

from math import cos, sin, pi
from mathutils import Vector, Quaternion

from arm_ik import elbow
from garment import smooth
from native_performance import author

ORIGIN = Vector((-5.763, 4.086, 2.731))
FACING = pi - 0.811
DURATION = 6.75


def solve(rest, t):
    """Native space, Y up, front along -Z. Rotation about each posed joint
    is relative to its own bind orientation, not the parent's rotation."""

    def turn(x=0.0, y=0.0, z=0.0):
        return Quaternion((0, 1, 0), y) @ Quaternion((1, 0, 0), x) @ Quaternion((0, 0, 1), z)

    lunge = smooth(0.084, 0.78, t)
    down = smooth(0.291, 1.016, t)
    catch = smooth(0.71, 1.036, t) * (1 - smooth(1.057, 1.24, t))
    rise = smooth(1.783, 3.454, t)
    ease = smooth(3.176, 3.541, t) * (1 - smooth(3.541, 4.026, t))
    low = down * (1 - rise)
    drop = 0.478 * low + 0.013 * catch + 0.013 * ease
    push = smooth(0.06, 0.39, t) * (1 - smooth(0.41, 1.07, t))
    support = smooth(1.141, 1.782, t) * (1 - smooth(3.08, 3.981, t))
    reach = smooth(0.217, 0.837, t) * (1 - smooth(1.147, 2.271, t))
    look = smooth(1.58, 2.441, t) - 1.67 * smooth(3.176, 4.271, t) + 0.67 * smooth(5.45, 6.65, t)
    offset = Vector((-0.029 * low + 0.014 * ease, -drop - 0.034 * push, 0.398 * (1 - lunge)))
    poses = {"offset": offset}
    centre = rest["root"].translation + offset
    rotations = {}
    locations = {"root": centre}

    def add(name, parent, rotation):
        o = locations[parent] + rotations[parent] @ (rest[name].translation - rest[parent].translation)
        locations[name] = o
        rotations[name] = rotation
        poses[name] = rotation

    rotations["root"] = turn()
    # She bends over the braced knee, then looks back to the woman at the door.
    lean = 0.186 * low + 0.071 * catch + 0.141 * push + 0.14 * support - 0.041 * ease
    add("spine", "root", turn(-0.52 * lean, -0.061 * look, 0.018 * low))
    add("chest", "spine", turn(-lean, -0.14 * look, 0.086 * low + 0.011 * look))
    add("neck", "chest", turn(-0.891 * lean, -0.237 * look, 0.097 * low))
    add(
        "head",
        "neck",
        turn(
            -0.287 * low - 0.173 * push + 0.254 * support + 0.07 * ease, -0.648 * look, 0.124 * low - 0.049 * look
        ),
    )
    for index, name in enumerate(("hair_0", "hair_1", "hair_2")):
        lag = 0.113 * index
        sway = smooth(0.591 + lag, 1.14 + lag, t) * (1 - smooth(1.14 + lag, 1.87 + lag, t))
        flutter = smooth(2.317 + lag, 3.16 + lag, t) * (1 - smooth(3.16 + lag, 4.1 + lag, t))
        poses[name] = turn(
            -0.074 - 0.061 * low - 0.22 * sway + 0.057 * flutter, 0, -0.45 + 0.067 * index + 0.09 * look
        )
    for s, label in ((-1, "L"), (1, "R")):
        pivot = "shoulder_" + label
        add(pivot, "chest", turn(-lean, -0.14 * look, 0.086 * low))
        arm = "upperarm_" + label
        bend = "forearm_" + label
        palm = "hand_" + label
        add(
            arm,
            pivot,
            turn(0.223 * low + 0.37 * reach - 0.029 * s, 0.018 * s, s * (-0.263 + 0.407 * support + 0.19 * reach)),
        )
        add(bend, arm, turn(0.537 * low + 0.613 * reach + 0.302 * support, -0.079 * s, s * (0.033 - 0.461 * reach)))
        add(
            palm,
            bend,
            turn(
                0.371 * low + 0.767 * reach + 0.238 * support,
                -s * (0.263 * low + 0.157 * reach),
                -0.169 * s * support,
            ),
        )
        thigh, shin, foot = "thigh_" + label, "calf_" + label, "foot_" + label
        upper = rest[shin].translation - rest[thigh].translation
        lower = rest[foot].translation - rest[shin].translation
        leg = rest[thigh].translation + offset
        step = smooth(0.092, 0.529, t) if s < 0 else smooth(0.529, 0.938, t)
        ankle = rest[foot].translation.copy()
        roll = (0.31 if s < 0 else 0.137) * low
        # Roll about the foremost point of the embroidered sole.
        ankle.y = 0.008 + 0.087 * cos(roll) + 0.186 * sin(roll) + 0.073 * sin(pi * step)
        ankle.x += s * 0.051 * low
        ankle.z += 0.398 * (1 - step) + (0.237 if s < 0 else 0.073) * low
        knee = elbow(leg, ankle, Vector((s * 0.031, 0, -1)), upper.length, lower.length)
        poses[thigh] = upper.rotation_difference(knee - leg)
        poses[shin] = lower.rotation_difference(ankle - knee)
        poses[foot] = turn(-roll)
    return poses


def heroine():
    return author(ORIGIN, FACING, DURATION, solve, name="gate_recovery")
