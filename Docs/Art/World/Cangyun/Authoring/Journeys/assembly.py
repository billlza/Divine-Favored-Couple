"""Chapter 305. A cough, a wrong word, then a quiet correction."""

from math import sin
from random import Random

from arm_ik import UP
from assembly_guests import assembly_guests
from court_dress import lashes
from garment import smooth
from geometry import light
from inspections import examine
from jiange_house import Bearing, arm_path, eyes, hand_pose, lowered, master
from mathutils import Euler, Quaternion, Vector
from movement import FPS, bind, clip, joint
from replay_camera import dolly, moves
from street_actor import gesture, head_and_torso, trousers
from street_portrait import contemporary
from sword_court import court

END = 12.5
FLOOR = 7.119
SU = Vector((3.171, 20.543, FLOOR - 0.006))
CHEN = Vector((4.956, 20.317, FLOOR - 0.003))
ZERO = (0, 0, 0)
WORDS = (
    (0.612, 0.197, 0.231),
    (1.063, 0.19, 0.61),
    (1.819, 0.26, 0.663),
    (2.149, 0.219, 0.124),
    (2.461, 0.267, 0.731),
    (2.773, 0.29, 0.417),
    (3.093, 0.273, 0.573),
    (3.467, 0.23, 0.81),
    (3.76, 0.29, 0.117),
    (4.081, 0.193, 0.596),
    (4.396, 0.241, 0.674),
    (4.683, 0.176, 0.44),
    (5.041, 0.269, 1),
    (5.581, 0.341, 0.84),
    (6.011, 0.26, 0.211),
    (6.247, 0.23, 0.77),
    (7.21, 0.219, 0.224),
    (7.412, 0.231, 0.614),
    (7.713, 0.276, 0.841),
    (8.073, 0.273, 0.23),
    (8.416, 0.229, 0),
    (8.712, 0.263, 0.413),
    (11.413, 0.271, 0.383),
    (11.936, 0.329, 0.087),
)
ARCH = (
    (0, 0.061),
    (0.811, -0.17),
    (1.74, 0.39),
    (3.711, 0.19),
    (5.417, 0.691),
    (6.131, 0.11),
    (6.83, 0.529),
    (7.93, 0.966),
    (8.731, 0.317),
    (9.84, -0.247),
    (10.611, -0.31),
    (11.937, 0.071),
    (END, 0.144),
)


def opening(t):
    cough = max(
        smooth(0.24, 0.643, t) * (1 - smooth(0.641, 0.973, t)),
        0.67 * smooth(0.866, 1.073, t) * (1 - smooth(1.076, 1.476, t)),
    )
    recite = smooth(1.231, 2.471, t)
    turn = smooth(6.099, 7.441, t) * (1 - smooth(10.621, 12.346, t))
    nod = smooth(10.327, 10.861, t) * (1 - smooth(10.93, 11.564, t))
    return Bearing(
        yaw=-0.074,
        chest=(
            0.021 + 0.131 * cough + 0.071 * turn + 0.073 * nod + 0.011 * sin(3.07 * t),
            -0.037 * cough,
            0.519 * turn - 0.024 * recite,
        ),
        head=(
            0.031
            + 0.234 * cough
            - 0.11 * recite
            + 0.066 * turn
            + 0.117 * nod
            + 0.017 * sin(t * 2.38),
            0.014 * recite - 0.071 * turn,
            -0.247
            + 0.186 * recite
            + 1.017 * turn
            - 0.221 * nod
            + 0.024 * sin(t * 1.913),
        ),
    )


def host(s, t, palm):
    small = hand_pose(
        s, 0.113, -0.256, 1.389, (-0.891 * s, 0.417, 0.71), (-0.121 * s, 1, 0.014)
    )
    show = hand_pose(
        s, 0.443, -0.379, 1.221, (0.519 * s, -0.706, 0.329), (-0.319 * s, 0.143, 0.877)
    )
    check = hand_pose(s, 0.117, -0.241, 1.076, (-0.711 * s, -0.517, 0.313))
    if s < 0:
        return arm_path(
            s,
            t,
            [
                (1.391, lowered(s)),
                (3.817, show),
                (5.131, show),
                (6.916, check),
                (9.51, check),
                (12.17, lowered(s)),
            ],
        )
    return arm_path(
        s,
        t,
        [
            (0.529, small),
            (1.11, small),
            (2.697, show),
            (4.574, show),
            (6.147, lowered(s)),
            (9.674, lowered(s)),
            (11.973, check),
        ],
    )


def correct():
    times = [i / FPS for i in range(1 + round(FPS * END))]
    root = joint("Chen | waiting", CHEN, [(t, ZERO, (0, 0, -0.643)) for t in (0, END)])
    angles = []
    gaze = []
    hips = []
    for t in times:
        hear = smooth(5.164, 6.231, t)
        reply = smooth(8.463, 9.163, t) * (1 - smooth(10.123, 11.076, t))
        lift = smooth(6.298, 6.984, t) * (1 - smooth(7.217, 7.839, t))
        crowd = smooth(10.787, 12.261, t)
        shift = Vector((0.016 * sin(2.633 * t), 0.013 * reply, -0.008 * reply))
        yaw = -0.344 * hear + 0.447 * crowd
        angles.append(
            (
                shift,
                Euler(
                    (0.011 + 0.073 * reply + 0.011 * sin(t * 1.37), -0.014 * lift, yaw)
                ),
            )
        )
        hips.append((shift, Quaternion(UP, 0.19 * yaw)))
        gaze.append(
            (
                0.019
                - 0.219 * lift
                + 0.074 * reply
                + 0.046 * sin(t * 13.179) * reply
                + 0.019 * sin(t * 1.379),
                0.083 * lift - 0.037 * hear,
                -0.601 * hear + 0.821 * crowd + 0.02 * sin(1.361 * t),
            )
        )

    def observer(name, origin, neck):
        head = contemporary(name, origin, 1.568)
        head.attach(neck, eyes((1.51, 4.361, 6.211, 8.097, 10.37), END))
        lashes(head)

    waist = head_and_torso(
        "Chen",
        CHEN,
        angles,
        gaze,
        Random("Jiange | Chen"),
        "porter",
        "nightWool",
        "vinyl",
        portrait_fit=observer,
    )
    bind(waist, root)
    for s in (-1, 1):
        feet = [Vector((s * 0.047, s * 0.063, 0)) for t in times]
        trousers(f"Chen | leg {s}", CHEN, s, hips, feet, station=root, laced=True)
        hand = hand_pose(
            s,
            0.137,
            0.27,
            0.989 + 0.048 * s,
            (-0.917 * s, 0.041, -0.239),
            (-0.018 * s, -1, 0.096),
        )
        gesture(
            f"Chen | arm {s:+}",
            CHEN,
            s,
            [hand] * len(times),
            "porter",
            waist,
            "nightWool",
            ribbed=True,
        )


def cameras():
    examine("guests", (0.481, -0.641, 11.541), (2.137, -9.617, 8.57), 54.14)
    examine("welcome", (2.88, 18.671, 8.736), (3.219, 20.424, 8.603), 28.731)
    examine("lesson", (3.331, 21.416, 8.487), (4.89, 20.321, 8.331), 32.971)
    dolly(
        "welcome",
        moves(
            (0, (2.319, 16.116, 8.913), (3.713, 20.436, 8.371), 31.711),
            (1.463, (2.541, 18.748, 8.779), (3.141, 20.491, 8.631), 24.171),
            (3.331, (1.914, 19.362, 8.614), (3.171, 20.438, 8.494), 38.31),
            (5.234, (2.974, 18.794, 8.647), (3.161, 20.347, 8.63), 20.913),
            (6.416, (3.27, 18.661, 8.531), (3.891, 20.413, 8.562), 35.316),
            (7.973, (3.94, 18.776, 8.582), (3.956, 20.381, 8.581), 49.16),
            (9.717, (3.611, 19.113, 8.641), (4.876, 20.289, 8.601), 21.471),
            (10.741, (3.977, 18.34, 8.611), (4.217, 20.493, 8.421), 35.49),
            (END, (4.371, 17.131, 8.737), (3.94, 20.431, 8.367), 39.517),
            turn=True,
        ),
    )


def jiange_assembly(p, rng):
    clip(END, (3.19, 20.151, 8.636), 41, still=6.75)
    court(p, rng, FLOOR, FLOOR + 0.816)
    assembly_guests(FLOOR, SU, END, rng)
    master(
        SU,
        END,
        opening,
        host,
        blinks=(0.731, 1.146, 4.194, 6.621, 9.211, 10.87),
        words=WORDS,
        brows=ARCH,
        close=True,
    )
    correct()
    light(
        "Open court | paving",
        (3.793, 18.743, 9.63),
        1.867,
        color=(1, 0.819, 0.649),
        landmark=True,
    )
    cameras()
