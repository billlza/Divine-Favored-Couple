"""After the wind in Lingxi. Use the bank from the earlier question,
including the same trees, stone lights, stream course and stepped trail.
"""

from math import cos, sin, tau
from random import Random

from baiyu_relief import END, YUN, H, relief
from geometry import Model, light
from inspections import examine
from lotus_heights import medicinal
from movement import clip
from recollection import bank
from replay_camera import dolly, moves


def drying_rack():
    """Interlace the laths rather than projecting stripes on the baskets."""
    m = Model("Lingxi | cut leaves and two bamboo sieves")
    rng = Random("Lingxi | drying rack")
    x, y, z = 5.217, 14.673, H + 0.713
    m.panel("cedar", (x, y, z - 0.037), (0.931, 1.917, 0.073), spacing=0.117)
    for s in (-1, 1):
        for side in (-1, 1):
            point = (x + 0.37 * side, y + 0.781 * s)
            m.pole("walnut", (*point, H - 0.173), (*point, z - 0.031), 0.051, 0.043, sides=11)
        v = y + 0.437 * s
        m.lathe("cedar", (x, v, z), [(0.307, 0.0), (0.383, 0.051), (0.391, 0.113)], sides=61)
        for r, h in ((0.317, 0.01), (0.387, 0.073), (0.391, 0.117)):
            m.hoop("hemp", (x, v, z + h), r, 0.009, sides=61)
        for i in range(-13, 14):
            length = (0.339 ** 2 - (0.024 * i) ** 2) ** 0.5
            for axis in range(2):
                path = []
                for j in range(49):
                    a = 0.024 * i
                    b = length * (j / 24 - 1)
                    h = z + 0.027 + (-1) ** (i + axis) * 0.0043 * cos(b * tau / 0.048)
                    path.append((x + (a if axis else b), v + (b if axis else a), h))
                m.cable("hemp" if axis else "cedar", path, 0.0033, sides=4)
        for j in range(13):
            rad = j ** 0.5 * 0.065
            u = 2.399 * j
            size = rng.uniform(0.137, 0.271)
            medicinal(m, (x + rad * cos(u), v + rad * sin(u), z + 0.031),
                      size, rng, close=j == 0)
    m.build()
    light("Lingxi | peach canopy", (3.117, 14.517, H + 2.71), 2.817,
          color=(1.0, 0.731, 0.61), landmark=True)
    light("Lingxi | rim", (4.371, 16.41, H + 2.317), 1.417,
          color=(0.671, 0.917, 1.0), landmark=True)


def studies():
    hear = ((3.117, 14.317, 11.071), (3.937, 15.371, 10.851), 25.13)
    palm = ((3.617, 14.613, 10.797), (4.031, 15.367, 10.723), 21.17)
    water = ((1.173, 11.137, 11.531), (6.173, 15.713, 10.017), 42.137)
    inspect = ((3.13, 14.317, 10.773), (3.891, 15.217, 10.791), 31.731)
    glass = ((3.671, 15.873, 10.947), (3.731, 15.091, 10.87), 31.113)
    far = ((4.631, 14.317, 10.837), (3.951, 15.37, 10.837), 21.131)
    for key, lens in (
        ("hear", hear), ("relief", palm), ("bank", water), ("lift", inspect),
        ("mirror", glass), ("wait", far),
    ):
        examine(key, *lens)
    dolly("hear", moves(
        (0.0, (1.471, 11.917, 11.13), (4.31, 15.31, 10.537), 39.137),
        (1.971, *hear),
        (3.137, (3.031, 14.671, 11.131), (4.113, 15.417, 10.717), 32.117),
        (4.473, *palm),
        (5.317, (4.137, 14.517, 10.817), (3.97, 15.337, 10.813), 27.171),
        (6.713, (4.137, 13.471, 11.517), (5.137, 14.713, 10.271), 43.731),
        (8.171, (2.413, 13.731, 11.417), (4.173, 15.217, 10.417), 43.731),
        (9.713, *inspect),
        (10.731, (2.913, 15.037, 11.117), (3.781, 15.317, 10.811), 33.173),
        (11.931, *glass),
        (12.813, (3.617, 15.637, 10.957), (3.731, 15.087, 10.893), 37.731),
        (14.337, (2.813, 15.171, 11.417), (3.917, 15.171, 10.731), 37.713),
        (15.717, *hear),
        (17.117, *far),
        (18.417, (3.131, 13.137, 11.171), (4.231, 15.717, 10.711), 34.917),
        (END, (1.071, 11.817, 12.173), (6.131, 16.171, 10.431), 43.713),
        turn=True,
    ))


def quiet_mirror(p, rng):
    clip(END, (YUN.x, YUN.y, YUN.z + 1.17), 17.31, still=0)
    bank(p, Random("Cangyun.lost_disciple"))
    drying_rack()
    relief()
    studies()
