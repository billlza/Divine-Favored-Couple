"""Chen's measured exits and approaches on the mountain."""

from math import pi, sin
from random import Random

from arm_ik import UP
from court_dress import lashes
from garment import smooth
from jiange_house import eyes, hand_pose
from mathutils import Euler, Quaternion, Vector
from movement import bind, joint
from street_actor import gesture, head_and_torso, samples, trousers
from street_portrait import contemporary


def stroll(base, times, window, length, steps, keyframes, *, blinks, yaw=0.0, staggered=False):
    start, stop = window
    origin = base + Vector((0, 0, -0.00271))
    walk, feet = samples("Chen", origin, times[-1], [(start, stop, -length, steps)], staggered=staggered)
    posture, looks, hips = [], [], []
    arms = {s: [] for s in (-1, 1)}
    swings = steps + int(not staggered)
    for t, (offset, angle) in zip(times, walk, strict=True):
        chest, neck = keyframes(t)
        hips.append((offset, Quaternion(UP, angle.z + 0.12 * chest.z)))
        posture.append((offset, Euler((chest.x + angle.x, chest.y + angle.y, chest.z + angle.z))))
        looks.append(neck)
        beat = (t - start) * swings / (stop - start)
        gait = smooth(0.0, 0.89, beat) * (1.0 - smooth(swings - 0.93, swings, beat))
        swing = gait * sin(pi * (beat - 0.5))
        for s, poses in arms.items():
            reach = 0.13 * s * swing
            poses.append(
                hand_pose(
                    s, 0.312, -0.149 + reach, 0.886 + 0.12 * abs(reach), (0.079 * s, -0.271 + 1.81 * reach, -1.0)
                )
            )

    def portrait(label, mark, neck):
        head = contemporary(label, mark, 1.568)
        head.attach(neck, eyes(blinks, times[-1]))
        lashes(head)

    station = joint("Chen | bearing", origin, [(t, (0, 0, 0), (0, 0, yaw)) for t in (0, times[-1])])
    waist = head_and_torso(
        "Chen", origin, posture, looks, Random("Chen"), "porter", "nightWool", "vinyl", portrait_fit=portrait
    )
    bind(waist, station)
    for s, poses in arms.items():
        trousers(f"Chen | leg {s}", origin, s, hips, feet[s], laced=True, station=station)
        poles = [Vector((s * 0.28, 1.0, -0.31)) for _ in times]
        gesture(f"Chen | arm {s:+}", origin, s, poses, "porter", waist, "nightWool", ribbed=True, poles=poles)
