"""A staggered recoil. An inspector may stop the chapter on the next
mark, after all three guards have brought their trailing shoe to rest.
"""

from math import sin
from random import Random

from arm_ik import UP
from company import gaze_at
from court_dress import lashes
from garment import smooth
from jacket_pose import cuff
from jiange_house import eyes, hand_pose
from mathutils import Euler, Quaternion, Vector
from movement import bind, joint
from palm_fit import blend, glove
from rite_marks import BASE, CLOCK, END, Z
from street_actor import head_and_torso, samples, trousers
from street_portrait import contemporary

# approach point, shock arrival, length of retreat and uniform
GUARDS = (
    ((4.781, -2.131), 3.57, 1.231, "nightWool"),
    ((7.617, 0.413), 3.73, 1.037, "tailoredWool"),
    ((4.17, 3.541), 3.947, 1.311, "fadedIndigo"),
)


def recoil(i):
    (x, y), start, length, material = GUARDS[i]
    name = f"Guard {i}"
    base = Vector((x, y, Z - 0.00271))
    turn = gaze_at(x, y, BASE)
    finish = start + 1.97 + 0.131 * i
    root = joint(name + " | station", base, [(t, (0.0, 0.0, 0.0), (0.0, 0.0, turn)) for t in (0.0, END)])
    walk, feet = samples(name, base, END, [(start, finish, length, 5)])
    hips, coats, necks = [], [], []
    arms = {s: [] for s in (-1, 1)}
    for time, (offset, angle) in zip(CLOCK, walk, strict=True):
        t = time - start
        thrust = smooth(-0.177, 0.381, t) - smooth(0.491, 1.419, t)
        glance = smooth(-1.441, -0.317, t) - smooth(1.71, 2.73, t)
        see = smooth(2.29, 3.741, t) - smooth(5.113, 6.773, t)
        lean = -0.221 * thrust + 0.049 * glance + 0.013 * sin(1.93 * t + i)
        roll = (0.11 if i % 2 else -0.14) * thrust
        pitch = angle.x + lean
        hips.append((offset, Quaternion(UP, angle.z)))
        coats.append((offset, Euler((pitch, roll + angle.y, angle.z + 0.041 * glance))))
        necks.append(Euler((0.14 * thrust - 0.413 * see + 0.09 * glance, 0.057 * see, -0.31 * angle.z)))
        for s, poses in arms.items():
            swing = smooth(-0.19 + s * 0.07, 0.33, t) - smooth(1.31 + s * 0.213, 2.77, t)
            shield = s == 1 if i == 1 else s == -1
            wave = swing * (0.311 if not shield else -0.281)
            direct = (s * 0.17, -0.713, 0.717 if shield else -0.17)
            breathe = 0.017 * sin(2.37 * time + i + s)
            rest = hand_pose(
                s,
                0.283,
                -0.171 + 0.033 * s + breathe,
                0.931 + 0.057 * s + 0.023 * i,
                (-0.141 * s, -0.47 + breathe, -0.973),
            )
            push = hand_pose(
                s,
                0.277 + 0.167 * wave,
                -0.491 + abs(wave) * 0.213,
                1.441 if shield else 1.277,
                direct,
                (-s * 0.913, -0.11, 0.317),
            )
            poses.append(blend(rest, push, swing))

    def watch(label, where, neck):
        head = contemporary(label, where, 1.568, spectacles=i == 2, iris="irisGlaze")
        head.attach(
            neck, eyes((0.67 + i * 0.39, start + 0.11, 6.47 + i * 0.317, 11.71 - i * 0.49, 17.17 + i * 0.53), END)
        )
        lashes(head)

    waist = head_and_torso(name, base, coats, necks, Random(name), "porter", material, "vinyl", portrait_fit=watch)
    bind(waist, root)
    for s, path in arms.items():
        trousers(f"{name} | leg {s}", base, s, hips, feet[s], laced=True, station=root)
        label = f"{name} | arm {s}"
        palm = glove(label, s, role="porter", gesture="rest")
        cuff(label, base, s, waist, palm, path, material)
