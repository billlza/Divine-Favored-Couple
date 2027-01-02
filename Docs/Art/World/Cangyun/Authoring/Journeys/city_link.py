"""Open roof link at the Agency. The roads remain in world metres, so
their lights pass well below the blade and occlude behind the parapet.
"""

from math import pi, sin
from random import Random

from avenue import office
from canal_city import offices
from city_crowns import balconies, crown, duplex, round_tower
from dispatch_cast import DECK, END
from felines import rigid
from geometry import Model, light
from movement import joint
from overpass import car
from skywalk_roof import rail, signal

AMBER = (1.0, 0.547, 0.223)
ICE = (0.431, 0.693, 1.0)
START, FINISH = -64, 64


def facade(m, rng, x, d, z, w, length, count):
    """Warm rooms in two out of five window bays, cooler service strips
    in others. Each occupied floor has a different cutoff at the blinds.
    """
    office(m, x, d, z, w, length, count, rng)
    side = -1 if x > 0 else 1
    for k in range(count):
        if rng.random() < 0.33:
            continue
        colour = rng.choice(("paperLight", "studio", "cellLight", "cellLight"))
        for j in range(6):
            if rng.random() > 0.61:
                continue
            y = d + (j - 2.5) * length / 6
            front = x + side * (w * 0.5 + 0.093)
            height = 3.41 * (k + 0.5) + z
            panel = rng.uniform(0.737, 2.71)
            m.box(colour, (front, y, height - 1.37 + panel * 0.5), (0.021, length / 6 - 0.23, panel))
            m.box("vinyl", (front + 0.021 * side, y, height - 0.86), (0.017, length / 6 - 0.19, 0.057))
            if j % 3 == 0 and panel > 1.871:
                m.box("iron", (front + 0.017 * side, y, height), (0.019, 0.081, 2.913))
    mast = z + 3.41 * count + 2.31
    m.cushion("redlamp", (x, d, mast + 1.217), (0.081, 0.081, 0.131), loops=5, sides=9)


def skyline():
    rng = Random("C Province | upper avenues")
    m = Model("C Province | receding office lights")
    for side in (-1, 1):
        for row in range(3):
            x = side * (34.13 + row * 33.713)
            for k in range(-4, 5):
                d = k * 26.17 + rng.uniform(-3.031, 3.031)
                width = rng.uniform(11.731, 19.17)
                x0 = x + rng.uniform(-3.13, 2.713)
                length = rng.uniform(9.113, 17.731)
                floors = rng.randint(4, 11 + row * 3)
                height = 3.41 * floors
                # Give the return through the same avenue several distinct
                # silhouette breaks. Share the near bank and service levels.
                style = (3 * k + 4 * row + side) % 8
                if style == 0:
                    round_tower(m, x0, d, min(width, length) * 0.49, height + 6.713, rng)
                elif style == 1:
                    duplex(m, x0, d, width, length, height, offices, rng)
                elif style == 2:
                    facade(m, rng, x0, d, 0, width, length, floors)
                else:
                    offices(m, x0, d, width, length, height, rng, trim=row < 2)
                    if style in (3, 4) and row < 2:
                        balconies(m, x0, d, width, length, height)
                    if style in (5, 6):
                        crown(m, x0, d, width, length, height, rng)
        for j in range(37):
            x = (137 + rng.uniform(0, 37)) * side
            d = -157 + j * 8.93
            h = rng.uniform(11.71, 63.73)
            m.box("slateGlass", (x, d, h / 2), (10.7, 8.671, h))
            for i in range(2, int(h / 4)):
                if rng.random() > 0.5:
                    m.box("cellLight", (x - side * 5.371, d, i * 4), (0.117, 7.373, 0.713))
    # Street blocks also close the long north/south sightlines at
    # the end of the flight. Leave a dark strip behind the silhouette.
    for side in (-1, 1):
        for row in range(2):
            for j in range(-5, 6):
                x = j * 21.17 + (row - 0.5) * 9.731
                d = (129.37 + row * 23.71 + rng.uniform(-2.0, 2.0)) * side
                height = rng.uniform(13.71, 37.71) if abs(j) < 2 else rng.uniform(29.71, 67.13)
                offices(m, x, d, rng.uniform(11.13, 17.37), 13.317, height, rng, trim=False)
                if abs(j) in (2, 4):
                    crown(m, x, d, 11.117, 13.317, height, rng)
    m.build()


def artery():
    m = Model("C Province | arterial road")
    m.box("concrete", (0, 0, -0.71), (354, 337, 1.343))
    for side in (-1, 1):
        centre = side * 14.81
        m.box("asphalt", (centre, 0, -0.071), (15.17, 327, 0.142))
        for x in (-7.31, 0, 7.31):
            m.box("cement", (centre + x, 0, 0.113), (0.217, 327, 0.227))
        for edge in (-1, 1):
            for j in range(49):
                m.box("wheat", (centre + 3.717 * edge, -146 + 6.13 * j, 0.009), (0.077, 2.731, 0.017))
            for j in range(14):
                d = -117 + 18.13 * j
                x = centre + 7.317 * edge
                m.pole("iron", (x, d, 0), (x, d, 5.713), 0.073, 0.051, sides=7)
                m.pole("iron", (x, d, 5.673), (x - 1.137 * edge, d, 6.013), 0.047, sides=7)
                m.box("sodium", (x - 1.17 * edge, d, 6.013), (0.73, 0.311, 0.091))
                if abs(d) < 41:
                    light("Avenue | streetlamp", (x - 1.17 * edge, d, 5.931), 11.13, color=AMBER)
    m.build()

    # Keep cars on opposing carriageways in the same uninterrupted take.
    for side in (-1, 1):
        for lane in range(4):
            group = Model(f"Avenue | carriageway {side:+}/{lane}")
            direction = 1 if lane < 2 else -1
            start = (side * 14.81 + (lane - 1.5) * 3.617, -direction * 69.71, 0.0)
            speed = 6.917 + 0.837 * (lane % 2) + side * 0.411
            for j in range(4):
                y = -66 + j * 39.73 + 7.31 * sin(1.713 * lane + j * 6.97)
                colour = ("ink", "spruceCar", "cobalt", "pearl")[(j + lane) % 4]
                car(group, (0, y, 0), pi if direction > 0 else 0.0, colour)
            travel = joint(group.name + " | traffic", start, [
                (0, (0, 0, 0), (0, 0, 0)),
                (END, (0, END * direction * speed, 0), (0, 0, 0)),
            ])
            rigid(group, start, 0, 1, travel)


def passage(m, side):
    """An occupied end of the bridge with a doorless threshold."""
    d = side * 48
    m.box("concrete", (0, d, DECK * 0.5 - 0.231), (13.777, 32, DECK - 0.46))
    m.box("panel", (0, d, DECK + 4.13), (11.317, 32, 0.23))
    for end in (-1, 1):
        x = end * 5.311
        m.box("iron", (x, d, DECK + 0.29), (0.277, 32, 0.58))
        m.box("cement", (x, d, DECK + 3.887), (0.371, 32, 0.311))
        for j in range(11):
            y = side * (32 + j * 3.2)
            m.box("silver", (x, y, DECK + 2), (0.153, 0.133, 4))
            if j != 10:
                m.box("avenueGlass", (x, y + side * 1.6, DECK + 2.13), (0.033, 3.13, 3.37))
                for h in (1.19, 3.21):
                    m.box("iron", (x - 0.033 * end, y + side * 1.6, DECK + h), (0.073, 3.131, 0.043))
            for level in range(7):
                m.box("slateGlass", (end * 6.917, y, level * 3.717 + 1.973), (0.097, 3.071, 3.07))
        for j in range(5):
            y = side * (34.713 + 6.17 * j)
            m.box("studio", (end * 2.113, y, DECK + 3.917), (0.317, 2.731, 0.087))
            light("Inside | overhead", (end * 2.113, y, DECK + 3.43), 9.13, color=ICE if j % 2 else AMBER)


def link():
    m = Model("Agency | open night crossing")
    m.panel("stoneSteps", (0, 0, DECK - 0.23), (11.037, 128, 0.46), spacing=0.571)
    for side in (-1, 1):
        passage(m, side)
        rail(m, [(5.331 * side, -32 + i * 2, DECK) for i in range(33)])
        for x, h, size in ((5.173, -0.137, 0.311), (5.217, -1.77, 0.33), (4.371, -0.47, 0.197)):
            m.box("iron", (side * x, 0, DECK + h), (size, 64, size))
        for j in range(16):
            y = -32 + 4 * j
            x = 5.171 * side
            m.pole("iron", (x, y, DECK - 0.17), (x, y + 4, DECK - 1.77), 0.103, sides=7)
            m.pole("iron", (x, y, DECK - 1.77), (x, y + 4, DECK - 0.17), 0.103, sides=7)
            m.box("lamp" if side > 0 else "studio", (side * 5.17, y + 2, DECK + 0.091), (0.091, 1.713, 0.113))
            if j % 2 == 0:
                light("Rail | spill", (side * 4.831, y + 2, DECK + 0.53), 2.13, color=AMBER)
        for j in range(4):
            d = side * (18 + j * 3.73)
            signal(m, -4.017, d, DECK, 0.61)
    m.build()
    light("Night | face", (4.617, -4.731, DECK + 2.3), 3.11, color=AMBER, landmark=True)
    light("Night | skyline", (1.137, -2.713, DECK + 3.17), 8.13, color=ICE)
    for j in range(-2, 3):
        light("Night | blade", (6.831, 3.817 * j, DECK + 5.317),
              5.73 if j % 2 else 7.73, color=ICE if j % 2 else AMBER, landmark=abs(j) <= 1)


def crossing():
    skyline()
    artery()
    link()
