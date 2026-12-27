"""A continuous approach through a ravine, over the stone bridge into the two courts."""

from math import cos, pi, sin, tau

from council_cast import HEIGHT as H
from craft import column, hall, moon_gate, roof, screen, stone_lamp
from crossings import lotus
from forest_landing import pine_stand
from garden import blades, tree, valley
from garment import smooth
from geometry import Model, track
from mountains import wooded_peak, watershed
from thresholds import teatable, chair
from reed_grove import bamboo
from stonework import boulder


def ravine(m, p, rng):
    """Expose the actual river below both sides of a seven metre span."""
    valley(m, p, -69, 72, rng, floor="fern", rise=8.091, width=68, apron=13.61)
    for i, (x, y, z) in enumerate(m.points):
        river = 1 - smooth(3.17, 6.218, abs(y + 21.5 + 0.017 * x))
        m.points[i] = (x, y, z - 3.732 * river)
    water = 5.233
    m.panel("pond", (-1, -21.5, water - 0.037), (75, 10, 0.074), spacing=0.873)
    for s in (-1, 1):
        for j in range(37):
            x = rng.uniform(-22, 21.331)
            if abs(x + 1.14) < 2.611:
                continue
            y = -21.5 + s * rng.uniform(2.17, 4.7)
            h = rng.uniform(0.179, 1.347)
            boulder(
                m,
                rng.choice(("rock", "shale", "moss")),
                (x, y, water - 0.231),
                (h * 1.44, h, h * 0.823),
                rng,
                sides=11,
            )
            if h > 0.631:
                blades(m, (x + 0.144, y, water + h * 0.31), rng.uniform(0.47, 1.3), rng, stems=14)
            for k in range(3):
                r = h * 0.61 + 0.073 * k
                m.rim(
                    "poolSpray",
                    (x, y, water + 0.003 + k * 0.001),
                    r,
                    0.006 - 0.0012 * k,
                    vertical=False,
                    width=0.659,
                )
        for j in range(10):
            y = -43 + 7.553 * j
            if -28 < y < -15:
                continue
            x = s * rng.uniform(33.71, 45.781)
            z = p.elevation(y) - 0.419
            height = rng.uniform(11.161, 27.467)
            wooded_peak(m, (x, y, z + height * 0.76), (8.4, 10.3, height), height * 0.30, rng, 10, resolution=30)
            if j in (0, 1, 4, 6, 9):
                pine_stand(m, (x * 0.76, y, z), 7.263, rng, 5)
    track(m, p, -57, -25, keys=("grey", "old", "shingle"), span=1.183, columns=4, bed="earth", apron=0.631, rng=rng)
    track(
        m, p, -18, -6, keys=("pale", "shingle", "quartz"), span=0.697, columns=6, bed="brick", apron=0.963, rng=rng
    )
    for s in (-1, 1):
        for j in range(110):
            y = rng.uniform(-46, -28.66) if j < 66 else rng.uniform(-15.211, -6.872)
            x = p.edge(y, s) + s * rng.uniform(0.867, 5.439)
            z = p.elevation(y) - 0.37
            size = rng.uniform(0.064, 0.457)
            boulder(m, rng.choice(("moss", "earth", "fern")), (x, y, z), (size * 1.324, size, size * 0.917), rng)
            blades(m, (x, y, z + 0.031), rng.uniform(0.337, 0.823), rng, stems=8)
        for i, y in enumerate((-38, -33.7, -29.846, -13.356, -10.147)):
            x = p.edge(y, s) + s * rng.uniform(2.63, 3.78)
            z = p.elevation(y) - 0.416
            if i in (1, 2, 4):
                for k in range(7):
                    bamboo(
                        m,
                        (x + rng.uniform(-0.63, 0.63), y + rng.uniform(-0.87, 0.87), z),
                        rng.uniform(3.33, 5.97),
                        rng,
                        fine=k < 1,
                    )
            else:
                tree(m, (x, y, z), rng.uniform(4.33, 7.93), rng, species="willow" if s < 0 else "pine", full=True)


def footbridge(m, p, rng):
    x = p.centre(-22)
    y = -21.5
    h = p.elevation(y)
    m.panel("shale", (x, y, h - 0.314), (4.339, 7.169, 0.421), spacing=0.739)
    track(m, p, -25, -18, keys=("grey", "quartz", "pale"), span=0.769, columns=4, bed="shale", apron=0.478, rng=rng)
    for side in (-1, 1):
        a = x + 1.953 * side
        for k in range(2):
            dy = -1 if k == 0 else 1
            m.box("brick", (x, y + dy * 3.121, h - 1.721), (4.186, 1.077, 2.918))
        for j in range(9):
            b = y + (j - 4) * 0.856
            m.lathe(
                "pale",
                (a, b, h - 0.117),
                [
                    (0.14, 0),
                    (0.126, 0.161),
                    (0.083, 0.191),
                    (0.083, 0.837),
                    (0.111, 0.893),
                    (0.086, 0.938),
                    (0.027, 0.99),
                ],
                sides=8,
            )
            m.hoop("bronze", (a, b, h + 0.752), 0.102, 0.0093, sides=17)
            m.cushion("celadon", (a, b, h + 0.926), (0.067, 0.067, 0.083), sides=12)
            if j:
                m.box("grey", (a, b - 0.428, h + 0.641), (0.106, 0.837, 0.118))
                m.box("pale", (a, b - 0.428, h + 0.167), (0.128, 0.837, 0.157))
                m.rim("celadon", (a, b - 0.428, h + 0.412), 0.181, 0.027, angle=pi / 2, sides=27)
                for ds in (-1, 1):
                    m.box("bronze", (a, b - 0.428 + 0.244 * ds, h + 0.418), (0.071, 0.034, 0.36))
        # The voussoirs carry the lip of the deck above the waterline.
        for j in range(28):
            lo = (j + 0.041) * pi / 28
            hi = (j + 0.969) * pi / 28
            wall = [
                (r * cos(t), (r * 0.574) * sin(t)) for t, r in ((lo, 2.741), (hi, 2.741), (hi, 3.124), (lo, 3.124))
            ]
            near = []
            far = []
            for u, v in wall:
                near.append(m.point((a - 0.236, y + u, h - 2.071 + v)))
                far.append(m.point((a + 0.236, y + u, h - 2.071 + v)))
            m.face("shingle", *near)
            m.face("shingle", *reversed(far))
            m.join("shingle", far, near)
        for b in (-26.321, -16.854):
            u = p.edge(b, side) + 1.13 * side
            m.lathe("old", (u, b, p.elevation(b) - 0.73), [(0.437, 0), (0.439, 0.621), (0.491, 0.727)], sides=14)
            stone_lamp(m, u, b, p.elevation(b), 0.897, lit=True)


def pavilion(m):
    """An open colonnade gives the discussion a side light, keeping the
    sight line from the path to all five faces open."""
    for x in (9.321, 14.318):
        for y in (-1.031, 4.743, 10.517, 16.291, 22.065):
            column(m, x, y, H, 4.172, 0.175, timber="cedar")
            m.box("walnut", (x, y, H + 3.722), (0.557, 1.202, 0.22))
            m.box("ebony", (x, y, H + 3.931), (0.696, 1.76, 0.159))
            if x > 12 and y > 0:
                screen(m, x, y - 2.887, H + 0.841, 5.719, 0.12, 2.407, angle=pi * 0.5)
                m.box("putty", (x, y - 2.887, H + 0.42), (0.259, 5.801, 0.849))
                m.box("walnut", (x, y - 2.887, H + 3.323), (0.277, 5.811, 0.141))
        m.box("cedar", (x, 10.517, H + 4.054), (0.334, 24.98, 0.266))
    roof(m, (11.821, 10.517, H + 4.122), 7.161, 26.071, 1.632, frame="walnut")
    for j in range(4):
        y = 1.856 + j * 5.774
        m.box("ebony", (11.81, y, H + 3.907), (6.224, 0.187, 0.166))
        # The decorative drop down to the chime is modelled independently.
        m.box("walnut", (9.173, y, H + 3.768), (0.723, 0.163, 0.126))


def terrace(m, rng):
    # The hall and the round garden door frame the far mountain.
    m.panel("grey", (5.671, 17.5, H - 0.35), (20.42, 47, 0.7), spacing=0.419)
    m.box("brick", (5.671, 17.5, H - 1.386), (20.009, 46.593, 2.217))
    m.panel("shingle", (-10.089, 32.558, H - 0.369), (11.101, 16.883, 0.738), spacing=0.661)
    m.panel("shingle", (-10.089, -1.87, H - 0.369), (11.101, 8.26, 0.738), spacing=0.661)
    for s in (-1, 1):
        for j in range(40):
            x = -3.833 if s < 0 else 8.661
            y = -5.347 + j * 1.153
            m.box("quartz", (x, y, H + 0.003), (0.411, 1.143, 0.012))
            m.box("celadon", (x + s * 0.253, y, H + 0.005), (0.036, 1.153, 0.013))
            if j % 4 == 2:
                m.rim("jade", (x, y, H + 0.011), 0.129, 0.0097, vertical=False, sides=24)
                for k in range(4):
                    a = k * pi / 2
                    m.rim(
                        "bronze",
                        (x + 0.066 * cos(a), y + 0.066 * sin(a), H + 0.013),
                        0.047,
                        0.0061,
                        vertical=False,
                        sides=13,
                    )
    moon_gate(m, (0.021, 24.611, H), 4.737, width=25.372, frame="ebony", band="celadon")
    hall(m, (-0.57, 35.34, H), 18.18, 9.712, 5.111, timber="cedar", gate=True, lit=True)
    hall(m, (-15.22, 8.98, H + 0.104), 7.871, 12.5, 3.114, timber="walnut")
    hall(m, (1.97, 56.241, H + 3.111), 28.771, 14.676, 8.47, timber="walnut")
    m.panel("brick", (0, 56.613, H + 0.478), (38.164, 19.448, 5.222), spacing=2.178)
    for j in range(14):
        m.box("shingle", (0.61, 41.377 + 0.41 * j, H + 0.109 + j * 0.219), (12.517, 0.447, 0.234))
    pavilion(m)
    for y in (1.741, 7.21, 14.624, 20.133):
        teatable(m, 11.143, y, H, yaw=pi / 2, size=1.318)
        for s in (-1, 1):
            chair(m, 11.148, y + 1.236 * s, H, 0 if s > 0 else pi)
    for j in range(4):
        y = 3.761 + j * 5.94
        m.box("grey", (-4.493, y, H + 0.081), (0.28, 1.17, 0.277))
        stone_lamp(m, -4.493, y, H + 0.219, 1.071, lit=j % 2 == 0)
    m.panel("pond", (-9.162, 13.12, H - 0.284), (9.627, 22.117, 0.174), spacing=0.386)
    for i in range(56):
        x = rng.uniform(-12.361, -5.257)
        y = rng.uniform(2.765, 23.218)
        lotus(m, (x, y, H - 0.197), rng.uniform(0.643, 1.333), rng)
    for x, y in ((-6.317, 6.411), (-9.452, 17.213), (-6.432, 21.776)):
        boulder(m, "moss", (x, y, H - 0.122), (1.667, 0.918, 0.771), rng, sides=16)
        tree(m, (x, y, H + 0.176), rng.uniform(4.86, 7.39), rng, species="willow", full=True)
    for x, y, kind in (
        (-7.717, 0.17, "peach"),
        (7.021, 2.617, "pine"),
        (6.416, 20.773, "peach"),
        (-6.739, 28.745, "pine"),
    ):
        m.lathe(
            "celadon",
            (x, y, H),
            [(1.31, 0), (1.37, 0.277), (1.46, 0.321), (1.454, 0.427), (1.288, 0.448), (1.237, 0.339)],
            sides=32,
        )
        m.lathe("earth", (x, y, H + 0.31), [(1.284, 0), (1.221, 0.059)], sides=33)
        tree(m, (x, y, H + 0.363), rng.uniform(5.471, 8.74), rng, species=kind, full=True, fine=True)
        for j in range(31):
            r = rng.uniform(0.369, 1.2)
            a = rng.random() * tau
            blades(
                m,
                (x + r * cos(a), y + r * sin(a), H + 0.363),
                rng.uniform(0.211, 0.53),
                rng,
                stems=11,
                flower="lotus" if j % 7 == 0 else None,
            )
    for y in (1.727, 8.613, 15.109, 20.789):
        for j in range(7):
            x = rng.uniform(-13.73, -11.114)
            b = y + rng.uniform(-1.04, 1.04)
            boulder(m, "moss", (x, b, H - 0.119), (0.433, 0.453, 0.586), rng)
            bamboo(m, (x, b, H + 0.06), rng.uniform(3.817, 6.731), rng, fine=j == 2)


def landscape(p, rng):
    watershed(rng, base=-5.664, heights=(47.219, 79.4, 176.31), radii=(83.4, 153, 281))
    m = Model("Council | ravine and footbridge")
    ravine(m, p, rng)
    footbridge(m, p, rng)
    m.build()
    m = Model("Council | moon gate and lotus terrace")
    terrace(m, rng)
    m.build()
