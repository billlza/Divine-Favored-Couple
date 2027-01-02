"""Ren's single-edged black blade. The exposed steel line follows the
curved cutting edge; the back is thicker and has an inlaid brass stop.
The drawing hand stays in the wrist space used by the braced grip.
"""

from math import cos, pi, sin, tau

from arm_ik import GRIP_WRIST
from garment import smooth
from geometry import Model
from mathutils import Euler, Quaternion, Vector
from standing_cast import HIPS
from weight_sword import RADIUS

WEAPON = "Ren Wuchang | black saber"
SPAN = 0.793
MOUTH = 0.117
START = Vector((0.287, -0.471, 1.063))


def section(v):
    """Fuller, spine and a worked bevel. The curve rises toward the
    back over the last third of the edge, well below the hand guard.
    """
    a = -0.013 * v**3
    taper = 1 - 0.937 * v**17
    scale = 1 + 0.351 * sin(v * 2.713)
    return [
        (x * taper * scale + a, y * taper, -MOUTH - v * (SPAN - MOUTH))
        for x, y in (
            (-0.0133, -0.0037), (-0.01, -0.0041), (-0.008, -0.0027), (-0.003, -0.0031),
            (0.001, -0.0037), (0.009, -0.0019), (0.0137, 0), (0.009, 0.0019),
            (0.001, 0.0037), (-0.003, 0.0031), (-0.008, 0.0027), (-0.01, 0.0041), (-0.0133, 0.0037)
        )
    ]


def edge(m):
    previous = None
    for j in range(39):
        ring = [m.point(v) for v in section(j / 38)]
        if previous is None:
            m.face("blackSteel", *ring)
        else:
            for i in range(len(ring)):
                pigment = "silver" if i in (6, 7) else "blade" if i in (0, 2, 11) else "blackSteel"
                m.face(pigment, previous[i-1], ring[i-1], ring[i], previous[i])
        previous = ring
    m.face("silver", *reversed(ring))


def hilt(m):
    m.pole("ebony", (0, 0, -0.081), (0, 0, 0.151), RADIUS, sides=36)
    m.lathe("bronze", (0, 0, -MOUTH), [
        (0.016, -0.011), (0.017, 0.009), (0.021, 0.017), (0.023, 0.033), (0.016, 0.041)
    ], sides=33)
    m.cushion("blackSteel", (0, 0, -0.093), (0.057, 0.034, 0.0097), loops=7, sides=27)
    m.cable("bronze", [(0.055 * cos(a * tau / 36), 0.033 * sin(a * tau / 36), -0.093)
                        for a in range(36)], 0.0019, sides=8, closed=True)
    for s in (-1, 1):
        scroll = []
        for k in range(24):
            t = k / 23
            scroll.append((s * (0.017 + t * 0.049), 0, -0.093 + s * t * t * 0.017))
        m.cable("bronze", scroll, 0.0037, end_radius=0.0071, sides=9)
    for i in range(9):
        z = 0.071 + i * 0.0071
        m.hoop("bronze" if i in (1, 8) else "inkSatin", (0, 0, z), RADIUS, 0.0013, sides=25)
    m.hoop("bronze", (0, 0, -0.069), RADIUS, 0.0017, sides=27)
    m.lathe("blackSteel", (0, 0, 0.146), [
        (0.016, -0.017), (0.021, -0.007), (0.019, 0.007), (0.011, 0.013)
    ], sides=27)
    m.hoop("bronze", (0, 0, 0.151), 0.0197, 0.00137, sides=27)
    m.rim("bronze", (0, 0, 0.173), 0.021, 0.0031, angle=pi / 2, sides=29)


def saber(side, palm):
    if side < 0:
        return None
    m = Model(WEAPON)
    edge(m)
    hilt(m)
    m.points = [tuple(Vector(v) - GRIP_WRIST) for v in m.points]
    return m


def draw(t):
    """The tip is constrained along its insertion axis until it clears
    the shell. Then the wielder brings the saber to his side."""
    rise = smooth(5.317, 10.331, t)
    twist = smooth(9.113, 11.73, t)
    settle = smooth(10.73, 14.713, t)
    grip = START + Vector((
        0.117 * twist + 0.019 * settle,
        0.037 * twist + 0.237 * settle,
        0.343 * rise - 0.479 * settle + 0.011 * sin(t * 2.31) * settle,
    ))
    axis = Quaternion((0, 1, 0), -0.771 * twist - 0.073 * settle)
    shaft = axis @ Quaternion((0, 0, 1), -1.237 + 0.357 * twist)
    return grip, shaft


def attached(chest, t):
    grip, rotation = draw(t)
    wrist = grip + rotation @ GRIP_WRIST
    inverse = Euler(chest).to_quaternion().inverted()
    return HIPS + inverse @ (wrist - HIPS), inverse @ rotation
