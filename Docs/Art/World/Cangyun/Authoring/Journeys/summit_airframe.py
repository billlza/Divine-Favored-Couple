"""An original light transport. Positive Y is the open passenger side.
The rotors, sliding hatch, skids and passengers travel in the airframe.
"""

from math import cos, pi, sin, tau

from felines import rigid
from garment import smooth
from geometry import Model
from mathutils import Vector
from movement import FPS, joint
from summit_hardware import fittings, lining, skin
from summit_hardware import sweep as shutter

ZERO = (0, 0, 0)
UP = Vector((0, 0, 1))
END = 20
TIMES = tuple(i / FPS for i in range(1 + END * FPS))
GROUND = 33.07
DECK = 0.187
PARKED = Vector((4.797, -3.61, GROUND))
DOOR = 0.831


def arrival(t):
    # Approach, flare, hover, then settle onto both shoes. Keep the
    # load floor level; the final yaw has stopped before ground contact.
    u = 1 - smooth(0, 4.871, t)
    z = 11.73 * (1 - smooth(0, 4.709, t)) + 1.723 * (1 - smooth(4.671, 6.63, t))
    z += 0.037 * sin(4.39 * t) * (1 - smooth(5.31, 6.413, t))
    return (39.717 * u, -13.711 * u + 3.41 * sin(pi * u), z), (0, 0, -0.431 * u + 0.237 * sin(pi * u))


def fairing(m, profile, key, *, panes=False):
    """Rounded cross sections perpendicular to the longitudinal axis."""
    prev = None
    for k, (x, y, z, w, h) in enumerate(profile):
        row = []
        for j in range(48):
            a = tau * j / 48
            u, v = cos(a), sin(a)
            p = (x, y + w * u / (0.581 + 0.419 * abs(u)), z + h * v / (0.581 + 0.419 * abs(v)))
            row.append(m.point(p))
        if prev:
            for j in range(48):
                finish = key
                if panes and 1 <= j <= 24 and k >= 2:
                    finish = "slateGlass" if j in (1, 2, 23, 24) else "cockpit"
                m.smooth.append(len(m.faces))
                m.face(finish, prev[j - 1], prev[j], row[j], row[j - 1])
        else:
            m.face(key, *reversed(row))
        prev = row
    m.face(key, *prev)


def fuselage(m):
    fairing(
        m,
        [
            (-2.967, 0, 1.039, 0.061, 0.047),
            (-2.917, 0, 1.067, 0.294, 0.233),
            (-2.741, 0, 1.109, 0.567, 0.417),
            (-2.342, 0, 1.143, 0.771, 0.714),
            (-1.741, 0, 1.144, 0.861, 0.901),
            (-1.153, 0, 1.147, 0.883, 1.011),
        ],
        "hull",
        panes=True,
    )
    for side in (-1, 1):
        m.cable(
            "iron",
            [
                (-2.973, 0.041 * side, 1.057),
                (-2.932, 0.114 * side, 1.309),
                (-2.749, 0.197 * side, 1.531),
                (-2.367, 0.229 * side, 1.859),
                (-1.737, 0.277 * side, 2.053),
                (-1.161, 0.314 * side, 2.139),
            ],
            0.024,
            sides=8,
        )
        m.cable(
            "oyster",
            [
                (-2.927, 0.273 * side, 1.013),
                (-2.741, 0.571 * side, 1.033),
                (-2.347, 0.777 * side, 1.057),
                (-1.741, 0.871 * side, 1.081),
                (-1.117, 0.889 * side, 1.097),
            ],
            0.023,
        )
        m.cable(
            "ink",
            [
                (-1.715, 0.84 * side, 0.641),
                (-1.719, 0.879 * side, 1.117),
                (-1.731, 0.863 * side, 1.47),
                (-1.741, 0.69 * side, 1.923),
                (-1.771, 0.21 * side, 2.041),
            ],
            0.027,
            sides=9,
        )
    m.cushion("jet", (-2.811, 0, 0.76), (0.21, 0.241, 0.181), sides=23, loops=10)
    m.cushion("studio", (-2.99, 0, 0.721), (0.057, 0.131, 0.071), sides=19)
    m.cable("ink", [(-2.211, 0.13, 0.391), (-2.391, 0.144, 0.169), (-2.321, 0.191, 0.117)], 0.019)

    fairing(
        m,
        [
            (1.138, 0, 1.147, 0.883, 1.011),
            (1.536, 0, 1.147, 0.841, 0.977),
            (2.053, 0, 1.251, 0.707, 0.747),
            (2.661, 0, 1.41, 0.449, 0.453),
            (3.097, 0, 1.437, 0.291, 0.247),
            (4.671, 0, 1.641, 0.211, 0.197),
            (6.091, 0, 1.891, 0.157, 0.154),
            (6.631, 0, 1.983, 0.146, 0.14),
        ],
        "hull",
    )
    for side in (-1, 1):
        m.cable(
            "oyster",
            [
                (1.047, side * 0.877, 0.853),
                (1.63, side * 0.819, 1.021),
                (2.181, side * 0.691, 1.21),
                (2.613, side * 0.477, 1.39),
                (3.171, side * 0.29, 1.461),
                (4.731, side * 0.213, 1.673),
                (6.397, side * 0.159, 1.993),
            ],
            0.027,
            sides=7,
        )
        m.cushion("ink", (0.097, side * 0.46, 2.123), (1.413, 0.367, 0.241), sides=37, loops=16)
        m.cushion("hull", (0.017, side * 0.46, 2.142), (1.269, 0.397, 0.244), sides=37, loops=16)
        m.put(
            "iron",
            (1.033, side * 0.463, 2.131),
            (1.0, 0.0, 0.19),
            [(0.187, 0), (0.187, 0.219), (0.147, 0.479), (0.161, 0.533), (0.141, 0.557), (0.123, 0.301)],
            sides=24,
        )
        for i in range(17):
            x = -0.873 + 0.067 * i
            m.box("iron", (x, side * 0.837, 2.171), (0.029, 0.037, 0.134), 0.311 * side)
    m.cable("hull", [(6.151, 0, 1.891), (6.627, 0, 2.173), (7.09, 0, 3.197)], 0.157, sides=10)
    m.box("oyster", (6.973, 0, 3.114), (0.361, 0.299, 0.179))
    m.box("hull", (4.797, 0, 1.769), (0.419, 2.146, 0.103))
    for s in (-1, 1):
        m.box("oyster", (4.829, s * 1.031, 1.873), (0.347, 0.071, 0.294))
        m.cushion("warmred" if s < 0 else "jade", (4.873, s * 1.081, 1.946), (0.067, 0.071, 0.043))


def cabin(m):
    # The near wall is carried by the hatch rather than a decorated box.
    # There is a real opening between the two stiles.
    m.box("iron", (0, 0, DECK - 0.041), (2.321, 2 * DOOR, 0.082))
    m.box("hull", (0, -0.817, 1.181), (2.337, 0.139, 2.009))
    m.box("cockpit", (0, -0.893, 1.389), (2.17, 0.027, 0.759))
    for side in (-1, 1):
        m.box("hull", (side * 1.061, 0.808, 1.16), (0.197, 0.141, 2.006))
        m.box("iron", (side * 0.973, 0.867, 1.094), (0.031, 0.067, 1.829))
        for j in range(21):
            m.cushion("silver", (side * 1.071, 0.881, 0.241 + 0.087 * j), (0.009, 0.007, 0.009), sides=7, loops=4)
        for z in (0.393, 1.973):
            m.pole("vinyl", (side * 0.911, 0.547, z), (side * 0.911, 0.726, z), 0.019, sides=8)
        m.pole("bronze", (side * 0.911, 0.726, 0.393), (side * 0.911, 0.726, 1.973), 0.021, sides=9)
    m.box("hull", (0, 0, 2.089), (2.31, 1.76, 0.191))
    for i in range(5):
        m.box("panel", (0, -0.6 + 0.28 * i, 1.987), (2.067, 0.219, 0.027))
    for side in (-1, 1):
        m.box("office", (side * 0.863, 0, 1.954), (0.047, 1.283, 0.019))
    m.pole("silver", (-1.173, 0.941, 2.019), (2.917, 0.941, 2.019), 0.021, sides=10)
    # Recess the lower guide into the lip. A rail floating outside the
    # threshold catches the first heel as the boot descends.
    m.pole("ink", (-1.174, DOOR, 0.15), (2.871, DOOR, 0.15), 0.014, sides=8)
    for x in (1.17, 1.91, 2.71):
        m.pole("iron", (x, DOOR, 0.15), (x, 0.241, 0.24 + (x - 1.17) * 0.611), 0.027, sides=8)


def hatch(parent):
    m = Model("Transport | sliding hatch")
    for h, z in ((0.657, 0.551), (0.269, 1.846)):
        m.box("hull", (0, 0.924, z), (2.046, 0.073, h))
    m.box("cockpit", (0, 0.929, 1.293), (1.997, 0.037, 0.846))
    for side in (-1, 1):
        m.box("iron", (side * 0.984, 0.931, 1.129), (0.093, 0.093, 1.812))
    for z in (0.869, 1.709):
        m.box("iron", (0, 0.943, z), (1.924, 0.057, 0.033))
    m.box("oyster", (0, 0.967, 0.491), (2.051, 0.026, 0.069))
    m.cable(
        "silver",
        [(-0.93, 0.971, 0.737), (-0.88, 1.033, 0.737), (-0.691, 1.033, 0.737), (-0.644, 0.971, 0.737)],
        0.019,
        sides=9,
    )
    fittings(m)
    slide = joint(
        "Transport | open",
        PARKED,
        [(t, (2.171 * smooth(6.701, 7.97, t), 0.049 * smooth(6.657, 6.883, t), 0), ZERO) for t in TIMES],
        parent=parent,
    )
    rigid(m, PARKED, 0, 1, slide)


def skids(parent):
    m = Model("Transport | skids")
    for s in (-1, 1):
        y = 0.681 * s
        m.cable(
            "jet",
            [
                (-2.191, y, 0.31),
                (-2.037, y, 0.161),
                (-1.753, y, 0.067),
                (-1.461, y, 0.0414),
                (1.441, y, 0.0414),
                (1.887, y, 0.077),
            ],
            0.041,
            sides=16,
        )
        for x in (-1.273, 1.083):
            m.pole("iron", (x, y, 0.053), (x, 0.413 * s, 0.193), 0.043, sides=8)
    rigid(m, PARKED, 0, 1, parent)


def rotor(parent, tail):
    name = "Tail" if tail else "Lift"
    centre = PARKED + Vector((6.531, 0.247, 1.981) if tail else (0, 0, 2.664))
    m = Model(name + " rotor | blades")
    factor = 0.163 if tail else 1
    m.lathe(
        "iron",
        ZERO,
        [(0.17 * factor, -0.057 * factor), (0.154 * factor, 0.063 * factor), (0.113 * factor, 0.157 * factor)],
        sides=23,
    )
    for k in range(3):
        a = k * tau / 3
        ray = Vector((cos(a), sin(a), 0))
        cross = UP.cross(ray)
        m.pole("silver", ray * 0.137 * factor, ray * 0.79 * factor, 0.061 * factor, sides=10)
        last = None
        for reach, sweep, chord, rise, key in (
            (0.397, 0, 0.047, 0, "iron"),
            (0.573, 0, 0.141, 0.019, "iron"),
            (0.916, 0.011, 0.159, 0.047, "ink"),
            (3.73, -0.071, 0.146, 0.114, "ink"),
            (4.816, -0.117, 0.134, 0.153, "ink"),
            (4.96, -0.129, 0.131, 0.167, "oyster"),
            (5.197, -0.19, 0.093, 0.173, "ink"),
            (5.219, -0.221, 0.031, 0.171, "ink"),
        ):
            at = reach * ray + sweep * cross + rise * UP
            ring = [
                m.point(factor * (at + u * chord * cross + v * 0.016 * UP))
                for u, v in ((1.0, 0.78), (0.193, 1.44), (-1.0, 0), (-0.193, -1.41))
            ]
            if last:
                m.join(key, last, ring)
            else:
                m.face(key, *reversed(ring))
            last = ring
        m.face("ink", *last)
        shutter(m, ray, cross, UP, factor, tail)
    angles = []
    for t in TIMES:
        # Fixed 24 Hz export. Angular increments stay strictly below a
        # quarter turn, including the higher-speed tail rotor.
        phase = (33.11 if tail else 23.17) * (t - 0.421 * max(0.0, t - 7.0) ** 2 / 13)
        angles.append((t, ZERO, (0, -phase, 0) if tail else (0, 0, phase)))
    rotor = joint(name + " rotor | shaft", centre, angles, parent=parent)
    if tail:
        m.points = [(x, z, -y) for x, y, z in m.points]
    rigid(m, centre, 0, 1, rotor)


def transport():
    body = joint("Transport | flight", PARKED, [(t, *arrival(t)) for t in TIMES])
    m = Model("Transport | fuselage")
    fuselage(m)
    cabin(m)
    lining(m)
    skin(m)
    m.pole("iron", (0, 0, 2.12), (0, 0, 2.71), 0.091, sides=21)
    m.pole("iron", (6.531, 0, 1.981), (6.531, 0.247, 1.981), 0.041)
    rigid(m, PARKED, 0, 1, body)
    skids(body)
    hatch(body)
    rotor(body, False)
    rotor(body, True)
    return body
