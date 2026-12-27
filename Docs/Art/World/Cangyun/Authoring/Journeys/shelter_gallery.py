"""The dining wing of the same shelter, before the orders arrive."""

from math import sin

from bureau import arch, sofa
from garden import blades, tree
from geometry import Model, light
from kitchen import greens
from preparation import POT, prepare
from provisions import caddy
from visiting_pair import H


def serving_counter(rng):
    m = Model("Dining wing | vegetable prep and hot stove")
    z = H + 0.899
    for x in (3.065, 5.36):
        m.box("vinyl", (x, -13, H + 0.441), (1.041, 7.611, 0.874))
        m.panel("silver", (x, -13, z - 0.034), (1.091, 7.661, 0.068), spacing=0.132)
        for j in range(7):
            y = -16.17 + j * 1.054
            m.box("fibre", (x - 0.532, y, H + 0.413), (0.031, 1.019, 0.773))
            m.box("iron", (x - 0.565, y, z - 0.183), (0.046, 0.307, 0.02))
    m.box("walnut", (3.032, -14.316, z + 0.029), (0.561, 0.731, 0.058))
    for j in range(11):
        m.lathe(
            "ochre",
            (2.899 + 0.041 * sin(j), -14.481 + 0.027 * j, z + 0.058),
            [(0.019, 0), (0.021, 0.011)],
            sides=15,
        )
    greens(m, (3.017, -14.097, z + 0.067), rng, 7)
    for j in range(6):
        caddy(m, (3.312, -16.14 + j * 0.249, z), rng, scale=0.81)
    for i in range(2):
        x, y = POT[0], POT[1] + 1.66 * i
        m.box("obsidian", (x, y, z + 0.013), (0.733, 1.011, 0.027))
        m.hoop("lamp", (x, y, z + 0.031), 0.193, 0.0083, sides=44)
        m.lathe(
            "iron",
            (x, y, z + 0.036),
            [
                (0.116, 0),
                (0.131, 0.006),
                (0.171, 0.053),
                (0.21, 0.157),
                (0.207, 0.172),
                (0.201, 0.175),
                (0.197, 0.164),
                (0.161, 0.048),
                (0.127, 0.019),
            ],
            sides=43,
        )
        m.hoop("silver", (x, y, z + 0.207), 0.207, 0.006, sides=42)
        m.lathe("broth", (x, y, z + 0.171), [(0.19, 0), (0.19, 0.006)], sides=40)
        for k in range(29):
            u, v = rng.uniform(-0.119, 0.119), rng.uniform(-0.119, 0.119)
            m.cushion(
                rng.choice(("creamShell", "ochre", "spruce", "reed")),
                (x + u, y + v, z + 0.18),
                (rng.uniform(0.007, 0.024), 0.024, 0.011),
                sides=9,
            )
        for s in (-1, 1):
            m.cable(
                "silver",
                [
                    (x + 0.131, y + s * 0.136, z + 0.147),
                    (x + 0.12, y + s * 0.283, z + 0.171),
                    (x - 0.12, y + s * 0.283, z + 0.171),
                    (x - 0.131, y + s * 0.136, z + 0.147),
                ],
                0.014,
            )
        m.box("iron", (x, y, H + 2.117), (0.913, 1.079, 0.094))
        m.box("silver", (x, y, H + 2.331), (0.571, 0.906, 0.353))
        m.box("studio", (x, y - 0.397, H + 2.048), (0.771, 0.124, 0.054))
        m.box("cement", (x, y, H + 3.171), (0.338, 0.513, 1.466))
        light(
            "Hood | warm working area",
            (x - 0.274, y, H + 1.884),
            1.731,
            color=(1, 0.781, 0.487),
        )
    for j in range(4):
        y = -15.731 + j * 1.114
        m.box("walnut", (5.877, y, H + 1.789), (0.381, 1.096, 0.946))
        for i in range(3):
            m.hoop(
                "gold",
                (5.651, y - 0.391 + 0.373 * i, H + 1.687),
                0.048,
                0.0037,
                sides=17,
            )
            caddy(m, (5.269, y - 0.391 + 0.373 * i, H + 0.9), rng)
        for s in (-1, 1):
            m.box("cedar", (5.671, y + 0.262 * s, H + 1.789), (0.067, 0.509, 0.904))
            m.box("iron", (5.609, y + 0.089 * s, H + 1.631), (0.047, 0.016, 0.18))
            m.box("lamp", (5.727, y, H + 1.28), (0.031, 0.45, 0.009))
    for i in range(12):
        y = -11.375 + (i % 3) * 0.346
        m.lathe(
            "pearlGlaze",
            (5.166, y, H + 0.904 + 0.054 * (i // 3)),
            [(0.061, 0), (0.071, 0.006), (0.121, 0.083), (0.11, 0.083), (0.064, 0.013)],
            sides=24,
        )
    m.box("vinyl", (6.223, -13.314, H + 2.191), (0.173, 8.139, 3.337))
    for i in range(27):
        for j in range(8):
            m.box(
                "ceramic",
                (6.131, -17.114 + i * 0.287, H + 0.897 + j * 0.284),
                (0.043, 0.28, 0.28),
            )
    # Both cooks are behind the pass. Its front edge leaves the aisle clear.
    prepare(m, rng)
    m.build()


def courtyard(m, rng):
    # Open light well with a parapet, deliberately no opaque blue pane.
    m.panel("pond", (12.721, 12.581, 0.149), (14.31, 32.417, 0.206), spacing=0.672)
    m.box("cement", (12.77, 29.014, 3.872), (17.913, 0.42, 10.763))
    m.box("wornWall", (12.77, -4.143, 3.872), (17.913, 0.42, 10.763))
    for j in range(11):
        y = -3.13 + j * 3.046
        m.box("wornWall", (19, y, 3.21), (1.07, 3.063, 9.471))
        for k in range(2):
            m.box("vinyl", (18.411, y, 2.51 + 3.541 * k), (0.281, 2.411, 2.13))
            m.box("slateGlass", (18.267, y, 2.47 + 3.541 * k), (0.031, 2.197, 1.974))
            for i in (-1, 0, 1):
                m.box(
                    "silver",
                    (18.199, y + 0.511 * i, 2.51 + 3.541 * k),
                    (0.046, 0.041, 1.994),
                )
        if j % 3 == 1:
            m.panel("concrete", (13.41, y, 0.161), (2.73, 3.371, 1.176), spacing=0.763)
            tree(
                m,
                (13.511, y, 0.691),
                rng.uniform(7.316, 9.613),
                rng,
                species="willow",
                full=False,
            )
            for i in range(17):
                blades(
                    m,
                    (rng.uniform(12.19, 14.66), y + rng.uniform(-1.63, 1.63), 0.741),
                    0.571,
                    rng,
                )
    for i in range(15):
        m.box(
            "grey",
            (9.37 + 0.481 * sin(i * 0.49), i * 1.827 - 1.711, 0.287),
            (1.913, 1.716, 0.134),
        )


def gallery(rng):
    m = Model("Zero | visitor corridor and dining wing")
    m.box("vinyl", (0, 0, H - 0.181), (13.131, 62.42, 0.241))
    # Beyond the dining room the solid roof gives way to a glazed
    # clerestory. Sun entering from the east traces the transoms on the floor.
    m.box("cement", (-1.051, 0, 4.666), (11.016, 62.42, 0.401))
    m.box("cement", (5.513, -16.19, 4.666), (2.121, 30.107, 0.401))
    m.box("cement", (5.513, 28.093, 4.666), (2.121, 6.271, 0.401))
    m.box("walnut", (4.499, 12, 4.424), (0.117, 26.027, 0.157))
    for k in range(7):
        length = 4 * k - 0.22
        m.box("iron", (5.436, length, 4.673), (2.141, 0.096, 0.231))
        m.box("silver", (5.414, length, 4.546), (2.079, 0.132, 0.017))
    # Third plane of the corridor behind both faces in the reverse shot.
    for s in (-1, 1):
        for j in range(15):
            x = (1.932 + 0.211 * j) * s
            m.box("walnut", (x, -6.076, 2.241), (0.156, 0.071, 3.291))
            m.box("bronze", (x, -6.016, 1.391), (0.109, 0.041, 0.013))
        m.box("silver", (3.531 * s, -6.031, 4.057), (3.581, 0.061, 0.092))
        m.box("studio", (3.531 * s, -5.976, 4.013), (3.471, 0.067, 0.062))
        light(
            "Wayfinding | wall wash",
            (3.17 * s, -5.137, 3.641),
            5.221,
            color=(1, 0.611, 0.314),
        )
        m.lathe(
            "ceramic",
            (3.416 * s, -5.487, H),
            [(0.236, 0), (0.322, 0.52), (0.348, 0.581), (0.316, 0.617), (0.276, 0.483)],
            sides=28,
        )
        for k in range(6):
            blades(m, (3.416 * s, -5.487, H + 0.533), rng.uniform(0.317, 1.417), rng)
    for y in (3.291, 9.134, 16.371, 21.873):
        light(
            "Standing lamps | bounced fill",
            (1.887, y, 2.991),
            2.646,
            color=(0.931, 0.759, 0.496),
        )
    for i in range(13):
        for j in range(62):
            key = (
                "wornFloor"
                if j < 28
                else (
                    "ceramic"
                    if i in (0, 1, 11, 12)
                    else rng.choice(("elm", "cedar", "walnut"))
                )
            )
            m.panel(
                key, (i - 6, j - 30.5, H - 0.0475), (0.997, 0.996, 0.094), spacing=0.144
            )
    for side in (-1, 1):
        x = 6.481 * side
        m.box("concrete", (0, side * 30.617, 2.413), (13.174, 0.431, 4.291))
        for j in range(20):
            y = -28.5 + 3 * j
            opening = side > 0 and 0 <= y < 27
            if not opening:
                m.box(
                    "cement" if y < 0 else "panel", (x, y, 2.48), (0.317, 2.995, 4.051)
                )
            else:
                m.box("cement", (x, y, H + 0.36), (0.33, 3.04, 0.728))
                m.box("walnut", (x, y, H + 0.744), (0.559, 3.01, 0.063))
                m.box("ink", (x, y + 1.483, 2.48), (0.269, 0.129, 4.06))
                m.box("iron", (x, y, 4.173), (0.43, 2.997, 0.596))
                m.box("silver", (x, y, 3.351), (0.091, 3, 0.059))
                for n in range(5):
                    m.box(
                        "walnut",
                        (x - 0.141, y, 3.519 + n * 0.083),
                        (0.197, 2.984, 0.029),
                    )
                light(
                    "Light well | blue bounce",
                    (x - 0.711, y, 2.957),
                    6.931,
                    color=(0.652, 0.839, 1.17),
                )
            m.box("vinyl", (x - side * 0.198, y, H + 0.106), (0.091, 2.988, 0.219))
            if side < 0 and j % 2 == 1:
                m.box("walnut", (x + 0.216, y, 2.417), (0.191, 2.413, 2.131))
                m.box("ceramic", (x + 0.317, y, 2.417), (0.033, 2.267, 1.997))
                for b in range(15):
                    z = 1.541 + b * 0.121
                    m.box(
                        "slateGlass",
                        (x + 0.351, y + 0.31 * sin(b * 0.417), z),
                        (0.019, 1.341 + 0.373 * sin(b), 0.047),
                    )
        for i in range(15):
            y = i * 4 - 28.19
            x = side * 2.63
            m.box("vinyl", (x, y, 4.372), (0.491, 2.531, 0.117))
            m.box("office" if y < 0 else "studio", (x, y, 4.293), (0.417, 2.413, 0.049))
            for k in range(9):
                m.box(
                    "silver", (x, y - 1.116 + 0.271 * k, 4.263), (0.411, 0.023, 0.017)
                )
            light(
                "Zero | roof panels",
                (x, y, 3.961),
                5.771,
                color=(0.877, 0.941, 1) if y < 0 else (1, 0.763, 0.581),
            )
    arch(m, -20.387, 0, 1.697, H)
    arch(m, -6.386, 0, 1.731, H)
    for y in (-14.417, -10.337, 1.221, 8.716, 13.527, 20.274):
        sofa(m, -4.931, y, H, -1, "teal" if y > 0 else "fibre")
        m.panel("walnut", (-3.551, y, H + 0.494), (0.811, 1.667, 0.113), spacing=0.137)
        for s in (-1, 1):
            m.box("vinyl", (-3.551, y + 0.547 * s, H + 0.226), (0.612, 0.183, 0.464))
            m.lathe(
                "pearlGlaze",
                (-3.541, y + 0.341 * s, H + 0.551),
                [(0.051, 0), (0.059, 0.127), (0.053, 0.131), (0.039, 0.026)],
                sides=24,
            )
    courtyard(m, rng)
    m.build()
    serving_counter(rng)
    light(
        "Dining wing | sunset spill",
        (5.943, 10.144, 2.783),
        5.761,
        color=(1, 0.867, 0.691),
        landmark=True,
    )
