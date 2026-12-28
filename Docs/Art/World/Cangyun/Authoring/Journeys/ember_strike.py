"""An unnamed officer advances, plants both feet and throws one punch."""

from math import pi, sin
from random import Random

from arm_ik import UP
from court_dress import lashes
from garment import smooth
from jacket_pose import cuff
from jiange_house import eyes, hand_pose
from mathutils import Euler, Quaternion, Vector
from movement import bind, joint
from officer_fist import fist
from oni_rig import HIT, ZERO
from palm_fit import blend
from street_actor import head_and_torso, samples, trousers
from street_portrait import contemporary

NAME = "Warden"
COAT = "nightWool"
PRESS = 1.27492
MARCH = 1.773


def advance(person):
    base = person.point(-0.017, -PRESS - MARCH, -person.hip - 0.00271)
    turn = person.yaw + pi
    station = joint(NAME + " | station", base, [(t, ZERO, (0.0, 0.0, turn)) for t in (0.0, person.end)])
    walk, feet = samples(NAME, base, person.end, [(13.817, 15.931, -MARCH, 6)])
    hips = []
    upper = []
    glance = []
    hands = {s: [] for s in (-1, 1)}
    for t, (displacement, gait) in zip(person.clock, walk, strict=True):
        entry = smooth(13.471, 14.471, t)
        guard = entry - smooth(17.311, 19.313, t)
        draw = smooth(15.471, 16.057, t) - smooth(16.057, HIT, t)
        drive = smooth(16.017, HIT, t) - smooth(HIT + 0.047, 17.173, t)
        weight = smooth(15.69, 16.079, t) - smooth(16.543, 17.813, t)
        shift = displacement + Vector((-0.017 * drive, -0.071 * drive, -0.041 * weight))
        pitch = 0.019 + 0.039 * guard + 0.157 * drive - 0.079 * draw + 0.011 * sin(2.1 * t)
        twist = 0.347 * draw - 0.291 * drive
        hips.append((shift, Quaternion(UP, gait.z + 0.39 * twist)))
        upper.append((shift, Euler((pitch + gait.x, gait.y - 0.073 * drive, gait.z + twist))))
        glance.append(Euler((-0.071 - 0.117 * drive, 0.049 * weight, -0.59 * twist)))
        for s, poses in hands.items():
            swing = 0.071 * gait.z * s
            down = hand_pose(s, 0.31, -0.151 + swing, 0.919 + 0.021 * s, (-0.13 * s, -0.471, -0.91))
            hold = hand_pose(
                s, 0.231, -0.357, 1.371 + 0.071 * s, (-0.21 * s, -0.93, 0.317), (-0.31 * s, 0.11, -0.93)
            )
            pose = blend(down, hold, guard)
            if s == 1:
                pose = blend(
                    pose, hand_pose(s, 0.29, -0.221, 1.251, (-0.29, -0.93, 0.13), (-0.137, 0.0, -1.0)), draw
                )
                pose = blend(
                    pose, hand_pose(s, 0.217, -0.553, 1.503, (0.07, -1.0, 0.173), (-0.113, -0.171, -0.973)), drive
                )
            else:
                pose = blend(pose, hand_pose(s, 0.211, -0.221, 1.177, (0.217, -0.71, 0.73)), drive)
            poses.append(pose)

    def portrait(name, point, head):
        mask = contemporary(name, point, 1.568, spectacles=False, iris="irisGlaze")
        mask.attach(head, eyes((1.73, 4.31, 7.71, 11.31, 14.31, 17.53), person.end))
        lashes(mask)

    waist = head_and_torso(
        NAME, base, upper, glance, Random(NAME), "porter", COAT, "jadePatina", portrait_fit=portrait, hood=False
    )
    bind(waist, station)
    for s, poses in hands.items():
        trousers(f"{NAME} | leg {s}", base, s, hips, feet[s], laced=True, station=station)
        label = f"{NAME} | arm {s}"
        palm = fist(label, s)
        cuff(label, base, s, waist, palm, poses, COAT)
