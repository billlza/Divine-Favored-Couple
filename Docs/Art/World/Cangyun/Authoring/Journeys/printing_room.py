"""Light wells, timber frames and open screens on the print-shop landing."""

from math import sin

from craft import lantern
from garden import blades
from geometry import Model, light
from intercept_actors import Z
from mathutils import Vector
from printing_street import AMBER, WHITE, pin_lamp
from printing_tools import documents, press


def sash(m, x, y, key):
    """A continuous bank of tall windows with small leaded transoms."""
    sign = 1 if x > 0 else -1
    m.box("cement", (x, y, Z + 0.43), (0.41, 2.84, 0.86))
    m.box("wornWall", (x, y, Z + 3.847), (0.41, 2.84, 1.03))
    m.box("walnut", (x - 0.07 * sign, y, Z + 0.887), (0.71, 2.84, 0.097))
    for k in range(4):
        h = Z + 1.183 + 0.617 * k
        for j in range(5):
            v = y - 0.233 * 4 + 0.466 * j
            if k > 2 or (j + k) % 3 == 0:
                m.box(key, (x + 0.061 * sign, v, h), (0.037, 0.436, 0.591))
            m.box("ink", (x, v - 0.233, h), (0.081, 0.031, 0.617))
        m.box("ink", (x, y, h + 0.287), (0.093, 2.53, 0.037))
    m.box("ink", (x, y + 1.163, Z + 2.13), (0.081, 0.033, 2.483))
    for side in (-1, 1):
        m.box("brick", (x, y + side * 1.27, Z + 2.11), (0.443, 0.281, 4.234))


def stock(m, x, y, rng):
    m.box("ebony", (x, y, Z + 1.17), (1.07, 2.62, 2.341))
    for side in (-1, 1):
        m.box("walnut", (x + 0.43, y + side * 1.307, Z + 1.171), (0.631, 0.093, 2.44))
    for j in range(5):
        h = Z + 0.27 + 0.433 * j
        m.box("walnut", (x + 0.581, y, h), (0.641, 2.62, 0.071))
        for i in range(4):
            v = y - 0.973 + i * 0.651
            if (j + i) % 5 == 1:
                for q in range(3):
                    a = Vector((x + 0.697, v + 0.183 * (q - 1), h + 0.037))
                    key = rng.choice(("ink", "vinyl", "plum", "porcelain"))
                    m.lathe(
                        key,
                        a,
                        [(0.061, 0.0), (0.079, 0.014), (0.079, 0.171), (0.067, 0.182), (0.067, 0.196)],
                        sides=14,
                    )
                    m.lathe("bronze", a, [(0.077, 0.191), (0.077, 0.213), (0.033, 0.217)], sides=18)
                    m.lathe("linen", a, [(0.08, 0.081), (0.08, 0.137)], sides=18)
                continue
            height = rng.uniform(0.117, 0.26)
            m.box("carton", (x + 0.698, v, h + 0.037 + 0.5 * height), (0.337, 0.541, height))
            m.box("panel", (x + 0.87, v, h + 0.037 + 0.5 * height), (0.009, 0.243, 0.081))
            for s in (-1, 1):
                m.box(
                    "linen", (x + 0.701, v + s * 0.171, h + 0.041 + 0.5 * height), (0.351, 0.047, height + 0.009)
                )
            for k in range(4):
                m.box(
                    "chestnut",
                    (x + 0.876, v + 0.016 * sin(k), h + height * 0.5 + 0.009 + 0.016 * k),
                    (0.003, 0.087 + 0.09 * abs(sin(j + k)), 0.004),
                )


def facings(m, x, d, w, h, side):
    """Overlapping lattice leaves retain a sightline into the open bay."""
    m.box("walnut", (x, d, Z + 0.311), (0.107, w, 0.623))
    m.box("paperLight", (x, d, Z + h - 0.417), (0.079, w, 0.79))
    for j in range(8):
        v = d + (j / 7 - 0.5) * w
        m.box("ebony", (x, v, Z + 0.5 * h), (0.111, 0.043, h))
        if j % 3 == 2:
            m.box("bronze", (x + 0.047 * side, v, Z + 1.11), (0.031, 0.057, 0.271))
    for z in (0.11, 0.61, 0.91, h - 0.813, h - 0.441, h - 0.073):
        m.box("walnut", (x, d, Z + z), (0.137, w, 0.047))
    for j in range(7):
        y = d + ((j + 0.5) / 7 - 0.5) * w
        for q in range(3):
            bottom = Z + 1.03 + q * 0.489
            half = w / 14
            m.cable(
                "chestnut",
                [
                    (x, y, bottom),
                    (x, y - half, bottom + 0.23),
                    (x, y, bottom + 0.461),
                    (x, y + half, bottom + 0.23),
                ],
                0.011,
                closed=True,
                sides=5,
            )


def office(m, rng):
    # A solid low wall separates the machines from the conversation.
    for d, width in ((-3.47, 3.99), (5.613, 3.91)):
        m.box("linenScreen", (4.583, d, Z + 1.691), (width, 0.14, 3.411))
        for j in range(12):
            x = 4.583 + (j - 5.5) * width / 12
            m.box("walnut", (x, d, Z + 1.681), (0.041, 0.191, 3.361))
            m.box("ebony", (x, d, Z + 0.427), (width / 12 - 0.013, 0.161, 0.817))
            m.box("bronze", (x, d, Z + 0.88), (width / 12, 0.197, 0.031))
        m.box("walnut", (4.583, d, Z + 3.357), (width + 0.1, 0.21, 0.21))
    for d in (-4.117, 5.37):
        facings(m, 2.217, d, 3.16, 3.357, -1)
    for x in (2.13, 6.711):
        for y in (-2.497, 3.839):
            m.box("ebony", (x, y, Z + 1.957), (0.151, 0.151, 3.927))
            for z in (0.33, 2.917):
                m.box("bronze", (x, y, Z + z), (0.161, 0.161, 0.043))
    # Shelves and a wall of narrow drawers face the corridor.
    for d in (-11.317, -7.971, -4.77, 0.477, 5.47, 8.971, 12.73):
        stock(m, -4.711, d, rng)
    for k in range(4):
        d = 8.347 + 2.217 * k
        m.box("walnut", (4.931, d, Z + 1.361), (1.14, 2.181, 2.741))
        for j in range(10):
            for i in range(5):
                v = d - 0.847 + 0.424 * i
                h = Z + 0.171 + 0.261 * j
                m.box("chestnut", (4.357, v, h), (0.071, 0.403, 0.237))
                m.box("bronze", (4.313, v, h), (0.017, 0.161, 0.089))
                m.box("linen", (4.303, v, h + 0.011), (0.009, 0.137, 0.044))
                m.box("ink", (4.293, v, h - 0.031), (0.049, 0.086, 0.019))
    for d in (-6.371, 7.713, 10.637, 13.261):
        x = 3.197
        m.box("cement", (x, d, Z + 0.316), (1.07, 1.83, 0.63))
        for j in range(23):
            blades(
                m,
                (x + rng.uniform(-0.31, 0.31), d + rng.uniform(-0.83, 0.83), Z + 0.617),
                rng.uniform(0.39, 1.17),
                rng,
                stems=11,
            )
    # The warm rim can be traced to the hanging lamp in front of the screen.
    lantern(m, (5.79, 4.291, Z + 2.471), 0.973, shade="lamp")
    m.pole("iron", (5.79, 4.291, Z + 2.471), (5.79, 4.291, Z + 4.317), 0.009, sides=5)
    light("Landing | lamplight", (5.743, 4.091, Z + 2.293), 4.31, color=AMBER)
    light("Landing | screen bounce", (2.453, 1.197, Z + 2.317), 6.33, color=(1.0, 0.719, 0.519), landmark=True)
    light("Landing | window spill", (4.981, -1.613, Z + 2.409), 5.91, color=WHITE, landmark=True)


def landing(rng):
    m = Model("Print shop | floor")
    m.panel("walnut", (0.917, 0.5, Z - 0.117), (12.681, 33.0, 0.234), spacing=0.21)
    for j in range(39):
        x = -5.117 + j * 0.317
        m.box("chestnut", (x, 0.5, Z - 0.002), (0.007, 32.97, 0.0043))
    m.build()
    m = Model("Print shop | beams")
    m.box("midnight", (0.917, 0.5, Z - 4.01), (12.61, 32.97, 7.57))
    m.box("panel", (0.917, 0.5, Z + 4.411), (12.97, 33.0, 0.319))
    for j in range(12):
        d = -14.631 + j * 2.74
        for side in (-1, 1):
            x = 0.917 + 6.141 * side
            sash(m, x, d, "blueglass" if j % 3 != 1 else "night")
        m.box("walnut", (0.917, d, Z + 4.073), (12.711, 0.167, 0.374))
        for x in (-2.681, 6.17):
            m.box("iron", (x, d, Z + 3.773), (0.047, 0.059, 0.709))
            pin_lamp(m, (x, d, Z + 3.171), 0.867, 3.91, cool=j % 3 == 0)
        if j % 3 == 0:
            m.pole("bronze", (-2.973, d, Z + 3.891), (-2.973, d, Z + 4.279), 0.046, sides=7)
    for d in (-6.2, 9.47):
        for s in (-1, 1):
            x = 0.917 + 4.931 * s
            m.box("concrete", (x, d, Z + 2.017), (0.327, 0.471, 4.091))
    for x in (-1.627, 2.731, 3.177):
        m.pole("vinyl", (x, -15.831, Z + 3.817), (x, 16.713, Z + 3.817), 0.061, sides=8)
    for x in (-3.811, 4.86):
        w = 3.417 if x < 0 else 5.173
        m.box("wornWall", (x, 16.91, Z + 2.111), (w, 0.181, 4.423))
    m.box("ink", (0.0, 16.91, Z + 3.941), (4.88, 0.218, 0.747))
    for d in (-15.49, 16.67):
        for x in (-2.097, 2.217):
            m.box("walnut", (x, d, Z + 1.877), (0.133, 0.31, 3.754))
    office(m, rng)
    m.build()
    press(rng)
    documents(rng)
