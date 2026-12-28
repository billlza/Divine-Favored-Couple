"""Question, confirmation, then the listener's silent reaction."""

from math import sin
from random import Random

from arm_ik import UP
from company import gaze_at
from court_dress import lashes
from daliang import portrait
from garment import smooth
from jiange_house import arm_path, eyes, hand_pose, lowered
from mathutils import Euler, Quaternion, Vector
from movement import FPS, bind, joint
from speaking import act
from standing_cast import standing
from street_actor import gesture, head_and_torso, trousers
from street_portrait import contemporary

Z = 10.137
PAUSE = 7.5
END = 15.0
MOMENTS = tuple(i / FPS for i in range(361))
MASTER = Vector((3.461, 2.671, Z))
GUEST = Vector((3.774, -0.231, Z))


def ask(t):
    watch = smooth(0.421, 1.613, t)
    question = smooth(2.67, 3.717, t) - smooth(4.67, 5.971, t)
    tilted = smooth(7.581, 8.914, t) - smooth(10.973, 12.57, t)
    away = smooth(11.517, 14.093, t)
    return (
        (
            0.017 * sin(2.14 * t) + 0.049 * question - 0.014 * tilted,
            0.037 * tilted,
            0.039 - 0.171 * watch + 0.531 * away,
        ),
        (
            0.141 * (1.0 - watch) - 0.067 * question + 0.017 * sin(2.31 * t) + 0.091 * tilted + 0.311 * away,
            -0.113 * question - 0.037 * tilted,
            0.63 * (1.0 - watch) + 0.161 * watch + 0.493 * away,
        ),
    )


def wait_for_reply(s, t):
    if s < 0:
        return lowered(s)
    half = hand_pose(s, 0.317, -0.271, 1.167, (0.371, -0.487, 0.187))
    pause = hand_pose(s, 0.339, -0.371, 1.341, (0.041, -0.17, 0.917), (-0.21, -0.911, 0.071))
    near = hand_pose(s, 0.343, -0.241, 0.931, (0.917, -0.17, -0.73))
    towards = hand_pose(s, 0.381, -0.317, 1.09, (0.94, -0.17, -0.431))
    return arm_path(
        s,
        t,
        [
            (2.531, lowered(s)),
            (3.119, half),
            (3.541, pause),
            (4.431, pause),
            (5.73, lowered(s)),
            (11.113, lowered(s)),
            (12.17, near),
            (13.391, towards),
            (14.683, near),
            (END, near),
        ],
    )


def receive():
    phrases = (
        (3.291, 0.177, 0.41),
        (3.571, 0.197, 0.83),
        (3.871, 0.19, 0.513),
        (4.125, 0.19, 1.0),
        (4.367, 0.17, 0.326),
        (9.917, 0.751, 0.0),
        (10.53, 0.52, 0.093),
        (10.933, 0.249, 0.71),
        (11.29, 0.183, 0.371),
        (11.491, 0.18, 0.657),
        (11.737, 0.16, 0.243),
        (11.917, 0.19, 0.438),
    )
    closures = (
        (0.0, 0.0),
        (0.941, 0.0),
        (1.041, 1.0),
        (1.213, 0.0),
        (3.411, 0.0),
        (4.063, 0.13),
        (5.221, 0.0),
        (6.17, 0.0),
        (6.291, 1.0),
        (6.47, 0.0),
        (7.513, 0.01),
        (8.497, 0.473),
        (8.951, 0.57),
        (9.741, 0.527),
        (10.53, 0.347),
        (11.73, 0.113),
        (12.167, 0.0),
        (12.311, 1.0),
        (12.49, 0.0),
        (END, 0.0),
    )
    brows = (
        (0.0, 0.19),
        (1.171, 0.47),
        (3.317, 1.0),
        (4.417, 0.671),
        (6.47, 0.33),
        (7.71, 0.39),
        (8.583, 0.0),
        (9.271, 0.046),
        (10.17, 0.63),
        (11.113, 0.91),
        (13.63, 0.19),
        (END, 0.31),
    )

    def fitted(name, role, origin, neck, height):
        portrait(origin, neck, END, closures, height=height, phrases=phrases, brows=brows)

    standing(
        "Daliang",
        MASTER - Vector((0, 0, 0.00571)),
        gaze_at(*MASTER.xy, GUEST),
        END,
        ask,
        wait_for_reply,
        "nightWool",
        "bronze",
        "porter",
        fitted,
        belt="ink",
    )


def courier():
    base = GUEST - Vector((0, 0, 0.00271))
    yaw = gaze_at(*base.xy, MASTER)
    station = joint("Courier | position", base, [(t, (0, 0, 0), (0, 0, yaw)) for t in (0.0, END)])
    body = []
    glances = []
    arms = {s: [] for s in (-1, 1)}
    for t in MOMENTS:
        first = smooth(0.171, 1.413, t) - smooth(2.49, 3.87, t)
        nod = smooth(4.983, 5.441, t) - smooth(5.441, 5.913, t)
        again = smooth(5.987, 6.249, t) - smooth(6.249, 6.611, t)
        lean = smooth(7.611, 9.17, t) - smooth(9.33, 11.37, t)
        study = smooth(12.17, 14.111, t)
        shift = 0.076 * first - 0.391 * study
        body.append(
            (
                Vector((0.0, 0.0, 0.039)),
                Euler((0.017 * sin(t * 2.87) + 0.087 * first + 0.061 * nod + 0.133 * lean, 0.011 * lean, shift)),
            )
        )
        glances.append(
            (
                0.017 + 0.216 * nod + 0.14 * again + 0.041 * lean + 0.193 * study - 0.061 * first,
                0.031 * first - 0.031 * lean,
                -0.457 * study - 0.043 * first,
            )
        )
        arms[1].append(lowered(1))
        near = hand_pose(-1, 0.267, -0.337, 1.003, (-0.024, -0.623, -0.483))
        tell = hand_pose(-1, 0.231, -0.477, 1.187, (0.177, -0.775, 0.17), (0.113, 0.317, 0.597))
        arms[-1].append(
            arm_path(
                -1,
                t,
                [
                    (0.27, lowered(-1)),
                    (0.943, near),
                    (1.44, tell),
                    (2.33, tell),
                    (2.97, near),
                    (4.113, lowered(-1)),
                ],
            )
        )

    def fitted(name, origin, neck):
        head = contemporary(name, origin, 1.568, spectacles=True, iris="irisGlaze")
        report = (
            (0.499, 0.161, 0.71),
            (0.793, 0.201, 0.37),
            (1.0, 0.199, 1.0),
            (1.283, 0.149, 0.241),
            (1.637, 0.161, 0.82),
            (1.89, 0.23, 0.479),
            (2.121, 0.167, 0.743),
            (2.39, 0.144, 0.56),
            (2.61, 0.163, 0.734),
            (5.17, 0.243, 0.861),
            (5.51, 0.187, 0.61),
            (5.744, 0.163, 0.253),
            (6.043, 0.22, 0.74),
            (6.29, 0.17, 0.367),
            (6.63, 0.16, 0.613),
            (6.93, 0.113, 0.713),
            (7.167, 0.157, 0.0),
        )
        brows = (
            (0.0, 0.1),
            (0.517, 0.81),
            (2.197, 0.67),
            (3.07, 0.241),
            (4.761, 0.19),
            (5.691, 0.813),
            (6.74, 0.517),
            (8.773, 0.123),
            (10.41, 0.261),
            (12.63, 0.43),
            (END, 0.113),
        )
        act(head, neck, END, name, report, brows, astonished=True)
        head.attach(neck, eyes((0.207, 1.773, 3.91, 6.21, 8.643, 12.17, 14.441), END))
        lashes(head)

    waist = head_and_torso(
        "Courier",
        base,
        body,
        glances,
        Random("Courier"),
        "porter",
        "tailoredWool",
        "nightWool",
        portrait_fit=fitted,
        hood=False,
    )
    bind(waist, station)
    for side, targets in arms.items():
        trousers(
            f"Courier | leg {side}",
            base,
            side,
            [(p, Quaternion(UP, q.z * 0.13)) for p, q in body],
            [Vector()] * len(body),
            laced=True,
            station=station,
        )
        gesture(f"Courier | hand {side:+}", base, side, targets, "porter", waist, "tailoredWool", ribbed=True)
