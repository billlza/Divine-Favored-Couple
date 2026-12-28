"""A sheer silk curtain across the private half of the healing chamber."""

from math import cos, sin, tau

from geometry import Model
from phoenix_exit import FLOOR, X

RAIL = 17.277
WIDTH = 4.511
HEIGHT = 3.613
COLUMNS = 384
ROWS = 53


def point(u, v):
    """Fold the two gathered edges more densely than the sightline.
    U is woven width, V the unpinned fraction measured from the rail.
    """
    side = 2 * u - 1
    x = X + WIDTH * 0.5 * side
    x += v * v * 0.031 * sin(4.77 * u + 1.31 * v)
    angle = tau * (8.31 * side + 4.91 * side**3 + 0.071 * sin(8 * u + 4 * v))
    deep = 0.031 + 0.047 * side**2 + 0.007 * cos(3.17 * v + 7.39 * u)
    y = RAIL + deep * (sin(angle) + 0.21 * sin(2 * angle + v)) + 0.027 * v * v
    hem = 0.091 + 0.11 * (1 - side**2) + 0.019 * cos(13.731 * u) + 0.013 * cos(angle)
    return x, y, FLOOR + HEIGHT - v * (HEIGHT - hem)


def hang():
    cloth = Model("Inner court | gauze")
    above = None
    for r in range(ROWS + 1):
        row = []
        v = r / ROWS
        for col in range(COLUMNS + 1):
            u = col / COLUMNS
            row.append(cloth.top_origin(point(u, v), u, v))
        if above is not None:
            cloth.band("innerGauze", row, above, smooth=True)
        above = row
    cloth.build()

    rail = Model("Inner court | veil supports")
    high = FLOOR + HEIGHT + 0.079
    reach = WIDTH * 0.5 + 0.161
    rail.cable("ebony", [(X - reach, RAIL, high), (X + reach, RAIL, high)], 0.041, sides=24)
    for s in (-1, 1):
        x = X + s * (reach - 0.079)
        rail.cable("ebony", [(x, RAIL, high), (x, 21.573, high + 0.217)], 0.037, sides=12)
        rail.cable("bronze", [(x, RAIL, high), (x, 18.031, high + 0.041)], 0.049, sides=12)
        rail.cushion("gold", (x + s * 0.109, RAIL, high), (0.097, 0.089, 0.091), loops=12, sides=19)
        rail.cable("brassThread", [(x, RAIL, high - 0.043), (x, RAIL, high - 0.531)], 0.0047, sides=7)
        for i in range(11):
            z = high - 0.079 - 0.041 * i
            rail.cushion(
                "celadon" if i % 2 == 0 else "gold", (x, RAIL, z), (0.013, 0.013, 0.02), loops=6, sides=11
            )
        for i in range(23):
            angle = tau * i / 23
            edge = 0.017 + 0.009 * sin(3 * angle)
            rail.cable(
                "teal",
                [
                    (x, RAIL, high - 0.518),
                    (x + 0.013 * sin(angle), RAIL + 0.013 * cos(angle), high - 0.571),
                    (x + edge * sin(angle), RAIL + edge * cos(angle), high - 0.963 + 0.019 * sin(5 * angle)),
                ],
                0.004,
                end_radius=0.0017,
                sides=6,
            )
    for i in range(49):
        u = i / 48
        x, y, z = point(u, 0)
        rail.cable("gold", [(x, y, z - 0.017), (x, RAIL, high)], 0.007, sides=8)
        rail.cushion("bronze", (x, RAIL, high), (0.024, 0.049, 0.051), loops=6, sides=12)
    rail.build()
