"""The one cut at Lingxi, chapters 309–310. The two soles never leave
the gravel. The rising wind cannot move the blade until Chen opens his arms.
"""

from math import sin
from random import Random

from mathutils import Vector, Quaternion, Euler

from arm_ik import UP
from company import gaze_at
from garment import smooth
from movement import joint, bind, FPS
from palm_fit import frame, sample
from piper import CHEN, QIONG, ZERO, BREAK, END
from siege import hand_sword
from street_actor import arm_pole, head_and_torso, trousers, gesture, fist
from street_portrait import contemporary

NAME = "Chen | Lingxi"
READY = 6.4167
WINDUP = 8.165
STRIKE = 8.512
YAW = gaze_at(*CHEN[:2], QIONG)


def sword_pose(t):
    def hold(x, y, z, axis):
        return Vector((x, y, z)), UP.rotation_difference(Vector(axis).normalized())

    rest = hold(-0.153, -0.229, 1.079, (0.694, -0.053, 0.751))
    return sample(
        (
            (0, rest),
            (READY, rest),
            (6.972, hold(-0.293, -0.319, 1.133, (0.234, -0.374, 0.928))),
            (7.599, hold(-0.417, -0.249, 1.475, (-0.414, -0.119, 0.876))),
            (WINDUP, hold(-0.361, -0.283, 1.617, (-0.68, 0.421, 0.694))),
            (8.292, hold(-0.373, -0.373, 1.576, (-0.663, -0.38, 0.591))),
            (STRIKE, hold(0.027, -0.454, 1.169, (0.551, -0.78, -0.181))),
            (BREAK, hold(0.053, -0.425, 1.123, (0.67, -0.74, -0.303))),
            (9.142, hold(0.034, -0.417, 1.126, (0.623, -0.731, -0.327))),
            (10.476, hold(-0.196, -0.381, 1.031, (-0.139, -0.936, -0.307))),
            (12.516, hold(-0.348, -0.207, 0.994, (-0.617, -0.418, -0.674))),
            (END, hold(-0.371, -0.173, 0.938, (-0.614, -0.384, -0.699))),
        ),
        t,
    )


def cradle(t):
    rest = (Vector((0.1204, -0.301, 1.074)), frame((-1, 0.317, 0.449), (0.371, 1, 0.229)))
    return sample(
        (
            (0, rest),
            (READY - 0.344, rest),
            (6.501, (Vector((0.211, -0.414, 1.049)), frame((-0.714, -0.071, 0.377), (0.107, 0.916, 0.039)))),
            (7.34, (Vector((0.421, -0.144, 0.968)), frame((0.479, -0.271, -1), (-0.934, 0.317, -0.291)))),
            (WINDUP, (Vector((0.493, -0.137, 0.998)), frame((0.681, -0.413, -0.813), (-1, 0.241, -0.319)))),
            (8.687, (Vector((0.541, 0.137, 1.087)), frame((0.689, 0.151, -0.517), (-0.463, -0.981, -0.137)))),
            (9.576, (Vector((0.447, 0.163, 1.001)), frame((0.617, 0.311, -0.963), (-1, 0.116, -0.244)))),
            (11.571, (Vector((0.337, -0.041, 0.861)), frame((-0.134, -0.057, -1), (-1, -0.136, 0.13)))),
            (END, (Vector((0.344, -0.073, 0.839)), frame((-0.061, -0.123, -1), (-1, 0.117, 0.079)))),
        ),
        t,
    )


def portrait(name, base, neck):
    head = contemporary(name, base, 1.568)
    timing = [(0, 0.081)]
    for t in (1.123, 5.876, 10.611, 13.417):
        timing.extend(((t - 0.109, 0.08), (t, 1), (t + 0.154, 0.049)))
    head.attach(neck, [*timing, (END, 0.05)])


def swordsman():
    single_cut(NAME, CHEN, YAW, END, lambda t: t, portrait, "nightWool")


def single_cut(name, base, facing, end, clock, face, coat):
    """The load, wrist turn and release have one common source clock.
    A memory can enter the movement late or hold on the follow-through.
    """
    station = joint(name + " | stance", base, [(t, ZERO, (0, 0, facing)) for t in (0, end)])
    chest, hips, looks, blade, poles, free = [], [], [], [], [], []
    for i in range(1 + round(end * FPS)):
        t = clock(i / FPS)
        draw = smooth(READY + 0.039, WINDUP, t)
        release = smooth(WINDUP - 0.063, BREAK, t)
        rest = smooth(9.131, 11.19, t)
        load = draw - release
        drop = release - rest
        follow = smooth(10.18, 12.276, t)
        yaw = -0.571 * load + 0.731 * drop + 0.061 * follow
        offset = Vector((-0.053 * load + 0.059 * drop, 0.033 * load - 0.039 * drop, -0.041 * load - 0.082 * drop))
        pitch = 0.019 - 0.109 * load + 0.173 * drop
        hips.append((offset, Quaternion(UP, 0.53 * yaw)))
        chest.append((offset, Euler((pitch, -0.079 * load + 0.131 * drop, yaw))))
        looks.append(
            (
                -0.041 - 0.122 * draw + 0.274 * rest + 0.014 * sin(1.671 * t),
                0.019 * sin(t * 2.1),
                -0.796 * yaw + 0.231 * follow,
            )
        )
        poles.append(arm_pole(-1).lerp(Vector((-2.212, 0.167, -0.119)), load))
        blade.append(sword_pose(t))
        free.append(cradle(t))
    waist = head_and_torso(
        name, base, chest, looks, Random("Chen at the gate"), "porter", coat, "vinyl", portrait_fit=face
    )
    bind(waist, station)
    for side in (-1, 1):
        loc = Vector((side * 0.057, side * 0.129, 0))
        trousers(name + f" | leg {side}", base, side, hips, [loc] * len(chest), station=station, laced=True)
    steel = hand_sword(name, ZERO, profile=(0.883, 0.74, 0.872))
    # The grip is braced against the other hand. Fit a short pommel
    # so its counterweight clears the jacket on the follow-through.
    for j, (x, y, z) in enumerate(steel.points):
        if z < -0.079:
            steel.points[j] = (x, y, -0.072 + 0.267 * (z + 0.079))
    fist(name, base, -1, blade, "porter", waist, coat, steel, poles=poles, ribbed=True)
    gesture(name + " | supporting", base, 1, free, "porter", waist, coat, ribbed=True)
