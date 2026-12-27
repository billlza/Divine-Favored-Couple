"""Two connected roofs, an open processional aisle and a sheltered pill altar."""

from math import pi, tau, sin, cos
from mathutils import Vector

from craft import column, lantern, roof, screen
from geometry import Model, light, track
from looking_glass import silk, moon_window
from offering import H
from stonework import boulder
from sanctuary import cauldron
from thresholds import chair
from yaochi_brazier import bench, jars
from furnace_study import bowl


def paving(m, p, rng):
    track(
        m,
        p,
        -63,
        -22,
        keys=("pale", "white", "shingle", "quartz"),
        columns=4,
        span=0.671,
        apron=0.731,
        bed="grey",
        rng=rng,
    )
    x0, x1 = -8.373, 8.373
    m.panel("grey", (0, 7, H - 0.711), (x1 - x0, 58, 1.197), spacing=0.578)
    # Full contact beneath every joint. Individual flagstones bevel
    # away from their neighbours but the foundation never disappears.
    m.panel("shingle", (0, 7, H - 0.113), (x1 - x0, 58, 0.214), spacing=0.443)
    for j in range(58):
        d = j - 22
        for k in range(14):
            x = x0 + k * (x1 - x0) / 14
            u = x + (x1 - x0) / 14
            tone = "pale" if k in (4, 5, 8, 9) else rng.choice(("shingle", "grey", "quartz"))
            m.slab(tone, [(x, d, H), (u, d, H), (u, d + 1, H), (x, d + 1, H)], H - 0.061, bevel=0.005)
    for side in (-1, 1):
        for x, w, key in (
            (2.379, 0.043, "gold"),
            (2.338, 0.037, "celadon"),
            (7.541, 0.331, "teal"),
            (7.317, 0.043, "gold"),
        ):
            m.box(key, (side * x, 7, H + 0.0007), (w, 57.996, 0.0014))
    for side in (-1, 1):
        prev = None
        for i in range(16):
            d = -53 + i * 2.057
            if side < 0 and -35.41 < d < -28.16:
                prev = None
                continue
            x = p.edge(d, side) + 0.563 * side
            z = p.elevation(d)
            m.lathe(
                "shingle",
                (x, d, z - 0.156),
                [
                    (0.123, 0),
                    (0.137, 0.241),
                    (0.084, 0.271),
                    (0.081, 0.926),
                    (0.107, 0.961),
                    (0.133, 1.013),
                    (0.104, 1.051),
                ],
                sides=10,
            )
            m.cushion("celadon", (x, d, z + 0.974), (0.137, 0.131, 0.111), sides=10, loops=6)
            if prev is not None:
                for h, r in ((0.191, 0.041), (0.651, 0.059)):
                    m.pole("pale", prev + Vector((0, 0, h)), (x, d, z + h), r, sides=7)
            prev = Vector((x, d, z))
        x = p.edge(-21.87, side) + 0.871 * side
        boulder(m, "shale", (x, -22.341, H - 0.861), (0.691, 0.921, 0.731), rng, sides=13)
    m.build()


def pendant(m, x, y, level, span, scale):
    pt = level - span
    m.pole("gold", (x, y, level), (x, y, pt + 0.239 * scale), 0.016, sides=7)
    for k in range(3):
        m.cushion("jade", (x, y, pt + (0.37 + 0.116 * k) * scale), (0.043, 0.043, 0.057), sides=10)
    lantern(m, (x, y, pt), scale, "lamp", fringe="teal", illuminated=True, frame="gold", oval=1.237)


def beam(m, x, y, h, span):
    z = H + h
    column(m, x, y, H, h, 0.219, timber="ebony", metal="gold", stone="pale")
    for i in (-1, 1):
        for s in (-1, 1):
            m.pole("elm", (x, y, z - 0.989), (x + i * 0.973, y + s * 0.283, z - 0.166), 0.068, sides=8)
    for key, r, d in (("gold", 0.241, 0.631), ("celadon", 0.276, 0.523), ("gold", 0.271, 0.484)):
        m.hoop(key, (x, y, z - d), r, 0.027, sides=17)
    m.box("ebony", (x, y, z - 0.113), (0.392, span, 0.259))
    m.box("teal", (x, y, z - 0.303), (0.353, span, 0.086))


def roofline(m, near, far, edge, top, n, *, outer):
    length = far - near
    mid = (near + far) * 0.5
    h = top - H
    roof(
        m,
        (0, mid, top + 0.103),
        edge * 2 + 1.976,
        length + 0.784,
        h * 0.391,
        colour="celadon" if outer else "tile",
        frame="ebony",
        accent="gold",
        pitch=0.248,
    )
    # Double caissons in the inner sanctum, exposed rafters outside.
    m.panel("cedar", (0, mid, top + 0.081), (2 * edge + 0.473, length, 0.162), spacing=0.817)
    for j in range(n + 1):
        y = near + j * length / n
        for side in (-1, 1):
            x = side * edge
            beam(m, x, y, h, length / n)
            pendant(
                m,
                x - side * (1.034 if outer else 1.51),
                y,
                top,
                1.813 if outer else 2.217,
                0.971 if outer else 1.264,
            )
            if j == n:
                continue
            if outer:
                m.box("ebony", (x, y + length / (2 * n), H + 0.639), (0.213, length / n, 0.131))
                for k in range(7):
                    a = y + (k + 0.5) * length / (n * 7)
                    m.pole("elm", (x, a, H), (x, a, H + 0.597), 0.04, sides=7)
            else:
                width = length / n
                b = y + width * 0.5
                m.box("ebony", (x, b, H + 1.03), (0.177, width, 2.06))
                m.box("paperLight", (x + 0.153 * side, b, H + 3.416), (0.093, width, 3.643))
                screen(m, x, b, H + 1.641, width, 0.103, 3.673, pi / 2, "elm")
                m.box("paperWall", (x, b, H + 5.951), (0.157, width, 1.47))
                m.box("elm", (x, b, H + 5.217), (0.26, width, 0.164))
                silk(m, x - side * 0.766, y + 0.317, H + 0.197, side, h - 0.661, 1.981, "mistSilk")
        m.box("ebony", (0, y, top - 0.113), (2 * edge + 0.326, 0.273, 0.36))
        m.box("gold", (0, y, top - 0.314), (2 * edge + 0.326, 0.131, 0.069))
        for i in range(17):
            x = (i - 8) * edge * 0.114
            m.box("teal", (x, y, top - 0.241), (0.611, 0.312, 0.101))
            m.box("elm", (x, mid, top - 0.026), (0.113, length, 0.117))
    if not outer:
        for side in (-1, 1):
            for j in (0, 1):
                # The centre of the public route turns west at the rear door.
                # Keep the full folded fabric outside its shoulder sweep.
                x = side * (4.559 + j * 2.377)
                screen(m, x, far, H, 2.359, 0.17, h - 0.374)
                m.box("paperLight", (x, far + 0.167, H + h * 0.483), (2.416, 0.103, h * 0.957))
            silk(m, side * 4.731, far - 0.287, H + 0.139, side, h - 0.577, 2.307, "mistSilk")


def filigree(m, x, y, z, scale):
    for i in range(16):
        a = i * tau / 16
        radial = Vector((cos(a), sin(a), 0))
        v = Vector((-sin(a), cos(a), 0))
        leaf = []
        for k in range(25):
            w = k * tau / 24
            point = Vector((x, y, z)) + scale * (
                (0.557 + 0.279 * cos(w)) * radial + 0.097 * sin(w) * v * (1 - 0.5 * cos(w))
            )
            leaf.append(point)
        m.cable("gold" if i % 2 else "jade", leaf, 0.0051, sides=5)
    for r in (0.191, 0.846, 0.889, 0.953):
        m.hoop("bronze", (x, y, z), r * scale, 0.0061, sides=101)


def anteroom(m, rng):
    for side in (-1, 1):
        a = side * 4.721
        y = 21.436
        m.box("ebony", (a, y, H + 0.139), (4.361, 6.19, 0.278))
        m.box("teal", (a, y, H + 0.28), (4.111, 5.961, 0.061))
        base = H + 0.311
        chair(m, a, y + 1.316, base, 0.041 * side, high=True)
        bench(m, a, y - 0.119, base, 2.571, 1.131, 0.786, rng)
        for j in range(4):
            x = a + 0.461 * (j - 1.71)
            b = y + 0.267 * sin(j * 2.361)
            if j == 2:
                bowl(m, (x, b, base + 0.788), 2.44, foot=True)
            else:
                jars(m, x, b, base + 0.788, 0.111 + 0.027 * j, True)
        cauldron(m, side * 5.496, 17.141, H, 0.821)
        cauldron(m, side * 3.613, 27.721, H, 0.471)
        moon_window(m, a, 25.128, H + 3.411, 1.482)
        m.box("ebony", (a, 25.297, H + 3.446), (4.113, 0.131, 6.671))
        for j in range(2):
            m.box("elm", (a + (2 * j - 1) * 1.941, 25.197, H + 3.446), (0.184, 0.197, 6.691))
        light("Yaochi | altar", (a, y - 0.718, H + 2.16), 2.76, color=(0.934, 0.771, 0.493))
    filigree(m, 0, 19.661, H + 0.0063, 2.297)
    filigree(m, 0, 27.166, H + 0.0063, 1.223)
    for j in range(9):
        u = j / 8
        m.hoop("gold", (0, 0.911 + j * 0.67, H + 0.0037), 0.049 + 0.07 * u, 0.0049, sides=23)


def long_gallery(p, rng):
    paving(Model("Yaochi | long gallery"), p, rng)
    m = Model("Yaochi | water arcade and inner hall")
    roofline(m, -20.36, 7.74, 7.62, 18.881, 6, outer=True)
    roofline(m, 8.07, 31.86, 7.98, 20.666, 5, outer=False)
    anteroom(m, rng)
    for x, y in ((-5.146, -18.616), (-5.18, 6.611), (-5.267, -9.039), (5.07, -18.616)):
        cauldron(m, x, y, H, 0.431)
    for side in (-1, 1):
        for j in range(12):
            y = -19.397 + 2.197 * j
            x = side * 7.61
            for h in (0.153, 0.744):
                m.box("gold", (x, y, H + h), (0.176, 2.181, 0.043))
            m.box("teal", (x, y, H + 0.428), (0.124, 2.147, 0.514))
            for u in (-0.763, -0.367, 0.0, 0.367, 0.763):
                m.rim("gold", (x - 0.079 * side, y + u, H + 0.434), 0.134, 0.014, angle=pi / 2, sides=14)
    for y in (-16.33, -8.19, -0.051):
        filigree(m, 0, y, H + 0.0064, 0.787)
    for x, y, z, w, tint in (
        (2.37, 10.117, 15.847, 2.87, (1.119, 0.897, 0.771)),
        (5.131, 9.316, 15.776, 1.991, (0.73, 0.791, 0.991)),
        (3.036, 11.436, 15.983, 1.857, (0.917, 0.774, 0.591)),
    ):
        light("Yaochi | reflected window", (x, y, z), w, color=tint)
    # Warm shafts from the open east wall cross the blue upper light.
    # The pill itself has no emission or lamp binding.
    for y in (-12.171, -6.117, 0.929, 7.716, 13.411):
        light("Yaochi | through the lattice", (5.47, y, H + 2.581), 1.742, color=(0.876, 0.783, 0.624))
        light("Yaochi | skylight", (-1.172, y, H + 2.799), 1.39, color=(0.391, 0.597, 0.819))
    m.build()
