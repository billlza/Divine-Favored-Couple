"""The empty washing pavilion at Yaochi. The material of the discarded
linen is carried over from the earlier, underground scenes.
"""

from math import cos, sin, tau, pi
from mathutils import Vector
from blossom import flower
from craft import column, lantern, roof, screen
from danyun import COAT, HEM
from guest_room import comb
from geometry import Model, light
from yaochi_brazier import jars

BASE = 12.716


def hanging(m, x, y, level, coat, edge, phase):
    """One continuous cloth surface folds over both sides of the rack."""
    prev = None
    for k in range(51):
        t = (k - 25) / 25
        side = 1 if t >= 0 else -1
        row = []
        for j in range(32):
            u = (j - 15.5) / 15.5
            wave = sin(u * 11.731 + 3 * t + phase) + 0.41 * sin(u * 19.967 + t)
            a = x - 0.361 * u * (1 + 0.127 * abs(t)) + 0.023 * t * sin(phase + t * 5)
            b = y + 0.031 * sin(max(-1, min(1, t * 9)) * pi / 2) + side * abs(t) ** 0.71 * (0.043 + 0.029 * wave)
            h = (
                level
                + 0.033 * cos(min(1, abs(t) * 9) * pi / 2)
                - abs(t) ** 1.189 * (0.993 + 0.083 * side + 0.027 * wave)
            )
            row.append(m.mapped((a, b, h), j / 31, k / 50))
        if prev:
            m.band(edge if k in (2, 3, 48, 49) else coat, prev, row, smooth=True)
        prev = row
    m.cable(edge, [m.points[v] for v in prev], 0.0037, sides=6)


def bath(m, x, y, rng):
    m.lathe(
        "cedar",
        (x, y, BASE),
        [
            (0.601, 0),
            (0.646, 0.066),
            (0.686, 0.49),
            (0.711, 0.732),
            (0.704, 0.749),
            (0.667, 0.75),
            (0.651, 0.736),
            (0.591, 0.071),
        ],
        sides=58,
    )
    for i in range(32):
        a = i * tau / 32
        m.pole(
            "elm",
            (x + 0.647 * cos(a), y + 0.647 * sin(a), BASE + 0.067),
            (x + 0.711 * cos(a), y + 0.711 * sin(a), BASE + 0.727),
            0.0061,
            sides=5,
        )
    for r, dz in ((0.653, 0.088), (0.663, 0.21), (0.706, 0.617), (0.708, 0.671), (0.702, 0.739)):
        m.hoop("bronze", (x, y, BASE + dz), r, 0.011, sides=61)
    m.lathe("pond", (x, y, BASE + 0.621), [(0.648, 0.0), (0.648, 0.013)], sides=58)
    for j in range(33):
        a = tau * rng.random()
        r = rng.uniform(0.113, 0.581)
        m.cushion(
            "pinkSnow" if j % 4 else "lotus",
            (x + r * cos(a), y + r * sin(a), BASE + 0.634),
            (0.029, 0.017, 0.0036),
            yaw=2 * a + 0.143 * j,
        )
    m.box("cedar", (x + 0.419, y, BASE + 0.769), (0.221, 1.57, 0.038))
    m.hoop("gold", (x + 0.412, y + 0.411, BASE + 0.797), 0.081, 0.0081, sides=41)
    jars(m, x + 0.412, y + 0.411, BASE + 0.787, 0.089, True)
    comb(m, x + 0.377, y - 0.307, BASE + 0.789, 1.331)


def changing(rng):
    m = Model("Yaochi | after the bath")
    b = BASE
    m.panel("cedar", (-4.817, -32.111, b - 0.209), (6.757, 5.86, 0.418), spacing=0.331)
    for x in (-7.914, -1.997):
        for y in (-34.721, -29.531):
            column(m, x, y, b, 3.791, 0.131, timber="ebony", metal="gold")
    for j in range(3):
        y = -33.731 + j * 1.64
        screen(m, -7.914, y, b, 1.636, 0.11, 3.649, pi / 2, "elm")
        m.box("paperLight", (-8.008, y, b + 1.833), (0.037, 1.65, 3.672))
        if j != 1:
            lantern(m, (-7.441, y, b + 2.711), 0.716, "lamp", fringe="teal", illuminated=True)
    for y in (-34.671, -29.543):
        m.box("cedar", (-4.891, y, b + 3.587), (6.727, 0.181, 0.31))
        for j in range(2):
            x = -6.569 + j * 2.38
            screen(m, x, y, b, 2.347, 0.116, 2.771)
            offset = -0.169 if y < -32 else 0.169
            screen(m, x, y + offset, b + 0.119, 2.341, 0.076, 2.584, key="cedar")
            m.box("silkHem", (x, y + (-0.088 if y < -32 else 0.088), b + 1.397), (2.354, 0.039, 2.792))
    for side in (-1, 1):
        y = -32.171 + side * 2.697
        for x in (-7.36, -4.87, -2.713):
            lantern(m, (x, y, b + 2.916), 0.929, "lamp", frame="gold", fringe="teal", illuminated=True)
    roof(m, (-4.911, -32.131, b + 3.714), 7.714, 6.726, 1.34, colour="celadon")
    bath(m, -4.331, -32.818, rng)
    for x in (-5.371, -3.531):
        m.box("cedar", (x, -31.381, b + 0.896), (0.071, 0.091, 1.79))
        m.box("ebony", (x, -31.381, b + 0.047), (0.207, 0.773, 0.094))
        m.cushion("gold", (x, -31.381, b + 1.794), (0.059, 0.059, 0.069), sides=14, loops=8)
    m.pole("cedar", (-5.631, -31.381, b + 1.676), (-3.289, -31.381, b + 1.676), 0.034, sides=18)
    hanging(m, -4.857, -31.381, b + 1.676, COAT, HEM, 0.76)
    hanging(m, -4.051, -31.381, b + 1.676, "iceSilk", "teal", 1.81)
    m.panel("elm", (-2.986, -31.423, b + 0.406), (0.571, 1.23, 0.079), spacing=0.121)
    for s in (-1, 1):
        for t in (-1, 1):
            m.box("ebony", (-2.986 + s * 0.213, -31.423 + t * 0.476, b + 0.204), (0.066, 0.066, 0.407))
    jars(m, -2.946, -31.617, b + 0.448, 0.119, False)
    at = Vector((-2.964, -31.067, b + 0.451))
    m.lathe("pearlGlaze", at, [(0.073, 0), (0.112, 0.109), (0.077, 0.216), (0.051, 0.34), (0.042, 0.345)], sides=31)
    for s in range(7):
        tip = at + Vector((rng.uniform(-0.163, 0.196), rng.uniform(-0.17, 0.214), rng.uniform(0.493, 0.77)))
        m.cable("reed", [at + Vector((0, 0, 0.191)), at + Vector((0, 0, 0.349)), tip], 0.0041, sides=6)
        flower(m, tip, Vector((0.61, 0.119, 0.761)), rng.uniform(0.047, 0.078), rng, True)
    light("Yaochi | sill", (-3.13, -33.617, b + 2.096), 1.26, color=(0.591, 0.773, 0.937))
    m.build()
