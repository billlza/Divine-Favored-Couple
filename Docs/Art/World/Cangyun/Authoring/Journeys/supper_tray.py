"""Folded paper, the tray lip underneath a single strip, and a narrow
counter between the two diners. The floor contact is shared with the arcade.
"""

from math import pi
from random import Random

import bpy
from geometry import Model
from mathutils import Vector
from street_bites import X, Y, Z, fry

TOP = 1.031
TABLE = "Late supper | counter"


def soda(m, pos, pigment):
    x, y, z = pos
    m.lathe("pearl", pos, [
        (0.037, 0), (0.039, 0.003), (0.041, 0.027), (0.048, 0.137),
        (0.051, 0.139), (0.051, 0.146), (0.049, 0.149), (0.047, 0.147),
    ], sides=43)
    m.lathe(pigment, pos, [(0.0413, 0.027), (0.04711, 0.117)], sides=47)
    for h, r in ((0.031, 0.0419), (0.111, 0.0471), (0.137, 0.049), (0.149, 0.041)):
        m.hoop("pearl", (x, y, z + h), r, 0.00157, sides=49)
    m.lathe("vinyl", pos, [(0.052, 0.143), (0.053, 0.149), (0.047, 0.153),
                           (0.041, 0.159), (0.039, 0.156), (0.001, 0.155)], sides=47)
    m.pole("palePaper", (x, y, z + 0.151), (x + 0.003, y, z + 0.237), 0.00351, sides=15)
    m.pole("vinyl", (x + 0.003, y, z + 0.236), (x + 0.003, y, z + 0.2373), 0.00283, sides=13)


def carton(m, x, y, h):
    # The turned-up fold holds the single upright strip just ahead of
    # the rest of the batch. Chen can lift it without snagging the rim.
    m.box("palePaper", (x, y - 0.041, TOP + 0.0027), (0.231, 0.19, 0.0051))
    m.box("vinyl", (x, y - 0.041, TOP + 0.0081), (0.237, 0.193, 0.006))
    m.box("palePaper", (x, y - 0.041, TOP + 0.013), (0.229, 0.189, 0.004))
    for s in (-1, 1):
        m.box("vinyl", (x + 0.117 * s, y - 0.041, TOP + 0.015), (0.003, 0.193, 0.019))
        m.box("vinyl", (x, y - 0.041 + 0.095 * s, TOP + 0.015), (0.231, 0.003, 0.019))
    for s in (-1, 1):
        m.box("palePaper", (x + s * 0.071, y - 0.041, h), (0.0017, 0.081, 0.011))
    front = []
    for t, width in ((TOP + 0.013, 0.047), (TOP + 0.067, 0.059), (h - 0.013, 0.071), (h, 0.071)):
        depth = width * 0.573
        row = [m.point((x + sign * width, y - 0.041 + edge * depth, t))
               for sign, edge in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        if front:
            m.join("paperRed" if t < h else "palePaper", front, row)
        front = row
    m.box("palePaper", (x, y, h - 0.0008), (0.141, 0.0091, 0.0016))
    for side in (-1, 1):
        m.box("palePaper", (x, y + side * 0.0057, h + 0.0047), (0.017, 0.0017, 0.0107))
    m.box("ochreSilk", (x, y - 0.041, h - 0.043), (0.129, 0.07, 0.004))
    rng = Random("Late supper | salt")
    for j in range(12):
        i, k = divmod(j, 4)
        xx = x + (k - 1.5) * 0.031 + rng.uniform(-0.003, 0.003)
        yy = y - 0.061 + i * 0.019
        length = rng.uniform(0.053, 0.093)
        start = len(m.points)
        fry(m, Vector(), length, rng.uniform(0.0031, 0.0047), 91 + j)
        for v in range(start, len(m.points)):
            a, b, c = m.points[v]
            m.points[v] = (xx - c + 0.077 * a, yy + b, h - 0.041 + length / 2 + a)
    # Scattered crumbs beyond the tray, never between the hand and the food.
    for i in range(87):
        r = rng.uniform(0.00041, 0.00137)
        m.box("saltFry", (x + rng.uniform(-0.079, 0.079), y - rng.uniform(0.093, 0.121), TOP + 0.016),
              (r, 1.71 * r, r), rng.uniform(-pi, pi))


def counter():
    m = Model(TABLE)
    m.panel("walnut", (X + 0.131, Y, TOP - 0.023), (1.753, 0.391, 0.046), spacing=0.049)
    for side in (-1, 1):
        x = X + 0.131 + side * 0.73
        m.box("blackSteel", (x, Y, (TOP + Z) / 2), (0.087, 0.257, TOP - Z - 0.071))
        m.box("steelRib", (x, Y, Z + 0.023), (0.237, 0.331, 0.047))
        m.box("steelRib", (X + 0.131, Y + side * 0.195, TOP - 0.031), (1.757, 0.007, 0.013))
        soda(m, (4.657, Y + side * 0.077, TOP + 0.00017), "paperRed" if side < 0 else "slateGlass")
    # Frame one is the reference before pickup. Only the underside of
    # the single strip defines the paper lip. The hand remains free to move.
    bpy.context.scene.frame_set(1)
    food = bpy.context.scene.objects["Chen | supper"]
    strip = [food.matrix_world @ v.co for v in food.data.vertices]
    x, y, _ = sum(strip, Vector()) / len(strip)
    h = min(p.z for p in strip) - 0.00039
    if not TOP + 0.11 < h < TOP + 0.27:
        raise ValueError("Unreachable tray")
    carton(m, x, y, h)
    for i in range(7):
        m.box("palePaper", (4.891, Y, TOP + 0.001 + i * 0.0021), (0.131, 0.137, 0.002), 0.011 * i)
    m.build()
