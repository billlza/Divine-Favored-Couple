"""An invented night approach from a sidewalk to Chen's desk.
The later crossing uses the same skyline and desk before the threshold.
"""

from math import cos, sin
from random import Random

from avenue import office
from bureau import sofa
from canal_city import offices, road_car
from garden import blades, tree
from geometry import Model, light, track
from night_desk import Z, desk
from reading_alcove import reading
from urban_distance import distant


def avenue(*, threshold):
    rng = Random("Apartment | outer road")
    m = Model("Study | skyline")
    m.box("concrete", (0, 0, -2), (417, 377, 4))
    for j in range(2):
        y = -23.7 + 58.13 * j
        m.box("asphalt", (0, y, 0.173), (203, 10.71, 0.341))
        for s in (-1, 1):
            m.box("pale", (0, y + s * 5.17, 0.261), (203, 0.113, 0.191))
            m.box("concrete", (0, y + s * 5.93, 0.227), (203, 1.171, 0.471))
            for i in range(14):
                x = -92.731 + i * 13.671 + 0.73 * s + rng.uniform(-1.171, 1.171)
                road_car(m, x, y + 2.73 * s, s, rng)
                a = i * 14.1 - 91
                m.pole("iron", (a, y + s * 5.91, 0.31), (a, y + s * 5.91, 5.71), 0.091, sides=9)
                m.pole("vinyl", (a, y + s * 5.91, 5.71), (a, y + s * 4, 6.293), 0.079, sides=9)
                m.cushion("sodium", (a, y + s * 4.17, 6.211), (0.131, 0.47, 0.091), loops=7, sides=11)
        for h in range(64):
            m.box("ochre", (-98 + h * 3.113, y, 0.353), (1.71, 0.13, 0.017))
    for s in (-1, 1):
        for i, (x, y) in enumerate(
            (
                (22, -43),
                (23, -3),
                (29, 17),
                (23, 57),
                (42, 3),
                (52, 64),
                (42, -44),
                (67, -13),
                (73, 15),
                (69, -54),
                (72, 49),
            )
        ):
            if i % 3 == 1:
                office(m, s * x, y, 0.071, 12.91, 15.71, rng.randint(8, 15), rng)
            else:
                offices(m, s * x, y, 13.11, 14.17, rng.uniform(22.71, 67.13), rng, trim=i < 7)
        # Leave the north end open for the climb in the second visit.
        for j in range(13):
            if threshold and s > 0:
                break
            x = -147 + 24.37 * j
            distant(
                m, x, s * (106 + 9.7 * sin(x)), 0, rng.uniform(15.17, 20.37), 16.43, rng.randint(7, 31), rng
            )
        for j in range(8):
            y = -79 + 22.17 * j
            # The north-east tower otherwise peeks between the bridge
            # and the saddle. Move both end towers beyond the south row,
            # preserving the skyline and window patterns at the desk.
            if threshold and y > 70:
                y -= 215
            distant(m, s * 117, y, 0, 15.47, 16.871, rng.randint(9, 27), rng)
    m.build()


def gallery(m, p, a, b, rng):
    track(
        m,
        p,
        a,
        b,
        keys=("concrete", "wornFloor", "cement", "concrete"),
        span=0.891,
        apron=2.217,
        columns=7,
        bed="cement",
        rng=rng,
    )
    for j, (lo, hi) in enumerate(p.bands(a, b, 3.17)):
        for s in (-1, 1):

            def at(d, h, s=s):
                return p.edge(d, s) + s * 1.791, d, p.elevation(d) + h

            for z, key, size in (
                (-0.271, "vinyl", 0.177),
                (0.577, "iron", 0.039),
                (1.113, "blackSteel", 0.071),
            ):
                m.pole(key, at(lo, z), at(hi, z), size, sides=8)
            m.pole("iron", at(lo, -0.37), at(lo, 1.13), 0.053, sides=9)
            if not j % 3:
                m.cushion("lamp", at(lo, 1.231), (0.081, 0.073, 0.147), loops=7, sides=13)
            if not j % 2 and (hi < -31 or lo > 49):
                x, y, z = at(lo, -0.117)
                m.box("cement", (x, y, z * 0.5), (0.71, 1.11, z + 0.031))
        if j % 5 == 4:
            light(f"Study | railing {lo}", at(lo, 1.237), 2.13, color=(0.73, 0.91, 1.17))


def interior(m, rng):
    m.panel("wornFloor", (0, 19, Z - 0.111), (18, 66, 0.222), spacing=0.417)
    m.box("cement", (0, 2, Z - 6.737), (17.913, 31.917, 13.217))
    m.box("cement", (0, 46, Z - 6.731), (17.913, 12, 13.217))
    for y in (23.7, 45.37):
        for j in range(13):
            x = -7.837 + 1.317 * j
            m.box("iron", (x, y, Z - 0.393), (0.217, 14.31, 0.541))
    for s in (-1, 1):
        x = 8.713 * s
        for j in range(6):
            y = -11 + 6 * j
            m.box("vinyl", (x, y, Z + 1.917), (0.173, 0.237, 3.837))
            m.box("wornWall", (x, y, Z + 0.39), (0.113, 5.997, 0.78))
            m.box("walnut", (x, y, Z + 0.81), (0.371, 6.001, 0.061))
            m.box("cement", (x, y, Z + 3.641), (0.271, 5.997, 0.461))
            for v in (-2, -1, 1, 2):
                m.box("blackSteel", (x, y + v, Z + 2.117), (0.097, 0.057, 2.733))
            for h in (0.927, 2.873, 3.19):
                m.box("ink", (x, y, Z + h), (0.103, 5.997, 0.053))
        m.box("wornWall", (x * 0.7, -4.531, Z + 1.813), (5.71, 0.187, 3.671))
        m.box("walnut", (x * 0.817, 16.631, Z + 1.833), (3.131, 0.371, 3.671))
        for i in range(12):
            d = 23.317 + 2.471 * i
            m.box("cement", (x, d, Z + 0.29), (0.637, 2.47, 0.581))
            m.box("iron", (x, d, Z + 0.817), (0.071, 0.103, 1.21))
            m.box("blackSteel", (x, d, Z + 1.337), (0.171, 2.471, 0.17))
    m.box("cement", (0, 3.913, Z + 3.971), (18.17, 36.071, 0.291))
    for i in range(8):
        d = -11.171 + i * 4.471
        m.box("walnut", (0, d, Z + 3.613), (17.537, 0.217, 0.521))
        m.box("amberglass", (0.11, d, Z + 3.347), (1.313, 0.107, 0.023))
        light(f"Study | ceiling {i}", (0.11, d, Z + 3.217), 3.71, color=(1.173, 0.871, 0.57))
    for s in (-1, 1):
        for j in range(3):
            x = s * (6.313 + 1.117 * (j % 2))
            y = 24.531 + 10.377 * j
            m.box("concrete", (x, y, Z + 0.317), (1.791, 5.791, 0.637))
            m.box("earth", (x, y, Z + 0.517), (1.653, 5.731, 0.331))
            for i in range(11):
                blades(m, (x + 0.417 * sin(i), y + 0.527 * (i - 5), Z + 0.673), 0.591, rng, flower="bud")
            tree(m, (x, y, Z + 0.391), rng.uniform(3.117, 5.471), rng, species="peach", full=True)
    for y in (-9.137, 1.271, 9.717):
        sofa(m, -5.937, y, Z, 1)
    for x, y in ((6.917, 1.71), (-4.331, 12.37), (7.31, 13.77)):
        m.lathe(
            "porcelain",
            (x, y, Z),
            [(0.21, 0), (0.231, 0.061), (0.273, 0.47), (0.33, 0.61), (0.321, 0.71)],
            sides=41,
        )
        m.cushion("earth", (x, y, Z + 0.673), (0.313, 0.313, 0.067), loops=6, sides=17)
        for k in range(3):
            blades(
                m,
                (x + 0.113 * cos(3 * k), y + 0.117 * sin(3 * k), Z + 0.71),
                rng.uniform(0.971, 1.531),
                rng,
                stems=17,
            )
    light("Study | window", (6.317, 6.941, Z + 2.313), 3.317, color=(0.547, 0.913, 1.47), landmark=True)
    light("Study | landing", (3.711, 5.617, Z + 2.331), 2.473, color=(1.117, 0.913, 0.713), landmark=True)


def night(p, *, threshold=False):
    avenue(threshold=threshold)
    rng = Random("Apartment | walk")
    m = Model("Study | gallery")
    gallery(m, p, -56, -14, rng)
    gallery(m, p, 52, 72, rng)
    interior(m, rng)
    m.build()
    reading()
    desk()
