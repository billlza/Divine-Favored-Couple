"""Common joinery for the prepared coffin and the bronze bier at Linchuan."""

from math import cos, sin, pi
from mathutils import Vector
from geometry import Model
from felines import rigid
from stonework import ring_seal


def coffin(name, xyz, yaw, *, scale=1.0, bronze=False):
    body = "bronze" if bronze else "ebony"
    edge = "gold" if bronze else "iron"
    recess = "teal" if bronze else "ink"
    m = Model(name)
    last = None
    for h, w, d, key in [
        (0.017, 0.447, 1.061, body),
        (0.089, 0.468, 1.071, edge),
        (0.119, 0.471, 1.072, body),
        (0.134, 0.419, 1.047, edge),
        (0.171, 0.411, 1.043, body),
        (0.643, 0.453, 1.072, body),
        (0.682, 0.473, 1.087, edge),
        (0.702, 0.478, 1.091, recess),
        (0.727, 0.481, 1.111, edge),
        (0.752, 0.509, 1.134, body),
        (0.796, 0.509, 1.139, edge),
        (0.834, 0.483, 1.103, body),
        (0.944, 0.277, 0.994, body),
        (0.957, 0.258, 0.976, edge),
    ]:
        row = []
        for x, distance in (
            (-0.81, -1),
            (0.81, -1),
            (1, -0.923),
            (1, 0.904),
            (0.81, 1),
            (-0.81, 1),
            (-1, 0.904),
            (-1, -0.923),
        ):
            row.append(m.point((w * x * (1 + 0.071 * distance), d * distance, h)))
        if last:
            m.join(key, last, row)
        else:
            m.face(recess, *reversed(row))
        last = row
    m.face(body, *last)
    for s in (-1, 1):
        m.box(body, (s * 0.317, 0, 0.013), (0.134, 1.828, 0.026))
        for sign in (-1, 1):
            x = s * 0.419
            y = sign * 0.751
            m.box(edge, (x, y, 0.424), (0.093, 0.121, 0.523))
            m.pole(edge, (x, y, 0.52), (x + s * 0.117, y, 0.52), 0.044, sides=15)
            m.rim(edge, (x + s * 0.086, y, 0.394), 0.123, 0.016, angle=pi / 2, sides=24)
        m.rim(edge, (0, s * 1.068, 0.409), 0.173, 0.012, sides=34)
        for i in range(18):
            d = -0.661 + i * 0.078
            x = s * (0.438 + 0.031 * d)
            m.cable(recess, [(x, d, 0.25), (x, d + 0.037, 0.413), (x, d, 0.571)], 0.013, sides=5)
            m.cushion(edge, (x, d, 0.414), (0.019, 0.021, 0.021), loops=4, sides=8)
        for j in range(-5, 6):
            angle = j * pi / 11
            m.box(edge, (0.217 * sin(angle), 0.504 * s + 0.187 * cos(angle), 0.96), (0.067, 0.017, 0.01), angle)
    ring_seal(m, (0, 0, 0.963), 0.207, key=edge, count=11)
    return rigid(m, Vector(xyz), yaw, scale)
