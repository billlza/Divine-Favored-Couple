"""Chapter 320. A guest room still bearing the traces of another occupant."""

from math import cos, sin, pi, tau
from mathutils import Vector

from afterglow import coverlet
from blossom import flower
from craft import column, lantern, roof, screen
from geometry import Model, light
from jasmine import flower_clip
from looking_glass import silk, live_disk
from thresholds import chair, teatable

H = 12.311
TOP = H + 0.829
MIRROR = Vector((3.533, 30.683, H + 1.369))
RADIUS = 0.391


def comb(m, x, y, z, angle):
    def p(u, v, h):
        return (x + u * cos(angle) - v * sin(angle), y + u * sin(angle) + v * cos(angle), z + h)

    prev = None
    for j in range(41):
        u = (j - 20) / 20
        v = 0.017 * (1 - u * u)
        row = []
        for i in range(14):
            a = tau * i / 14
            row.append(m.point(p(u * 0.109, v + 0.016 * cos(a), 0.006 + 0.0057 * sin(a))))
        if prev:
            m.join("jade", prev, row)
        else:
            m.face("jade", *reversed(row))
        prev = row
    m.face("jade", *prev)
    for j in range(27):
        u = (j - 13) / 14
        v = 0.017 * (1 - u * u)
        m.pole(
            "jade",
            p(u * 0.109, v - 0.011, 0.006),
            p(u * 0.107, -0.059 + 0.011 * u * u, 0.004),
            0.00258,
            0.0011,
            sides=8,
        )
    for i in range(7):
        u = i / 4 - 0.75
        m.cushion("gold", p(u * 0.109, 0.017 * (1 - u * u), 0.011), (0.0037, 0.0021, 0.00183), sides=9)
    # Two loose dark hairs curl under the teeth, lying on the lacquer.
    for j in range(2):
        path = []
        for k in range(37):
            t = k / 36
            path.append(p(0.182 * t - 0.046 + j * 0.029, 0.027 * cos(t * 4.31 + j * 0.731) - 0.067, 0.00074))
        m.cable("hair", path, 0.000327, sides=5, end_radius=0.00013)


def dresser(m):
    x, y, z = MIRROR
    # Lens, backing and metal band have different radii. No furniture
    # can appear on the wrong side of the reflection plane.
    live_disk("Yaochi | bronze dressing mirror", "bronzeGlass", x, y, z, RADIUS)
    m.pole("bronze", (x, y + 0.008, z), (x, y + 0.046, z), 0.413, 0.376, sides=96)
    for dy, r, w, key in (
        (-0.011, 0.396, 0.009, "gold"),
        (0.011, 0.417, 0.023, "bronze"),
        (0.027, 0.444, 0.009, "jade"),
        (0.027, 0.462, 0.006, "gold"),
    ):
        m.rim(key, (x, y + dy, z), r, w, sides=96)
    for i in range(36):
        a = tau * i / 36
        u = x + 0.452 * cos(a)
        v = z + 0.452 * sin(a)
        m.cushion("pearl" if i % 3 else "jade", (u, y + 0.022, v), (0.012, 0.013, 0.013), sides=10)
        m.pole(
            "bronze",
            (x + 0.428 * cos(a), y + 0.027, z + 0.428 * sin(a)),
            (u, y + 0.026, v),
            0.0043,
            0.0033,
            sides=7,
        )
    for side in (-1, 1):
        u = x + 0.494 * side
        m.lathe(
            "walnut",
            (u, y + 0.019, TOP),
            [
                (0.102, 0),
                (0.114, 0.027),
                (0.09, 0.041),
                (0.035, 0.073),
                (0.031, 0.287),
                (0.041, 0.339),
                (0.037, 0.551),
                (0.053, 0.587),
                (0.023, 0.619),
            ],
            sides=19,
        )
        m.cushion("gold", (u, y + 0.019, TOP + 0.623), (0.021, 0.021, 0.027), sides=14)
        m.pole("gold", (u, y + 0.019, z), (x + side * 0.397, y + 0.019, z), 0.018, sides=13)
        m.hoop("bronze", (u, y + 0.019, TOP + 0.284), 0.032, 0.004, sides=21)
    m.box("walnut", (x, y - 0.226, TOP - 0.037), (2.191, 0.993, 0.074))
    m.box("bronze", (x, y - 0.226, TOP - 0.081), (2.156, 0.972, 0.029))
    for s in (-1, 1):
        for t in (-1, 1):
            m.lathe(
                "ebony",
                (x + 0.944 * s, y - 0.226 + 0.357 * t, H),
                [(0.061, 0), (0.073, 0.057), (0.036, 0.117), (0.048, 0.661), (0.074, 0.742)],
                sides=16,
            )
        for i in range(2):
            d = y - 0.706 if s > 0 or i else y - 0.819
            u = x + s * (0.259 + i * 0.501)
            m.box("ebony", (u, d + 0.362, TOP - 0.211), (0.496, 0.724, 0.216))
            m.box("cedar", (u, d, TOP - 0.216), (0.476, 0.022, 0.174))
            m.rim("bronze", (u, d - 0.033, TOP - 0.231), 0.037, 0.006, sides=28)
            m.pole("gold", (u, d, TOP - 0.194), (u, d - 0.036, TOP - 0.194), 0.009, sides=11)
    # One jar is uncapped. The lid and the last hairpin lie under the
    # lamp instead of being set symmetrically on the opposite side.
    for i in range(3):
        u = x + 0.387 + 0.157 * i
        v = y - 0.327 + 0.093 * sin(i * 2.31)
        key = ("porcelain", "pearlGlaze", "celadon")[i]
        m.lathe(
            key,
            (u, v, TOP),
            [
                (0.051, 0),
                (0.057, 0.011),
                (0.068, 0.053),
                (0.067, 0.077),
                (0.061, 0.088),
                (0.057, 0.089),
                (0.054, 0.084),
                (0.053, 0.066),
                (0.037, 0.056),
            ],
            sides=47,
        )
        m.hoop("gold", (u, v, TOP + 0.071), 0.068, 0.002, sides=43)
        if i == 0:
            m.cushion("plum", (u, v, TOP + 0.067), (0.051, 0.051, 0.011), sides=21, loops=9)
            u -= 0.091
            v -= 0.139
        level = TOP if i == 0 else TOP + 0.088
        m.lathe(
            key,
            (u, v, level),
            [(0.071, 0), (0.072, 0.013), (0.067, 0.022), (0.037, 0.031), (0.011, 0.033)],
            sides=44,
        )
        m.cushion("gold", (u, v, level + 0.037), (0.009, 0.009, 0.008), sides=13)
    comb(m, x - 0.137, y - 0.497, TOP, 0.227)
    a = Vector((x - 0.627, y - 0.313, TOP + 0.017))
    b = Vector((x - 0.343, y - 0.408, TOP + 0.0073))
    m.pole("silver", a, b, 0.0039, 0.0021, sides=12)
    flower_clip(m, a + Vector((0, 0, 0.017)), 0.033, 1)
    for j in range(29):
        t = 0.137 * j
        m.cushion(
            "pearl",
            (x + 0.108 + 0.117 * cos(t), y - 0.333 + 0.106 * sin(t), TOP + 0.0087),
            (0.0085,) * 3,
            sides=11,
            loops=7,
        )
    for i in range(2):
        u = x + 0.943 * (1 if i else -1)
        v = y - 0.173
        m.lathe(
            "bronze",
            (u, v, TOP),
            [(0.096, 0), (0.099, 0.014), (0.044, 0.032), (0.026, 0.186), (0.084, 0.217), (0.058, 0.228)],
            sides=23,
        )
        m.pole("ceramic", (u, v, TOP + 0.228), (u, v, TOP + 0.441), 0.032, sides=17)
        m.cushion("lamp", (u, v, TOP + 0.471), (0.013, 0.015, 0.036), sides=13)
        light("Yaochi | dressing lamp", (u, v, TOP + 0.50), 0.691, color=(0.921, 0.61, 0.331))
    chair(m, x + 1.258, y - 1.573, H, pi + 0.717)


def bed(m):
    x, y = -4.343, 27.931
    for side in (-1, 1):
        for q in (-1, 1):
            u = x + 1.397 * side
            v = y + 2.183 * q
            column(m, u, v, H, 3.683, 0.061, timber="walnut")
            silk(m, u, v, H + 0.612, side, 3.011, 0.913, "mistSilk")
    m.box("walnut", (x, y, H + 0.389), (2.936, 4.437, 0.677))
    m.box("gold", (x, y, H + 0.744), (2.974, 4.471, 0.041))
    m.box("hemp", (x, y, H + 0.811), (2.817, 4.294, 0.131))
    m.box("walnut", (x, y, H + 3.723), (3.237, 4.734, 0.161))
    coverlet(m, x, y, H + 0.907)
    m.cushion("iceSilk", (x - 0.221, y + 1.514, H + 1.321), (0.633, 0.364, 0.147), loops=17, sides=34, yaw=0.221)
    for i in range(27):
        u = x + 1.447 * sin(tau * i / 27)
        v = y + 2.214 * cos(tau * i / 27)
        m.cushion("gold", (u, v, H + 3.633), (0.027, 0.027, 0.039), sides=11)


def window(m):
    """Build the reveal out of actual curved masonry. Keep the middle
    open so the mountain and stream move as the visitor walks."""
    y = 36.571
    h = H + 2.344
    r = 1.927
    for i in range(88):
        a = tau * i / 88
        b = tau * (i + 1) / 88

        def end(angle):
            u, v = cos(angle), sin(angle)
            d = 2.44 / max(abs(u), abs(v))
            return [(q * u, h + q * v) for q in (r, d)]

        near = []
        far = []
        for x, z in end(a) + end(b)[::-1]:
            near.append(m.point((x, y, z)))
            far.append(m.point((x, y + 0.243, z)))
        m.face("putty", *near)
        m.face("putty", *reversed(far))
        m.join("putty", near, far)
    for dy, w, key in ((0, 0.116, "walnut"), (-0.077, 0.056, "gold"), (-0.129, 0.071, "ebony")):
        m.rim(key, (0, y + dy, h), r, w, sides=111)
    for side in (-1, 1):
        m.box("putty", (4.444 * side, y, H + 2.684), (4.01, 0.377, 5.574))
        screen(m, 4.55 * side, y - 0.209, H + 1.671, 3.063, 0.086, 1.961, key="cedar")
        silk(m, 2.931 * side, y - 0.573, H + 0.138, side, 4.816, 2.067, "mistSilk")
    m.box("ebony", (0, y, H + 4.994), (12.91, 0.521, 0.586))


def small_cabinet(m, x, y, z, rng):
    """Fine winter branches across the two doors of a lacquer cabinet."""
    for s in (-1, 1):
        u = x + 0.471 * s
        for q in (-1, 1):
            v = y + 0.261 * q
            m.lathe("walnut", (u, v, z), [(0.081, 0), (0.096, 0.047), (0.064, 0.084), (0.064, 0.281)], sides=13)
        m.box("ebony", (u, y, z + 1.327), (0.928, 0.647, 2.221))
        m.box("inlaidWood", (u, y - 0.328, z + 1.392), (0.862, 0.061, 1.891))
        for dy in (-1, 1):
            m.box("gold", (u + 0.376 * dy, y - 0.369, z + 1.392), (0.009, 0.011, 1.761))
        for h in (0.514, 2.27):
            m.box("gold", (u, y - 0.369, z + h), (0.761, 0.011, 0.009))
        m.pole(
            "gold",
            (x + 0.083 * s, y - 0.351, z + 1.276),
            (x + 0.083 * s, y - 0.399, z + 1.276),
            0.037,
            0.029,
            sides=14,
        )
        m.rim("bronze", (x + 0.083 * s, y - 0.401, z + 1.221), 0.059, 0.011, sides=21)
        for j in range(4):
            base = Vector((u + 0.064 * (j - 2), y - 0.366, z + 0.531))
            span = 0.791 + 0.841 * abs(cos(j * 2.16))
            bend = rng.uniform(-0.177, 0.21)
            stem = []
            for i in range(21):
                t = i / 20
                stem.append(base + Vector((t * bend + 0.076 * sin(t * (3.1 + j)), 0, span * t)))
            m.cable("bronze", stem, 0.0086, sides=7, end_radius=0.0027)
            for i in range(7, 20, 3):
                r = stem[i]
                b = r + Vector((0.107 * (-1) ** i, 0, 0.083))
                m.pole("gold", r, b, 0.0051, 0.00179, sides=6)
                flower_clip(m, b, 0.02271, 1)
    m.box("walnut", (x, y, z + 2.447), (2.039, 0.764, 0.111))
    m.box("bronze", (x, y, z + 2.514), (2.01, 0.731, 0.023))
    m.box("walnut", (x, y, z + 0.337), (1.94, 0.703, 0.257))


def tray(m, x, y, z, rng):
    """A glaze that has accumulated at the foot and around the lip."""
    m.lathe(
        "celadon",
        (x, y, z),
        [
            (0.122, 0),
            (0.143, 0.053),
            (0.189, 0.134),
            (0.214, 0.311),
            (0.163, 0.423),
            (0.074, 0.541),
            (0.071, 0.691),
            (0.137, 0.747),
            (0.113, 0.769),
            (0.061, 0.707),
            (0.053, 0.423),
        ],
        sides=43,
    )
    for h, r in ((0.067, 0.151), (0.376, 0.188), (0.751, 0.127)):
        m.hoop("gold", (x, y, z + h), r, 0.0061, sides=41)
    for j in range(9):
        a = tau * j / 9
        dz = rng.uniform(1.017, 1.476)
        leaf = Vector((cos(a), sin(a), 0))
        base = Vector((x, y, z + 0.671))
        stem = [
            base + (0.037 * t + 0.273 * t * t) * leaf + Vector((0, 0, (dz - 0.671) * t))
            for t in (0, 0.1, 0.3, 0.6, 0.8, 1)
        ]
        m.cable("spruce", stem, 0.0059, sides=6, end_radius=0.0024)
        for q in (3, 4, 5):
            flower(m, stem[q], leaf + Vector((0, 0, rng.uniform(0.461, 1.147))), 0.0631, rng, True)


def mat(m, rng):
    """Couching and fringe meet the wooden floor below the feet."""
    z = H + 0.004
    m.panel("rug", (0, 27.437, H + 0.0006), (3.541, 12.62, 0.0058), spacing=0.317)
    for side in (-1, 1):
        for i, w in enumerate((0.071, 0.044, 0.013)):
            x = side * (1.674 - 0.087 * i)
            m.box("silkHem" if i == 0 else "brassThread", (x, 27.437, z), (w, 12.613, 0.0021))
            m.box("brassThread", (0, 27.437 + side * (6.217 - 0.061 * i), z + 0.0006), (3.541, w * 0.427, 0.0021))
        for j in range(24):
            x = side * 1.294
            y = 21.961 + j * 0.474
            path = []
            for k in range(38):
                a = k * tau / 38
                r = 0.149 + 0.034 * sin(5 * a - 0.667)
                path.append((x + r * cos(a), y + r * sin(a), z + 0.00097))
            m.cable("brassThread", path, 0.0031, sides=4, closed=True)
            m.hoop("silkHem", (x, y, z + 0.0013), 0.059, 0.0033, sides=26)
        for j in range(143):
            x = (j - 71) * 0.02437
            r = rng.uniform(0.084, 0.131)
            y = 27.437 + side * 6.307
            m.cable(
                "silkHem",
                [(x, y, z), (x + 0.007, y + side * 0.041, z), (x + 0.018, y + side * r, z)],
                0.0041,
                sides=4,
                end_radius=0.0021,
            )


def keepsakes(m, rng):
    small_cabinet(m, -4.244, 33.467, H, rng)
    tray(m, 2.719, 35.121, H, rng)
    tray(m, -4.444, 21.376, H, rng)
    # A pair of slippers left at different angles by the bed.
    for x, y, yaw in ((-2.314, 27.314, -0.45), (-2.529, 27.359, -0.083)):
        m.cushion("teal", (x, y, H + 0.026), (0.059, 0.131, 0.026), yaw=yaw, sides=23, loops=9)
        m.cushion(
            "silkHem",
            (x + 0.039 * sin(yaw), y - 0.039 * cos(yaw), H + 0.047),
            (0.057, 0.086, 0.041),
            yaw=yaw,
            sides=23,
            loops=11,
        )
        m.cushion("gold", (x + 0.067 * sin(yaw), y - 0.067 * cos(yaw), H + 0.083), (0.018, 0.009, 0.006), sides=14)
    # A thin length of rolled cloth beside the unfolded note.
    x, y = 4.16, 23.63
    m.box("letterPaper", (x, y, H + 0.8007), (0.32, 0.251, 0.0037), 0.091)
    m.pole("hemp", (x + 0.153, y - 0.128, H + 0.836), (x + 0.128, y + 0.129, H + 0.836), 0.033, sides=21)
    m.box("plum", (x - 0.109, y - 0.077, H + 0.8029), (0.039, 0.039, 0.0016), 0.091)
    light("Guest | filtered daylight", (1.621, 25.38, H + 3.311), 8.73, color=(0.647, 0.833, 0.957))
    light("Guest | water light", (-0.417, 34.881, H + 2.171), 3.571, color=(0.431, 0.771, 1.0))
    mat(m, rng)


def guest_room(rng):
    m = Model("Yaochi | room above the herb beds")
    m.panel("brick", (0, 27.782, H - 0.774), (13.179, 18.419, 1.401), spacing=1.281)
    for i in range(43):
        m.box("waxed" if i % 9 else "elm", ((i - 21) * 0.304, 27.82, H - 0.067), (0.3027, 18.34, 0.134))
    m.box("ebony", (0, 27.793, 17.671), (13.32, 17.477, 0.314))
    roof(m, (0, 27.78, 17.794), 15.479, 20.651, 3.611, colour="celadon", frame="ebony", accent="gold")
    window(m)
    for side in (-1, 1):
        x = 6.337 * side
        m.box("putty", (4.247 * side, 19.319, H + 2.611), (4.496, 0.323, 5.497))
        m.box("walnut", (2.086 * side, 19.229, H + 2.317), (0.211, 0.404, 4.834))
        silk(m, 2.741 * side, 19.031, H + 0.131, side, 4.389, 1.131, "mistSilk")
        for j in range(4):
            y = 21.441 + 4.307 * j
            m.box("putty", (x, y, H + 0.48), (0.27, 4.32, 0.971))
            m.box("walnut", (x, y, H + 4.594), (0.273, 4.32, 1.327))
            if j != 3 or side < 0:
                m.box("paperLight", (x + 0.097 * side, y, H + 2.411), (0.053, 4.32, 3.016))
            for q in (-1, 1):
                screen(
                    m, x - 0.137 * side, y + 1.061 * q, H + 0.931, 2.124, 0.093, 3.069, angle=pi / 2, key="walnut"
                )
            column(m, x - 0.19 * side, y - 2.128, H, 5.121, 0.119, timber="ebony")
            light("Yaochi | reflected window", (x - 0.951 * side, y, H + 2.613), 2.153, color=(0.746, 0.871, 1.0))
            if j in (0, 2):
                v = x - 1.191 * side
                m.pole("ebony", (v, y, H + 5.163), (v, y, H + 3.76), 0.024, sides=8)
                lantern(m, (v, y, H + 3.671), 0.811, shade="lamp", illuminated=True)
    m.box("walnut", (0, 19.219, H + 4.941), (12.98, 0.68, 0.91))
    m.box("bronze", (0, 19.114, H + 4.473), (12.98, 0.71, 0.069))
    # Pair of pulled-open doors. A displaced stool is visible from the mirror.
    for side in (-1, 1):
        for dx in (-0.83, 0.83):
            screen(m, side * (3.941 + dx), 18.989, H + 1.19, 1.63, 0.119, 2.41, key="walnut")
        m.box("cedar", (side * 3.941, 18.986, H + 0.617), (3.341, 0.142, 1.236))
    dresser(m)
    bed(m)
    teatable(m, 3.961, 23.182, H, yaw=pi * 0.5, size=1.141)
    chair(m, 4.13, 21.444, H, pi - 0.124, high=True)
    chair(m, 3.824, 24.621, H, 0.071)
    keepsakes(m, rng)
    # Keep the same cut and folded seams in the guest room's celadon palette.
    dyes = {
        "warmred": "riverFlax",
        "velvet": "inlaidCloth",
        "silkBraid": "brassThread",
        "lacquer": "inlaidWood",
        "putty": "paperWall",
    }
    m.keys = [dyes.get(k, k) for k in m.keys]
    m.build()
