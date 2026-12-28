"""Movable type, the stone bed of the press and the paper on the drafting table."""

from math import cos, pi, sin, tau

from geometry import Model, light
from intercept_actors import Z
from lettering import lettering
from mathutils import Vector

MAP = Vector((5.681, 1.733, Z + 0.927))


def drum(m, key, x, d, h, length, radius):
    m.pole(key, (x - 0.5 * length, d, h), (x + 0.5 * length, d, h), radius, sides=41)


def case(m, x, d, h, rng):
    # The open galley has several empty spaces among the sorts.
    m.box("walnut", (x, d, h - 0.047), (0.913, 1.21, 0.087))
    for j in range(13):
        m.box("chestnut", (x - 0.413 + j * 0.069, d, h + 0.014), (0.007, 1.18, 0.043))
    for k in range(17):
        y = d - 0.561 + k * 0.07
        m.box("chestnut", (x, y, h + 0.014), (0.841, 0.009, 0.043))
        if not k:
            continue
        for j in range(12):
            if rng.random() < 0.11:
                continue
            u = x - 0.379 + j * 0.069
            z = h + rng.uniform(0.017, 0.026)
            m.box(rng.choice(("iron", "bronze", "vinyl")), (u, y - 0.034, z), (0.059, 0.061, 0.049))
            for i in range(4):
                dx = i * 0.009 - 0.0135
                m.box("ink", (u + dx, y - 0.034, z + 0.0247), (0.004, rng.uniform(0.011, 0.047), 0.002))
            m.box("ink", (u, y - 0.036, z + 0.0249), (0.041, 0.004, 0.002))


def flywheel(m, x, d, h):
    def at(a, r, offset=0.0):
        return x + offset, d + r * cos(a), h + r * sin(a)

    for k in (-1, 1):
        for r, key, weight in ((0.611, "iron", 0.024), (0.574, "vinyl", 0.022), (0.162, "bronze", 0.014)):
            m.cable(key, [at(i * tau / 64, r, k * 0.026) for i in range(64)], weight, closed=True, sides=9)
    for i in range(8):
        a = tau * i / 8
        m.cable(
            "walnut",
            [at(a + 0.27 * sin(pi * k / 12), 0.079 + 0.041 * k) for k in range(13)],
            0.041,
            end_radius=0.021,
            sides=10,
        )
        drum(m, "bronze", *at(a, 0.573), 0.101, 0.019)
    drum(m, "ink", x, d, h, 0.171, 0.111)
    drum(m, "iron", x - 0.07, d, h, 0.083, 0.059)
    drum(m, "bronze", x - 0.111, d, h, 0.033, 0.029)
    drum(m, "iron", *at(-0.231, 0.543, -0.087), 0.271, 0.013)
    drum(m, "walnut", *at(-0.231, 0.543, -0.191), 0.131, 0.023)


def press(rng):
    m = Model("Type | flatbed cylinder")
    x, d = 3.447, -12.13
    m.box("midnight", (x, d, Z + 0.105), (1.971, 2.497, 0.21))
    for s in (-1, 1):
        for k in (-1, 1):
            y = d + k * 0.79
            m.box("ink", (x + s * 0.761, y, Z + 0.527), (0.211, 0.393, 0.73))
            m.box("bronze", (x + s * 0.761, y, Z + 0.267), (0.279, 0.446, 0.071))
        m.box("vinyl", (x + s * 0.743, d, Z + 0.961), (0.231, 2.317, 0.209))
        m.box("iron", (x + s * 0.679, d, Z + 1.097), (0.043, 2.417, 0.079))
        m.box("ink", (x + s * 0.813, d + 0.346, Z + 1.31), (0.119, 0.823, 0.497))
        for j in range(9):
            y = d - 0.931 + j * 0.237
            drum(m, "bronze", x + s * 0.863, y, Z + 0.961, 0.069, 0.03)
    m.box("wornFloor", (x, d, Z + 1.066), (1.371, 2.267, 0.031))
    m.box("panel", (x, d - 0.476, Z + 1.089), (1.217, 1.079, 0.014))
    h = Z + 1.437
    drum(m, "iron", x, d + 0.34, h, 1.517, 0.341)
    for j in range(4):
        q = 0.817 + 1.491 * j / 3
        y = d + 0.34 + 0.434 * cos(q)
        z = h + 0.434 * sin(q)
        drum(m, "ink", x, y, z, 1.441, 0.088)
        for s in (-1, 1):
            m.pole("bronze", (x + s * 0.758, d + 0.34, h), (x + s * 0.758, y, z), 0.034, sides=7)
            drum(m, "iron", x + s * 0.767, y, z, 0.214, 0.026)
    drum(m, "iron", x - 0.217, d + 0.341, h, 2.377, 0.047)
    flywheel(m, x - 1.21, d + 0.341, h)
    for side in (-1, 1):
        for i in range(11):
            m.box("ink", (x + 0.439 * side, d - 0.989 + 0.047 * i, Z + 1.097), (0.167, 0.011, 0.0013))
    # Letter cases stand to one side, below a shelf of ink tins.
    for j in range(3):
        y = -11.03 + 1.293 * j
        m.box("walnut", (-2.631, y, Z + 0.429), (1.063, 1.273, 0.857))
        for k in range(6):
            z = Z + 0.081 + 0.117 * k
            m.box("chestnut", (-2.087, y, z), (0.071, 1.119, 0.104))
            for s in (-1, 1):
                m.box("bronze", (-2.03, y + 0.37 * s, z), (0.079, 0.171, 0.027))
        case(m, -2.631, y, Z + 0.931, rng)
    m.build()


def paper_height(u, v, seed):
    lift = 0.006 * abs(sin(3 * pi * u)) + 0.009 * (u**21 + (1 - u) ** 17) * (1.0 + 0.41 * sin(6 * v + seed))
    return lift + 0.001 * sin(u * 8.0 + v * 13.0 + seed)


def folded(m, centre, key, seed):
    """Creases in the sheet cast real shadows along the two folds."""
    last = None
    for j in range(46):
        row = []
        v = j / 45
        for i in range(35):
            u = i / 34
            point = centre + Vector(((u - 0.5) * 0.831, (v - 0.5) * 1.27, paper_height(u, v, seed)))
            p = m.point(point)
            m.paint[p] = (0.351, 0.291, 0.139, 0.077 + 0.13 * abs(cos(3 * pi * u)) ** 7)
            row.append(p)
        if last:
            m.band(key, last, row, smooth=True)
        last = row


def map_page(m):
    # An illustrated district plan. The irregular contour lines do not
    # purport to be a survey of a real city.
    folded(m, MAP, "archivePaper", 0.77)

    def ink(x, y, h):
        return MAP + Vector((x, y, paper_height(0.5 + x / 0.831, 0.5 + y / 1.27, 0.77) + h))

    for i in range(13):
        arc = []
        for j in range(87):
            a = tau * j / 87
            r = 0.061 + 0.0207 * i
            x = r * (cos(a) + 0.149 * sin(4 * a + 0.061 * i) + 0.063 * cos(7 * a))
            y = r * 1.343 * (sin(a) + 0.157 * sin(3 * a + 0.031 * i) + 0.073 * sin(5 * a)) + 0.047
            arc.append(ink(x, y, 0.00113))
        m.cable("bronze" if i % 6 == 2 else "chestnut", arc, 0.00094, sides=4, closed=True)
    for s in (-1, 1):
        path = []
        for j in range(96):
            u = j / 95
            path.append(
                ink(-0.117 + 0.153 * sin(5.3 * u) + 0.081 * sin(7.1 * u) + s * 0.006, -0.573 + 1.139 * u, 0.00191)
            )
        m.cable("jade", path, 0.0023, sides=6)
    mark = len(m.points)
    lettering(m, "天府", (0.0, 0.0, 0.0), 0.067, key="ink")
    # Orient the map to read across the desk when viewed from the corridor.
    for i in range(mark, len(m.points)):
        u, w, v = m.points[i]
        m.points[i] = tuple(ink(v - 0.113, -u - 0.057, 0.0031 - w))
    for x, y in ((-0.231, 0.281), (0.177, 0.33), (0.241, -0.29)):
        point = MAP + Vector((x, y, 0.021))
        m.pole("bronze", point - Vector((0, 0, 0.022)), point + Vector((0, 0, 0.033)), 0.003, sides=9)
        m.cushion("plum", point + Vector((0, 0, 0.037)), (0.012, 0.012, 0.014), sides=11)


def documents(rng):
    m = Model("Table | papers under the lamp")
    x, y, z = MAP
    m.box("walnut", (x, y, z - 0.036), (1.361, 3.11, 0.071))
    for s in (-1, 1):
        for k in (-1, 1):
            m.box("ebony", (x + s * 0.557, y + k * 1.373, Z + 0.431), (0.123, 0.127, 0.867))
        m.box("walnut", (x + 0.521 * s, y, z - 0.166), (0.097, 2.79, 0.229))
        m.box("bronze", (x + s * 0.667, y, z - 0.033), (0.021, 3.091, 0.017))
        m.box("walnut", (x, y + 1.31 * s, Z + 0.231), (1.141, 0.081, 0.067))
    for j in range(9):
        h = z + 0.011 * j + 0.008
        m.box(
            "carton" if j % 3 == 0 else "archivePaper",
            (x + 0.067 * sin(j), y - 0.971, h),
            (0.529, 0.379, 0.011),
            0.2 * j - 0.811,
        )
    map_page(m)
    for j in range(5):
        lean = rng.uniform(-0.137, 0.137)
        k = Vector((x - 0.519 + lean * 0.21, y - 0.513 + 0.146 * j, z + 0.009 + 0.007 * j))
        v = k + Vector((lean, 0.357, 0.0))
        m.pole("chestnut", k, v, 0.0091, sides=8)
        m.pole("gold", v, v + (v - k) * 0.097, 0.0091, 0.0013, sides=8)
    lamp = MAP + Vector((0.367, 0.756, 0.0))
    m.lathe(
        "bronze",
        lamp,
        [(0.143, 0.0), (0.143, 0.03), (0.131, 0.04), (0.07, 0.053), (0.047, 0.081), (0.016, 0.116)],
        sides=26,
    )
    head = lamp + Vector((-0.19, -0.557, 0.707))
    m.cable(
        "bronze",
        [lamp, lamp + Vector((0.071, 0.071, 0.391)), lamp + Vector((0.0, 0.0, 0.64)), head],
        0.0137,
        sides=12,
    )
    m.lathe(
        "porcelain",
        head,
        [(0.183, -0.091), (0.173, -0.037), (0.117, 0.036), (0.063, 0.047), (0.031, 0.111)],
        sides=28,
    )
    m.cushion("studio", head - Vector((0, 0, 0.091)), (0.146, 0.147, 0.046), sides=21)
    light("Desk | pool of light", head - Vector((0, 0, 0.183)), 1.237, color=(1.0, 0.617, 0.293), landmark=True)
    m.build()
