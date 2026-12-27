"""The passages shared by the two visits to Yaochi. The same fault,
repaired hinge and interrupted course of damp masonry mark Danyun's cell.
"""

from math import sin, cos, pi
from random import Random
from geometry import Model
from guardians import chain
from stonework import boulder
from danyun import FLOOR

THRESHOLD = 21.791
LEDGE = 24.413
SIDE = 3.791
COOL = (0.307, 0.517, 0.967)
WARM = (1, 0.516, 0.194)


def wedge(m, key, y, width, x0, x1, z0, z1, slope):
    """A stone voussoir with its own outward-facing plane."""
    level = FLOOR + 2.707

    def point(a, r, d):
        return m.point((r * cos(a), y + d, level + 0.473 * r * sin(a) + slope))

    low = []
    high = []
    for a in (x0, x1):
        for r, ring in ((z0, low), (z1, high)):
            ring.extend((point(a, r, -0.5 * width), point(a, r, 0.5 * width)))
    for ring in (low, high):
        ring[2], ring[3] = ring[3], ring[2]
    m.face(key, *reversed(low))
    m.join(key, low, high)
    m.face(key, *high)


def lintel(m, y, ceiling, rng):
    slope = ceiling - FLOOR - 4.481
    for j in range(19):
        a = pi * j / 19
        wedge(
            m,
            "shale" if j % 4 else "jet",
            y,
            0.673 if j == 9 else 0.59,
            a + 0.0013,
            a + pi / 19 - 0.0013,
            3.19 if j == 9 else rng.uniform(3.239, 3.283),
            3.984,
            slope,
        )
    for side in (-1, 1):
        x = 3.573 * side
        m.box("jet", (x, y, FLOOR + 1.407), (0.617, 0.587, 2.973 + slope * 2))
        for i in range(8):
            h = (2.701 + slope) / 8
            m.box("brick" if i % 3 else "coal", (x, y, FLOOR + (i + 0.5) * h), (0.679, 0.632, h - 0.011))
        m.box("shale", (x, y, FLOOR + 2.677 + slope), (0.897, 0.817, 0.251))
        m.box("bronze", (x, y, FLOOR + 2.511 + slope), (0.752, 0.701, 0.071))
        m.box("coal", (x, y, FLOOR + 0.281), (0.967, 0.931, 0.618))


def hinge(m, x, y, h, side):
    m.lathe(
        "iron",
        (x, y, h),
        [(0.102, -0.163), (0.134, -0.113), (0.112, 0.081), (0.122, 0.14), (0.093, 0.156)],
        sides=14,
    )
    m.box("iron", (x + 0.527 * side, y - 0.064, h), (1.071, 0.09, 0.181))
    for j in range(4):
        m.put(
            "bronze",
            (x + side * (0.21 + 0.241 * j), y - 0.097, h),
            (0, -1, 0),
            [(0.033, 0), (0.034, 0.021), (0.017, 0.03)],
            sides=7,
        )


def east_cell(m, s, at, rng):
    """Two recessed side cells. Further eyes can see past the grate."""
    x = 3.654 * s
    d = 1.791
    m.box("jet", (s * 5.137, at, FLOOR + 1.887), (0.397, 4, 3.977))
    for edge in (-1, 1):
        m.box("coal", (4.091 * s, at + d * edge, FLOOR + 1.967), (1.842, 0.316, 4.113))
    m.box("jet", (4.517 * s, at, FLOOR + 3.153), (2.151, 4.116, 0.743))
    m.box("jet", (4.136 * s, at, FLOOR - 0.219), (2.145, 3.887, 0.414))
    for i in range(13):
        y = at - 1.61 + i * 0.269
        m.pole("iron", (x, y, FLOOR), (x, y, FLOOR + 3.05), 0.036, sides=8)
    for h in (0.217, 1.051, 2.678):
        m.box("iron", (x, at, FLOOR + h), (0.147, 3.797, 0.123))
    m.rim("bronze", (x - 0.101 * s, at + 0.231, FLOOR + 0.951), 0.133, 0.014, angle=pi / 2, sides=17)
    chain(m, (x, at - 1.201, FLOOR + 2.731), (x, at + 0.703, FLOOR + 2.731), rng.uniform(0.447, 1.321))
    for j in range(37):
        u = s * rng.uniform(3.8, 4.9)
        y = at + rng.uniform(-1.531, 1.531)
        boulder(m, "shale", (u, y, FLOOR - 0.017), (0.092, 0.076, 0.048), rng, sides=5)


def gate(m, closed):
    y = THRESHOLD
    m.box("shale", (0, y, FLOOR + 3.703), (7.911, 0.809, 1.101))
    m.box("jet", (0, y, FLOOR + 3.176), (7.781, 0.483, 0.291))
    m.box("bronze", (0, y - 0.251, FLOOR + 3.141), (7.73, 0.061, 0.043))
    m.box("coal", (0, y, FLOOR + 0.041), (7.79, 0.523, 0.097))
    for s in (-1, 1):
        m.box("coal", (3.327 * s, y, FLOOR + 1.611), (1.123, 0.712, 3.31))
    # A narrow service gate is unbolted when the furnace is in use.
    for j in range(16):
        x = -2.717 + 0.36 * j
        if not closed and 2 <= j <= 6:
            continue
        m.pole("iron", (x, y, FLOOR + 0.041), (x, y, FLOOR + 3.197), 0.037 if j not in (1, 7) else 0.084, sides=10)
        for h in (0.133, 2.923):
            m.lathe(
                "bronze",
                (x, y, FLOOR + h),
                [(0.046, -0.057), (0.069, -0.028), (0.069, 0.027), (0.049, 0.056)],
                sides=10,
            )
    for h in (0.17, 0.512, 2.581, 2.93):
        for a, b in ((-2.781, -2.359), (-0.197, 2.873)):
            m.box("iron", ((a + b) / 2, y, FLOOR + h), (b - a, 0.121, 0.094))
        if closed:
            m.box("iron", (-1.271, y, FLOOR + h), (2.174, 0.121, 0.094))
    for h in (0.521, 2.594):
        if closed:
            hinge(m, -2.358, y, FLOOR + h, 1)
    if not closed:
        # Swing the leaf into the alcove, retaining all its bars and
        # straps. Its tip stays out of the traveller's capsule.
        leaf = Model("Yaochi | open service gate")
        for j in range(1, 6):
            x = j * 0.36
            leaf.pole("iron", (x, 0, 0.093), (x, 0, 3.137), 0.037, sides=10)
            for h in (0.133, 2.923):
                leaf.lathe(
                    "bronze",
                    (x, 0, h),
                    [(0.046, -0.057), (0.069, -0.028), (0.069, 0.027), (0.049, 0.056)],
                    sides=10,
                )
        for h in (0.17, 0.512, 2.581, 2.93):
            leaf.box("iron", (1.087, 0, h), (2.174, 0.121, 0.094))
        for h in (0.521, 2.594):
            hinge(leaf, 0, 0, h, 1)
        leaf.box("iron", (2.119, 0, 1.571), (0.127, 0.091, 2.831))
        leaf.box("iron", (1.891, -0.131, 1.031), (0.653, 0.075, 0.082))
        slab = leaf.build()
        slab.location = (-2.358, y, FLOOR)
        slab.rotation_euler.z = -pi / 2 - 0.107
    m.box("bronze", (-0.119, y - 0.056, FLOOR + 1.023), (0.391, 0.122, 0.184))
    m.rim("iron", (-0.119, y - 0.141, FLOOR + 0.904), 0.127, 0.022, width=1.134)
    if closed:
        m.box("iron", (-0.301, y - 0.131, FLOOR + 1.031), (0.72, 0.075, 0.082))
        chain(m, (-0.277, y - 0.16, FLOOR + 1.037), (0.54, y - 0.08, FLOOR + 2.556), 0.39)


def chamber(ceiling, present):
    m = Model("Yaochi | recessed cage and the repaired bolt")
    rng = Random("Yaochi.masonry")
    gate(m, present)
    for j in range(7):
        for i in range(11):
            x = (i - 5) * 0.761
            y = 20.157 + j * 0.67
            m.box("shale" if i % 4 else "jet", (x, y, FLOOR - 0.164), (0.758, 0.667, 0.327))
    m.box("jet", (0, LEDGE + 0.358, FLOOR + 2.533), (8.193, 0.397, 5.261))
    for j in range(16):
        for i in range(9):
            x = (i - 4.27 + 0.5 * (j % 2)) * 1.083
            y = LEDGE + rng.uniform(-0.041, 0.023)
            m.box(
                rng.choice(("brick", "brick", "shale", "jet")),
                (x, y + 0.143, FLOOR + 0.161 + j * 0.319),
                (1.074, 0.281, 0.311),
            )
    for i in range(5):
        x = -0.514 + 0.114 * sin(i * 3.7)
        m.cable(
            "ink",
            [
                (x, LEDGE - 0.042, FLOOR + 2.791 - 0.32 * i),
                (x + 0.143, LEDGE - 0.041, FLOOR + 2.63 - 0.32 * i),
                (-0.514 + 0.114 * sin((i + 1) * 3.7), LEDGE - 0.043, FLOOR + 2.471 - 0.32 * i),
            ],
            0.007,
            sides=4,
        )
    for s in (-1, 1):
        m.box("brick", (3.817 * s, 22.791, FLOOR + 2.514), (0.391, 4.237, 5.271))
        chain(m, (s * 3.619, 22.741, FLOOR + 2.776), (s * 2.557, LEDGE - 0.061, FLOOR + 1.747), 0.473)
    # A worn rush mat under the seated figure, with loose ends at the edge.
    for j in range(77):
        y = 22.996 + j * 0.0177
        u = -1.28 + rng.uniform(-0.021, 0.027)
        m.pole(
            "elm" if j % 7 else "cedar",
            (u - 0.741, y, FLOOR + 0.023),
            (u + 0.741, y, FLOOR + 0.023),
            0.0096,
            sides=7,
        )
    for j in range(9):
        x = -1.941 + j * 0.161
        m.cable(
            "ebony",
            [(x, 22.971 + 0.0177 * k, FLOOR + 0.023 + (-1) ** k * 0.0121) for k in range(80)],
            0.004,
            sides=4,
        )
    for i in range(193):
        a = rng.uniform(-3.47, 3.47)
        d = rng.uniform(21.94, 24.33)
        if (a + 1.311) ** 2 + (d - 23.73) ** 2 > 1.54:
            size = rng.uniform(0.016, 0.078)
            boulder(
                m,
                "jet" if i % 2 else "shale",
                (a, d, FLOOR + 0.004),
                (size, size * 0.611, size * 0.41),
                rng,
                sides=6,
            )
    m.box("jet", (0, 23.19, ceiling + 0.23), (8.21, 3.34, 0.46))
    m.build()


def wall_lamp(m, x, y, z, side, *, hot=False, recess=False):
    from craft import lantern
    from geometry import light

    hook = x - side * 0.413
    m.box("bronze", (x, y, z + 0.748), (0.16, 0.361, 0.513))
    m.pole("ebony", (x, y, z + 0.83), (hook - 0.071 * side, y, z + 0.83), 0.061, sides=8)
    m.pole("bronze", (x, y, z + 0.473), (hook, y, z + 0.83), 0.029, sides=8)
    m.pole("iron", (hook, y, z + 0.836), (hook, y, z + 0.353), 0.013, sides=5)
    lantern(
        m,
        (hook, y, z),
        size=0.763,
        shade="lamp" if hot else "blueglass",
        frame="ebony",
        fringe="deepBand",
        oval=1.431,
    )
    # The silken ribs remain readable over the glow at doorway distance.
    for level in (-0.191, -0.116, 0.116, 0.191):
        m.hoop("bronze", (hook, y, z + level), 0.209 if abs(level) < 0.14 else 0.193, 0.007, sides=24)
    for k in range(10):
        a = 2 * pi * k / 10
        ribs = [
            (hook + cos(a) * r, y + sin(a) * r, z + h)
            for r, h in (
                (0.133, -0.271),
                (0.195, -0.193),
                (0.211, -0.096),
                (0.211, 0.096),
                (0.195, 0.193),
                (0.133, 0.271),
            )
        ]
        m.cable("ebony", ribs, 0.0091, sides=5)
    light(
        "Wick at the hinge",
        (hook - 0.171 * side, y, z - 0.216),
        4.917 if hot else 3.916,
        color=WARM if hot else COOL,
        landmark=recess,
    )


def steps(p, m, rng):
    from garden import blades, tree
    from mountains import watershed
    from geometry import light
    from craft import stone_lamp, hall

    for a, b in p.bands(-40, -22, 0.331):
        height = p.elevation((a + b) / 2)
        m.box("shale", (0, (a + b) / 2, height - 0.226), (6.631, b - a - 0.007, 0.451))
        m.box("grey", (0, b - 0.036, height - 0.041), (6.674, 0.071, 0.082))
    for s in (-1, 1):
        m.box("jet", (s * 3.699, -31, 1.976), (1.096, 18.721, 12.391))
        for i in range(12):
            y = -38.161 + i * 1.437
            z = p.elevation(y)
            m.box("shale", (3.233 * s, y, 0.5 * z + 0.29), (0.449, 1.428, z + 1.116))
            m.box("rock", (3.233 * s, y, z + 0.841), (0.561, 1.429, 0.124))
            if i % 4 == 0:
                stone_lamp(m, 3.251 * s, y, z + 0.89, 1.07)
            for j in range(4):
                blades(
                    m,
                    (s * rng.uniform(2.477, 3.041), y + rng.uniform(-0.38, 0.52), z - 0.086),
                    rng.uniform(0.191, 0.513),
                    rng,
                )
            if i % 3:
                tree(m, (s * 3.716, y, 7.971), rng.uniform(4.213, 9.87), rng, full=i % 2 == 1, species="pine")
        for j in range(7):
            h = 7.427 - j * 0.926
            m.box("coal", (s * 3.647, -22.231, h), (1.113, 1.194, 0.917))
        m.box("jet", (s * 7.681, -31.1, 3.646), (7.791, 19.251, 8.117))
    m.box("brick", (0, -40.013, 5.871), (22.813, 1.143, 3.147))
    m.box("jet", (0, -21.368, 7.123), (13.133, 2.217, 2.421))
    hall(m, (0, -21.231, 8.31), 11.77, 5.693, 3.143, roof_key="celadon", gate=True)
    light("Outer shaft", (0.37, -24.53, 4.889), 5.33, color=COOL)
    watershed(rng, base=-16, radii=(71, 144, 212), heights=(53, 92, 132), terrain="spires", window=103)


def corridor(p, *, first):
    from geometry import track, light

    rng = Random("Yaochi.passage")
    m = Model("Yaochi | passage with recessed bays")
    ceiling = 5.767 if first else 6.201
    start = -22 if first else -39.81
    if first:
        steps(p, m, Random("Yaochi.steps"))
    else:
        m.box("jet", (0, start, 3.627), (8.671, 0.62, 5.931))
        m.box("ebony", (0, start + 0.48, 3.073), (4.851, 0.459, 3.874))
    # Keep the underfloor out of the joins in the worn paving.
    m.box("coal", (0, (start + 22) / 2, FLOOR - 0.366), (8.731, 22.01 - start, 0.609))
    m.box("jet", (0, (start + 22) / 2, ceiling + 0.39), (8.731, 22.09 - start, 0.78))
    track(
        m,
        p,
        start,
        20.016,
        keys=("shale", "jet", "shale", "grey"),
        columns=5,
        span=0.817,
        apron=0.941,
        base=0.449,
        bevel=0.019,
        rng=rng,
    )
    for s in (-1, 1):
        for a, b in p.bands(start, 20.016, 0.91):
            y = (a + b) / 2
            lo = s * p.edge(y, s) + 0.612
            m.box("jet", (s * (lo + 4.09) / 2, y, FLOOR - 0.199), (4.09 - lo, b - a - 0.013, 0.373))
            m.box("ebony", (s * 2.977, y, FLOOR - 0.003), (0.151, b - a - 0.013, 0.052))
            for j in range(3):
                m.box("iron", (s * (3.116 + 0.053 * j), y, FLOOR + 0.009), (0.027, b - a - 0.012, 0.023))
    for i in range(-3 if not first else 0, 7):
        y = -21.691 + i * 6.211
        lintel(m, y, ceiling, rng)
        for s in (-1, 1):
            recessed = (i, s) in ((-2, 1), (0, -1), (1, 1), (2, -1), (3, -1), (5, 1))
            if recessed:
                east_cell(m, s, y + 3.113, rng)
            for j in range(7):
                if recessed and 1 <= j <= 5:
                    continue
                d = y + (j + 0.5) * 6.211 / 7
                m.box("jet", (s * (SIDE + 0.181), d, FLOOR + 2.537), (0.393, 0.918, 5.347))
                for k in range(11):
                    m.box(
                        rng.choice(("brick", "jet", "jet", "jet")),
                        (s * rng.uniform(3.76, 3.847), d, FLOOR + 0.229 + k * 0.463),
                        (0.316, 0.879, 0.451),
                    )
            if recessed:
                for j in (-1, 1):
                    m.box("brick", (s * 3.918, y + 3.113 + 1.844 * j, FLOOR + 2.441), (0.634, 1.017, 5.011))
                m.box("jet", (s * 3.882, y + 3.113, FLOOR + 4.313), (0.509, 4.63, 2.377))
            if i % 2 == (s > 0) or i in (0, 3, 6):
                # At the last pier keep the lamp behind the shoulder of
                # the atlas camera throughout a full rightward pan.
                if i == 6:
                    wall_lamp(m, s * 3.617, y + 2.297, FLOOR + 2.251, s, hot=s < 0)
                else:
                    wall_lamp(m, s * 3.204, y, FLOOR + 2.251, s, hot=(i + s) % 3 != 2)
            for j in range(21):
                r = rng.uniform(0.014, 0.117)
                boulder(
                    m,
                    "charcoal",
                    (rng.uniform(2.633, 3.471) * s, y + rng.uniform(0.543, 5.82), FLOOR + 0.011),
                    (r, r * 0.793, r * 0.37),
                    rng,
                    sides=6,
                )
    lintel(m, 21.786, ceiling, rng)
    for side in (-1, 1):
        m.box("jet", (side * 3.858, 20.51, FLOOR + 2.421), (0.519, 5.96, 5.276))
        wall_lamp(m, side * 3.102, 21.537, FLOOR + 2.143, side, hot=first == (side < 0), recess=True)
    light(
        "Cold light through the vent",
        (-0.831, 22.741, 4.037),
        3.174 if first else 1.591,
        color=(0.56, 0.751, 0.971),
        landmark=True,
    )
    m.build()
    chamber(ceiling, first)
