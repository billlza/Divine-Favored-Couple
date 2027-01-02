"""Parked cars and road furniture measured from a paved kerb.
Local front is -Y. Body, windscreen and headlamps use separate finishes."""

from math import cos, sin, tau

from geometry import light
from mathutils import Vector

UP = (0, 0, 1)


def tyre(m, x, y, z, side):
    axis = (side, 0, 0)
    m.put(
        "ink",
        (x, y, z),
        axis,
        [(0.251, -0.151), (0.311, -0.133), (0.333, -0.091), (0.333, 0.091), (0.317, 0.124), (0.261, 0.137)],
        sides=29,
    )
    m.put("blackSteel", (x, y, z), axis, [(0.219, 0.137), (0.211, 0.153), (0.173, 0.159)], sides=27)
    m.put("silver", (x, y, z), axis, [(0.069, 0.16), (0.057, 0.183)], sides=17)
    for j in range(7):
        t = tau * j / 7
        m.pole(
            "iron",
            (x + 0.173 * side, y + 0.047 * cos(t), z + 0.047 * sin(t)),
            (x + 0.161 * side, y + 0.201 * cos(t + 0.217), z + 0.201 * sin(t + 0.217)),
            0.021,
            0.031,
            sides=6,
        )


def car(m, position, yaw, colour="spruceCar", *, lit=False):
    start = len(m.points)

    def hull(key, parts):
        last = None
        for level, width, front, rear, edge in parts:
            row = [
                m.point((u, v, level))
                for u, v in (
                    (-width + edge, front),
                    (width - edge, front),
                    (width, front + edge),
                    (width, rear - edge),
                    (width - edge, rear),
                    (-width + edge, rear),
                    (-width, rear - edge),
                    (-width, front + edge),
                )
            ]
            if last:
                m.band(key, last + [last[0]], row + [row[0]])
            else:
                m.face(key, *reversed(row))
            last = row
        m.face(key, *last)

    hull(
        colour,
        (
            (0.197, 0.769, -2.011, 2.0, 0.137),
            (0.371, 0.891, -2.173, 2.121, 0.227),
            (0.677, 0.913, -2.117, 2.097, 0.243),
            (0.887, 0.861, -1.951, 1.977, 0.173),
            (0.937, 0.817, -1.137, 1.771, 0.171),
        ),
    )
    hull("slateGlass", ((0.918, 0.811, -1.137, 1.719, 0.191), (1.417, 0.671, -0.377, 1.071, 0.153)))
    hull(
        colour,
        (
            (1.401, 0.691, -0.437, 1.131, 0.153),
            (1.453, 0.657, -0.371, 1.037, 0.217),
            (1.487, 0.591, -0.273, 0.913, 0.27),
        ),
    )
    for s in (-1, 1):
        for d in (-1.317, 1.331):
            tyre(m, 0.847 * s, d, 0.335, s)
        for d, v in ((-1.02, -0.293), (0.41, 0.41), (1.617, 1.017)):
            m.pole(colour, (s * 0.791, d, 0.917), (s * 0.671, v, 1.42), 0.047, 0.037, sides=8)
        m.box("blackSteel", (s * 0.911, 0.0, 0.417), (0.043, 2.051, 0.119))
        m.box("silver", (s * 0.854, 0.08, 0.891), (0.021, 2.491, 0.017))
        m.box("blackSteel", (s * 0.887, -0.637, 1.017), (0.197, 0.137, 0.113))
        m.cushion(colour, (s * 0.987, -0.613, 1.031), (0.137, 0.061, 0.079), sides=13)
        for d in (-0.071, 1.097):
            m.box("iron", (s * 0.887, d, 0.779), (0.041, 0.193, 0.033))
        for j in range(3):
            x = s * (0.497 + 0.093 * j)
            m.box("strikeCold" if lit else "blueglass", (x, -2.071, 0.741 + 0.011 * j), (0.081, 0.107, 0.097))
            m.box("redlamp" if lit else "redEnamel", (x, 2.061, 0.767), (0.091, 0.119, 0.073))
        m.box("vinyl", (s * 0.531, -2.143, 0.417), (0.237, 0.117, 0.157))
    m.box("ink", (0, -2.137, 0.527), (0.831, 0.073, 0.317))
    for h in (0.411, 0.473, 0.537, 0.601):
        m.box("iron", (0, -2.181, h), (0.813, 0.021, 0.009))
    for r in (-1, 1):
        m.box("cobalt", (0, r * 2.143 - 0.049, 0.493), (0.41, 0.019, 0.107))
    origin = Vector(position)

    def at(p):
        x, y, z = p
        return origin + Vector((x * cos(yaw) - y * sin(yaw), x * sin(yaw) + y * cos(yaw), z))

    for j in range(start, len(m.points)):
        m.points[j] = tuple(at(m.points[j]))
    if lit:
        light("Headlamps", at((0, -2.51, 0.741)), 1.341, color=(0.57, 0.731, 1.0))
        light("Rear reflectors", at((0, 2.391, 0.717)), 0.71, color=(1.0, 0.041, 0.027))


def cone(m, x, d, z):
    m.box("ink", (x, d, z + 0.031), (0.423, 0.423, 0.061))
    for a, b, key in (
        (0.061, 0.321, "emberwood"),
        (0.321, 0.431, "oyster"),
        (0.431, 0.557, "emberwood"),
        (0.557, 0.631, "oyster"),
        (0.631, 0.717, "emberwood"),
    ):
        m.put(key, (x, d, z), UP, [(0.191 - 0.211 * h, h) for h in (a, b)], sides=19)


def guard(m, p, side, distances):
    # Follow every change in grade; span seams have a real joining post.
    prior = None
    for d in distances:
        x = p.edge(d, side) + side * 0.473
        z = p.elevation(d)
        m.box("concrete", (x, d, z - 0.157), (0.481, 0.417, 1.017))
        m.box("iron", (x, d, z + 0.431), (0.143, 0.173, 1.271))
        m.box("oyster", (x - 0.083 * side, d, z + 0.931), (0.031, 0.131, 0.107))
        if prior is not None:
            a, b, c = prior
            for h, key, r in ((0.277, "ebony", 0.097), (0.733, "iron", 0.043), (1.073, "silver", 0.053)):
                m.pole(key, (a, b, c + h), (x, d, z + h), r, sides=8)
        prior = x, d, z


def mast(m, x, d, z, side, *, lit):
    base = (x, d, z)
    m.put(
        "iron",
        base,
        UP,
        [(0.221, 0.001), (0.231, 0.171), (0.157, 0.317), (0.113, 1.11), (0.066, 6.91)],
        sides=15,
    )
    m.cable(
        "iron",
        [
            (x - side * a, d, z + h)
            for a, h in ((0, 6.8), (0.07, 7.1), (0.23, 7.37), (0.537, 7.61), (1.27, 7.77), (2.13, 7.77))
        ],
        0.073,
        sides=9,
    )
    m.box("blackSteel", (x - 2.17 * side, d, z + 7.713), (1.171, 0.371, 0.157))
    at = (x - 2.17 * side, d, z + 7.617)
    m.box("sodium" if lit else "cement", at, (0.943, 0.271, 0.073))
    if lit:
        light("Street lamp", (at[0], d, at[2] - 0.17), 13.71, color=(1.0, 0.587, 0.217))
