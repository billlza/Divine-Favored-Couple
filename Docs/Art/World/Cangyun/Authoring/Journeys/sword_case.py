"""The hand is solved from a fixed lid. The rest of the figure can
breathe and turn while the fingers stay on the same five patches.
"""

from dataclasses import replace
from functools import partial
from math import cos, pi, sin

import bpy
import numpy as np
from mathutils import Euler, Vector

from arm_ik import elbow
from company import fittings, flex
from court_dress import lashes
from cylindrical_grip import carpal
from garment import smooth
from geometry import Model
from hand_join import fit_join
from jade_players import moment
from jiange_house import eyes, lowered, whiskers
from palm_fit import frame, glove
from seated_portrait import Portrait, heads
from silver_drape import fall, silver_portrait
from speaking import act
from standing_cast import HIPS, standing

LEVEL = 6.113
AT = Vector((4.937, 16.717, LEVEL))
CHEN = AT - Vector((0, 10, 0))
RIGHT = Vector((-0.417, -0.313, 1.1835))
RIM = 1.14163
BOX = Vector((AT.x - RIGHT.x, AT.y - RIGHT.y + 0.107, LEVEL))
END = 20.0


def posture(t):
    a = moment(t, 10.417, 12.117, 13.61, 14.931)
    b = moment(t, 15.037, 16.513, 17.731, 19.37)
    breath = 0.0091 * sin(1.731 * t)
    neck = 0.071 * smooth(6.131, 9.731, t)
    return (
        (0.021 + 0.061 * b + breath, -0.017 - 0.043 * b, 0.017 - 0.073 * a - 0.11 * b),
        (
            0.011 + 0.047 * a + 0.137 * b + breath,
            0.067 * b,
            neck - 0.21 * a - 0.47 * b + 0.013 * cos(1.371 * t),
        ),
    )


def listen(t):
    scan = moment(t, 0.417, 2.171, 3.417, 5.31)
    sign = moment(t, 4.17, 5.917, 6.731, 9.317)
    speak = moment(t, 11.117, 12.71, 13.371, 15.171)
    start = moment(t, 14.317, 15.213, 15.51, 16.31)
    wait = smooth(16.131, 17.413, t)
    return (
        (0.011 + 0.053 * scan - 0.07 * sign + 0.009 * sin(2.13 * t), 0.011 * start, 0.019 - 0.173 * scan),
        (
            0.047 + 0.273 * scan - 0.317 * sign - 0.113 * speak - 0.11 * start + 0.057 * wait,
            -0.071 * scan - 0.039 * wait,
            -0.37 * scan + 0.051 * sign + 0.017 * cos(1.71 * t),
        ),
    )


def settle(name, s, role):
    if s > 0:
        return glove(name, s, role=role)
    # The palm lies above the lid. The five offsets are basal flexion
    # angles fitted to the thumb pad and four finger pads in this grip.
    spec = fittings(role)
    angles = (-0.3401, 0.03395, 0.0386, 0.11315, 0.18677)
    posed, _ = flex(spec["hand"], spec["knuckles"], angles, 0.217)
    m = Model(name + " | palm")
    for v in posed:
        m.point((v[1], 0.022 - v[2], v[0]))
    for face in spec["fingers"]:
        m.smooth.append(len(m.faces))
        m.face("tanned", *face[::-1])
    # The hand and the forearm have distinct joints. Match both at
    # the crease in their initial frame, mirroring the scanned fit.
    wrist, q = support(s, 0)
    forearm = wrist - elbow(Vector((-0.179, 0, 1.325)), wrist, Vector((-1.281, 0.17, -1.24)))
    axis = q.inverted() @ forearm.normalized()
    flip = np.array([1.0, 1.0, -1.0])
    fitted = carpal(np.asarray(m.points) * flip, spec["hand"], np.asarray(axis) * flip)
    m.points = list(map(tuple, fitted * flip))
    return m


def support(s, t):
    if s > 0:
        return lowered(s)
    inv = Euler(posture(t)[0]).to_quaternion().inverted()
    return HIPS + inv @ (RIGHT - HIPS), inv @ frame((-0.071, -1, 0.017), (0, 0, -1))


def temples(pose, t):
    upper, neck = pose(t)
    return -0.227 - 0.81 * (upper[0] + neck[0])


def portrait(name, role, base, neck, h):
    head = Portrait(name, role, base, h, iris="irisGlaze")
    head.older = True
    # Leave linear headroom for the brow and root fibres, which vary
    # by up to 1.69 times this value. The free lengths use moonHair.
    head.pattern = replace(head.pattern, skin=(0.473, 0.273, 0.19), hair=(0.539, 0.567, 0.581))
    heads.build(head, beard=False, headwear=False)
    face = next(p for p in head.pieces if p.name.endswith(" | visage"))
    fall(head, neck, END, wind=False, compensation=partial(temples, posture))
    words = (
        (11.71, 0.167, 0.41),
        (11.97, 0.19, 0.67),
        (12.17, 0.171, 0.51),
        (12.437, 0.211, 1.0),
        (12.731, 0.21, 0.31),
        (13.17, 0.11, 0.87),
        (13.431, 0.17, 0.37),
        (13.71, 0.217, 0.61),
        (13.97, 0.211, 0.0),
        (15.91, 0.177, 0.21),
        (16.171, 0.23, 0.371),
        (16.371, 0.11, 0.57),
        (16.71, 0.177, 0.31),
        (17.117, 0.193, 0.791),
        (17.331, 0.131, 0.217),
        (17.731, 0.191, 0.637),
        (18.171, 0.241, 0.0),
    )
    brows = (
        (0, 0.03),
        (9.31, 0.071),
        (11.917, 0.71),
        (12.731, 0.337),
        (13.213, 0.617),
        (14.31, 0.037),
        (15.71, 0.13),
        (16.731, 0.91),
        (17.737, 0.41),
        (19.13, 0.11),
        (END, 0.031),
    )
    act(head, neck, END, name, words, brows, astonished=True)
    head.attach(neck, eyes((1.31, 3.717, 6.13, 8.171, 10.117, 11.47, 13.971, 15.53, 18.417), END))
    lashes(head)
    whiskers(base, neck, face, words, END, name, dyes=("moonHair", "pewterHair"))


def nape(t):
    # When he looks up, gravity keeps the long hair sliding over the
    # shoulder blades instead of letting the tips swing into his skirt.
    chest, neck = listen(t)
    return max(-0.137, -0.927 * (chest[0] + neck[0]))


def two_men():
    standing(
        "Keeper",
        AT,
        pi,
        END,
        posture,
        support,
        "frostBrocade",
        "silver",
        "porter",
        portrait,
        hand_fit=settle,
        belt="moonFlax",
    )
    position, _ = support(-1, 0)
    for part in ("palm", "wrist bone"):
        fit_join(bpy.context.scene.objects["Keeper | arm -1 | " + part], position)
    face = silver_portrait(
        END,
        (0.537, 2.731, 4.131, 7.613, 9.731, 12.31, 14.531, 15.91, 19.113),
        wind=False,
        compensation=partial(temples, listen),
        support=nape,
    )
    standing(
        "Chen",
        CHEN,
        pi,
        END,
        listen,
        lambda s, t: lowered(s),
        "inkSatin",
        "silver",
        "porter",
        face,
        belt="night",
    )


def reliquary():
    m = Model("Keeper | sword case")
    x, y, z = BOX
    w = 0.241
    d = 0.179
    m.box("ebony", (x, y, z + RIM / 2), (w - 0.011, d - 0.007, RIM - 0.017))
    m.box("bronze", (x, y, z + 0.013), (w + 0.003, d + 0.001, 0.026))
    m.box("ink", (x, y, z + RIM - 0.013), (w, d, 0.026))
    for j in (0.037, 0.093, 0.27, 0.673, 0.931, 1.083):
        m.box("bronze", (x, y, z + j), (w + 0.002, d + 0.003, 0.013))
        m.box("gold", (x, y, z + j), (w + 0.003, d + 0.004, 0.0027))
    for s in (-1, 1):
        for v in (-1, 1):
            m.pole(
                "silver",
                (x + s * 0.113, y + v * 0.083, z + 0.03),
                (x + s * 0.113, y + v * 0.083, z + RIM - 0.019),
                0.0071,
                sides=9,
            )
        m.rim("gold", (x, y + s * 0.089, z + 0.727), 0.033, 0.0037, sides=41)
        m.cushion("jade", (x, y + s * 0.091, z + 0.727), (0.023, 0.011, 0.021), sides=17)
        for j in range(2):
            twine = []
            for k in range(37):
                t = k / 36
                a = 3.71 * t + pi * j
                twine.append((x + 0.031 * sin(a), y + s * 0.087, z + 0.71 - 0.37 * t))
            m.cable("bronze", twine, 0.00211, sides=7)
    m.build()
