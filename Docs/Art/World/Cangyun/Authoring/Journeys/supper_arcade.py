"""Under the covered pavement below the Agency. Steel at the fryer,
brushed paper at the counter and traffic beyond the last row of posts.
"""

from math import pi, sin
from random import Random

from city_link import AMBER, ICE, artery, skyline
from garden import tree
from geometry import Model, light
from street_bites import X, Y, Z
from supper_tray import soda


def table(m, x, y, h):
    m.lathe("iron", (x, y, Z), [
        (0.431, 0.011), (0.371, 0.049), (0.101, 0.069), (0.039, 0.183),
        (0.039, h - 0.15), (0.147, h - 0.073),
    ], sides=19)
    m.lathe("walnut", (x, y, Z + h), [
        (0.071, -0.073), (0.453, -0.067), (0.471, -0.013), (0.453, 0), (0.001, 0),
    ], sides=31)
    m.hoop("brassThread", (x, y, Z + h - 0.031), 0.47, 0.009, sides=39)
    for s in (-1, 1):
        yy = y + s * 0.77
        m.cushion("paperRed", (x, yy, Z + 0.523), (0.217, 0.217, 0.061), loops=6, sides=17)
        for j in range(4):
            a = pi * j / 2 + 0.137
            m.pole("blackSteel", (x + 0.143 * sin(a), yy + 0.143 * sin(a+pi/2), Z + 0.511),
                   (x + 0.23 * sin(a+0.41), yy + 0.23 * sin(a+pi/2+0.41), Z), 0.017, sides=8)
        m.hoop("iron", (x, yy, Z + 0.193), 0.189, 0.013, sides=19)


def shutters(m, d, colour):
    m.box("vinyl", (-6.17, d, Z + 4.193), (1.37, 7.913, 8.37))
    m.box("midnight", (-5.613, d, Z + 0.513), (0.371, 7.871, 1.017))
    for j in range(5):
        y = d - 2.931 + 1.473 * j
        m.box("blackSteel", (-5.171, y, Z + 1.93), (0.077, 0.117, 3.73))
        m.box("avenueGlass", (-5.293, y, Z + 1.931), (0.139, 1.43, 3.17))
    for j in range(43):
        h = Z + 0.137 + j * 0.079
        m.box("iron", (-5.031, d, h), (0.031, 7.31, 0.057))
        m.box("blackSteel", (-5.021, d, h - 0.029), (0.031, 7.31, 0.013))
    m.box(colour, (-4.973, d, Z + 3.971), (0.473, 7.71, 0.791))
    for s in (-1, 1):
        m.box("steelRib", (-4.813, d + 3.791 * s, Z + 1.987), (0.37, 0.17, 4.013))
        m.box("paperLight", (-4.731, d, Z + 3.917 + 0.307 * s), (0.073, 7.37, 0.037))
    m.box("iron", (-4.37, d, Z + 3.37), (2.217, 7.917, 0.073))
    m.box(colour, (-3.27, d, Z + 3.217), (0.039, 7.713, 0.313))


def fryer(m, d):
    x, h = -5.23, Z + 0.98
    m.panel("steelRib", (x, d, h - 0.173), (0.973, 1.337, 0.343), spacing=0.13)
    m.box("blackSteel", (x, d, h + 0.011), (0.853, 1.217, 0.027))
    for side in (-1, 1):
        centre = d + 0.293 * side
        m.box("bronze", (x, centre, h + 0.033), (0.803, 0.531, 0.019))
        for j in range(31):
            y = centre + (j - 15) * 0.017
            m.cable("silver", [(x + u, y, h + z) for u, z in (
                (-0.41, 0.211), (-0.33, 0.057), (0.33, 0.057), (0.41, 0.211)
            )], 0.003, sides=5)
        for j in range(37):
            u = x + (j - 18) * 0.018
            m.cable("silver", [(u, centre + v, h + z) for v, z in (
                (-0.253, 0.211), (-0.231, 0.051), (0.231, 0.051), (0.253, 0.211)
            )], 0.003, sides=5)
        m.pole("vinyl", (x - 0.37, centre, h + 0.127), (x - 0.79, centre, h + 0.331), 0.027, sides=11)
        m.pole("redlamp", (x + 0.493, centre, h - 0.117), (x + 0.51, centre, h - 0.117), 0.029, sides=11)


def cart(m):
    m.box("midnight", (-6.291, Y, Z + 2.37), (0.319, 15.871, 4.713))
    m.box("paperRed", (-4.713, Y, Z + 0.413), (2.417, 13.317, 0.827))
    m.panel("walnut", (-4.117, Y, Z + 0.951), (1.231, 13.331, 0.123), spacing=0.13)
    for side in (-1, 1):
        m.box("paperRed", (-4.731, Y + side * 6.717, Z + 1.93), (2.713, 0.197, 3.817))
        m.box("iron", (-5.131, Y + side * 4.171, Z + 1.913), (0.87, 2.913, 0.073))
        for i in range(9):
            soda(m, (-4.913, Y + 4.131 * side + 0.31 * (i - 4), Z + 1.951),
                 "paperRed" if i % 3 else "teal")
        for j in range(5):
            x, y = -3.813 - 0.11 * (j % 2), Y + side * 3.93 + j * 0.171
            m.lathe("paperRed" if j % 2 else "pearl", (x, y, Z + 1.017),
                    [(0.049, 0), (0.051, 0.15), (0.031, 0.177), (0.017, 0.217)], sides=15)
            m.hoop("vinyl", (x, y, Z + 1.203), 0.023, 0.006, sides=17)
        fryer(m, Y + 1.131 * side)
    for i in range(31):
        y = Y + (i - 15) * 0.43
        key = "palePaper" if i % 4 in (1, 2) else "paperRed"
        m.box(key, (-4.471, y, Z + 3.817), (3.71, 0.429, 0.073))
        m.box(key, (-2.631, y, Z + 3.581), (0.061, 0.429, 0.417))
    for i in range(6):
        y = Y + (i - 2.5) * 2.231
        m.pole("iron", (-3.571, y, Z + 3.731), (-3.571, y, Z + 3.057), 0.011)
        m.lathe("ink", (-3.571, y, Z + 2.917), [(0.257, 0), (0.137, 0.11), (0.037, 0.173)], sides=23)
        m.cushion("studio", (-3.571, y, Z + 2.913), (0.141, 0.141, 0.057), sides=19)
        light("Window | menu light", (-3.571, y, Z + 2.717), 3.713, color=AMBER)


def arcade():
    rng = Random("Food arcade | C Province")
    m = Model("Food arcade | open window")
    m.panel("wet", (0, 6, Z / 2), (13.77, 128, Z), spacing=0.43)
    for side in (-1, 1):
        for j in range(7):
            y = Y + side * (12 + 8 * j)
            shutters(m, y, ("cobalt", "teal", "vinyl", "paperRed")[j % 4])
        for i in range(7):
            x = 5.957
            d = Y + side * (9 + i * 8.61)
            tree(m, (x, d, Z), rng.uniform(4.71, 6.713), rng, full=False)
            m.box("concrete", (x, d, Z + 0.19), (1.113, 1.437, 0.37))
            m.box("grit", (x, d, Z + 0.377), (1.017, 1.331, 0.023))
        for i in range(5):
            d = Y + side * (5.31 + i * 4.917)
            table(m, 4.73, d, 0.741)
            if i == 2:
                soda(m, (4.83, d, Z + 0.741), "paperRed")
        # Keep this flight of windows at the height of the previous link.
        m.box("concrete", (-6.217, Y + 41 * side, 14.21), (1.117, 37, 28.417))
        m.box("cement", (0, Y + 41 * side, 28.71), (12.17, 37, 0.417))
        for j in range(8):
            d = Y + (22 + j * 5.31) * side
            m.box("iron", (5.73, d, 14.311), (0.271, 0.271, 28.47))
            m.box("lamp", (5.73, d, 3.313), (0.371, 0.37, 0.147))
            light("Street | covered path", (5.17, d, 3.31), 5.71, color=AMBER)
        for i in range(8):
            d = Y + side * (5.31 + i * 7.371)
            light("Street | closed stalls", (-3.17, d, 3.71), 6.13, color=ICE)
    cart(m)
    m.build()
    light("Table | pendant", (X - 0.31, Y, Z + 2.67), 4.13, color=(1.0, 0.737, 0.491), landmark=True)
    light("Table | warm left", (X - 1.73, Y - 0.71, Z + 1.917), 1.73, color=AMBER, landmark=True)
    light("Table | cool right", (X + 1.713, Y + 0.413, Z + 2.31), 2.731, color=ICE, landmark=True)
    skyline()
    artery()
