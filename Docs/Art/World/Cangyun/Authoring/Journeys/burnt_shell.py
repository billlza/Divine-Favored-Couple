"""Damage on the three shells the returning pair examine. The cut and
the scorched channels displace the abdomen itself. Fine hairs start on
the plates and are missing from the hottest part of the burn.
"""

from math import cos, exp, pi, sin, tau
from random import Random

from garment import smooth
from mathutils import Vector


def distance_to_scar(x, y, cut):
    if cut:
        return abs(y + 0.29 * x)
    # A sinuous conducting path with much smaller, tapered lateral forks.
    trunk = 0.117 * x + 0.037 * sin(27 * x) + 0.009 * sin(73 * x) + 0.006 * sin(157 * x)
    distance = abs(y - trunk)
    for i, (origin, side) in enumerate((
        (-0.32, 1), (-0.247, -1), (-0.13, 1), (-0.071, -1),
        (0.087, 1), (0.179, -1), (0.273, 1), (0.33, -1),
    )):
        h = side * (y - 0.117 * origin - 0.037 * sin(27 * origin))
        length = 0.321 + 0.137 * sin(7.31 * i)
        if not 0 < h < length:
            continue
        offset = 0.093 * h + 0.017 * sin(61 * h + i) + 0.009 * sin(137 * h)
        fork = abs(x - origin - offset) + 0.047 * h / length
        distance = min(distance, fork)
    return distance


def plates(m, core, scale, *, cut):
    count, rings = 83, 101
    origin = core + scale * Vector((0, 0.651, 0.091))
    rng = Random("Gate | incision" if cut else "Gate | scorched")
    below = m.point(origin + scale * Vector((0, -0.739, 0)))
    previous = []
    rows = []
    for j in range(1, rings):
        tilt = pi * (j / rings - 0.5)
        y, breadth = 0.739 * sin(tilt), cos(tilt)
        row = []
        for i in range(count):
            a = tau * i / count
            x = 0.527 * sin(a) * breadth
            z = 0.417 * cos(a) * breadth
            plate = 2.71 * sin(23 * y + 1.137 * cos(a)) - 0.871 * cos(51 * y)
            pore = sin(57 * x + 5.317 * y) * cos(89 * y + 5.113 * x)
            scale_edge = smooth(0.15, 1.0, abs(sin(a))) * smooth(0.01, 0.47, breadth)
            d = distance_to_scar(x, y, cut)
            top = smooth(0.031, 0.177, z)
            scar = top * exp(-(d / (0.023 if cut else 0.039)) ** 2)
            halo = top * exp(-(d / (0.057 if cut else 0.121)) ** 2)
            groove = (0.067 if cut else 0.039) * scar
            texture = 0.0027 * pore + scale_edge * 0.0039 * plate
            normal = Vector((x / 0.527 ** 2, y / 0.739 ** 2, z / 0.417 ** 2)).normalized()
            point = origin + scale * (Vector((x, y, z)) + normal * (texture - groove))
            index = m.point(point)
            value = (0.061 + 0.013 * pore + 0.0061 * plate) * (1 - 0.71 * halo)
            edge = (halo - scar) * (0.197 if cut else 0.031)
            m.paint[index] = (0.713 * value + edge, 0.671 * value + 0.73 * edge,
                              value + 0.41 * edge, 0.61 + 0.33 * halo)
            row.append(index)
            if halo > 0.31 or z < -0.07 or rng.random() > 0.057:
                continue
            length = rng.uniform(0.013, 0.057) * scale
            tangent = normal + Vector((0.17 * sin(7 * a), 0.617, 0.07))
            end = point + length * tangent
            rows.append((point - normal * 0.003, point + normal * (0.37 * length), end))
        for i in range(count):
            k = (i + 1) % count
            m.smooth.append(len(m.faces))
            if previous:
                m.face("tidePlate", previous[i], previous[k], row[k], row[i])
            else:
                m.face("tidePlate", below, row[k], row[i])
        previous = row
    cap = m.point(origin + scale * Vector((0, 0.739, 0)))
    for i in range(count):
        m.smooth.append(len(m.faces))
        m.face("tidePlate", previous[i], previous[(i + 1) % count], cap)
    for i, line in enumerate(rows):
        m.cable("ink" if i % 7 else "blackSteel", line, 0.00197 * scale, sides=4, end_radius=0.00039)
