"""A single fluted porcelain bottle passes from the supporting hand
to the long-neck grip, rises for inspection and returns the same way.
It inclines towards Chen only during inspection. Distances are metres in the authoring scene.
"""

from math import cos, pi, sin, tau

from arm_ik import FORWARD, UP
from garment import smooth
from geometry import Model
from jade_bottle import PROFILE
from mathutils import Quaternion, Vector
from movement import FPS, bind, joint
from palm_fit import frame, glove

GROUND = 13.73
END = 20
TIMES = tuple(i / FPS for i in range(round(END * FPS) + 1))
FIRST = 5.5
SECOND = 9.5
ZERO = (0.0, 0.0, 0.0)
CHEN = Vector((3.97, -0.113, GROUND - 0.00271))
WANG = Vector((3.97, 1.017, GROUND - 0.00571))
SU = Vector((5.671, 0.413, GROUND - 0.00571))

# The grip contacts the neck below the slightly narrower opening. Leave a
# 14 mm bore so the 13 mm pellet fits through the real rolled ceramic rim.
LIP = 0.184
NECK = 0.129
SEAT = 0.157
RADIUS = 0.0144
PELLET = 0.0065
TITLE = "Gift | porcelain"
TRANSFER = Vector((3.724, 0.447, GROUND + 1.137))
REST = Vector((3.719, 0.731, GROUND + 0.917))
READ = Vector((3.937, 0.327, GROUND + 1.217))
TAKE = 11.375
GIVE = 16.875
SUPPORT = frame(FORWARD, UP)


def shape():
    mug = Model(TITLE)
    profile = (
        *PROFILE[:9],
        (0.027, 0.066),
        (0.0187, 0.073),
        (0.0157, 0.077),
        (RADIUS, 0.081),
        (RADIUS, 0.166),
        (0.0137, 0.173),
        (0.01391, 0.181),
        (0.01341, 0.183),
        (0.01171, LIP),
        (0.0081, LIP),
        (0.00731, 0.1829),
        (0.00713, 0.163),
        (0.00704, SEAT),
    )
    mug.lathe("lakeGlaze", ZERO, profile, sides=64)
    # The recessed throat gets little light. Vary the celadon slip most
    # strongly at the curved foot and thin it around the rolled lip.
    for j, (radius, z) in enumerate(profile):
        arc = 0.37 + 0.29 * cos(z * 71.31)
        if radius < 0.009:
            depth = smooth(SEAT, LIP, z)
            colour = (0.013 + 0.073 * depth, 0.029 + 0.137 * depth, 0.041 + 0.163 * depth, 1.0)
        else:
            colour = (0.157 + 0.07 * arc, 0.296 + 0.077 * arc, 0.31 + 0.117 * arc, 0.23 + 0.57 * arc)
        for i in range(64):
            mug.paint[j * 64 + i] = colour
    mug.cushion("rosePellet", (0, 0, SEAT + PELLET + 0.0001), (PELLET,) * 3, loops=18, sides=27)
    for z, r, w, key in (
        (0.004, 0.02709, 0.0009, "gold"),
        (0.0187, 0.03547, 0.0007, "jade"),
        (0.0631, 0.0293, 0.00097, "jade"),
        (0.074, 0.018, 0.00073, "gold"),
        (0.175, 0.0137, 0.00033, "jade"),
        (0.178, 0.0137, 0.00037, "gold"),
    ):
        mug.hoop(key, (0, 0, z), r, w, sides=47)
    for k in range(9):
        a = k * tau / 9
        # Apply a raised lotus spray around the shoulder without obstructing
        # the straight section used during the release.
        path = []
        for i in range(33):
            t = i / 32
            h = 0.021 + 0.031 * t
            direction = a + 0.271 * sin(4.17 * t)
            r = 0.03941 - 0.00297 * ((h - 0.036) / 0.016) ** 2
            path.append((r * cos(direction), r * sin(direction), h))
        mug.cable("celadon", path, 0.00087, end_radius=0.00029, sides=6)
        centre = path[15]
        for j in range(5):
            angle = tau * j / 5
            v = Vector(centre)
            tangent = Vector((-v.y, v.x, 0)).normalized()
            v += 0.0027 * (tangent * cos(angle) + UP * sin(angle))
            mug.cushion("jade", v, (0.00147,) * 3, loops=4, sides=6)
        mug.cushion("gold", centre, (0.00163,) * 3, loops=5, sides=7)
    return mug


def palm_offset():
    """Place the foot against the actual cupped palm, using the lower
    envelope of the fired profile. Keep the thumb beside the belly.
    """
    palm = glove("Wang", -1, role="porter", gesture="clap")
    seat = Vector((0.0037, -0.088, 0.0))
    candidates = []
    for p in palm.points:
        v = SUPPORT @ Vector(p) - seat
        r = v.xy.length
        for rim, h in ((0.028, 0.0), (0.031, 0.006), (0.037, 0.011), (0.041, 0.021)):
            if r <= rim:
                candidates.append(v.z - h)
                break
    seat.z = max(candidates) + 0.00061
    return seat


def support(t):
    offer = smooth(8.573, 10.61, t) - smooth(17.947, 19.71, t)
    drop = smooth(TAKE, 12.43, t) - smooth(15.397, GIVE, t)
    return REST.lerp(TRANSFER, offer) + Vector((-0.097, 0.099, -0.117)) * drop


def transfer(t):
    if t <= TAKE or t >= GIVE:
        return support(t)
    lift = smooth(TAKE, 12.947, t) - smooth(15.563, GIVE, t)
    inspect = smooth(13.071, 13.897, t) - smooth(14.613, 15.493, t)
    p = TRANSFER.lerp(READ, lift)
    return p + Vector((0.011, 0.011, -0.041)) * inspect + UP * (0.077 * sin(lift * pi))


def neck(t):
    """Allow the grasping fingers to pass over the narrower lip."""
    clear = smooth(9.39, 10.411, t) - smooth(18.041, 19.17, t)
    settle = smooth(10.531, TAKE, t) - smooth(GIVE, 17.83, t)
    height = TRANSFER + UP * (NECK + 0.139)
    wait = Vector((3.641, 0.081, GROUND + 0.917))
    if TAKE <= t <= GIVE:
        return transfer(t) + UP * NECK
    return wait.lerp(height, clear) - UP * (0.139 * settle)


def reading(t):
    tilt = smooth(12.371, 13.147, t) - smooth(13.671, 14.497, t)
    return Quaternion((1.0, 0.0, 0.0), 0.673 * tilt)


def animate():
    mug = shape()
    first = transfer(0.0)
    obj = mug.build()
    obj.location = first
    grip = joint(
        "Gift | axis", first + UP * NECK, [(t, transfer(t) - first, reading(t).to_euler()) for t in TIMES]
    )
    bind(obj, grip)
