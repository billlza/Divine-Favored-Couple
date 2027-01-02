"""The Agency after the tide. The lecture hall, exterior windows, lobby
openings and north walk are the same ones visited before the hunt.
"""

from functools import partial
from math import cos, pi, sin, sqrt
from random import Random

from agency_hall import buildings
from avenue import office
from brief_chart import FLOOR
from burnt_shell import plates
from garden import tree
from geometry import Model, light, track
from mathutils import Vector
from overpass import car, cone
from returning_pair import CHEN, GROUND, LIN
from strike_floor import fracture
from tide_spider import still


def scorched(m, centre, scale, yaw, *, cut):
    """Keep a burned fork and a clean incision legible on dark chitin.
    The path follows the upper ellipsoid instead of facing the lens.
    """
    x, d, z = centre

    def point(a, b):
        h = 0.432 + 0.417 * sqrt(max(0.0, 1 - (a / 0.527) ** 2 - (b / 0.739) ** 2))
        y = b + 0.651
        return Vector((x, d, z)) + scale * Vector(
            (a * cos(yaw) - y * sin(yaw), a * sin(yaw) + y * cos(yaw), h + 0.003)
        )

    def line(u):
        return point(0.43 * u, (-0.17 * u if cut else 0.053 * sin(16.7 * u) + 0.131 * u))

    path = [line(j / 18 - 1) for j in range(37)]
    m.cable("charcoal", path, scale * (0.043 if cut else 0.031), sides=9)
    if cut:
        m.cable("blade", [p + Vector((0, 0, 0.039 * scale)) for p in path], scale * 0.009, sides=7)
    else:
        for j, sign in enumerate((-1, 1, -1, 1, 1)):
            origin = 4 + 7 * j
            branch = [path[origin]]
            for k in range(1, 9):
                a = (origin / 18 - 1) * 0.43 + 0.017 * sin(k * 1.31)
                branch.append(point(a, sign * (0.021 + k * 0.039)))
            m.cable("charcoal", branch, scale * 0.023, sides=6, end_radius=scale * 0.003)
            m.cable("cement", [p + Vector((0, 0, scale * 0.017)) for p in branch[:-2]],
                    scale * 0.005, sides=5, end_radius=0.003)


def aftermath(p, *, rain=False):
    rng = Random("Agency | traces at the entrance")
    m = Model("Agency | traced shell and open seam")
    fracture(m, next(iter(p.islands.values())), GROUND, -45.117, -0.17, rng,
             crossings=((CHEN.x, 0.253), (LIN.x, 0.217)), paving="rainSlab" if rain else "grit")
    for x, y, scale, yaw, cut in (
        (5.771, -46.973, 0.513, -1.771, False),
        (5.93, -45.237, 0.371, -0.167, True),
        (5.853, -43.531, 0.421, -0.271, True),
    ):
        still(m, (x, y, GROUND), scale, yaw, fallen=True, detailed=True,
              abdomen=partial(plates, cut=cut))
    m.build()
    light("Gate | raking light", (6.417, -47.671, GROUND + 1.37), 1.13,
          color=(1.0, 0.71, 0.431), landmark=True)
    # More than a hundred fallen spiders are visible around the doors.
    # Broken rows, varying size and several layers keep the walk clear.
    for side in (-1, 1):
        bank = Model(f"Agency | aftermath {side:+}")
        for j in range(18):
            for i in range(3):
                scale = rng.uniform(0.37, 0.63)
                d = -56.47 + 1.211 * j + (i % 2) * 0.471 + rng.uniform(-0.157, 0.157)
                x = (10.391 if side > 0 else -7.79) + side * (1.317 * i + rng.uniform(-0.137, 0.137))
                yaw = rng.uniform(-pi, pi)
                still(bank, (x, d, FLOOR), scale, yaw, fallen=True)
                if i == 0 or j % 4 == 1:
                    scorched(bank, (x, d, FLOOR), scale, yaw, cut=(i + j) % 3 != 0)
                if i == 1 and j % 4 in (1, 2):
                    # The upper shell settles into its lower neighbour,
                    # with its feet folded into the interstices.
                    still(bank, (x - side * 0.19, d + 0.27, FLOOR + scale * 0.54),
                          scale * 0.89, yaw + 1.137, fallen=True)
        bank.build()


def doors(m):
    # Bronze lettering already belongs to the hall. Give it a dark
    # stone backing, a grazing lamp and the actual mounting hardware.
    m.box("charcoal", (4.892, -29.758, FLOOR + 2.31), (2.313, 0.039, 0.917))
    for side in (-1, 1):
        m.box("bronze", (4.892, -29.789, FLOOR + 2.31 + side * 0.417), (2.217, 0.031, 0.033))
        for edge in (-1, 1):
            m.pole("brassThread", (4.892 + side * 1.031, -29.79, FLOOR + 2.31 + edge * 0.331),
                   (4.892 + side * 1.031, -29.827, FLOOR + 2.31 + edge * 0.331), 0.031, sides=9)
        m.box("iron", (4.892 + side * 0.731, -29.933, FLOOR + 3.173), (0.047, 0.431, 0.071))
    m.box("vinyl", (4.892, -30.157, FLOOR + 3.173), (2.271, 0.147, 0.117))
    m.box("studio", (4.892, -30.157, FLOOR + 3.107), (2.17, 0.113, 0.023))
    light("Gate | brass letters", (4.971, -30.53, FLOOR + 2.913), 2.93,
          color=(1.0, 0.717, 0.431))
    for side in (-1, 1):
        x = 0.413 + 2.911 * side
        for h in (0.19, 3.331):
            m.box("bronze", (x - 0.137 * side, -31.071, FLOOR + h), (0.071, 2.537, 0.061))
        for y in (-30.17, -31.973):
            m.box("bronze", (x - 0.137 * side, y, FLOOR + 1.777), (0.071, 0.053, 3.071))
        m.pole("brassThread", (x - 0.237 * side, -31.71, FLOOR + 0.937),
               (x - 0.237 * side, -31.71, FLOOR + 1.583), 0.043, sides=12)
        for h in (0.973, 1.543):
            m.pole("iron", (x, -31.71, FLOOR + h),
                   (x - 0.241 * side, -31.71, FLOOR + h), 0.057, sides=12)
        m.box("iron", (x, -31.07, FLOOR + 1.74), (0.197, 2.631, 3.47))
        for h in (0.51, 1.741, 2.971):
            m.pole("blackSteel", (x, -29.857, FLOOR + h - 0.197),
                   (x, -29.857, FLOOR + h + 0.197), 0.147, sides=17)
            m.box("blackSteel", (x - 0.137 * side, -31.097, FLOOR + h), (0.091, 2.37, 0.117))
            for j in range(6):
                m.pole("bronze", (x - 0.161 * side, -32.11 + j * 0.389, FLOOR + h),
                       (x - 0.197 * side, -32.11 + j * 0.389, FLOOR + h), 0.023, sides=9)
        m.box("sodium", (x, -32.397, FLOOR + 1.71), (0.083, 0.021, 0.177))
        m.box("iron", (x, -30.27, FLOOR + 3.71), (0.37, 1.113, 0.131))


def pavement(m, p, *, rain=False):
    rng = Random("Agency | south embankment")
    track(m, p, -101, -67, keys=("asphalt",), apron=5.117, columns=7, span=2.317,
          bevel=0.005, split=0.004, bed="concrete", rng=rng)
    m.panel("rainCourt" if rain else "grit", (0.417, -50, FLOOR - 0.177), (29.31, 34, 0.354), spacing=0.431)
    m.box("cement", (0.417, -50, FLOOR / 2 - 0.173), (29.3, 33.97, FLOOR - 0.331))
    doors(m)
    for s in (-1, 1):
        for i in range(4):
            d = -96.71 + 8.91 * i
            x = p.edge(d, s) + s * 2.23
            z = p.elevation(d)
            m.pole("iron", (x, d, z - 0.371), (x, d, z + 4.513), 0.087, 0.047, sides=9)
            m.pole("iron", (x, d, z + 4.47), (x - 1.317 * s, d, z + 4.917), 0.061, 0.033)
            m.box("studio", (x - 1.317 * s, d, z + 4.83), (0.741, 0.237, 0.137))
            light("Approach", (x - 1.317 * s, d, z + 4.637), 29.31, color=(1.0, 0.781, 0.477))
            office(m, 24.131 * s, d * 1.31 + 22.31, -2, 11.17, 9.73, rng.randint(4, 8), rng)
            tree(m, (s * 14.37, d, 0.013), rng.uniform(6.13, 9.47), rng, full=False)
        for j in range(15):
            x, d = 0.417 + 7.417 * s, -65.71 + j * 2.113
            m.box("cement", (x, d, FLOOR + 0.004), (0.073, 0.973, 0.009))
    car(m, (-9.917, -61.73, FLOOR), -0.087, "cobalt", lit=True)
    car(m, (11.73, -61.73, FLOOR), pi + 0.191, "ink", lit=True)
    for k in range(4):
        cone(m, 10.371 + k * 0.713, -58.431, FLOOR)
    for x, d, color in ((7.33, -45.73, (1.0, 0.717, 0.451)), (-2.917, -52.131, (0.671, 0.813, 1.0))):
        light("Gate | spill", (x, d, FLOOR + 4.971), 47.713, color=color, landmark=x > 0)


def approach(p, *, feature_hall=True, rain=False):
    # Keep the city and hall geometry stable across every return.
    buildings(p, Random("Cangyun.hunt_briefing"), forecourt=partial(pavement, rain=rain),
              feature_hall=feature_hall, rain=rain)
    aftermath(p, rain=rain)
