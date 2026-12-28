"""A pine on the outside of the first turn, within reach of the camera."""

from math import cos, pi, sin

from cliff_pines import cliff_pine
from geometry import Model
from mathutils import Vector
from stonework import boulder


def cone(m, stem, size, rng):
    droop = Vector((0.31, -0.11, -0.95)).normalized()
    normal = droop.orthogonal().normalized()
    tangent = droop.cross(normal)
    stop = stem + size * droop
    m.pole("bark", stem, stop, 0.217 * size, 0.117 * size, sides=9)
    for i in range(69):
        u = 0.04 + 0.94 * i / 69
        a = 2.4 * i
        out = normal * cos(a) + tangent * sin(a)
        side = normal * sin(a) - tangent * cos(a)
        root = stem + size * (u * droop + 0.09 * out)
        length = (0.161 + 0.119 * sin(pi * u)) * size
        anchor = root + length * out + size * 0.119 * droop
        left = anchor - 0.094 * side * size
        right = anchor + 0.094 * side * size
        tip = anchor + size * (0.086 * droop + 0.053 * out)
        ridge = anchor + size * (0.067 * out - 0.056 * droop)
        base = anchor - 0.071 * out * size
        r, x, y, p, z, b = [m.point(pos) for pos in (root, left, right, tip, ridge, base)]
        key = rng.choice(("cedar", "elm", "wornRush"))
        for triangle in ((r, x, z), (r, z, y), (z, x, p), (z, p, y), (r, b, x), (b, r, y), (x, b, p), (p, b, y)):
            m.face(key, *triangle)


def tuft(m, a, b, rng):
    axis = (b - a).normalized()
    normal = axis.orthogonal().normalized()
    tangent = axis.cross(normal)
    m.pole("bark", a, b, 0.0067, 0.0021, sides=6)
    for i in range(39):
        u = (i + 1) / 40
        base = a.lerp(b, u)
        f = 2.4 * i
        for k in (-1, 0, 1):
            phi = f + 0.237 * k
            out = normal * cos(phi) + tangent * sin(phi)
            side = normal * sin(phi) - tangent * cos(phi)
            extent = rng.uniform(0.091, 0.173)
            aim = (out * (0.74 - 0.52 * u) + axis * (0.51 + 0.37 * u)).normalized()
            tint = 0.69 + 0.38 * rng.random()
            previous = None
            for t in (0.0, 0.37, 0.74, 1.0):
                pos = base + extent * (t * aim + 0.21 * t * t * out + Vector((0, 0, -0.117 * t * t)))
                radius = 0.00137 * (1.09 - t**3)
                row = []
                for side_sign in (-1, 1):
                    # U carries the wind travel. The roots stay at zero.
                    p = m.mapped(pos + side * (radius * side_sign), 0.031 * t * t, phi)
                    m.paint[p] = (0.057 * tint * t, 0.237 * tint * t, 0.161 * tint * t, 0.21 + 0.413 * t)
                    row.append(p)
                if previous:
                    m.band("pineNeedle", previous, row, smooth=True)
                previous = row


def needles(profile, rng):
    d = -30.71
    x = profile.edge(d, 1) + 1.39
    z = profile.elevation(d)
    m = Model("Needles | knotted trunk and cones")
    boulder(m, "moss", (x, d, z - 0.683), (1.113, 1.73, 0.913), rng)
    tree = Vector((x, d, z - 0.237))
    limb = cliff_pine(m, tree, 1, 4.91, rng, verge=True)
    end = Vector((4.931, -29.387, profile.elevation(-29.387) + 1.673))
    offset = Vector((0.37, -0.817, 0.41))
    line = []
    for i in range(21):
        t = i / 20
        q = limb.lerp(end, t) + sin(pi * t) * offset + 0.041 * sin(13 * t) * Vector((1, 1, 0))
        line.append(q)
    m.cable("bark", line, 0.067, sides=12, end_radius=0.0071)
    for i in (8, 11, 13, 14, 16, 17, 18, 19):
        v = -1 if i % 2 == 0 else 1
        branch = line[i] + Vector((v * 0.23, 0.147, rng.uniform(0.07, 0.27)))
        m.pole("bark", line[i], branch, 0.021, 0.006, sides=9)
        for j in range(4):
            direction = Vector((v * (0.161 + 0.051 * cos(j)), 0.063 + j * 0.041, 0.119 + 0.13 * sin(2.4 * j)))
            tuft(m, branch.lerp(line[i], 0.157 * j), branch + direction, rng)
        if i in (11, 16, 19):
            cone(m, branch.lerp(line[i], 0.59), rng.uniform(0.11, 0.137), rng)
    m.build()
    return end
