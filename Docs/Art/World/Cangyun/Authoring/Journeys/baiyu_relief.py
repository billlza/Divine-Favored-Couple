"""Baiyu hears the request. One palm reaches the upper fold of the
robe, the other keeps the Yang mirror level as she lowers her gaze.
"""

from math import atan2, cos, pi, sin, tau

import bpy
from arm_ik import GRIP_WRIST, UP
from jade_search import MIRROR
from jade_search import frame as mirror_frame
from jiange_house import lowered
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree
from mirror_cast import grip_mesh, seat
from palm_fit import fit, frame, glove, rest_surface, sample
from recollection import H
from standing_cast import HIPS, close_face, standing
from tide_voices import END, beat, say

YUN = Vector((3.991, 15.513, H - 0.00571))
YAW = -0.137
CHEST = (4.37, 4.83)
LOOK = (10.37, 13.17)


def breath(t):
    hear = beat(t, 0.391, 1.117, 1.731, 2.713)
    exhale = beat(t, 3.71, 5.17, 6.313, 7.931)
    lift = beat(t, 7.131, LOOK[0], LOOK[1], 15.713)
    think = beat(t, 14.371, 16.217, 17.137, 19.313)
    return (
        (0.017 - 0.097 * hear + 0.093 * exhale + 0.09 * lift + 0.011 * sin(1.917 * t),
         -0.037 * hear + 0.037 * exhale, -0.131 * lift + 0.093 * think),
        (0.071 - 0.073 * hear + 0.13 * exhale + 0.171 * lift - 0.137 * think,
         0.077 * exhale - 0.031 * lift, 0.171 * hear - 0.271 * lift + 0.431 * think),
    )


def hold(t):
    up = beat(t, 7.317, LOOK[0], LOOK[1], 16.317)
    p = YUN + Vector((-0.331 + 0.063 * up, -0.389 - 0.051 * up, 0.943 + 0.307 * up))
    return seat(p, YUN, HIPS, YAW, breath(t)[0], -1, 0.179, Vector((-1.13, 0.17, -1.237)))


def sun_inlay(m, centre):
    """Convex face with its own chart. The radial polishing marks must
    turn with the hand and the reflection must stay tied to the sky.
    """
    axis = Vector((1, 0, 0))
    radius, count = 0.117, 131

    def point(u, a):
        y, z = u * cos(a), u * sin(a)
        depth = 0.01437 + 0.00317 * (1 - u * u)
        pos = centre + Vector((-depth, radius * y, radius * z))
        return m.top_origin(pos, 0.5 * (1 + y), 0.5 * (1 + z))

    origin = point(0, 0)
    previous = []
    for j in range(1, 17):
        loop = [point(j / 16, -tau * i / count) for i in range(count)]
        if previous:
            m.band("yangSilver", loop + loop[:1], previous + previous[:1], smooth=True)
        else:
            for i in range(count):
                m.smooth.append(len(m.faces))
                m.face("yangSilver", origin, loop[i - 1], loop[i])
        previous = loop
    # The two sides of the mirror appear in distinct beats of the lift.
    back = centre + axis * 0.016
    for r in (0.023, 0.029, 0.079, 0.107, 0.119, 0.131):
        m.rim("gold" if r < 0.09 else "ebony", back, r, 0.00151, angle=pi / 2, sides=117)
    m.cushion("jade", back, (0.007, 0.021, 0.021), loops=13, sides=29)
    for i in range(16):
        a = tau * i / 16
        path = []
        for j in range(25):
            t = tau * j / 24
            r = 0.056 + 0.023 * cos(t)
            theta = a + 0.17 * sin(t)
            path.append(back + Vector((0.0013, r * cos(theta), r * sin(theta))))
        m.cable("gold", path, 0.00157, sides=7)
        loc = back + Vector((0, 0.093 * cos(a), 0.093 * sin(a)))
        m.rim("ebony", loc, 0.0113, 0.0017, angle=pi / 2, sides=23)
        m.cushion("jade", loc, (0.00371, 0.0071, 0.0071), loops=6, sides=11)


def mirror(side, palm):
    if side > 0:
        return None
    m = mirror_frame()
    sun_inlay(m, MIRROR)
    # Aim the polished side back at the reader. The grip is 213 mm
    # below the centre. The same hook is present as on the earlier visit.
    _, pose = hold(11)
    turn = Quaternion(UP, YAW + breath(11)[0][2]) @ pose
    normal = turn @ Vector((-1, 0, 0))
    orient = Quaternion(UP, 1.043 - atan2(normal.y, normal.x))
    offset = MIRROR - UP * 0.213
    m.points = [tuple(orient @ (Vector(v) - offset) - GRIP_WRIST) for v in m.points]
    return m


def pat(palm, direction, chest):
    # A fitted palm pad can clear the cloth at every vertex and still
    # catch a raised seam between two fingers. Seat the actual triangles.
    tip, q = fit(palm, direction, -0.011, 1.341, chest, clearance=0.0)
    points = [tip + q @ Vector(p) for p in palm.points]

    def touches(distance):
        shift = Vector((0, -distance, 0))
        surface = BVHTree.FromPolygons([p + shift for p in points], palm.faces)
        return bool(surface.overlap(chest))

    low, high = -0.0017, 0.023
    if not touches(low) or touches(high):
        raise ValueError("No unique approach to the bodice")
    for _ in range(12):
        middle = 0.5 * (low + high)
        if touches(middle):
            low = middle
        else:
            high = middle
    return tip - Vector((0, high + 0.00041, 0)), q


def relief():
    path = []

    def fitting(label, side, role):
        if side < 0:
            return grip_mesh(label, side)
        palm = glove(label, side, role=role)
        chest = rest_surface(bpy.context.scene.objects["Baiyu"], Vector())
        direction = frame((-0.831, 0.117, 0.37), (0.113, 1, -0.073))
        touch, rotation = pat(palm, direction, chest)
        away = (touch - Vector((0, 0.097, 0.073)), rotation)
        raised = (touch - Vector((0, 0.071, -0.031)), rotation)
        path.extend(((0, lowered(1)), (1.171, lowered(1)), (3.171, away), (3.917, raised),
                     (CHEST[0], (touch, rotation)), (CHEST[1], (touch, rotation)), (5.513, raised),
                     (6.731, away), (8.817, lowered(1)), (END, lowered(1))))
        return palm

    def arms(s, t):
        return hold(t) if s < 0 else sample(path, t)

    face = close_face(
        END, (0.713, 2.177, 3.31, 4.73, 5.113, 7.31, 9.417, 11.137, 13.831, 15.93, 18.77),
        skin=(0.53, 0.317, 0.237), formal=True, open_mouth=True, smile=True,
        words=say((23, (0.37, 0.817, 0.271, 0.93, 0.311, 0.73, 0)),
                  (102, (0.371, 0.913, 1, 0.351, 0.0)), (374, (0.217, 0.073, 0))),
        brows=((0, 0.187), (1.137, 1.0), (2.113, 0.73), (4.717, 0.13), (7.31, 0.37),
               (11.171, -0.113), (12.117, -0.317), (14.13, 0.071), (16.13, 0.63), (END, 0.213)),
    )
    standing("Baiyu", YUN, YAW, END, breath, arms, "peacockCloth", "silver", "dyer", face,
             hand_fit=fitting, prop=mirror, outward=1.13)
