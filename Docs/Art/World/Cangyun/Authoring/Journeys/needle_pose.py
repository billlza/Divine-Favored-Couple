"""Hand sewing on the same rig as the standing heroine.

Work in the skeleton's Y-up metres. A needle slides between the two pads
of the right hand. The left pinch holds the turned edge of the silk.
"""

from math import cos, radians, sin

from arm_ik import elbow
from book import ASSETS
from garment import smooth
from hand_pivots import DIGITS, fitted
from mathutils import Matrix, Quaternion, Vector
from meditation import folded
from native_performance import METRES, author
from quiet_nods import turn

END = 20.0
FLOOR = 1.917
FACING = 0.0
ORIGIN = Vector((4.417, 13.417, FLOOR + 0.081))
# Opposition, abduction and flexion as exponential coordinates (degrees).
# Each row follows the three measured folds, from the palm to the nail.
FINGERS = (
    ((9, 11, 28.23), (6, 6, 4), (-2, 0, 9)),
    ((2.43, 1, -16), (0, 0, -24), (0, 1, -11)),
    ((-4.873, 0.424, -21.165), (0.359, -1.233, -38.608), (1, 0, -27.977)),
    ((-4.486, -3.86, -27.155), (-2.583, 1.883, -51.29), (0, 0, -25.309)),
    ((-0.846, 0, -28.624), (-0.41, 0, -39.893), (0, -1, -34)),
)
# Midpoint and normal from the fitted thumb/index pair. Grip radius is
# 0.481 mm here. No finger vertex is moved independently of its bone.
PIN = Vector((-0.047963676, -0.12796182, -0.057840317))
NORMAL = Vector((0.3395157, -0.91827613, -0.203711)).normalized()
FIXED = Vector((-0.077, 0.559, -0.447))
AXIS = Vector((0.53, 0.59, -0.61)).normalized()
ENTRY = Vector((0.004, 0.547, -0.437))
TAIL = 0.0221
HOME = ENTRY + AXIS * 0.0417
DRAW = Vector((0.113, 0.119, -0.013))
TURN = Vector((0.093, 0.043, 0.021))


def stage(p):
    """Convert from the neutral hand to the writing platform."""
    return ORIGIN + Vector((p.x, -p.z, p.y)) * METRES


def pulse(t, a, b, c, d):
    return smooth(a, b, t) * (1.0 - smooth(c, d, t))


def stitches(t):
    # One pull, a moment of hesitation, then take the remaining slack.
    pull = pulse(t, 2.13, 5.31, 6.47, 9.17)
    hold = pulse(t, 12.13, 14.71, 15.43, 18.91)
    loop = (
        pulse(t, 1.17, 2.93, 3.37, 5.31)
        + pulse(t, 6.71, 8.73, 11.93, 14.71)
        + pulse(t, 15.73, 18.91, 19.7, 21.13)
    )
    lift = pull + 0.81 * hold
    return lift, loop * (1.0 - lift)


def working(t):
    a, b = stitches(t)
    return HOME + DRAW * a + TURN * b


def mirror(p, side):
    return Vector((side * p.x, p.y, p.z))


def basis(d, point):
    span = point.cross(d).normalized()
    return Matrix((d, span, d.cross(span))).transposed()


def orientation(side):
    # Roll the fingers so the needle clears the middle knuckle.
    angle = radians(134.0 if side < 0 else 126.0)
    across = NORMAL.cross(Vector((0.0, 0.0, 1.0))).normalized()
    shaft = across * cos(angle) + NORMAL.cross(across) * sin(angle)
    grip = basis(mirror(shaft, side), mirror(PIN, side))
    reach = Vector((0.84, 0.041, -0.64)) if side < 0 else Vector((-0.81, 0.13, -0.69))
    preferred = Vector((-0.23, 0.93, -0.17)).normalized() if side < 0 else AXIS
    return (basis(preferred, reach) @ grip.transposed()).to_quaternion()


def flexion():
    creases = fitted(ASSETS)
    rotations = {}
    for digit, bends in zip(DIGITS, FINGERS, strict=True):
        for index, angles in enumerate(bends):
            name = f"{digit}_{index}"
            anchor = Vector(creases[name + "_R"])
            for s, suffix in ((-1, "_L"), (1, "_R")):
                centre = mirror(anchor, s)
                # Mirroring a rotation reverses the handedness of its axis.
                axis = mirror(Vector(angles), s) * s
                q = Quaternion(axis, radians(axis.length))
                rotations[name + suffix] = (q, centre - q @ centre)
    return rotations


def sew(rest, t):
    pose = folded(rest, t)
    pull, slack = stitches(t)
    pause = pulse(t, 8.31, 9.91, 11.31, 12.73)
    breath = 0.007 * sin(t * 1.571)
    lean = 0.087 + breath - 0.031 * pull + 0.019 * slack
    pose["spine"] = turn(-lean * 0.47)
    pose["chest"] = turn(-lean, -0.037 * pull, -0.017 * pull)
    pose["neck"] = turn(-0.221 + 0.071 * pause, -0.071 * pull, 0.021 * pause)
    pose["head"] = turn(
        -0.403 + 0.173 * pause + 0.057 * pull, -0.139 * pull + 0.117 * pause, 0.051 * pause - 0.037 * slack
    )
    for k in range(3):
        age = max(0.0, t - 0.079 * (k + 1))
        pose[f"hair_{k}"] = turn(
            -0.293 - 0.31 * k + 0.031 * sin(age * 1.43), -0.103 * stitches(age)[0], -0.073 - 0.031 * k
        )

    def joint(key):
        return rest[key].translation

    def child(key, parent, origin):
        return origin + pose[parent] @ (joint(key) - joint(parent))

    spine = child("spine", "root", joint("root") + pose["offset"])
    chest = child("chest", "spine", spine)
    for side, suffix in ((-1, "_L"), (1, "_R")):
        upper, fore, hand, base = (key + suffix for key in ("upperarm", "forearm", "hand", "shoulder"))
        pose[base] = turn(-0.11, 0.101 * side, -0.113 * side)
        shoulder = child(upper, base, child(base, "chest", chest))
        first = joint(fore) - joint(upper)
        second = joint(hand) - joint(fore)
        pose[hand] = orientation(side)
        grip = FIXED if side < 0 else working(t)
        wrist = grip - pose[hand] @ mirror(PIN, side)
        bend = elbow(shoulder, wrist, Vector((side, -0.67, 0.31)), first.length, second.length)
        pose[upper] = first.rotation_difference(bend - shoulder)
        pose[fore] = Quaternion(wrist - bend, -0.17 * side) @ second.rotation_difference(wrist - bend)
    return pose


def stitching():
    angles = flexion()
    return author(ORIGIN, FACING, END, sew, name="needle_light", articulate=lambda t: angles)
