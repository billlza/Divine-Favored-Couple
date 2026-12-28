"""A half question, two small nods and the interrupted rejoinder."""

from functools import partial
from math import sin

from garment import smooth
from jiange_house import arm_path, hand_pose, lowered
from mathutils import Vector
from movement import clip
from plum_dress import embroidery, hair
from quiet_nods import interrupt
from standing_cast import close_face, standing

END = 10.0
Z = 6.37
BASE = Vector((3.73, 6.131, Z))
MEI = BASE + Vector((0.139, 0.739, 0.0))
YAW = -0.174


def reaction(t):
    lean = smooth(0.45, 1.39, t) * (1.0 - smooth(1.51, 2.86, t))
    # She points immediately before Qingran covers her mouth. Let the
    # head recoil with the fingers and come to rest during the hold.
    point = smooth(3.42, 4.14, t)
    protest = point * (1.0 - smooth(4.371, 5.117, t))
    retreat = smooth(5.31, 5.62, t)
    ease = smooth(7.33, 9.77, t)
    breath = 0.009 * sin(2.71 * t) * (1.0 - smooth(3.91, 4.61, t))
    chest = (
        0.053 + 0.094 * lean + 0.167 * point - 0.063 * retreat - 0.116 * ease + breath,
        -0.039 * lean + 0.017 * protest,
        0.028 * protest,
    )
    neck = (
        -0.087 - 0.174 * lean - 0.197 * point - 0.092 * protest + 0.067 * retreat + 0.174 * ease,
        0.058 * lean + 0.051 * protest + 0.083 * ease,
        0.017 + 0.063 * lean + 0.017 * point - 0.116 * ease,
    )
    return chest, neck


def point_arm(s, t):
    if s == -1:
        mark = hand_pose(s, 0.215, -0.417, 1.362, (0.19, -0.796, 0.53), (0.97, 0.041, -0.11))
        up = hand_pose(s, 0.217, -0.384, 1.279, (0.281, -0.841, 0.537))
        return arm_path(
            s, t, [(3.21, lowered(s)), (3.72, up), (4.057, mark), (4.68, mark), (5.171, up), (5.941, lowered(s))]
        )
    turn = hand_pose(s, 0.526, 0.141, 1.059, (0.379, -0.367, 0.821), (-0.863, -0.461, -0.191))
    return arm_path(s, t, [(3.16, lowered(s)), (4.69, turn), (8.43, turn), (9.72, lowered(s))])


def shumei():
    words = (
        (0.397, 0.183, 0.43),
        (20 / 24, 0.213, 0.0),
        (1.177, 0.141, 0.71),
        (1.361, 0.121, 0.53),
        (3.437, 0.257, 0.47),
        (97 / 24, 0.256, 1.0),
        (4.321, 0.18, 0.73),
        (4.639, 0.157, 0.88),
        (4.891, 0.116, 0.93),
        (5.153, 0.131, 0.67),
    )
    brows = (
        (0, 0.19),
        (0.46, 0.53),
        (1.35, 0.93),
        (2.53, 0.433),
        (3.91, 1.0),
        (5.38, 0.83),
        (5.79, 0.143),
        (8.4, 0.33),
        (END, 0.13),
    )
    portrait = close_face(
        END,
        (1.517, 3.151, 5.414, 7.121, 9.411),
        skin=(0.671, 0.423, 0.321),
        words=words,
        brows=brows,
        open_mouth=True,
        hairstyle=partial(hair, end=END, reaction=reaction),
    )
    standing(
        "Mei",
        MEI,
        YAW,
        END,
        reaction,
        point_arm,
        "plumGauze",
        "plumBorder",
        "dyer",
        portrait,
        pointing=-1,
        belt="deepBand",
        adornments=embroidery,
    )


def cast():
    clip(END, BASE + Vector((0.089, 0.371, 1.311)), 9, still=6.21)
    shumei()
    interrupt(BASE, END)
