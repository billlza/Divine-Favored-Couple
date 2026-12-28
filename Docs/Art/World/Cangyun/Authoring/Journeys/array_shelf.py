"""A continuous ascent, an inlaid shelf above the valley and five spurs."""

from math import cos, sin, tau

from array_mark import LIN, MARK, Z
from array_pass import pass_through
from cliff_pines import cliff_pine, ledges
from craft import hall, stone_lamp
from five_rims import HAO, RIM
from garden import blades, tree
from geometry import Model, light, track
from hill_tracks import edges, ramble, spur, wear
from mathutils import Vector
from mountains import watershed, wooded_peak
from stonework import boulder, cliff_path, ring_seal
from summit_range import grass
from summit_spurs import fold, timberline


def route(p, rng):
    m = Model("High path | rim stones")
    ramble(m, p, -58, 18, 0.897)
    edges(p, -57.77, -11.13)
    edges(p, -11.13, 5.13, signs=(-1,))
    edges(p, 5.13, 17.93)
    edges(p, 33.3, 73.83)
    track(m, p, 18, 33, rng=rng, span=0.771, apron=0.39, bed="ridge", keys=("rock", "pale"))
    ramble(m, p, 33, 74, 0.893)
    cliff_path(m, p, -58, 18, rng, apron=1.67, depth=43.0)
    cliff_path(m, p, 33, 74, rng, apron=1.61, depth=47.0)
    # Broken stone balusters lead the eye across the open saddle.
    for s in (-1, 1):
        for a, b in p.bands(18, 33, 2.287):
            x, y = p.edge(a, s) + 0.291 * s, p.edge(b, s) + 0.291 * s
            z, w = p.elevation(a), p.elevation(b)
            for d in (0.152, 0.851):
                m.pole("shale", (x, a, z + d), (y, b, w + d), 0.063, sides=9)
            m.pole("quartz", (x, a, z - 0.33), (x, a, z + 1.061), 0.117, sides=9)
            m.cushion("bronze", (x, a, z + 1.113), (0.139, 0.147, 0.111), sides=11)
            for i in range(1, 5):
                t = i / 5
                bottom = Vector((x, a, z)).lerp(Vector((y, b, w)), t)
                m.pole("shale", bottom, bottom + Vector((0, 0, 0.83)), 0.023, sides=6)
    for d in (18.0, 23.71, 29.43, 33.0):
        z = p.elevation(d)
        m.pole(
            "shale",
            ((p.edge(d, -1) + p.edge(d, 1)) * 0.5, d, z - 39),
            ((p.edge(d, -1) + p.edge(d, 1)) * 0.5, d, z - 0.137),
            1.79,
            1.21,
            sides=13,
        )
    m.build()
    m = Model("High path | red needles and flowering plum")
    for s in (-1, 1):
        for start, end in ((-57, -21), (34, 73)):
            for i in range(22):
                d = start + (end - start) * i / 21
                x = p.edge(d, s)
                z = p.elevation(d)
                if i % 6 == 3:
                    stone_lamp(m, x + s * 0.791, d, z, 0.79, lit=False)
                if i % 3 == 0:
                    perch = (x + s * 2.813, d, z - 0.871)
                    boulder(m, "moss", perch, (2.11, 2.671, 0.86), rng)
                    tree(
                        m,
                        (perch[0], d, z - 0.273),
                        rng.uniform(3.87, 6.31),
                        rng,
                        species="peach" if i % 4 == 0 else "pine",
                        full=False,
                        fine=i % 4 != 0,
                    )
                for j in range(6):
                    blades(
                        m,
                        (x + s * (0.47 + j * 0.133), d + 0.226 * j, z - 0.153),
                        rng.uniform(0.28, 0.717),
                        rng,
                        stems=9,
                    )
    m.build()


def rim(m, p, rng):
    """Run the shelf into the high trail on the west. Lashed-together
    levels of shale step back below an irregular eastern lip."""
    last = None
    for j in range(107):
        v = j / 106
        d = -11.23 + 15.967 * v
        start = p.edge(d, 1) + 0.579
        end = 9.91 + 0.673 * sin(0.873 * d) + 0.316 * sin(2.41 * d) + 0.237 * cos(5.371 * d)
        row = []
        for i in range(47):
            t = i / 46
            rough = max(0.0, (t - 0.711) / 0.289)
            east = start + (end - start) * t
            depth = (
                d
                + (1.0 - v) ** 13 * (0.26 * cos(3.9 * east) - 0.116 * sin(1.81 * east))
                + v**14 * 0.259 * sin(2.3 * east)
            )
            h = Z + rough * (0.171 * sin(2.29 * east + depth) + rng.uniform(-0.037, 0.037))
            h -= 0.031 * max(0.0, 1.0 - t / 0.114)
            if t > 0.109 and t < 0.743:
                h = Z
            point = m.point((east, depth, h))
            row.append(point)
            gap = min(abs(east - 3.871), abs(east - 6.574))
            canopy = 0.881 * (1.0 - max(0, 1.0 - gap / 0.931))
            m.paint[point] = wear(east, depth, canopy + 0.51 * rough - 0.17)
        x, y, z = m.points[row[-1]]
        for i in range(8):
            side = 0.178 * sin(1.21 * i + 0.741 * y)
            deep = (0.137, 0.379, 0.81, 1.43, 1.83, 2.53, 3.813, 5.861)[i]
            row.append(m.point((x + side - 0.13 * deep, y, z - deep)))
        if last:
            m.band("meadow", last[:47], row[:47], smooth=True)
            m.band("moss", last[46:49], row[46:49], smooth=True)
            m.band("ridge", last[48:], row[48:])
        last = row
    # Flank the broken edge with clumps of shale rather than a straight slab.
    for sign in (-1, 1):
        for i in range(18):
            d = -11.34 if sign < 0 else 4.846
            x = 2.423 + i * 0.437
            if sign < 0 and 2.537 < x < 7.841:
                continue
            boulder(
                m,
                rng.choice(("shale", "rock", "moss")),
                (x, d, Z - 1.067),
                (rng.uniform(0.57, 1.13), rng.uniform(0.614, 1.03), rng.uniform(1.13, 1.571)),
                rng,
                sides=8,
            )


def bracken(m, rng):
    for i in range(713):
        x = rng.uniform(2.414, 8.729)
        y = rng.uniform(-10.671, 4.371)
        radius = ((x - MARK.x) ** 2 + (y - MARK.y) ** 2) ** 0.5
        gap = min(abs(x - 3.871), abs(x - 6.574))
        if (gap < 0.811 and y < 1.781) or (radius < 2.293) or ((x - LIN.x) ** 2 + (y - LIN.y) ** 2 < 0.531):
            continue
        h = rng.uniform(0.211, 0.527) if radius < 3.017 else rng.uniform(0.531, 1.263)
        grass(m, x, y, Z - 0.023, h, rng, 11, leaf="reed")
        if i % 11 == 7 and radius > 3.711:
            boulder(m, "moss", (x, y, Z - 0.097), (0.183, 0.221, 0.149), rng, sides=7)


def altar(p, rng):
    m = Model("Shelf | fitted platform")
    rim(m, p, rng)
    m.build()
    m = Model("Shelf | wild margins")
    bracken(m, rng)
    m.build()
    m = Model("Shelf | incised stone")
    x, y, z = MARK
    # The inset stays away from Lin's and the departing pair's shoes.
    m.lathe("wet", (x, y, z - 0.127), [(1.437, 0), (1.441, 0.129)], sides=96)
    ring_seal(m, (x, y, z + 0.003), 1.387, key="bronze", count=18, offset=0.095)
    ring_seal(m, (x, y, z + 0.007), 0.87, key="jade", count=9, offset=0.47)
    for j in range(6):
        a = tau * j / 6
        path = []
        for i in range(26):
            t = i / 25
            r = 0.11 + t * 0.48
            path.append((x + r * cos(a + t), y + r * sin(a + t), z + 0.009))
        m.cable("gold", path, 0.0073, end_radius=0.0031, sides=6)
    light("Shelf | backscatter", (3.274, -0.231, Z + 1.814), 0.76, color=(0.931, 0.857, 0.77), landmark=True)
    light("Shelf | filtered sunlight", (5.03, -2.361, Z + 1.497), 1.47, color=(0.861, 0.942, 1.0), landmark=True)
    m.build()
    m = Model("Shelf | fractured rim")
    for i in range(8):
        for j in range(3):
            d = -9.87 + i * 1.891
            x = 2.93 + 3.27 * j
            boulder(
                m,
                "ridge" if j else "shale",
                (x, d, Z - 17.5),
                (2.631, 2.887, 15.481),
                rng,
                sides=15,
                lean=0.061,
                fracture=0.091,
            )
    m.box("ridge", (6.1, -3.17, Z - 1.873), (7.913, 15.219, 2.914))
    for i in range(27):
        d = -10.01 + 0.519 * i
        x = 9.841 + rng.uniform(-0.41, 0.177)
        boulder(m, "ridge", (x, d, Z - 1.573), (1.373, 1.163, rng.uniform(1.21, 1.83)), rng)
        for j in range(7):
            blades(
                m,
                (x - 0.33 - 0.091 * j, d + rng.uniform(-0.31, 0.31), Z - 0.021),
                rng.uniform(0.24, 0.89),
                rng,
                keys=("reed", "willow", "wheat"),
            )
    for i in range(6):
        tree(
            m,
            (9.691, -9.79 + 2.387 * i, Z - 0.137),
            rng.uniform(1.74, 3.67),
            rng,
            species="pine" if i % 2 else "willow",
            full=False,
            fine=True,
        )
    m.build()


def spurs(p, rng):
    m = Model("High path | five lookouts")
    for j, mark in enumerate((HAO, *RIM)):
        out = (mark - LIN).xy.normalized().to_3d()
        n = Vector((-out.y, out.x, 0))
        x, d, z = mark + out * 0.981
        spur(m, (x, d, z), 2.061, rng)
        for i in range(13):
            a = tau * i / 13
            lower = Vector((x, d, z)) + 1.933 * Vector((cos(a), sin(a), -0.97))
            boulder(m, "shale" if i % 3 else "moss", lower, (0.721, 0.763, 1.287), rng)
            if i % 6 == j and abs(lower.x) > 5.71:
                cliff_pine(m, lower, 1 if lower.x > 0 else -1, 2.167, rng)
        for s in (-1, 1):
            for k in range(9):
                point = mark + out * (k * 0.27 - 0.117) + s * n * rng.uniform(0.683, 1.211)
                blades(m, point, rng.uniform(0.21, 0.793), rng, stems=12)
    m.build()
    m = Model("High path | valley floor")
    for s in (-1, 1):
        for i in range(12):
            d = -57 + 11.0 * i + rng.uniform(-5.0, 4.0)
            x = s * rng.uniform(22.0, 43.0)
            h = rng.uniform(20.3, 56.0)
            if i in (3, 5, 7, 9):
                ledges(m, x, d, h, rng.uniform(5.71, 8.13), 7.921, rng)
            else:
                wooded_peak(
                    m,
                    (x, d, h),
                    (rng.uniform(4.771, 9.31), 8.413, h + 23.0),
                    rng.uniform(2.271, 4.131),
                    rng,
                    6,
                    resolution=36,
                )
    for x, d, z in ((27.271, 31.411, 25.71), (-23.631, -23.131, 31.913), (-24.17, 54.71, 19.913)):
        spur(m, (x, d, z), 6.981, rng, top="shale")
        hall(m, (x, d, z), 7.313, 5.31, 3.991, roof_key="celadon", timber="elm")
    m.build()


def shelf(p, rng):
    land = watershed(rng, base=-19.31, radii=(82.0, 157.0, 261.0), heights=(67.0, 134.0, 197.0), sculpt=fold)
    timberline(land)
    route(p, rng)
    altar(p, rng)
    spurs(p, rng)
    pass_through(rng)
