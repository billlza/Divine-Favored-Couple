"""Voices take shape around the cat. Human profiles on coiled bodies.

All directions are relative to the listener. The section of floor is
an image of the interior world, with no physical gate or destination.
"""

from math import atan2, cos, sin, tau
from random import Random

from alert_cat import CLOCK
from company import fittings
from felines import ZERO, rigid, world
from geometry import Model, light
from mathutils import Vector
from movement import joint
from tide_voices import beat

AT = (4.61, 6.11, 1.71)
SCALE = 0.897
GATHER = (
    (-5.073, 1.377, 2.731, 0.71),
    (-5.771, 11.073, 3.417, 2.73),
    (9.431, 12.71, 4.17, 5.57),
    (5.971, -2.971, 2.917, 7.13),
    (9.371, 3.617, 2.837, 9.31),
    (4.77, 15.813, 2.513, 15.73),
    (10.317, 8.117, 2.273, 17.37),
)


def ghost(kind, size):
    """Use the human mesh at the end of the neck, including its lips
    and ear rims. Narrow the jaw where it merges into the coils.
    """
    m = Model("Voice | face " + str(kind))
    role = ("mender", "dyer", "porter")[kind % 3]
    shape = fittings(role)
    width = 1 + .193 * cos(kind * 2.37)
    for x, y, h in shape["head"]:
        chin = 0.53 + 0.47 * min(1, max(0, (h + 0.167) / 0.071))
        m.point((x * width * 2.61 * chin, (y - 0.059) * 2.53 * chin, 2.791 * h))
    for row in shape["quads"]:
        m.smooth.append(len(m.faces))
        m.face("coilShadow", *row)
    for side in (-1, 1):
        x = side * 0.0781 * width
        m.cushion("callingEye", (x, -0.189, 0.003), (0.0327, 0.0311, 0.0143), sides=17, loops=9)
        m.cushion("coilShadow", (x, -0.219, 0.003), (0.0073, 0.0047, 0.0131), sides=11, loops=7)
        for j in range(7):
            arc = []
            for i in range(17):
                t = i / 16
                arc.append((side * (0.167 + 0.147*t + 0.059*sin(t*7.13 + j)),
                            0.017 + t * (0.47 + 0.091*j), 0.037 + 0.031*j + 0.139*sin(4.19*t) - t*t*0.381))
            m.cable("coilShadow", arc, 0.039 - 0.0021*j, sides=9, end_radius=0.0017)
    for i, (_, _, z) in enumerate(m.points):
        m.chart[i] = (GATHER[kind][3], -z * size)
    return m


def spine(u, phase):
    v = (1 - u)
    return Vector((0.203*v*sin(13.7*u + phase),
                   0.63*v + 0.179*v*cos(9.731*u + phase), -1.173 + 1.123*u))


def serpent(k, x, y, size, cue):
    root = (x, y, AT[2])
    yaw = atan2(AT[0] - x, y - AT[1])
    phase = k * 1.871
    base = Vector(root) + Vector((0, 0, size * 0.913))
    body = Model(f"Voice | serpent {k}")
    points = [spine(j/64, phase) for j in range(65)]
    body.cable("coilShadow", points, 0.201, sides=23, end_radius=0.131)
    for side in (-1, 1):
        for j in range(17):
            u = 0.17 + 0.037 * j
            start = spine(u, phase)
            dx = 0.177 - 0.021*u
            spine_tip = start + Vector((side * 0.537, 0.157, -0.141))
            body.cable("coilShadow", [start, start + Vector((side*dx, 0, 0.013)), spine_tip],
                       0.033, sides=7, end_radius=0.0013)
    for i, (_, _, z) in enumerate(body.points):
        body.chart[i] = (cue, -z * size)
    # A low centre of rotation keeps the foot embedded during a call.
    def rise(t):
        return beat(t, cue - 0.47, cue + 0.117, cue + 0.47, cue + 1.73)

    keys = []
    for t in CLOCK:
        swing = 0.131 * sin(1.371*t + phase) + 0.103 * rise(t)
        keys.append((t, (0, 0, 0.207*rise(t)), (swing*cos(yaw), swing*sin(yaw), 0.113*sin(t + k))))
    trunk = joint(f"Voice {k} | coil", root, keys)
    rigid(body, base, yaw, size, trunk)
    pivot = world(base, yaw, size, (0, 0, -0.131))
    keys = []
    for t in CLOCK:
        bow = 0.159 + 0.13 * rise(t) + 0.057 * sin(t * 2.317 + k)
        keys.append((t, ZERO, (bow*cos(yaw), bow*sin(yaw), 0.137*sin(1.231*t + phase))))
    face = joint(f"Voice {k} | face", pivot, keys, parent=trunk)
    rigid(ghost(k, size), base, yaw, size, face)


def sea():
    rng = Random("Questions in darkness")
    bed = Model("Chorus | reflected paths")
    bed.panel("darkPool", (0, 1, AT[2] - 0.13), (78, 101, 0.26), spacing=0.617)
    for x in (-1, 1):
        for j in range(9):
            d = -36.17 + j*8.31
            for k in range(11):
                y = d + rng.uniform(-3.71, 3.71)
                a = x * rng.uniform(7.913, 33.73)
                h = rng.uniform(3.17, 17.31)
                r = rng.uniform(0.47, 2.913)
                phase = rng.random() * tau
                spine_points = []
                for i in range(31):
                    u = i/30
                    angle = phase + 8.731*u
                    spine_points.append((a + r * cos(angle), y + r * sin(angle), h*u))
                bed.cable("ink", spine_points, 0.471*r, end_radius=0.031, sides=9)
    bed.build()
    for k, (x, y, size, cue) in enumerate(GATHER):
        serpent(k, x, y, size, cue)
    light("Chorus | reflected ice", (2.13, 4.373, 4.731), 23.7, color=(0.53, 0.731, 1.231), landmark=True)
    light("Chorus | warm rim", (5.937, 6.273, 3.73), 17.71, color=(1.31, 0.337, 0.101), landmark=True)
    light("Chorus | side", (3.671, 7.811, 3.171), 9.131, color=(0.237, 0.71, 0.971), landmark=True)
    for k, (x, y, size, _) in enumerate(GATHER):
        light(f"Caller | {k}", (x + 0.313, y - 0.77, AT[2]+size+1.13), 4.71,
              color=(0.617, 0.773, 1.317))
