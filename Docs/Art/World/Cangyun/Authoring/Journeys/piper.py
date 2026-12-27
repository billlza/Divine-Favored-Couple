"""Lingxi. Stop the flute at the actual lower lip. Wrist paths are solved
from the six finger holes, with delayed shoulder and hair movement.
"""

from dataclasses import replace
from math import cos, pi, sin, tau
from random import Random

import numpy as np
from mathutils import Vector, Euler, Quaternion

from arm_ik import carried, sleeve_pair
from company import attendant, gaze_at
from disciple_groom import tied_knot
from felines import rigid
from fine_hair import strand
from garment import smooth
from geometry import Model
from jade_flute import transverse, RADIUS, hand_base, support, finger
from movement import joint, FPS
from palm_fit import sample
from seated_portrait import heads, Portrait

END = 15.5
BREAK = 8.625
AT_LIP = 2.125
FLOOR = 2.14
QIONG = Vector((3.821, 4.173, FLOOR - 0.005))
CHEN = Vector((-3.778, -3.534, FLOOR))
ZERO = (0, 0, 0)
HIPS = Vector((0, 0, 0.982))
NECK = Vector((0, -0.013, 1.444))
COAT = "iceSilk"
BIND = "deepBand"


def gust(t):
    surge = smooth(2.09, 5.73, t) * (1 - smooth(BREAK, 11.941, t))
    return surge * (0.794 + 0.147 * sin(t * 4.147) + 0.051 * sin(t * 7.93))


def crown(head, neck, samples, *, wind=gust):
    role = head.name
    tied_knot(head, neck)
    comb = Model(role + " | silver laurel")
    for s in (-1, 1):
        comb.cable(
            "silver",
            [
                (s * (0.014 + 0.094 * i / 15), -0.051 + 0.067 * i / 15, 1.678 + 0.073 * (i / 15) ** 1.31)
                for i in range(16)
            ],
            0.00293,
            sides=9,
            end_radius=0.0011,
        )
        for j in range(4):
            p = Vector((s * (0.027 + j * 0.021), -0.046 + j * 0.015, 1.683 + 0.013 * j))
            comb.cushion("jade", p, (0.008, 0.009, 0.011), loops=9, sides=14)
            for i in range(6):
                a = tau * i / 6
                q = p + 0.0102 * Vector((cos(a), -0.16, sin(a)))
                comb.cushion("silver", q, (0.006, 0.004, 0.005), loops=7, sides=10)
    rigid(comb, head.origin, 0, 1, neck)
    # Two sections of windblown hair. The high tie is under the comb.
    for side in (-1, 1):
        rng = Random(f"Qionghua | hair {side}")
        m = Model(f"Qionghua | streaming locks {side}")
        base = Vector((side * 0.024, 0.034, 1.688))
        for j in range(202):
            w = rng.uniform(-0.034, 0.031)
            root = base + Vector((w, 0.012 * sin(j), 0.021 * cos(j)))
            span = rng.uniform(0.576, 0.833)
            phase = 7.12 * w + 0.471 * (j % 7)
            points = []
            for k in range(21):
                u = k / 20
                v = u**0.74
                free = sin(0.5 * pi * u)
                points.append(
                    root
                    + Vector(
                        (
                            side * (0.056 * v + 0.013 * sin(7.21 * v + phase) * free) + w * free,
                            0.224 * v + 0.134 * u * u + 0.024 * free * sin(6.397 * v + phase),
                            -0.838 * span * u**1.23 + 0.041 * sin(4.39 * v + phase) * u,
                        )
                    )
                )
            if j < 20:
                m.cable("hair", points, 0.0093, sides=6, end_radius=0.00083)
            strand(m, points, rng.uniform(0.00057, 0.00157), 0.00011)
        keys = []
        for t in samples:
            lift = wind(t - 0.137 * side)
            keys.append(
                (
                    t,
                    ZERO,
                    (
                        0.257 * lift + 0.027 * sin(3.115 * t),
                        -0.361 * lift,
                        0.259 * lift + 0.053 * side * sin(2.74 * t),
                    ),
                )
            )
        hair = joint(f"Qionghua | wind {side}", head.origin + base, keys, parent=neck)
        rigid(m, head.origin, 0, 1, hair)


def lip_pose(head):
    # Locate the centreline at a tangent to the lower lip. The nose and
    # the side of the face must both remain clear of the actual shell.
    model = next(m.data for m in head.pieces if m.name.endswith(" | visage"))
    points = np.array([v.co for v in model.vertices])
    quat = Euler((0, -0.083, 0.176)).to_quaternion()
    x_axis = np.array(quat @ Vector((1, 0, 0)))
    h = 1.502

    def clearance(y):
        relative = points - (0, y, h)
        d = np.linalg.norm(np.cross(relative, x_axis), axis=1)
        return d.min() - RADIUS, points[np.argmin(d)]

    low, high = -0.184, -0.129
    if not clearance(low)[0] > 0 > clearance(high)[0]:
        raise ValueError("Unseated embouchure")
    for _ in range(21):
        y = 0.5 * (low + high)
        if clearance(y)[0] > 0.00048:
            low = y
        else:
            high = y
    _, contact = clearance(low)
    if abs(contact[0]) > 0.023 or abs(contact[2] - h) > 0.01:
        raise ValueError(f"Bamboo misses the mouth at {contact}")
    return Vector((0, low, h)), quat


def play(t, pose):
    def hold(x, y, z, pitch, yaw):
        return Vector((x, y, z)), Euler((0, pitch, yaw)).to_quaternion()

    return sample(
        (
            (0, hold(0.109, -0.293, 1.147, -0.434, 0.176)),
            (0.561, hold(0.138, -0.331, 1.151, -0.415, 0.092)),
            (1.477, hold(0.028, -0.254, 1.416, -0.263, 0.311)),
            (AT_LIP, pose),
            (BREAK + 0.063, pose),
            (9.117, hold(0.074, -0.329, 1.39, 0.11, 0.33)),
            (10.257, hold(0.137, -0.343, 1.187, -0.32, 0.217)),
            (13.519, hold(0.131, -0.354, 1.17, -0.297, 0.278)),
            (END, hold(0.107, -0.324, 1.133, -0.419, 0.207)),
        ),
        t,
    )


def flautist():
    times = [i / FPS for i in range(round(FPS * END) + 1)]
    yaw = gaze_at(*QIONG[:2], CHEN)
    base = joint("Qionghua | mark", QIONG, [(t, ZERO, (0, 0, yaw)) for t in (0, END)])
    chest = []
    looks = []
    for t in times:
        release = smooth(BREAK, 9.123, t)
        recoil = release * (1 - smooth(9.147, 10.633, t))
        focus = smooth(0.386, 1.651, t) * (1 - release)
        breathe = 0.0081 * sin(2.47 * t)
        chest.append(
            (
                t,
                ZERO,
                (
                    0.037 + 0.04 * focus - 0.261 * recoil + breathe,
                    -0.047 * recoil,
                    0.123 * focus - 0.214 * recoil - 0.116,
                ),
            )
        )
        looks.append(
            (
                t,
                ZERO,
                (
                    0.024 + 0.063 * focus - 0.174 * recoil + 0.016 * release,
                    0.038 * focus - 0.143 * release,
                    0.154 * (1 - focus) + 0.217 * recoil - 0.047,
                ),
            )
        )
    torso = joint("Qionghua | chest", QIONG + HIPS, chest, parent=base)
    neck = joint("Qionghua | neck", QIONG + NECK, looks, parent=torso)

    def face(name, role, origin, hinge, height):
        head = Portrait(name, role, origin, height)
        head.pattern = replace(head.pattern, skin=(0.733, 0.468, 0.344))
        heads.build(head, beard=False, headwear=False)
        crown(head, neck, times)
        head.attach(
            hinge,
            (
                (0, 0.017),
                (0.81, 0.04),
                (0.924, 1),
                (1.07, 0.017),
                (3.7, 0.071),
                (3.822, 0.791),
                (3.926, 0.019),
                (6.8, 0.117),
                (8.53, 0.091),
                (8.68, 0.894),
                (8.85, 0.77),
                (9.112, -0.114),
                (10.829, 0),
                (12.145, 0.027),
                (12.27, 0.9),
                (12.413, 0),
                (END, 0.026),
            ),
        )
        play_flute(head, torso, times, looks)

    attendant(
        "Qionghua",
        QIONG,
        0,
        Random("Lingxi | flute"),
        height=1.69,
        role="dyer",
        coat=COAT,
        trim=BIND,
        belt="keeperSilk",
        together=False,
        waist=torso,
        hem=base,
        feet={s: base for s in (-1, 1)},
        neck=neck,
        portrait=face,
        separate_arms=True,
        brocade=True,
        ranked=True,
    )


def play_flute(head, torso, times, looks):
    pose = lip_pose(head)
    axes = []
    for t, (_, _, angles) in zip(times, looks, strict=True):
        p, q = play(t, pose)
        follow = smooth(1.123, AT_LIP, t) * (1 - smooth(BREAK + 0.063, 9.177, t))
        tilt = Quaternion().slerp(Euler(angles).to_quaternion(), follow)
        axes.append((NECK + tilt @ (p - NECK), tilt @ q))
    base = head.origin
    root = carried("Qionghua | flute", base, axes, parent=torso)
    pivot, roll = axes[0]

    def fit(m, parent):
        m.points = [tuple(pivot + roll @ Vector(v)) for v in m.points]
        rigid(m, base, 0, 1, parent)

    fit(transverse(), root)
    for side in (-1, 1):
        palm, centre, across = support(side)
        fit(palm, root)
        for i in range(4):
            m, start = finger(side, i, centre, across)
            parent = root
            if i == 1 or (side < 0 and i == 2):
                keys = []
                axis = roll @ Vector((side, 0, 0))
                for t in times:
                    lift = sum(
                        smooth(k - 0.13, k, t) * (1 - smooth(k + 0.139, k + 0.244, t))
                        for k in (
                            (2.72, 3.319, 5.1, 6.913)
                            if side == 1
                            else (3.531 + 0.15 * i, 5.71 - 0.183 * i, 7.56 + 0.23 * i)
                        )
                    )
                    keys.append((t, ZERO, Quaternion(axis, 0.296 * lift).to_euler()))
                parent = joint(f"Qionghua | stop {side}.{i}", base + pivot + roll @ start, keys, parent=root)
            fit(m, parent)
        wrist = hand_base(side)
        sleeve_pair(
            f"Qionghua | arm {side}",
            base,
            side,
            [p + q @ wrist for p, q in axes],
            COAT,
            BIND,
            0.741 + side,
            parent=torso,
            tied=True,
            layered=True,
            setback=0.079 if side > 0 else 0.097,
            wrist="skin",
            outward=1.581,
        )
