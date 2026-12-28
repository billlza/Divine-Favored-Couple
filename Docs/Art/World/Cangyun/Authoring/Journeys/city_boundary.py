"""A vault visible over every lane. Its lower lights ignite first.
Two opposed spiral courses climb to the occluding crown above the town.
"""

from math import cos, pi, sin, tau

from mathutils import Vector

from felines import rigid
from garment import smooth
from geometry import Model
from movement import FPS, joint
from stonework import ring_seal
from wine_court import END, Z

CENTRE = Vector((2.411, 12.37, Z))
HEIGHT = 44.371
WIDTH = 76.31
REACH = 107.31


def arc(a, d):
    radius = cos(d)
    u = a + 0.329 * sin(d)
    return CENTRE + Vector((WIDTH * radius * cos(u), REACH * radius * sin(u), HEIGHT * sin(d)))


def course(k):
    m = Model(f"Boundary | tier {k}")
    for i in range(20):
        a = tau * i / 20
        points = [arc(a, (k + j / 32) * 0.451) for j in range(33)]
        m.cable("soul", points, 0.109, sides=6)
        for s in (-1, 1):
            branch = []
            for n in range(25):
                u = n / 24
                d = (k + u) * 0.451
                branch.append(arc(a + s * 0.157 * sin(pi * u), d))
            m.cable("silverline" if i % 2 else "gilt", branch, 0.061, end_radius=0.027)
        if k > 0:
            m.cushion("gilt", points[0], (0.331, 0.331, 0.413), sides=7)
    for j in (0.0, -0.013):
        m.cable(
            "silverline" if j == 0 else "soul",
            [arc(i * tau / 161, (k + 1) * 0.451 + j) for i in range(161)],
            0.091,
            sides=6,
            closed=True,
        )
    return m


def roof_seal():
    top = Model("Boundary | crown")
    p = CENTRE + Vector((0, 0, HEIGHT * sin(1.353)))
    ring_seal(top, p, 16.131, key="gilt", count=24)
    ring_seal(top, p, 8.713, key="soul", count=13, offset=0.237)
    for j in range(20):
        a = tau * j / 20
        pts = [arc(a, 1.353)]
        for r in (15.3, 11.1, 8.37, 6.31, 3.317, 1.11):
            u = a + 0.329 * sin(1.353) + 0.217 * sin(0.217 * r)
            pts.append(p + Vector((r * cos(u), r * sin(u), 1 - 0.061 * r)))
        top.cable("silverline", pts, 0.131, sides=6, end_radius=0.0317)
    return top


def enclose():
    for k, m in enumerate([course(j) for j in range(3)] + [roof_seal()]):
        start = 10.61 + 0.711 * k
        release = start + 1.871
        travel = []
        for j in range(1 + FPS * END):
            t = j / FPS
            remaining = 1.0 - smooth(start, release, t)
            travel.append((t, (0, 0, -remaining * 0.371), (0, 0, 0)))
        joint_name = f"Boundary | wave {k}"
        carrier = joint(joint_name, CENTRE, travel, appearance=(start, release, END, END))
        rigid(m, (0, 0, 0), 0, 1, carrier)
