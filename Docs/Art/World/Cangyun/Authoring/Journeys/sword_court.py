"""Cliff terrace, tiled roofs, bracket sets and a hall at the far end of the sword court."""

from math import sin, cos, tau
from craft import roof, hall, column, lantern, standard
from geometry import Model, light, track
from lettering import lettering
from garden import tree
from mountains import watershed, distant_grove, mesa

STONE = ("flagstone1", "flagstone2", "flagstone3", "flagstone4")


def backwall(m, top, rng):
    # The inner doors rise behind two rows of columns rather than
    # meeting the speaker's back. The sign belongs to the outer beam.
    hall(m, (0, 38.617, top), 31.47, 14.89, 7.918, timber="ebony", roof_key="celadon", lit=True)
    hall(m, (0, 38.617, top + 8.157), 23.761, 10.41, 4.641, timber="elm", roof_key="tile")
    roof(m, (0, 38.617, top + 13.817), 21.98, 9.817, 3.671, colour="celadon", frame="ebony", accent="gold")
    for d in (27.971, 30.097):
        for j in (-3, -2, -1, 1, 2, 3):
            x = 4.583 * j
            column(m, x, d, top, 6.141, 0.243, "ebony", "bronze", "quartz")
            for band in range(4):
                z = top + 4.917 + band * 0.239
                width = 1.139 + band * 0.419
                m.box("deepBand", (x, d, z), (width, 0.339, 0.157))
                m.box("cedar", (x, d, z + 0.081), (0.313, width * 0.67, 0.124))
                for s in (-1, 1):
                    m.box("bronze", (x + s * (width * 0.5 - 0.097), d, z), (0.071, 0.353, 0.168))
                    m.pole(
                        "ebony",
                        (x + s * 0.286, d, z - 0.284),
                        (x + s * (width * 0.5 - 0.083), d, z),
                        0.105,
                        0.077,
                        sides=8,
                    )
        m.box("ebony", (0, d, top + 5.971), (31.141, 0.411, 0.31))
        m.box("bronze", (0, d - 0.221, top + 5.737), (31.17, 0.041, 0.061))
    roof(m, (0, 29.917, top + 6.121), 32.956, 6.971, 1.994, colour="tile", frame="ebony", accent="gold")
    m.box("walnut", (0, 27.53, top + 5.161), (5.227, 0.43, 1.916))
    m.box("deepBand", (0, 27.291, top + 5.161), (5.083, 0.106, 1.784))
    for j in (-1, 1):
        m.box("bronze", (0, 27.201, top + 5.161 + j * 0.811), (4.926, 0.037, 0.033))
        m.box("bronze", (2.461 * j, 27.201, top + 5.161), (0.033, 0.037, 1.62))
        for k in (-1, 1):
            m.rim("bronze", (j * 2.177, 27.183, top + 5.161 + 0.526 * k), 0.139, 0.018, sides=18)
        lantern(
            m, (3.361 * j, 27.339, top + 4.816), 1.17, shade="lamp", illuminated=True, frame="ebony", fringe="teal"
        )
        for k in range(5):
            x = j * (5.771 + k * 1.877)
            m.box("silver", (x, 27.701, top + 4.831), (0.014, 0.014, 1.731))
            m.lathe("jade", (x, 27.701, top + 3.617), [(0.011, 0), (0.156, 0.131), (0.067, 0.361)], sides=11)
    lettering(m, "剑阁", (0, 27.16, top + 5.161), 1.247)
    for j in (-1, 1):
        for i in range(3):
            x = j * (20.713 + i * 2.296)
            y = 17.317 - 16.93 * i
            hall(
                m,
                (x, y, top - 0.671 - i * 0.761),
                11.913,
                7.493,
                4.361,
                timber="ebony",
                roof_key="tile",
                gate=i == 2,
            )
            tree(m, (x - 4.131 * j, y - 3.94, top - 1.013), rng.uniform(6.85, 9.761), rng)
    for x in (-7.891, -0.8, 7.891):
        light("Speaker | colonnade", (x, 28.591, top + 2.849), 4.193)
    light(
        "Speaker | morning bounce", (-1.053, 23.799, top + 2.046), 2.161, color=(1.0, 0.863, 0.797), landmark=True
    )


def burner(m, x, y, z, rng):
    """Handled incense burner, with openwork crown and visible ash below."""
    for i in range(3):
        a = i * tau / 3
        p = x + 0.367 * cos(a)
        d = y + 0.367 * sin(a)
        m.pole("bronze", (p, d, z), (x + 0.71 * (p - x), y + 0.71 * (d - y), z + 0.581), 0.068, 0.101, sides=14)
        m.cushion("gold", (p, d, z + 0.047), (0.096, 0.096, 0.066), loops=5, sides=10)
    m.lathe(
        "bronze",
        (x, y, z),
        [
            (0.139, 0.32),
            (0.413, 0.463),
            (0.501, 0.661),
            (0.423, 0.917),
            (0.479, 0.94),
            (0.491, 1.02),
            (0.437, 1.017),
            (0.39, 0.96),
            (0.369, 0.773),
            (0.016, 0.744),
        ],
        sides=41,
    )
    for r, h in ((0.392, 0.467), (0.497, 0.668), (0.481, 0.941), (0.497, 1.006)):
        m.hoop("gold", (x, y, z + h), r, 0.013, sides=43)
    for s in (-1, 1):
        m.rim("bronze", (x + s * 0.538, y, z + 0.961), 0.196, 0.037, width=1.476)
    m.pole("coal", (x, y, z + 0.709), (x, y, z + 0.873), 0.391, 0.371, sides=36)
    for i in range(33):
        start = (x + rng.uniform(-0.218, 0.193), y + rng.uniform(-0.153, 0.207), z + 0.85)
        end = (
            start[0] + rng.uniform(-0.11, 0.091),
            start[1] + rng.uniform(-0.017, 0.03),
            z + rng.uniform(1.19, 1.56),
        )
        m.pole("lacquer", start, end, 0.009, sides=6)
        m.cushion("redlamp", end, (0.009, 0.009, 0.016), loops=4, sides=6)


def highroad(m, p, rng, base):
    # The incline is continuous. Step edges, side stones and rails follow
    # that slope so feet remain on the same measured grade.
    track(
        m, p, -49, -22, keys=STONE, span=0.471, columns=5, split=0.006, bevel=0.008, apron=0.981, bed="jet", rng=rng
    )
    for s in (-1, 1):
        prev = None
        for i in range(11):
            d = -46 + 2.343 * i
            x = p.edge(d, s) + s * 0.613
            z = p.elevation(d)
            m.lathe(
                "quartz",
                (x, d, z),
                [(0.21, -1.341), (0.198, 0.101), (0.139, 0.221), (0.137, 0.847), (0.197, 0.913), (0.161, 1.017)],
                sides=8,
            )
            m.cushion("celadon", (x, d, z + 1.121), (0.127, 0.127, 0.164), loops=8, sides=12)
            if prev:
                a, b, h = prev
                for height in (0.354, 0.813):
                    m.pole("quartz", (a, b, h + height), (x, d, z + height), 0.064, sides=8)
            prev = (x, d, z)
            if i % 3 == 0:
                u = x + s * 1.31
                m.pole("ebony", (u, d, z - 19), (u, d, z + 0.541), 0.349, sides=12)
                standard(m, u, d, z, -s, height=4.13, span=1.011)
    for i in range(6):
        d = -47 + i * 4.191
        m.box("brick", (p.centre(d), d, p.elevation(d) - 9.51), (4.687, 1.137, 17.73))
        m.box("grey", (p.centre(d), d, p.elevation(d) - 0.736), (7.186, 1.187, 0.438))


def court(p, rng, base, top):
    watershed(rng, base=-32, radii=(88, 167, 298), heights=(76, 141, 221), terrain="spires", rows=33, columns=291)
    m = Model("Sword pavilion | distant peaks")
    for i in range(19):
        a = tau * i / 19
        x = cos(a) * rng.uniform(54, 81)
        y = sin(a) * rng.uniform(54, 76)
        z = rng.uniform(1.7, 24.31)
        w = rng.uniform(6, 14.21)
        mesa(m, (x, y, z), (w, w * 0.913, z + 52), rng, resolution=13)
        distant_grove(m, (x, y, z), 8.361, rng, 6)
        if i % 4 == 0:
            hall(m, (x, y, z - 0.137), 7.517, 4.247, 3.331, roof_key="celadon", gate=True)
    m.build()
    m = Model("Sword pavilion | long approach")
    highroad(m, p, rng, base)
    m.box("shale", (0, 12.0, base - 10.659), (38.34, 68.411, 20.737))
    m.box("jet", (0, 12.0, base - 0.261), (38.49, 68.411, 0.415))
    for i in range(30):
        d = -22 + 1.59 * i
        for j in range(-10, 11):
            x = j * 1.923 + (i % 2) * 0.9615
            m.panel(
                rng.choice(STONE),
                (x, d + 0.795, base - 0.107),
                (1.918, 1.587, 0.214),
                spacing=0.716 if abs(x) < 10 else 1.139,
            )
    for i in range(4):
        m.box("shale", (0, 24.06 + 0.356 * i, base + 0.204 * (i + 0.5)), (20.137 - i * 0.37, 0.714, 0.204))
    m.box("brick", (0, 34.722, base + 0.234), (35.82, 19.51, 0.744))
    m.panel("quartz", (0, 34.712, top - 0.128), (35.821, 19.15, 0.256), spacing=0.617)
    for s in (-1, 1):
        for j in range(6):
            d = -19.117 + j * 7.776
            x = 13.391 * s
            standard(m, x, d, base, -s, height=5.713, span=1.61)
            column(m, 18.361 * s, d, base - 0.447, 4.474, 0.224, "ebony", "gold", "grey")
            lantern(m, (18.361 * s, d, base + 4.261), 0.817, illuminated=True)
        for i in range(3):
            burner(m, s * (6.271 + i * 4.227), 21.713, base, rng)
    m.build()
    m = Model("Sword pavilion | hall of the sect master")
    backwall(m, top, rng)
    m.build()
