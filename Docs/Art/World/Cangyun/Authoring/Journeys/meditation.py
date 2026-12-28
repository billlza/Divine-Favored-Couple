"""An uninterrupted seated breath, in Y-up bind space. The crossed calves,
folded hands and skirt are fitted to the same shipped armature.
"""

from math import pi, sin

from mathutils import Matrix, Quaternion, Vector

from arm_ik import elbow
from native_performance import author
from quiet_nods import turn

FIRST_LIGHT = 18.917
CUSHION = 0.081
ROOM = 106.117
ORIGIN = Vector((6.017, ROOM, FIRST_LIGHT + CUSHION))
FACING = -pi / 2
LIFT = 0.301
BREATH = 5


def open_palm(side):
    # Fingers rest across the lap. Keep the palms up as the forearms
    # roll independently, so the thumbs can overlap without a hard fist.
    axis = Vector((side, -0.03, 0.271 if side < 0 else 0.19)).normalized()
    down = Vector((0, -side, 0))
    normal = (down - axis * axis.dot(down)).normalized()
    palm = Matrix((normal, axis, normal.cross(axis))).transposed()
    return Quaternion(axis, side * 0.071) @ palm.to_quaternion()


def folded(rest, t):
    pulse = sin(2 * pi * (t % BREATH) / BREATH)

    def at(k):
        return rest[k].translation.copy()

    pose = {"offset": Vector((0, LIFT, 0)) - at("root"), "root": turn()}
    joint = {"root": at("root") + pose["offset"]}

    def place(n, parent, q):
        joint[n] = joint[parent] + pose[parent] @ (at(n) - at(parent))
        pose[n] = q

    place("spine", "root", turn(-0.029 - 0.011 * pulse))
    place("chest", "spine", turn(-0.047 - 0.017 * pulse))
    place("neck", "chest", turn(-0.037 - 0.011 * pulse))
    place("head", "neck", turn(-0.113 - 0.013 * pulse, 0.0, 0.013))
    # Keep the fall behind the waist. The short fringe follows the scalp.
    pose["hair_0"] = turn(-0.22, -0.037, -0.117)
    pose["hair_1"] = turn(-0.491, -0.079, -0.17)
    pose["hair_2"] = turn(-0.903, -0.171, -0.23)
    for s, suffix in [(-1, "_L"), (1, "_R")]:

        def chain(a, b, c, origin, goal, pole, suffix=suffix):
            upper = at(b + suffix) - at(a + suffix)
            lower = at(c + suffix) - at(b + suffix)
            bend = elbow(origin, goal, Vector(pole), upper.length, lower.length)
            pose[a + suffix] = upper.rotation_difference(bend - origin)
            pose[b + suffix] = lower.rotation_difference(goal - bend)
            return bend

        ankle = Vector((0.085, 0.131, -0.371) if s < 0 else (-0.053, 0.100, -0.221))
        hip = at("thigh" + suffix) + pose["offset"]
        chain("thigh", "calf", "foot", hip, ankle, (s, -0.147, -0.39))
        pose["foot" + suffix] = turn(0.113, 1.419 * s, 0)
        place("shoulder" + suffix, "chest", turn(-0.083, 0.071 * s, -0.117 * s))
        arm = at("upperarm" + suffix) - at("shoulder" + suffix)
        shoulder = joint["shoulder" + suffix] + pose["shoulder" + suffix] @ arm
        height = 0.503 + s * 0.0114 + 0.003 * pulse
        wrist = Vector((0.133 * s, height, -0.334 if s < 0 else -0.307))
        bend = chain("upperarm", "forearm", "hand", shoulder, wrist, (s, -0.31, 0.317))
        roll = Quaternion(wrist - bend, 0.221 if s < 0 else -0.147)
        pose["forearm" + suffix] = roll @ pose["forearm" + suffix]
        pose["hand" + suffix] = open_palm(s)
    return pose


def stillness(seconds):
    return author(ORIGIN, FACING, seconds, folded, name="crystal_crossing")
