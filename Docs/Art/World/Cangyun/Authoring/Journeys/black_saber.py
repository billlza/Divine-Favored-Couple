"""The view from below the same roof. The scar is an open notch in the
two halves of a raised bay, with its own fractured bed and broken edges.
"""

from math import pi

from abandoned_site import reinforcement, site_lamp, stack, upper_floor, yard
from book import PathProfile
from geometry import Model, track
from inspections import examine
from movement import clip
from overpass import car, cone
from replay_camera import dolly, moves
from roof_wine import LEVEL
from strike_floor import fracture
from worksite_cast import END, FLOOR, invitation, waiting


def ground(p, rng):
    yard()
    m = Model("Worksite | western wall")
    # Retain the same balcony span, lamps and concrete supports when
    # looking back at the observers' position from ground level.
    upper_floor(m, next(iter(PathProfile("roof_watch").islands.values())), LEVEL)
    m.box("grit", (-2.131, 1.731, 4.39), (11.831, 47.13, 0.28))
    for i in range(15):
        d = -19.93 + 2.97 * i
        m.box("iron", (3.453, d, 2.437), (0.023, 1.937, 1.261))
        for j in range(3):
            m.box("avenueGlass", (3.471, d + (j - 1) * 0.611, 2.43), (0.017, 0.571, 1.11))
        m.box("cement", (3.537, d, 1.737), (0.241, 2.063, 0.137))
    m.build()
    m = Model("Worksite | split apron")
    track(m, p, -55, 87, keys=("grit",), span=2.713, columns=4, bevel=0.007,
          split=0.006, bed="cement", rng=rng)
    fracture(m, next(iter(p.islands.values())), FLOOR, 10.817, -0.331, rng)
    site_lamp(m, 12.117, 9.371, 0.537, -1, hot=False, power=31.711)
    site_lamp(m, 4.031, 16.731, 0.537, 1, hot=True, power=87.137)
    for side in (-1, 1):
        for i, d in enumerate((-47, -39, -33, 35, 47, 54, 65, 78, 83)):
            x = p.edge(d, side) + side * 1.437
            reinforcement(m, x, d, 0.461, rng)
            cone(m, x + side * 0.471, d + 1.031, 0.467)
            if i in (1, 6):
                site_lamp(m, x, d + 1.73, 0.467, -side, hot=side > 0, power=15.73, landmark=False)
    for d in (-38.11, 42.17, 57.11):
        stack(m, p.edge(d, 1) + 3.17, d, 0.467)
    car(m, (9.63, -43.13, 0.467), 0.071, "cobalt", lit=True)
    car(m, (-4.73, 49.731, 0.467), pi - 0.137, "ink")
    m.build()


def lenses():
    scar = ((7.413, 10.171, 1.183), (8.17, 10.913, 0.741), 24.317)
    look = ((7.41, 11.917, 2.211), (8.087, 12.731, 2.247), 24.713)
    root = ((7.737, 11.931, 2.317), (8.107, 12.771, 2.293), 22.713)
    edge = ((7.631, 11.631, 1.237), (8.371, 12.377, 1.301), 36.713)
    rise = ((7.517, 11.617, 1.713), (8.393, 12.391, 1.627), 45.13)
    invite = ((6.93, 11.717, 2.313), (8.031, 12.71, 2.123), 38.71)
    response = ((7.671, 10.537, 2.331), (8.127, 9.461, 2.307), 23.71)
    for note, lens in (
        ("scar", scar), ("look", look), ("root", root), ("edge", edge),
        ("rise", rise), ("invite", invite), ("response", response),
    ):
        examine(note, *lens)
    dolly("scar", moves(
        (0.0, (6.113, 10.317, 1.737), (8.371, 10.917, 0.937), 41.73),
        (1.311, *scar),
        (2.713, (7.071, 11.131, 1.91), (8.147, 12.713, 2.121), 41.713),
        (3.537, *look),
        (4.831, *root),
        (5.913, (6.973, 11.731, 2.071), (8.147, 12.637, 1.651), 54.131),
        (7.173, *edge),
        (8.131, (7.713, 11.931, 1.431), (8.351, 12.431, 1.237), 25.71),
        (9.731, *rise),
        (11.117, (7.317, 11.337, 1.911), (8.311, 12.631, 1.831), 53.73),
        (13.217, *invite),
        (14.431, (7.217, 11.317, 2.27), (8.113, 12.753, 2.213), 29.317),
        (15.917, (5.637, 11.177, 2.617), (8.131, 11.137, 2.013), 61.717),
        (17.371, *response),
        (18.417, (8.011, 10.517, 2.337), (8.137, 9.461, 2.313), 21.137),
        (END, (6.71, 11.031, 2.437), (8.147, 9.417, 2.117), 39.17),
        turn=True,
    ))


def black_saber(p, rng):
    clip(END, (8.137, 11.371, 1.537), 17.0, still=0)
    ground(p, rng)
    invitation()
    waiting()
    lenses()
