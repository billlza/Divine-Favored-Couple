"""A low reading table and a single spray on the quiet side of the door."""

from math import cos, pi, sin, tau
from random import Random

from mathutils import Vector

from geometry import Model
from guest_room import tray as plum_vase
from meditation import FIRST_LIGHT as FLOOR
from meditation import ROOM
from wine_court import cup


def incense(m, base):
    """The dome has separate ribs so the warm core shows through the vents."""
    x, y, z = base
    for i in range(3):
        a = i * tau / 3
        m.pole(
            "bronze",
            (x + 0.081 * cos(a), y + 0.081 * sin(a), z + 0.001),
            (x + 0.06 * cos(a), y + 0.06 * sin(a), z + 0.041),
            0.014,
            0.009,
            sides=10,
        )
    m.lathe(
        "celadon",
        base,
        [
            (0.047, 0.023),
            (0.071, 0.03),
            (0.093, 0.048),
            (0.104, 0.083),
            (0.097, 0.103),
            (0.074, 0.123),
            (0.079, 0.134),
            (0.069, 0.134),
            (0.064, 0.121),
            (0.089, 0.092),
            (0.081, 0.065),
            (0.041, 0.039),
        ],
        sides=44,
    )
    m.lathe("ink", base, [(0.073, 0.073), (0.073, 0.11), (0.058, 0.118)], sides=24)
    m.cushion("velvet", (x, y, z + 0.121), (0.061, 0.061, 0.024), sides=19)
    for i in range(19):
        arc = []
        for j in range(8):
            angle = tau * i / 19 + 0.511 * j / 7
            u = pi * j / 14
            radius = 0.011 + 0.063 * cos(u)
            arc.append((x + radius * cos(angle), y + radius * sin(angle), z + 0.134 + 0.048 * sin(u)))
        m.cable("bronze", arc, 0.0071, sides=6, end_radius=0.0029)
    for level, radius in ((0.05, 0.094), (0.125, 0.076), (0.136, 0.078), (0.154, 0.069), (0.179, 0.029)):
        m.hoop("brassThread", (x, y, z + level), radius, 0.0021, sides=39)
    m.lathe(
        "gold", base, [(0.019, 0.177), (0.015, 0.19), (0.011, 0.194), (0.014, 0.205), (0.003, 0.221)], sides=16
    )


def books(m, x, y, z):
    for i in range(3):
        # A paper block, indigo boards and five loops through the spine.
        h = z + 0.026 * i
        d = y + (0.0, -0.019, 0.012)[i]
        m.box("hemp", (x, d, h + 0.012), (0.237, 0.169, 0.019))
        for side in (-1, 1):
            m.box("deepBand", (x, d, h + 0.012 + side * 0.011), (0.244, 0.173, 0.004))
        for j in range(5):
            u = d + 0.033 * (j - 2)
            m.cable(
                "hemp",
                [
                    (x + 0.104, u, h + 0.025),
                    (x + 0.123, u, h + 0.025),
                    (x + 0.124, u, h + 0.001),
                    (x + 0.104, u, h + 0.001),
                ],
                0.0015,
                sides=6,
            )
    m.box("linen", (x - 0.047, d + 0.051, z + 0.078), (0.109, 0.027, 0.0017))


def furnishings():
    m = Model("Stillness | low table and plum spray")
    x, y, z = 6.704, ROOM + 1.51, FLOOR + 0.367
    for s in (-1, 1):
        for t in (-1, 1):
            m.lathe(
                "walnut",
                (x + s * 0.18, y + t * 0.407, FLOOR),
                [(0.047, 0), (0.043, 0.027), (0.038, 0.033), (0.027, 0.157), (0.03, 0.267), (0.04, 0.309)],
                sides=14,
            )
        m.box("cedar", (x + s * 0.17, y, FLOOR + 0.273), (0.049, 0.847, 0.087))
        m.box("bronze", (x + s * 0.197, y, FLOOR + 0.259), (0.007, 0.857, 0.009))
    m.box("walnut", (x, y, z - 0.033), (0.531, 1.016, 0.066))
    m.box("inlaidWood", (x, y, z + 0.002), (0.473, 0.934, 0.004))
    for s in (-1, 1):
        m.box("brassThread", (x + s * 0.239, y, z + 0.002), (0.005, 0.951, 0.004))
        m.box("brassThread", (x, y + s * 0.474, z + 0.002), (0.479, 0.005, 0.004))
    books(m, x + 0.053, y + 0.312, z + 0.004)
    cup(m, Vector((x - 0.141, y + 0.073, z + 0.004)))
    incense(m, (x + 0.043, y - 0.137, z + 0.004))
    plum_vase(m, 7.13, ROOM - 1.49, FLOOR, Random("moon window plum"))
    m.build()
