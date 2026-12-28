"""The same two fish on the surface and in the bright space below it."""

from math import cos, pi, sin, sqrt, tau

from mathutils import Vector

from geometry import Model
from movement import FPS, bind, joint


def fish(m, at, r):
    # Two arcs of radius r/2 meet at the centre. The centre seam is
    # shared in position with independent normals across the two dyes.
    for sign, colour, iris in ((1, "pearlGlaze", "obsidian"), (-1, "obsidian", "pearlGlaze")):
        pivot = m.point(at + Vector((0, -sign * r, 0)))
        last = None
        for k in range(-95, 96):
            angle = sign * k * pi / 192
            y = sin(angle)
            edge = cos(angle)
            mid = sqrt(max(0, abs(y) - y * y)) * (1 if y > 0 else -1)
            row = [m.point(at + Vector((x * r, y * r, 0))) for x in (mid, sign * edge)]
            if last is not None:
                m.band(colour, last, row)
            else:
                m.face(colour, pivot, row[1], row[0])
            last = row
        top = m.point(at + Vector((0, sign * r, 0)))
        m.face(colour, *last, top)
        point = at + Vector((0, -sign * r * 0.5, 0.005))
        m.cushion(iris, point, (0.113 * r, 0.113 * r, 0.011), sides=31)
        m.hoop("silverline", point, 0.119 * r, 0.0063 * r, sides=37)


def revolving(seconds, *, start=0.0):
    """Key every exported sample, including both ends. Automatic
    easing at the outside keys would nearly stop the diagram during
    the first and last half second of the visit."""
    result = []
    for i in range(round(seconds * FPS) + 1):
        t = i / FPS
        age = start + t
        result.append((t, 0.183 * age + 0.071 * sin(0.471 * age)))
    return result


def sign(at, r, turns, *, appearance=None):
    m = Model("Two fish | central inlay")
    fish(m, at, r)
    for key, span, width in (("bronze", 1.021, 0.021), ("silverline", 1.047, 0.009)):
        m.hoop(key, at, r * span, r * width, sides=131)
    for j in range(72):
        a = tau * j / 72
        u = Vector((cos(a), sin(a), 0))
        m.pole(
            "silver" if j % 3 else "gold",
            at + u * (r * 1.079),
            at + u * (r * (1.137 + 0.041 * (j % 3 == 0))),
            r * 0.0067,
            sides=6,
        )
    keys = [(t, (0, 0, 0), (0, 0, q)) for t, q in turns]
    bind(m.build(), joint("Two fish | turn", at, keys, appearance=appearance))
