"""A single, straight draw. The blade and the hollow scabbard start
coaxial. They cannot turn apart until the point has cleared the mouth.
"""

from math import cos, pi, sin, tau

import bpy
import numpy as np
from mathutils import Quaternion, Vector

from arm_ik import GRIP_WRIST, elbow
from company import fittings
from cylindrical_grip import carpal, fingers
from garment import smooth
from geometry import Model
from hand_join import fit_join
from palm_fit import tuck_tail
from shaft_hand import finger_weights, shaft_hand
from silver_drape import silver_portrait
from standing_cast import standing
from weight_sword import RADIUS

END = 20.0
AT = Vector((4.317, 13.41, 12.113))
AXIS = Vector((1, 0, 0))
TY = Vector((0, 1, 0))
TIP = 0.861
THROAT = -0.107
BEGIN = 1.137
CLEAR = 2.917
STILL = 5.137
STEEL = "Chen | Shenjiang"
SCABBARD = "Chen | scabbard"


def blade(m):
    """A broadening fuller bounded by two fine bevels in dark steel.
    No emissive finish on the cutting edge or the centre ridge."""
    prior = None
    for z, width in (
        (0.107, 1.0),
        (0.169, 0.997),
        (0.419, 0.951),
        (0.711, 0.807),
        (0.803, 0.703),
        (0.837, 0.431),
    ):
        ring = []
        for u, v in (
            (1, 0),
            (0.791, 0.413),
            (0.37, 0.77),
            (0.151, 0.631),
            (0, 1),
            (-0.151, 0.631),
            (-0.37, 0.77),
            (-0.791, 0.413),
            (-1, 0),
            (-0.791, -0.413),
            (-0.37, -0.77),
            (-0.151, -0.631),
            (0, -1),
            (0.151, -0.631),
            (0.37, -0.77),
            (0.791, -0.413),
        ):
            ring.append(m.point((0.01371 * width * u, 0.00491 * width * v, z)))
        if prior:
            for i in range(16):
                j = (i + 1) % 16
                metal = "silver" if i % 8 in (0, 7) else "blackSteel" if i % 8 in (2, 5) else "blade"
                m.face(metal, prior[i], prior[j], ring[j], ring[i])
        else:
            m.face("blade", *reversed(ring))
        prior = ring
    tip = m.point((0, 0, TIP))
    for i in range(16):
        m.face("silver", prior[i - 1], prior[i], tip)


def hilt(m):
    m.pole("ebony", (0, 0, -0.133), (0, 0, 0.109), RADIUS, sides=36)
    for j in range(7):
        for s in (-1, 1):
            z = s * (0.063 + 0.00531 * j)
            m.hoop("bronze" if j % 4 else "deepBand", (0, 0, z), RADIUS, 0.00113, sides=29)
    m.lathe(
        "blackSteel",
        (0, 0, 0),
        [(0.011, -0.166), (0.023, -0.157), (0.023, -0.137), (0.016, -0.133), (0.017, -0.12)],
        sides=32,
    )
    m.hoop("gold", (0, 0, -0.149), 0.023, 0.00157, sides=25)
    m.lathe(
        "bronze",
        (0, 0, 0.113),
        [(0.021, -0.017), (0.031, -0.007), (0.033, 0.003), (0.027, 0.011), (0.019, 0.014)],
        sides=28,
    )
    for s in (-1, 1):
        ridge = []
        for j in range(37):
            t = j / 36
            z = 0.109 + 0.017 * sin(4.731 * t) - 0.011 * t
            ridge.append((s * (0.013 + 0.091 * t), 0, z))
        m.cable("blackSteel", ridge, 0.011, sides=12, end_radius=0.007)
        for v in (-1, 1):
            m.cable("silver", [(x, 0.0091 * v, z) for x, y, z in ridge], 0.00113, sides=6)
        end = Vector(ridge[-1])
        m.rim("bronze", end + Vector((s * 0.003, 0, -0.011)), 0.0131, 0.0037, sides=28)
        m.cushion("jade", end + Vector((s * 0.003, 0, -0.011)), (0.0093, 0.0071, 0.0093), loops=6, sides=14)


def hollow(m):
    """The ferrule stays hollow right through the lip. A closed plug
    beyond the sheathed tip is a separate part of the wooden shell."""
    rings = []
    for r, z in (
        (0.01497, THROAT),
        (0.0187, THROAT),
        (0.0187, -0.093),
        (RADIUS, -0.081),
        (RADIUS, 0.087),
        (0.0191, 0.093),
        (0.0191, 0.593),
        (0.017, 0.617),
        (0.015, 0.617),
        (0.01497, 0.581),
    ):
        row = [m.point((r * cos(tau * i / 48), r * sin(tau * i / 48), z)) for i in range(48)]
        if rings:
            m.join(
                ("silver", "bronze", "bronze", "ebony", "bronze", "blackSteel", "bronze", "bronze", "ebony")[
                    len(rings) - 1
                ],
                rings[-1],
                row,
            )
        rings.append(row)
    m.join("ebony", rings[-1], rings[0])
    m.pole("ebony", (0, 0, 0.617), (0, 0, 0.643), 0.017, 0.013, sides=32)
    for h in (0.106, 0.117, 0.53, 0.537, 0.581, 0.599):
        m.hoop("bronze", (0, 0, h), 0.019, 0.0017, sides=29)
    for k in range(4):
        seam = []
        for j in range(81):
            t = j / 80
            a = k * pi / 2 + 0.131 * sin(6.37 * t) + 0.171 * cos(13.31 * t)
            seam.append((0.019 * cos(a), 0.019 * sin(a), 0.127 + 0.391 * t))
        m.cable("bronze", seam, 0.00091, sides=6)


def carried(s, palm):
    m = Model(STEEL if s < 0 else SCABBARD)
    if s < 0:
        hilt(m)
        blade(m)
    else:
        hollow(m)
    m.points = [tuple(Vector(pt) - GRIP_WRIST) for pt in m.points]
    return m


def spread(s, t):
    out = smooth(BEGIN, CLEAR, t)
    rest = smooth(3.17, STILL, t)
    return 0.491 + 2.331 * out - (2.139 if s > 0 else 2.183) * rest


def grip(s, t):
    draw = smooth(BEGIN, CLEAR, t)
    up = smooth(CLEAR, 3.971, t)
    settle = smooth(3.937, STILL, t)
    if s < 0:
        x = -0.137 - 0.377 * draw + 0.021 * up + 0.18 * settle
        y = -0.433 - 0.106 * up + 0.042 * settle
        z = 1.17 + 0.167 * up - 0.017 * settle
        pitch = 0.0
    else:
        x = 0.121 + 0.397 * draw - 0.025 * up - 0.081 * settle
        y = -0.433 + 0.117 * up + 0.107 * settle
        z = 1.17 - 0.037 * up - 0.107 * settle
        pitch = 1.371 * smooth(3.437, STILL, t)
    roll = -1.137 + 0.411 * draw - (0.341 if s > 0 else 0.597) * smooth(2.91, 4.937, t)
    rotate = Quaternion(TY, pi / 2 + pitch) @ Quaternion((0, 0, 1), roll)
    centre = Vector((x, y, z))
    return centre + rotate @ GRIP_WRIST, rotate


def hands(label, s, role):
    m = shaft_hand(label + " | palm", s, GRIP_WRIST)
    tuck_tail(m, GRIP_WRIST)
    fit = fittings(role)
    points = fit["hand"]
    weights = finger_weights(points, fit["knuckles"], fit["fingers"])
    pose = fingers(np.asarray(m.points), points, weights, 0.0, RADIUS)
    axes = []
    for t in np.linspace(0, STILL, 43):
        wrist, q = grip(s, float(t))
        joint = elbow(Vector((s * 0.179, 0, 1.325)), wrist, Vector((s * spread(s, t), 0.17, -1.24)))
        axes.append(np.asarray(q.inverted() @ (wrist - joint).normalized()))
    mirror = np.array((1, 1, s))
    axis = np.mean(axes, axis=0) * mirror
    if s > 0:
        # Let the ulnar side roll under the scabbard as the mouth
        # turns down. Keep the five support patches in place.
        axis[2] -= 0.081
    m.points = list(map(tuple, carpal(pose * mirror, points, axis) * mirror))
    return m


def swordsman(*, origin=AT, yaw=0.0, stroke=lambda t: t):
    """Keep the blade, carpus and elbow on the same progress curve."""

    def reach(side, t):
        return grip(side, stroke(t))

    face = silver_portrait(END, (0.931, 3.413, 10.713, 16.317), wind=False, compensation=lambda t: -0.219)
    standing(
        "Chen",
        origin,
        yaw,
        END,
        lambda t: ((0, 0, 0), (0, 0, 0)),
        reach,
        "inkSatin",
        "silver",
        "porter",
        face,
        belt="night",
        prop=carried,
        hand_fit=hands,
        outward=lambda s, t: spread(s, stroke(t)),
        turnback=0.061,
    )
    for side in (-1, 1):
        wrist, _ = reach(side, 0)
        for part in ("palm", "wrist bone"):
            fit_join(bpy.context.scene.objects[f"Chen | arm {side:+} | {part}"], wrist)
