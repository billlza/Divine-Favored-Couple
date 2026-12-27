"""Two moments on a continuous approach. A visitor can stay at the
hall without triggering the action at the distant cave."""

from math import sin, cos
from mathutils import Vector
from movement import clip, joint
from geometry import Model
from felines import rigid
from inspections import examine
from petition import BREAK, END, courtyard
from sword_rider import flight
from tomb_counter import counter, transit, ORIGIN, LAUNCH, ARRIVE, DISTANCE
from tomb_landscape import landscape
from replay_camera import dolly, moves


def trace():
    # Short free ends pick up the light only along the flash path. Use
    # the same arc as the moving body rather than a straight chord.
    foot = ORIGIN - Vector((0, DISTANCE, 0))
    pulse = joint(
        "Chen | trail",
        (0, 0, 0),
        [(0, (0, 0, 0), (0, 0, 0)), (END, (0, 0, 0), (0, 0, 0))],
        appearance=(LAUNCH, LAUNCH + 0.129, ARRIVE, ARRIVE + 0.247),
    )
    m = Model("Tomb | flash step")
    for j in range(21):
        start = 0.114 + 0.101 * sin(j * 9.63)
        end = 0.841 + 0.113 * cos(j * 3.371)
        path = []
        for i in range(21):
            u = start + (end - start) * i / 20
            offset, _ = transit(LAUNCH + u * (ARRIVE - LAUNCH))
            p = (
                foot
                + offset
                + Vector(
                    (
                        0.261 * sin(j * 7.933 + u * 3.427),
                        0.021 * cos(j * 1.871),
                        0.374 + j * 0.039 + 0.081 * sin(7.14 * u + 1.314 * j),
                    )
                )
            )
            path.append(p)
        m.cable(
            "questBlade" if j % 4 else "silverline",
            path,
            0.0084 * max(0.131, sin(j * 0.381) ** 2),
            sides=5,
            end_radius=0.0011,
        )
    rigid(m, (0, 0, 0), 0, 1, pulse)


def sword_tomb(p, rng):
    clip(END, (-0.33, 1.33, 4.091), 36.37, still=16.375)
    landscape(p, rng)
    courtyard()
    flight()
    counter()
    trace()
    examine("request", (-1.171, -20.137, 4.451), (-5.137, -22.477, 3.107), 38.211)
    examine("promise", (-0.581, -17.814, 5.371), (-4.873, -22.741, 3.183), 37.131)
    examine("startle", (1.479, 20.467, 7.021), (5.317, 22.736, 6.467), 37.211)
    dolly(
        "request",
        moves(
            (0, (-1.171, -20.137, 4.451), (-5.137, -22.477, 3.107), 38.211),
            (1.491, (-1.591, -20.381, 4.314), (-5.171, -22.531, 3.106), 37.141),
            (2.887, (-2.367, -22.334, 3.671), (-4.71, -21.322, 3.386), 33.631),
            (4.141, (-3.111, -21.713, 3.397), (-3.931, -22.854, 2.918), 25.311),
            (5.416, (-3.451, -21.904, 2.951), (-3.774, -22.784, 2.701), 21.441),
            (5.716, (-3.451, -21.904, 2.951), (-3.774, -22.784, 2.701), 21.441),
            (6.911, (-3.124, -22.274, 3.429), (-3.897, -23.11, 3.174), 27.281),
            (BREAK, (-3.139, -22.269, 3.441), (-3.897, -23.11, 3.173), 26.919),
        ),
        span=(0, BREAK),
    )
    first = ((1.31, 21.446, 7.341), (4.37, 27.93, 6.734), 39.317)
    dolly(
        "startle",
        moves(
            (0, *first),
            (BREAK, *first),
            (8.17, (1.473, 21.361, 7.217), (5.071, 28.486, 6.614), 31.61),
            (9.967, (1.214, 20.81, 7.567), (5.131, 18.743, 6.733), 39.931),
            (11.21, (1.181, 21.27, 7.294), (5.411, 21.414, 6.817), 36.517),
            (12.251, (-0.277, 22.937, 7.363), (5.314, 24.087, 6.497), 44.84),
            (13.713, (1.241, 22.091, 6.837), (5.38, 22.264, 6.581), 40.841),
            (14.71, (1.369, 23.819, 7.96), (5.214, 22.97, 6.637), 44.731),
            (16.031, (2.317, 22.833, 7.613), (5.297, 22.851, 6.928), 43.427),
            (17.561, (4.831, 21.731, 7.057), (5.38, 23.693, 7.121), 23.313),
            (18.036, (4.813, 21.771, 7.163), (5.347, 23.667, 7.171), 22.813),
            (END, (1.981, 19.884, 7.566), (5.327, 22.736, 6.551), 42.647),
        ),
        span=(BREAK, END),
    )
