"""A pursuit with an interrupted second stroke. The elder yields
ground from each advance before both fighters look towards the lake.
"""

from itertools import pairwise
from math import atan2, cos, sin

from arm_ik import GRIP_WRIST, elbow, free_hand, grip
from company import attendant
from garment import smooth
from jiange_house import hand_pose
from lake_cliffs import UP
from lake_companions import END, TIMES, ZERO
from lake_wake import pleats, trails
from mathutils import Matrix, Quaternion, Vector
from movement import bind, joint
from palm_fit import glove, sample
from shaft_hand import shaft_hand
from siege import hand_sword

MID = Vector((31, 13.41, 11.963))
AXIS = Vector((0.741, 0.672, 0)).normalized()
RIGHT = Vector((1, 0, 0))
HALT = 17 + 2 / 24


def approach(s, t):
    advance = smooth(14.397, 15.796, t)
    check = smooth(15.776, 16.047, t)
    press = smooth(16.072, 16.761, t)
    halt = smooth(16.691, HALT, t)
    step = 0.361 * check - 0.483 * press + 0.436 * halt
    yield_ground = 1.481 * smooth(15.578, 16.161, t) + 0.691 * smooth(16.633, HALT, t)
    distance = 3.976 - 2.929 * advance + step
    offset = AXIS * (s * distance - yield_ground)
    altitude = 0.771 + s * (0.573 + 0.191 * advance) + 0.693 * check - 0.628 * press
    drift = AXIS.cross(UP) * (0.813 - 1.341 * advance + 0.641 * check - 0.321 * s * (advance - check))
    pitch = 0.136 + s * (0.237 + 0.376 * advance - 0.246 * check + 0.18 * press - 0.219 * halt)
    roll = 0.083 * s + 0.199 * advance - 0.353 * check + 0.214 * press
    yaw = atan2(-s * AXIS.x, s * AXIS.y) + 0.171 * s * (advance - check) + 0.413 * s * halt
    return offset + drift + altitude * UP, (pitch, roll, yaw)


def weapon(t):
    """Aim the blade in the plane of the wrist, then roll across the
    stroke. A thrust also extends the elbow. The pommel must remain
    clear of the cuff even halfway between authored poses.
    """

    def mark(x, y, z, roll, extension):
        # Stash the wrist and angles. Solve *after* easing so that the
        # intermediate rotation respects the same two rigid arm lengths.
        return Vector((x, y, z)), Vector((roll, extension))

    keys = [
        (0, mark(-0.361, -0.257, 1.241, -0.481, 0.131)),
        (15.12, mark(-0.491, -0.237, 1.469, -0.681, 0.17)),
        (15.51, mark(-0.407, -0.427, 1.585, -0.537, 0.374)),
        (15.792, mark(-0.451, -0.493, 1.176, 1.067, 0.551)),
        (16.109, mark(-0.437, -0.336, 1.041, 1.571, 0.443)),
        (16.431, mark(-0.587, -0.223, 1.139, 0.481, 0.23)),
        (16.693, mark(-0.473, -0.479, 1.291, 1.193, 0.61)),
        (HALT, mark(-0.439, -0.409, 1.293, 0.527, 0.42)),
    ]
    wrist, angles = keys[-1][1]
    for (a, begin), (b, end) in pairwise(keys):
        if t <= b:
            u = smooth(a, b, t)
            wrist, angles = (x.lerp(y, u) for x, y in zip(begin, end, strict=True))
            break
    pole = Vector((-0.717, 0.17, -1.24))
    bend = elbow(Vector((-0.179, 0, 1.325)), wrist, pole)
    forward = (wrist - bend).normalized()
    vertical = forward.cross(RIGHT).normalized()
    roll, thrust = angles
    tip = Quaternion(forward, -roll) @ vertical
    z = (cos(thrust) * tip + sin(thrust) * forward).normalized()
    x = (z.dot(forward) * z - forward).normalized()
    rotation = Matrix((x, z.cross(x), z)).transposed().to_quaternion()
    rotation @= Quaternion(UP, -atan2(GRIP_WRIST.y, GRIP_WRIST.x))
    return wrist - rotation @ GRIP_WRIST, rotation


def hand_path(s, side, t):
    def mark(x, y, z, point):
        return hand_pose(side, x, y, z, point)

    if s > 0:
        # An extended counterweight on the left, then draw the elbow in.
        hold = mark(0.473, 0.127, 1.082, (0.467, 0.197, -1))
        return sample(
            [
                (0, hold),
                (15.46, mark(0.414, -0.317, 1.337, (0.381, -1, 0.31))),
                (15.894, mark(0.627, 0.182, 1.214, (1, 0.341, -0.41))),
                (16.274, mark(0.447, 0.029, 1.174, (0.718, -0.613, -0.79))),
                (16.72, mark(0.564, -0.173, 1.347, (1, -0.534, -0.49))),
                (HALT, hold),
                (END, hold),
            ],
            t,
        )
    high = mark(0.233, -0.399, 1.583, (0.427 * side, -0.174, 1))
    brace = mark(0.117, -0.471, 1.379, (-0.327 * side, -0.331, 1))
    apart = mark(0.451, -0.197, 1.323, (0.471 * side, -0.631, 0.71))
    return sample(
        [
            (0, apart),
            (15.37, high),
            (15.737, brace),
            (16.094, high if side > 0 else apart),
            (16.663, brace),
            (HALT, apart),
            (END, apart),
        ],
        t,
    )


def airborne(rng):
    for s in (-1, 1):
        name = "Xu An" if s > 0 else "Elder"
        coat, edge = ("moonFlax", "deepBand") if s > 0 else ("ink", "bronze")
        root = joint(
            name + " | flight", MID, [(t, *approach(s, t)) for t in TIMES], appearance=(12.61, 13.31, END, END)
        )
        neck = joint(
            name + " | turn",
            MID + 1.437 * UP,
            [
                (
                    t,
                    ZERO,
                    (
                        -0.173 + 0.489 * smooth(16.74, 17.951, t),
                        0.056 * s * sin(2.7 * min(t, HALT)),
                        0.937 * s * smooth(16.811, 17.951, t),
                    ),
                )
                for t in TIMES
            ],
            parent=root,
        )
        pieces = attendant(
            name,
            MID,
            0,
            rng,
            height=1.69,
            role="porter",
            ranked=True,
            neck=neck,
            together=False,
            coat=coat,
            trim=edge,
            separate_arms=True,
            tint="linen" if s < 0 else "hair",
            **trails(name, MID, root, s),
        )
        pleats(pieces, name, s)
        for body in pieces:
            if body.parent is None:
                bind(body, root)
        for side in (-1, 1):
            label = f"{name} | arm {side}"
            if s > 0 and side < 0:
                blade = hand_sword(name, ZERO, profile=(0.991, 0.971, 1.073))
                grip(
                    label,
                    MID,
                    -1,
                    [weapon(t) for t in TIMES],
                    blade,
                    parent=root,
                    coat=coat,
                    edge=edge,
                    tied=True,
                    palm=shaft_hand(label + " | fingers", -1, GRIP_WRIST),
                )
            else:
                free_hand(
                    label,
                    MID,
                    side,
                    [hand_path(s, side, t) for t in TIMES],
                    coat,
                    edge,
                    root,
                    role="porter",
                    palm=glove(label, side, role="porter", gesture="clap"),
                    tied=True,
                    setback=0.072,
                    layered=True,
                )
