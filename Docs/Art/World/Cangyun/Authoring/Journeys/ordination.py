"""The two practitioners remember a light above a blank jade tablet.
Only the audience sees the scene as a whole. No runes appear to them.
"""

from dataclasses import replace
from math import cos, sin, tau

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from court_dress import lashes, mistress, neckline
from garment import smooth
from jade_players import moment
from jiange_house import eyes, hand_pose, lowered
from offering import finery
from palm_fit import blend
from seated_portrait import Portrait, heads
from standing_cast import standing

FLOOR = 8.117
Z = 8.31
YU = Vector((4.047, 13.253, Z))
FEN = Vector((6.23, 13.277, Z))
STONE = Vector((5.117, 12.137, Z + 0.931))
END = 19.0


def initiate(name, role, base, neck, h):
    face = Portrait(name, role, base, h, iris="irisGlaze")
    face.pattern = replace(face.pattern, skin=(0.457, 0.237, 0.151), hair=(0.043, 0.031, 0.023))
    heads.build(face, beard=False, headwear=False, shaven=True)
    face.attach(neck, eyes((1.21, 4.737, 6.31, 8.71, 11.117, 12.41, 14.17, 17.713), END))
    lashes(face)


def beads(m, skirt, coat, edge):
    """Lay the front of the string on the finished robe. Resample by
    length to leave small, regular gaps even over the crossed collar."""
    neckline(m, coat, edge)
    surface = BVHTree.FromPolygons(m.points, m.faces)
    guide = []
    for i in range(241):
        a = tau * i / 240
        y = cos(a)
        x = 0.117 * sin(a)
        drop = max(0, y)
        z = 1.419 - 0.273 * drop**1.51 + 0.017 * max(0, -y)
        if drop < 0.47:
            depth = -0.14 * y
        else:
            hit = surface.ray_cast((x, -0.26, z), (0, 1, 0), 0.31)[0]
            if hit is None:
                raise ValueError("String has no support on the robe")
            depth = min(hit.y - 0.014, -0.139 * y)
            depth = -0.14 * y + (depth + 0.14 * y) * smooth(0.47, 0.733, drop)
        guide.append([x, depth, z])
    p = np.asarray(guide)
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    u = np.linspace(0, arc[-1], 55)[:-1]
    pts = np.stack([np.interp(u, arc, axis) for axis in p.T], axis=1)
    m.cable("boundBraid", pts, 0.00191, sides=6, closed=True)
    for i, pt in enumerate(pts):
        size = 0.00897 if i % 9 else 0.00947
        m.cushion("ebony" if i % 9 else "gold", pt, (size,) * 3, loops=7, sides=11)
    foot = Vector(pts[0])
    m.pole("gold", foot, foot + Vector((0, -0.001, -0.041)), 0.00137, sides=8)
    m.cushion("jade", foot + Vector((0, -0.003, -0.027)), (0.011, 0.011, 0.014), loops=8, sides=13)


def look(s, t):
    turn = moment(t, 0.731, 2.417, 4.37, 6.17)
    if s < 0:
        lift = moment(t, 6.47, 8.471, 14.731, 18.31)
        focus = moment(t, 2.313, 4.713, 6.173, 7.31)
    else:
        lift = moment(t, 10.47, 12.337, 15.13, 18.11)
        focus = moment(t, 5.33, 9.71, 10.61, 12.13)
    breath = 0.0097 * sin(2.03 * t + 1.31 * s)
    return (
        (0.031 + 0.08 * focus - 0.114 * lift + breath, 0.017 * s, s * (0.033 - 0.07 * turn)),
        (
            0.271 + 0.091 * focus - 0.687 * lift - 0.037 * turn + breath,
            0.031 * s * (1 - lift),
            s * (0.071 + 0.091 * turn - 0.114 * lift),
        ),
    )


def gesture(s, t, *, owner):
    down = lowered(s)
    if s == owner:
        return down
    reach = moment(t, 1.37, 3.317, 4.31, 6.71) if owner < 0 else moment(t, 6.171, 8.73, 10.317, 12.73)
    point = hand_pose(s, 0.247, -0.473, 1.131, (-s * 0.417, -0.73, -0.531), (0.13 * s, 0.31, 0.937))
    return blend(down, point, reach)


def cast():
    face = mistress(
        eyes((0.873, 3.31, 5.117, 6.413, 9.171, 13.137, 15.313, 18.137), END), END, lambda t: look(-1, t)[1]
    )
    standing(
        "Yuyao",
        YU,
        0.731,
        END,
        lambda t: look(-1, t),
        lambda s, t: gesture(s, t, owner=-1),
        "keeperSilk",
        "gold",
        "mender",
        face,
        belt="teal",
        adornments=finery,
        pointing=1,
    )
    standing(
        "Fenye",
        FEN,
        -0.731,
        END,
        lambda t: look(1, t),
        lambda s, t: gesture(s, t, owner=1),
        "ochreSilk",
        "gold",
        "porter",
        initiate,
        belt="mulberry",
        adornments=beads,
        pointing=-1,
    )
