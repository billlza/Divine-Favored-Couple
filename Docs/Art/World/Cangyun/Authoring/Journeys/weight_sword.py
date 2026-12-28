"""Zhang Mengchu leans on a planted straight sword. Solve the hand in the breathing torso's space."""

from math import cos, sin, tau

import numpy as np
from mathutils import Euler, Vector

from arm_ik import GRIP_WRIST
from company import fittings
from cylindrical_grip import BRACED_AXIS, carpal, fingers
from geometry import Model
from palm_fit import glove, tuck_tail
from shaft_hand import finger_weights, shaft_hand
from standing_cast import HIPS

TIP = Vector((0.271, -0.397, 0.00031))
SPAN = 1.1273
RADIUS = 0.0167


def shoulder(m):
    """A worked bronze guard with raised scrolls and a narrow jade inset."""
    for s in (-1, 1):
        wing = []
        for i in range(18):
            t = i / 17
            wing.append((s * (0.011 + 0.053 * t), 0, -0.123 - 0.011 * sin(t * 4.13) + 0.013 * t))
        m.cable("bronze", wing, 0.0071, sides=8)
        for side in (-1, 1):
            m.cable("silver", [(x, side * 0.0067, z) for x, _, z in wing], 0.00093, sides=5)
        x, _, z = wing[-1]
        stem = []
        for i in range(26):
            t = i / 25
            r = 0.011 - 0.007 * t
            a = tau * (0.251 - 1.17 * t)
            stem.append((x + s * r * cos(a), 0, z - 0.011 + r * sin(a)))
        m.cable("bronze", stem, 0.00243, sides=7)
        m.cushion("jade", (s * 0.022, 0, -0.123), (0.011, 0.0111, 0.009), sides=10)
    m.lathe(
        "bronze",
        (0, 0, -0.119),
        [(0.013, -0.024), (0.022, -0.016), (0.025, 0), (0.023, 0.01), (0.016, 0.017)],
        sides=20,
    )


def blade(m):
    """A diamond section and two recessed channels converge at one tip."""
    last = None
    for z, r in (
        (-0.128, 1.0),
        (-0.183, 1.0),
        (-0.271, 0.98),
        (-0.791, 0.79),
        (-1.013, 0.65),
        (-1.069, 0.49),
        (-1.109, 0.19),
    ):
        xy = (
            (0.023, 0),
            (0.018, 0.0031),
            (0.009, 0.0031),
            (0.0061, 0.0024),
            (0, 0.0041),
            (-0.0061, 0.0024),
            (-0.009, 0.0031),
            (-0.018, 0.0031),
            (-0.023, 0),
        )
        xy = xy + tuple((x, -y) for x, y in reversed(xy[1:-1]))
        ring = [m.point((r * x, r * y, z)) for x, y in xy]
        if last:
            for i in range(16):
                metal = "silver" if i % 8 in (0, 7) else "blackSteel" if i % 8 in (2, 5) else "blade"
                j = (i + 1) % 16
                m.face(metal, last[j], last[i], ring[i], ring[j])
        else:
            m.face("blade", *ring)
        last = ring
    tip = m.point((0, 0, -SPAN))
    for i in range(16):
        m.face("silver", last[(i + 1) % 16], last[i], tip)


def sword():
    m = Model("Zhang | resting blade")
    blade(m)
    shoulder(m)
    m.pole("ebony", (0, 0, -0.107), (0, 0, 0.151), RADIUS, sides=36)
    for side in (-1, 1):
        for j in range(8):
            z = side * (0.061 + 0.0053 * j)
            m.hoop("bronze" if j % 5 == 1 else "deepBand", (0, 0, z), RADIUS, 0.00137, sides=19)
    m.lathe(
        "bronze",
        (0, 0, 0.133),
        [
            (0.014, -0.031),
            (0.016, -0.027),
            (0.017, -0.017),
            (0.021, 0),
            (0.018, 0.013),
            (0.013, 0.021),
            (0.007, 0.023),
        ],
        sides=24,
    )
    m.cushion("jade", (0, 0, 0.153), (0.011, 0.011, 0.0091), sides=13)
    m.points = [tuple(Vector(pt) - GRIP_WRIST) for pt in m.points]
    return m


def palms(label, side, role):
    if side < 0:
        return glove(label, side, role=role)
    m = shaft_hand(label + " | palm", side, GRIP_WRIST)
    tuck_tail(m, GRIP_WRIST)
    spec = fittings(role)
    weights = finger_weights(spec["hand"], spec["knuckles"], spec["fingers"])
    curl = fingers(np.asarray(m.points), spec["hand"], weights, 0.0, RADIUS)
    m.points = list(map(tuple, carpal(curl, spec["hand"], BRACED_AXIS)))
    return m


def brace(lean, t):
    """Gradient of the lean never translates the blade tip."""
    settle = sin(3.17 * t) * 0.004 + sin(14.1 * t) * 0.0019
    shaft = Euler(
        (-0.057 + settle, -0.16 + 0.013 * sin(1.71 * t), -1.236 + 0.018 * sin(2.137 * t))
    ).to_quaternion()
    inverse = Euler(lean).to_quaternion().inverted()
    centre = TIP + shaft @ Vector((0, 0, SPAN))
    wrist = centre + shaft @ GRIP_WRIST
    return HIPS + inverse @ (wrist - HIPS), inverse @ shaft
