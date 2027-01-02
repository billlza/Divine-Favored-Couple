"""The spider braces on six feet and strikes with its free pair.
The six planted legs and the shell are one rigid receiver. Only the
four links that can actually move need tracks on the shared clock.
"""

from math import sin

from alley_spear import END, push
from arm_ik import elbow
from geometry import Model
from mathutils import Vector
from movement import FPS
from tide_spider import JOINTS, PAD, articulated_leg, limb, shell
from watchers import FLOOR

ORIGIN = Vector((9.637, 13.428, FLOOR))
SIZE = 0.799
LABEL = "Worksite | braced spider"


def hip(side, k):
    return Vector((side * 0.301, 0.191 * (k - 1.5), 0.727)) * SIZE


def front_leg(side, t):
    # The first short jab probes the guard. The second is longer, and
    # the opposite foreleg checks the sweep after Lingling changes feet.
    right = side > 0
    if right:
        strike = push(t, 0.371, 1.087, 1.317, 2.13) + push(t, 12.173, 13.217, 13.557, 14.513)
        recoil = push(t, 1.183, 1.713, 1.897, 2.61) + push(t, 13.417, 14.113, 14.671, 15.471)
        threaten = push(t, 5.313, 6.771, 8.113, 9.73) + push(t, 17.831, 18.417, 18.731, 19.631)
    else:
        strike = push(t, 3.731, 4.177, 4.51, 5.37) + push(t, 15.31, 16.073, 16.313, 17.037)
        recoil = push(t, 4.073, 4.731, 5.131, 5.83) + push(t, 16.17, 16.937, 17.237, 17.917)
        threaten = push(t, 9.731, 10.317, 11.113, 12.217)
    foot = Vector((
        side * (0.877 - 0.47 * strike + 0.157 * recoil - 0.113 * threaten),
        -1.191 - 0.891 * strike + 0.327 * recoil - 0.513 * threaten,
        0.237 + 0.217 * strike + 0.673 * recoil + 0.57 * threaten + 0.037 * sin(t * 3.417 + side),
    ))
    start = hip(side, 0)
    knee = elbow(start, foot, Vector((0.531 * side, -0.193, 1)), 1.269 * SIZE, 1.391 * SIZE)
    return start, knee, foot


def brace():
    body = Model(LABEL)
    shell(body, ORIGIN + Vector((0, 0, 0.799 * SIZE)), SIZE)
    for side, k in JOINTS:
        if k == 0:
            poses = [front_leg(side, tick / FPS) for tick in range(1 + round(FPS * END))]
            articulated_leg(f"{LABEL} {side:+} {k}", ORIGIN, poses, SIZE)
            continue
        root = hip(side, k)
        foot = Vector((side * (1.817 - 0.271 * abs(k - 1.5)), 0.887 * (k - 1.5), PAD)) * SIZE
        knee = elbow(root, foot, Vector((side * 0.373, 0.271 * (k - 1.5), 1)), 1.269 * SIZE, 1.391 * SIZE)
        limb(body, ORIGIN + root, ORIGIN + knee, SIZE, distal=False)
        limb(body, ORIGIN + knee, ORIGIN + foot, SIZE, distal=True)
    body.build()
