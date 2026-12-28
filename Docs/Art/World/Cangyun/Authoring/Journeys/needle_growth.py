"""Layered sprays of short and long needles on the near mountain pines."""

from math import cos, sin, tau
from random import Random

from mathutils import Vector

UP = Vector((0.0, 0.0, 1.0))


def brush(m, start, direction, size, rng, count):
    """An open, tapered shoot with three irregular ranks of needles.
    The chart's first component is travel in the existing cloth wind field.
    """
    right = direction.cross(UP).normalized()
    top = right.cross(direction)
    right *= size
    top *= size
    forward = direction * size
    shade = rng.uniform(0.731, 1.29)
    phase = rng.random() * tau

    def vertex(p, t, shade):
        idx = m.mapped(p, 0.096 * t * t, phase)
        g = shade * (0.53 + 0.47 * t)
        m.paint[idx] = (0.049 * g, 0.139 * g, 0.079 * g, 0.891)
        return idx

    # A narrow centre tapers into the opening between the last shoots.
    def axis(t):
        return start + forward * t + top * (0.18 * t * t - 0.041 * t) + right * (0.061 * sin(t * 5.13))

    pair = None
    for i in range(5):
        t = i / 4
        radius = 0.047 * (1.0 - 0.949 * t)
        edge = [vertex(axis(t) + s * radius * right, t, 0.61 * shade) for s in (-1, 1)]
        if pair:
            m.band("pineNeedle", pair, edge, smooth=True)
        pair = edge
    for i in range(count):
        t = (i + 0.17) / (count + 1.61)
        angle = i * 2.4 + phase + rng.uniform(-0.111, 0.119)
        root = axis(t)
        # Clumps vary in their inclination and in their relation to
        # the sun. Thin upper edges catch the sky above the valley.
        out = (0.17 + 0.371 * sin(3.0 * t + 0.37)) * (right * cos(angle) + 0.703 * top * sin(angle))
        reach = rng.uniform(0.419, 0.891) * (1.0 - 0.64 * t * t)
        spot = root + reach * (out + forward * 0.439 + top * (0.11 + 0.31 * t))
        along = forward * (0.076 + 0.036 * t) + right * 0.057 * sin(angle) + top * 0.047 * cos(angle)
        colour = shade * (0.87 + 0.193 * sin(angle) + 0.071 * cos(2.0 * angle))
        a = vertex(root, t, 0.59 * colour)
        b = vertex(spot - along, t + 0.086, 0.974 * colour)
        c = vertex(spot + 0.31 * along + 0.517 * reach * out + 0.127 * forward, t + 0.147, 1.31 * colour)
        d = vertex(spot + along, t + 0.103, 1.07 * colour)
        m.smooth.extend((len(m.faces), len(m.faces) + 1))
        m.face("pineNeedle", a, b, c)
        m.face("pineNeedle", a, c, d)


def whorl(m, p, outward, size):
    rng = Random(repr(tuple(round(v, 5) for v in p)))
    side = outward.cross(UP)
    phase = rng.uniform(-0.71, 0.71)
    # Fine growth on the near bends and broad, older fans at the end
    # of the bough. Bent stems keep their own wind phase in both cases.
    close = abs(p.y) < 9.31 or abs(p.y + 29.31) < 2.41
    count = 21 if close else 14
    for j in range(6 if close else 5):
        a = phase + j * 2.399963
        axis = outward * (0.37 + 0.77 * cos(a)) + side * sin(a) + UP * rng.uniform(0.043, 0.621)
        brush(m, p, axis.normalized(), size * rng.uniform(0.713, 1.27), rng, count)
