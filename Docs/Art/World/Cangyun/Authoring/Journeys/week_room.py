"""Inside and outside the same threshold at Shelter Zero."""

from math import cos, pi, sin
from random import Random

from bureau import quarters
from geometry import Model, light

FLOOR = 0.54
DOOR = 3.078


def herbs(m, x, y, z):
    """A small tray with linen, stems, rolled leaves and exposed roots."""
    rng = Random("Zero | daily herbs")
    m.panel("walnut", (x, y, z + 0.011), (0.413, 0.293, 0.022), spacing=0.071)
    for s in (-1, 1):
        m.box("elm", (x + 0.201*s, y, z + 0.031), (0.013, 0.293, 0.049))
        m.box("elm", (x, y + 0.143*s, z + 0.031), (0.403, 0.011, 0.049))
    m.box("palePaper", (x, y, z + 0.023), (0.377, 0.267, 0.003))
    for j in range(11):
        x0 = x - 0.129 + rng.uniform(-0.021, 0.017)
        y0 = y + (j-5) * 0.0167
        h = z + 0.029 + rng.uniform(0.001, 0.011)
        end = y0 + rng.uniform(-0.023, 0.023)
        stem = [(x0 + 0.279*u, y0 + (end-y0)*u, h + 0.003 * sin(5.17*u)) for u in [i/16 for i in range(17)]]
        m.cable("cedar", stem, 0.00317, sides=7, end_radius=0.00091)
        for k in range(4):
            root = [(x0-0.005*i, y0+0.0013*k*i + 0.0027*sin(k + 0.7*i), h - 0.0004*i)
                    for i in range(8)]
            m.cable("brassThread", root, 0.00083, sides=5, end_radius=0.00021)
        for k in range(4):
            sx, sy, sz = stem[4+k*3]
            angle = (1 if k % 2 else -1) * rng.uniform(0.47, 0.93)
            tip = rng.uniform(0.029, 0.063)
            edge, mid, other = [], [], []
            for i in range(11):
                u = i / 10
                w = 0.0013 + 0.0097 * sin(pi * u)
                for sign, ids in ((-1, edge), (0, mid), (1, other)):
                    p = (sx + u*tip*cos(angle) - sign*w*sin(angle), sy + u*tip*sin(angle) + sign*w*cos(angle),
                         sz + 0.037*u + 0.017*sin(4.13*u) - abs(sign)*0.47*w)
                    ids.append(m.point(p))
            m.band("celadonLeaf", edge, mid, smooth=True)
            m.band("celadonLeaf", mid, other, smooth=True)


def room(p, *, closed):
    quarters(p, Random("Cangyun.shelter"), staffed=False)
    m = Model("Zero | inner door and reading lamps")
    for s in (-1, 1):
        # The tracks and status strip occupy the same places on both visits.
        for z in (FLOOR+0.113, FLOOR+2.297):
            m.box("steelRib", (s * 2.121, DOOR-0.267, z), (0.077, 0.037, 0.113))
        m.box("airlock", (s * 2.117, DOOR-0.287, FLOOR+1.951), (0.013, 0.021, 0.511))
        if closed:
            m.panel("slateGlass", (s*0.991, DOOR, FLOOR+1.391), (1.981, 0.127, 2.771), spacing=0.217)
            for h in (0.113, 0.197, 0.781, 1.79, 2.297, 2.471):
                m.box("iron", (s*0.993, DOOR-0.073, FLOOR+h), (1.917, 0.019, 0.033))
            m.box("silver", (s*0.117, DOOR-0.087, FLOOR+1.27), (0.017, 0.019, 1.871))
            for h in (1.07, 1.39):
                m.pole("steelRib", (s*.27, DOOR-.071, FLOOR+h), (s*.27, DOOR-.147, FLOOR+h),
                       0.011, sides=17)
            m.pole("steelRib", (s*.27, DOOR-.147, FLOOR+1.07), (s*.27, DOOR-.147, FLOOR+1.39),
                   0.013, sides=19)
    if closed:
        herbs(m, 1.331, DOOR-0.441, FLOOR)
    else:
        x, y = 3.313, 10.317
        m.panel("elm", (x, y, FLOOR+0.733), (0.831, 0.537, 0.079), spacing=0.073)
        for sign in (-1, 1):
            for side in (-1, 1):
                m.box("iron", (x+sign*0.337, y+side*0.19, FLOOR+0.36), (0.041, 0.041, 0.71))
        herbs(m, x, y, FLOOR + 0.773)
    m.build()
    light("Zero | door edge", (1.413, 1.971, 3.377), 3.11, color=(.431,.813,1.17), landmark=True)
    light("Zero | soft return", (1.71, 7.11, 3.137), 3.391, color=(.631,.813,1.131), landmark=True)
    light("Zero | window", (4.371, 9.931, 2.737), 3.11, color=(1.213,.931,.731), landmark=True)
