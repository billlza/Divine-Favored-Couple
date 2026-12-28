"""The same tiled ramparts as the lower ward. A return around a
screen wall keeps the memory separate from the present-day courtyard.
"""

from math import cos, pi, sin, tau

from craft import column, lantern, roof, screen
from garden import blades, tree
from gate_lions import guardian
from geometry import Model, light
from lower_ward import district, ground, shophouse
from recalled_guard import FLOOR as Z
from stonework import boulder


def medallion(m, x, y, z, sign):
    for r in (1.537, 1.613, 1.683):
        m.rim("bronze" if r > 1.6 else "gold", (x, y, z), r, 0.0197, sides=81)
    for k in range(14):
        a = tau * k / 14
        cord = []
        for j in range(37):
            u = j / 36
            radius = 0.237 + 1.207 * sin(pi * u)
            b = a + sin(tau * u) * 0.181
            cord.append((x + radius * cos(b), y + sign * (0.073 + 0.021 * sin(pi * u)), z + radius * sin(b)))
        m.cable("verdigris" if k % 2 else "brassThread", cord, 0.033, end_radius=0.011)
    m.cushion("jade", (x, y + 0.13 * sign, z), (0.297, 0.071, 0.297), loops=12, sides=26)


def screen_wall(m):
    x = -2.731
    y = 3.07
    for s, w in ((-1, 10.13), (1, 16.731)):
        side = x + s * 2.541
        centre = side + s * w * 0.5
        m.panel("paperWall", (centre, y, Z + 2.317), (w, 0.493, 4.691), spacing=0.531)
        m.panel("brick", (centre, y, Z + 0.473), (w, 0.817, 0.983), spacing=0.637)
        for j in range(5):
            u = side + s * w * j / 4
            column(m, u, y, Z, 4.711, 0.271, timber="ebony")
        for v in (-1, 1):
            for h in (1.13, 4.477):
                m.box("walnut", (centre, y + v * 0.31, Z + h), (w, 0.187, 0.167))
            if s > 0:
                medallion(m, side + 6.131, y + 0.271 * v, Z + 2.8, v)
        roof(m, (centre, y, Z + 4.713), w + 0.711, 3.317, 1.137, pitch=0.491)
        for v in (-1, 1):
            m.pole("elm", (side, y, Z + 3.873), (side, y + 1.131 * v, Z + 3.873), 0.071)
            lantern(m, (side, y + 0.91 * v, Z + 3.243), 1.13, "lamp", illuminated=True, fitted=True)
    roof(m, (x, y, Z + 4.311), 6.413, 4.313, 1.831, pitch=0.371)
    m.box("elm", (x, y, Z + 4.177), (5.71, 0.617, 0.43))


def paving(m, p, rng):
    m.panel("jet", (0, 0, Z - 0.517), (151.0, 213.0, 1.017), spacing=3.613)
    ground(m, p.d[0] - 13, p.d[-1] + 13, rng)
    # Keep the two action areas, the two ashlar courses and both
    # foot contacts on one datum, including the intermission.
    for s in (-1, 1):
        for i in range(23):
            d = -66 + 6.23 * i
            u = 8.37 * s
            m.box("grey", (u, d, Z + 0.131), (0.537, 6.111, 0.29))
            for k in range(17):
                m.box("walnut", (u + 0.431 * s, d - 2.891 + 0.371 * k, Z + 0.037), (0.377, 0.11, 0.073))


def walks(p, rng):
    district("Street | south", east=True)
    m = Model("East | stone and elm")
    paving(m, p, rng)
    screen_wall(m)
    for s in (-1, 1):
        for y in (-63.13, -51.917, -39.71, -27.71, 34.13, 46.371, 59.11, 71.13):
            shophouse(m, s, y, rng.uniform(6.331, 9.13), rng)
        for d in (-14.11, 18.11):
            x = s * 9.571
            m.box("wornWall", (x + 0.41 * s, d, Z + 1.93), (0.471, 19.73, 3.973))
            m.box("brick", (x + 0.17 * s, d, Z + 0.53), (0.691, 19.91, 1.131))
            roof(m, (x + s * 1.17, d, Z + 3.917), 7.71, 21.113, 1.73, pitch=0.557)
            for j in range(5):
                v = d + (j - 2) * 3.871
                column(m, x - 0.313 * s, v, Z, 4.713, 0.177, timber="lacquer")
                screen(m, x + 0.11 * s, v, Z + 1.241, 3.411, 0.171, 2.17, pi / 2, key="walnut")
                if j % 2 == 0:
                    lantern(m, (x - 0.533 * s, v, Z + 2.931), 1.017, illuminated=True, fitted=True)
        for y in (-30.31, -21.31, -7.41, 9.713, 25.93, 31.31, 49.17):
            x = s * (6.571 + rng.uniform(-0.291, 0.731))
            tree(
                m,
                (x, y, Z - 0.237),
                rng.uniform(4.517, 7.113),
                rng,
                species="peach" if y > 0 else "pine",
                full=False,
            )
            for j in range(8):
                a = j * tau / 8
                u = x + cos(a) * 0.891
                v = y + sin(a) * 1.33
                boulder(m, "moss", (u, v, Z - 0.173), (0.51, 0.57, rng.uniform(0.37, 0.731)), rng)
                blades(m, (u, v, Z + 0.047), rng.uniform(0.47, 0.791), rng, stems=11)
        guardian(-0.671 + s * 4.337, -33.37, Z, s)
    m.build()
    light("East | low fill", (3.61, -10.731, Z + 2.31), 3.337, color=(1.0, 0.71, 0.47), landmark=True)
    light("East | jacket", (3.773, 20.317, Z + 2.17), 3.417, color=(0.917, 0.771, 0.613), landmark=True)
    light("East | Bai", (4.513, 19.737, Z + 2.73), 2.713, color=(0.731, 0.893, 1.117), landmark=True)
