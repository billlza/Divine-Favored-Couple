"""Morning at Yueying. Looking out from Kunlun. The bronze gate."""

from math import pi, tau, cos, sin
from mathutils import Vector

from company import attendant
from craft import column, lantern, stone_lamp, hall, roof, screen, moon_gate
from garden import blades, tree, valley
from geometry import Model, track, weather, light
from lettering import lettering
from movement import bind, clip, joint
from mountains import watershed, mesa, distant_grove
from stonework import boulder, ring_seal
from thresholds import knot, swag, chair, teatable

STILL = (0, 0, 0)


def coverlet(m, x, y, z):
    """Two bound panels, one turned back over the other. A seam is stitched
    into the folded edge rather than applied to a separate stack of pads."""

    def point(u, v):
        return (
            x + u * 1.193 + 0.047 * sin(7 * v) - 0.096 * v,
            y + v * 1.957 + 0.063 * sin(8 * u),
            z
            + 0.063
            + 0.107 * (1 - u * u)
            + 0.119 * cos(2.341 * v - 0.871 * u)
            + 0.033 * cos(23 * u + 4 * v)
            + 0.031 * sin(14 * v + 8 * u)
            + 0.041 * sin(17 * u - 7 * v) * cos(11 * v)
            + 0.074 * abs(u) ** 6,
        )

    prev = None
    for j in range(89):
        v = j / 44 - 1
        row = []
        for i in range(61):
            u = i / 30 - 1
            row.append(m.point(point(u, v)))
        if prev:
            for i in range(60):
                key = "warmred" if j < 10 or j > 80 or i < 4 or i > 55 else "velvet"
                if i in (2, 4, 55, 57) or j in (5, 8, 81, 84):
                    key = "bronze"
                m.smooth.append(len(m.faces))
                m.face(key, prev[i], prev[i + 1], row[i + 1], row[i])
        prev = row
    for side in (-1, 1):
        for edge in (True, False):
            line = [point(side, j / 44 - 1) if edge else point(j / 44 - 1, side) for j in range(89)]
            m.cable("warmred", line, 0.029, sides=7)
            for a, b in zip(line, line[1:]):
                m.face("velvet", m.point(a), m.point(b), m.point((*b[:2], z - 0.183)), m.point((*a[:2], z - 0.183)))
    # Turned corner with a raised roll and an exposed gold-lined underside.
    prev = None
    for j in range(28):
        a = pi * j / 27
        row = []
        for i in range(43):
            v = i / 21 - 1
            u = -0.36 + 0.411 * cos(a) + 0.061 * sin(4 * v)
            xx, d, h = point(u, v)
            row.append(m.point((xx, d, h + 0.177 * sin(a) + 0.017 * a)))
        if prev:
            m.band("bronze" if j in (17, 19) else "warmred", prev, row, smooth=True)
        prev = row
    for j in range(11):
        for k in range(4):
            path = [
                point(
                    0.191 + k * 0.17 + 0.053 * cos(a * tau / 36) * (1 + 0.29 * sin(a * tau / 6)),
                    -0.714 + j * 0.137 + 0.047 * sin(a * tau / 36) * (1 + 0.29 * sin(a * tau / 6)),
                )
                for a in range(36)
            ]
            m.cable("bronze", [(u, d, h + 0.013) for u, d, h in path], 0.0053, closed=True, sides=4)


def bedchamber(m, rng):
    h = 4.79
    m.box("cedar", (0, -27.631, h - 0.564), (16.0, 23.373, 1.083))
    m.box("warmred", (0, -38.827, h + 3.136), (15.611, 0.391, 6.937))
    for i in range(23):
        m.box("elm", ((i - 11) * 0.683, -27.619, h - 0.121), (0.679, 23.214, 0.237))
    roof(m, (0, -27.341, h + 5.651), 18.6, 25.736, 5.7, colour="celadon", frame="lacquer", accent="bronze")
    m.box("ebony", (0, -27.323, h + 5.701), (15.594, 22.921, 0.273))
    for side in (-1, 1):
        x = 7.46 * side
        m.box("lacquer", (x, -27.614, h + 0.563), (0.301, 22.811, 1.09))
        m.box("cedar", (side * 5.374, -16.21, h + 2.734), (4.796, 0.469, 5.981))
        m.box("cedar", (0, -16.183, h + 4.847), (6.387, 0.494, 1.61))
        for j in range(7):
            y = -38.314 + j * 3.664
            column(m, x, y, h, 5.823, 0.214)
            if j < 6:
                # Lattice shutters admit strips of morning sun.
                for k in range(13):
                    m.box("elm", (x, y + 0.214 + 0.265 * k, h + 3.103), (0.113, 0.043, 4.023))
                for k in range(8):
                    m.box("elm", (x, y + 1.691, h + 1.371 + k * 0.517), (0.069, 3.776, 0.047))
                m.box("lacquer", (x, y + 1.831, h + 5.314), (0.341, 3.67, 0.413))
                if j % 2:
                    lantern(m, (x - side * 0.913, y, h + 3.519), 1.289, illuminated=True)
            for u in (-1, 1):
                m.pole("bronze", (x, y, h + 4.079), (x - u * 1.441, y, h + 5.417), 0.096, 0.161, 9)
        column(m, side * 3.173, -16.627, h, 5.571, 0.237)
        lantern(m, (side * 3.57, -15.597, h + 3.296), 1.496, illuminated=True)
        lettering(m, "喜", (side * 4.571, -15.942, h + 2.619), 1.141)
    for y in (-36.69, -30.167, -22.946, -16.911):
        m.box("lacquer", (0, y, h + 5.361), (15.781, 0.371, 0.387))
        for i in (-1, 1):
            swag(m, (i * 6.761, y, h + 5.23), (0, y, h + 5.23), 0.917, 0.391)
        knot(m, (0, y, h + 5.113), 0.77)
    # Raised wedding couch with carved feet, paired bolsters and a folded quilt.
    x, y = -4.793, -24.067
    for k in range(4):
        m.box(("bronze", "elm", "lacquer", "velvet")[k], (x, y, h + 0.251 + 0.097 * k), (3.811, 5.094, 0.109))
    for side in (-1, 1):
        for sign in (-1, 1):
            u = x + 1.801 * side
            v = y + 2.427 * sign
            column(m, u, v, h, 3.841, 0.071, timber="elm")
            m.cushion("bronze", (u, v, h + 3.857), (0.143, 0.137, 0.21))
        m.box("lacquer", (x + 1.814 * side, y, h + 3.611), (0.131, 5.1, 0.326))
        m.box("lacquer", (x, y + side * 2.474, h + 3.611), (3.81, 0.136, 0.326))
        m.cushion(
            "warmred",
            (x - 0.991, y + side * 0.831, h + 0.72),
            (0.411, 0.739, 0.18),
            sides=17,
            loops=8,
            yaw=-0.104 * side,
        )
        swag(m, (x + 1.817, y + side * 2.409, h + 3.497), (x + 1.817, y, h + 3.497), 0.413, 0.227)
    coverlet(m, x + 0.021, y, h + 0.667)
    light("Yueying | reflected morning", (x + 3.14, y - 1.473, h + 2.469), 2.437, color=(0.967, 0.653, 0.337))
    for i in range(12):
        d = y - 2.361 + i * 0.443
        m.box("bronze", (x + 1.912, d, h + 0.349), (0.051, 0.081, 0.177))
        m.rim("bronze", (x + 1.937, d, h + 0.273), 0.047, 0.009, angle=pi / 2, sides=11)
    for j in range(5):
        screen(m, -5.941, -30.177 - j * 1.071, h, 1.277, 0.111, 2.436, pi * 0.5 + (-1) ** j * 0.427)
    teatable(m, 4.513, -26.173, h, pi / 2, 1.136)
    for i in (-1, 1):
        chair(m, 4.417, -26.111 + i * 1.963, h, 0 if i > 0 else pi)
    for j in range(5):
        x = 5.311 + 0.191 * cos(j * 1.56)
        y = -21.181 + 0.137 * j
        m.cable(
            "willow",
            [(5.363, -20.694, h + 0.817), (x, y, h + 1.741), (x + 0.207 * sin(j), y + 0.311, h + 2.616)],
            0.023,
            end_radius=0.006,
        )
    m.lathe(
        "ceramic",
        (5.363, -20.694, h),
        [(0.263, 0), (0.414, 0.181), (0.476, 0.791), (0.166, 1.117), (0.243, 1.134)],
        sides=21,
    )
    for j in range(23):
        a = rng.uniform(-1.3, 1.3)
        m.cushion(
            "pinkSilk",
            (5.36 + 0.39 * sin(a * 6), -20.696 + 0.437 * cos(a * 5), h + 2.427 + 0.461 * a),
            (0.074, 0.059, 0.071),
            loops=5,
            sides=8,
        )


def morning(rng):
    x, y, z = -2.967, -23.797, 4.79
    yaw = 1.139
    clip(5.75, (x, y, z + 0.797), 2.34, still=2.341)
    # His line of sight moves from Qingran's lowered head to the doorway.
    head = joint(
        "Chen | after the wedding",
        (x, y, z + 1.014),
        [
            (0, STILL, (0.137, 0.164, -0.41)),
            (1.936, STILL, (-0.047, -0.123, -0.017)),
            (3.311, STILL, (-0.036, -0.144, 0.291)),
            (4.879, STILL, (0.041, -0.086, 0.817)),
            (5.717, STILL, (0.059, -0.06, 0.768)),
        ],
    )
    reach = joint(
        "Chen | let go",
        (x + 0.176, y + 0.167, z + 0.686),
        [
            (0, STILL, STILL),
            (0.781, STILL, (-0.143, -0.49, 0.031)),
            (2.811, STILL, (-0.337, -0.931, 0.09)),
            (3.973, STILL, (-0.171, -0.734, 0.033)),
            (5.567, STILL, (0.011, -0.081, -0.09)),
        ],
    )
    attendant(
        "Chen Huai'an | morning",
        (x, y, z),
        yaw,
        rng,
        role="porter",
        coat="indigo",
        trim="grey",
        belt="ink",
        height=1.69,
        together=False,
        seated=True,
        neck=head,
        wrists={1: reach},
    )


def farewell(p, rng):
    watershed(rng, base=-21, radii=(72, 136, 261), heights=(67, 133, 201), columns=257, rows=24)
    m = Model("Yueying | morning shutters")
    bedchamber(m, rng)
    m.build()
    morning(rng)
    m = Model("Yueying | down to the pass")
    valley(m, p, -43, 51, rng, rise=1.23, floor="fern", apron=7.48)
    # A roofed chamber, two courtyards and a narrowing mountain lane.
    track(
        m, p, -16, 36, keys=("old", "grey", "old", "quartz"), span=0.914, columns=6, bed="jet", apron=0.741, rng=rng
    )
    for s in (-1, 1):
        last = None
        for j in range(7):
            y = -15.961 + j * 0.972
            x = p.edge(y, s) + s * 0.742
            z = p.elevation(y)
            m.lathe(
                "grey",
                (x, y, z),
                [(0.24, -0.626), (0.231, 0.164), (0.143, 0.209), (0.117, 0.794), (0.143, 0.86)],
                sides=8,
            )
            m.cushion("bronze", (x, y, z + 0.903), (0.171, 0.173, 0.122))
            if last is not None:
                m.pole("grey", last, (x, y, z + 0.764), 0.097, 0.097, 9)
                m.pole("grey", (last[0], last[1], last[2] - 0.41), (x, y, z + 0.354), 0.081, 0.081, 8)
            last = x, y, z + 0.764
        for y in (-5.41, 4.37, 18.281, 27.71):
            x = p.edge(y, s) + s * 2.796
            h = p.elevation(y)
            tree(
                m,
                (x, y, h - 0.361),
                rng.uniform(4.581, 7.187),
                rng,
                species="peach" if y < 16 else "pine",
                full=True,
            )
            boulder(m, "shale", (x, y, h - 0.53), (1.63, 1.917, 1.151), rng)
        for y in (-8.41, -2.71, 6.817, 16.36, 22.81, 29.781):
            stone_lamp(m, p.edge(y, s) + s * 0.913, y, p.elevation(y), 1.071, lit=y < 0)
        for j in range(196):
            y = rng.uniform(-13, 39)
            x = p.edge(y, s) + s * rng.uniform(0.937, 8.164)
            blades(m, (x, y, p.elevation(y) - 0.183), rng.uniform(0.279, 0.696), rng, stems=9)
        for j in range(3):
            y = -11.81 + j * 12.437
            hall(
                m,
                (s * (13.411 + rng.uniform(-0.541, 1.373)), y, p.elevation(y) - 0.731),
                9.913,
                9.61,
                4.31,
                timber="cedar",
                roof_key="celadon",
                lit=j == 1,
            )
        hall(m, (s * 12.73, 35.69, 1.013), 10.33, 7.84, 7.13, timber="cedar", roof_key="celadon")
    moon_gate(m, (0.384, 10.293, 3.21), 4.671, width=24.17, frame="elm", band="bronze", cap="celadon", lit=False)
    moon_gate(m, (0, 35.293, 2.437), 3.981, width=17.669, lit=True)
    for s in (-1, 1):
        tree(m, (s * 3.819, 31.927, 2.296), 6.531, rng, species="willow", full=True)
    weather(m, "petals", ((-11, 11), (-13.37, 36), (2.71, 10.411)), 1171, 0.043, rng)
    m.build()


def cascade(m, origin, width, drop, rng):
    """Manifold stream filaments. Fall distance is g t² / 2 in metres."""
    x, y, z = origin
    duration = (2 * drop / 9.81) ** 0.5
    for j in range(14):
        u = (j - 6.5) / 13
        r = width * rng.uniform(0.041, 0.079)
        velocity = rng.uniform(1.91, 2.49)
        offset = width * u
        phase = rng.uniform(0, tau)
        prior = None
        for k in range(56):
            t = k * duration / 55
            d = y - velocity * t
            h = z - 4.905 * t * t
            mist = 1 + 0.37 * t * t / duration
            centre = x + offset * (1.0 + t * 0.086) + 0.067 * sin(t * 5.81 + phase)
            row = []
            for i in range(7):
                a = tau * i / 6
                row.append(m.mapped((centre + r * mist * cos(a), d + 0.657 * r * sin(a), h), j + 0.911 * i / 6, t))
            if prior:
                m.band("cascade", prior, row, smooth=True)
            prior = row


def island_grove(m, x, y, h, w, rng):
    # A level shelf on the ridge, with separate stems rooted in the shelf.
    m.lathe(
        "ridge",
        (x, y, h - 0.091 * w),
        [
            (0.171 * w, -0.46 * w),
            (0.832 * w, -0.221 * w),
            (0.981 * w, -0.043 * w),
            (1.03 * w, 0.063 * w),
            (0.991 * w, 0.089 * w),
        ],
        sides=31,
        oval=0.811,
        irregular=0.066,
    )
    m.cushion("fern", (x, y, h - 0.263), (0.986 * w, 0.787 * w, 0.364), loops=7, sides=33)
    for j in range(13):
        a = (j - 6) * 0.357 + pi / 2
        radius = rng.uniform(0.529, 0.894) * w
        u, v = x + radius * cos(a), y + 0.79 * radius * sin(a)
        size = w * rng.uniform(0.231, 0.511)
        m.pole("elm", (u, v, h - 0.263), (u + 0.13 * size, v, h + 0.91 * size), 0.047 * size, 0.017 * size, 6)
        for k in range(3):
            b = rng.random() * tau
            m.cushion(
                ("pine", "spruce", "willow")[j % 3],
                (u + 0.137 * size * cos(b), v + 0.167 * size * sin(b), h + (0.61 + k * 0.14) * size),
                (0.274 * size, 0.263 * size, 0.236 * size),
                loops=4,
                sides=7,
            )
    # Stepped roof silhouette and clear gaps between colonnades.
    # Keep the roof against clear space on the near lip of the shelf.
    x += 0.286 * w
    y -= 0.319 * w
    scale = w * 0.109
    m.box("grey", (x, y, h + 0.131 * scale), (7.173 * scale, 5.031 * scale, 0.414 * scale))
    for s in (-1, 1):
        for j in range(5):
            d = y + (j - 2) * 1.027 * scale
            m.pole(
                "lacquer",
                (x + s * 2.813 * scale, d, h + 0.263 * scale),
                (x + s * 2.813 * scale, d, h + 3.39 * scale),
                0.158 * scale,
                0.111 * scale,
                8,
            )
    for i in range(2):
        m.box("elm", (x, y, h + scale * (3.21 + i * 1.491)), (5.821 * scale, 4.016 * scale, 0.421 * scale))
        roof(
            m,
            (x, y, h + scale * (3.279 + i * 1.391)),
            (9.41 - 1.2 * i) * scale,
            (6.81 - 1.21 * i) * scale,
            1.496 * scale,
            colour="celadon",
            frame="elm",
            accent="bronze",
            pitch=0.53,
        )
        for s in (-1, 1):
            m.box(
                "plasterwork",
                (x + s * 2.613 * scale, y, h + 2.146 * scale),
                (0.416 * scale, 4.17 * scale, 1.94 * scale),
            )
    m.pole("bronze", (x, y, h + 6.163 * scale), (x, y, h + 7.783 * scale), 0.151 * scale, 0.014, 9)


def sanctuary_mountains(m, rng, *, floating):
    # The same landscape family is sighted from two distinct time periods.
    centre = 118.0 if not floating else 104.0
    if not floating:
        mesa(m, (7.0, centre + 73.0, 143.0), (44.831, 47.719, 218.0), rng, key="ridge", resolution=87)
        for j in range(15):
            x = -91 + j * 13.0
            h = 127.0 - abs(x) * 0.911 + rng.uniform(-21, 19)
            mesa(
                m,
                (x, centre + rng.uniform(36, 82), h),
                (rng.uniform(14, 31), rng.uniform(12, 29), h + 49),
                rng,
                key="ridge",
                resolution=39,
            )
    crowns = [
        (-47, 17, 38, 11),
        (-24, -5, 56, 13),
        (-6, 3, 41, 9),
        (11, -14, 26, 14),
        (31, 9, 63, 15),
        (52, 24, 51, 11),
    ]
    for i, (x, dy, h, w) in enumerate(crowns):
        y = centre + dy
        if floating:
            y += i * 2.767
            h += rng.uniform(14, 39)
        base = rng.uniform(0.91, 1.573) * w
        mesa(
            m,
            (x, y, h),
            (1.041 * w, 0.817 * w, base * 2.49 if floating else h + 41),
            rng,
            key="ridge",
            floating=floating,
            resolution=41,
        )
        island_grove(m, x, y, h, w, rng)
        if i in (1, 3, 4):
            # The falling water leaves a continuous lip at the shelf's edge.
            m.cushion("pond", (x, y - 0.57 * w, h + 0.119), (0.214 * w, 0.326 * w, 0.114), loops=5, sides=19)
            cascade(
                m,
                (x, y - 0.819 * w, h + 0.18),
                {1: 0.184, 3: 0.271, 4: 0.348}[i] * w,
                2.11 * w if floating else h + 7,
                rng,
            )
    for i in range(47):
        x = rng.uniform(-138, 147)
        y = centre + rng.uniform(1.01, 119)
        w = rng.uniform(2.31, 13.0)
        h = rng.uniform(21.315, 92.461) if floating else rng.uniform(11.1, 41.937)
        mesa(
            m,
            (x, y, h),
            (w, w * 0.93, w * 2.75 if floating else h + 41),
            rng,
            key="ridge",
            floating=floating,
            resolution=19,
        )
        distant_grove(m, (x, y, h), max(0.87, w * 0.261), rng, 3)


def kunlun_peak(p, rng):
    from tribulation import huajin
    from white_cranes import crossing
    from voyage import field
    from stonework import eroded_ground

    watershed(
        rng,
        base=-54,
        radii=(86, 169, 281),
        heights=(71, 162, 211),
        columns=347,
        rows=29,
        window=1.16,
        surface="alpine",
        terrain="Kunlun",
    )
    m = Model("Kunlun | the sudden peak")
    sanctuary_mountains(m, rng, floating=False)
    field(m, "cloudSea", 271, 264, 137, 113, -16.17)
    m.build()
    m = Model("Kunlun | snow line")
    eroded_ground(m, p, -47, 30.921, rng, surface="cornSnow", apron=2.12)
    for s in (-1, 1):
        for j in range(16):
            d = -42.116 + 4.36 * j
            x = p.edge(d, s) + s * rng.uniform(8.4, 14.6)
            h = p.elevation(d) + max(0.0, 14.0 - 0.43 * (d + 21.0)) * rng.uniform(0.43, 1.17)
            mesa(m, (x, d, h), (5.69, 9.89, 69), rng, key="alpine", resolution=27)
        for j in range(173):
            d = rng.uniform(-43, 29)
            x = p.edge(d, s) + s * rng.uniform(0.827, 5.731)
            if abs(x - 2.416) < 1.47 and d > 23:
                continue
            h = p.elevation(d)
            r = min(abs(x - p.edge(d, s)) * 0.39, rng.uniform(0.13, 2.38))
            boulder(
                m,
                "ice" if j % 9 == 0 else "alpine",
                (x, d, h - 0.421 * r),
                (r, r * 1.27, r * rng.uniform(0.831, 1.584)),
                rng,
            )
        for j in range(13):
            d = rng.uniform(-43, -8)
            x = p.edge(d, s) + s * rng.uniform(3.98, 7.413)
            tree(m, (x, d, p.elevation(d) - 0.746), rng.uniform(3.437, 7.583), rng, species="pine", full=False)
    # Snow banks overlap the angular rock below. Wind-scoured patches of
    # ice appear where the drift thins rather than on every exposed stone.
    for s in (-1, 1):
        for j in range(49):
            d = -42 + 1.357 * j
            x = p.edge(d, s) + s * rng.uniform(0.93, 2.37)
            if d > 23 and s == 1:
                continue
            m.cushion(
                "cornSnow",
                (x, d, p.elevation(d) - 0.131),
                (0.82, 1.29, rng.uniform(0.23, 0.73)),
                loops=9,
                sides=19,
                yaw=0.213 * sin(j),
            )
    # Rock below the shelf as seen looking back into the pass.
    for j in range(15):
        y = -46 + j * 5.19
        boulder(m, "alpine", (p.centre(y), y, p.elevation(y) - 18.231), (8.94, 7.41, 15.23), rng)
    weather(m, "flakes", ((-17, 17), (-43, 27), (4.38, 18.61)), 1461, 0.031, rng)
    x, y, z = 2.836, 26.613, 14.633
    m.lathe("cornSnow", (x, y, z), [(1.217, -0.613), (1.196, -0.05), (0.761, -0.002)], sides=16, irregular=0.071)
    m.build()
    clip(8.25, (x, y, z + 1.17), 3.81, still=3.591)
    look = joint(
        "Hua Jin | tracks the birds",
        (x, y, z + 1.457),
        [
            (0, STILL, (0.064, 0, 0.116)),
            (1.81, STILL, (0.321, 0.079, 0.373)),
            (4.19, STILL, (0.146, -0.037, -0.061)),
            (6.211, STILL, (0.061, -0.07, -0.466)),
            (7.961, STILL, (0.364, 0.021, -0.237)),
        ],
    )
    huajin((x, y, z), -2.636, rng, neck=look)
    for i in range(5):
        crossing(
            (-37.171 - 6.269 * i, 56.31 + 5 * i, 22.391 + 2.46 * i),
            pi * 0.466,
            1.494 - i * 0.081,
            i,
            8.25,
            10.093,
            mounted=False,
        )


def fallen_prop(xyz):
    """A dropped prop, its first contact, a smaller rebound and the final lay."""
    from mathutils import Euler

    x, y, z = xyz
    start = Vector((x + 0.237, y - 0.149, z + 0.759))
    item = Model("Lin | dropped sidearm")
    item.box("ink", (0, -0.073, 0.047), (0.043, 0.217, 0.056))
    item.box("iron", (0, -0.073, 0.071), (0.039, 0.213, 0.019))
    item.cable("ink", [(0, -0.021, 0.047), (0, 0.003, -0.047), (0, 0.011, -0.081)], 0.023, sides=9)
    item.rim("ink", (0, -0.049, 0.004), 0.026, 0.005, angle=pi / 2, width=0.733, sides=12)
    # Compute support from the rotated silhouette rather than a centre point.
    # Positions at sub-frame samples are checked separately on the exported prop.
    pivot = joint("Lin | release", start, drop_keys(start, z, item.points, Euler))
    obj = bind(item.build(), pivot)
    obj.location = start


def drop_keys(start, ground, points, euler):
    contact = ground - start.z

    def resting_height(angles):
        basis = euler(angles).to_matrix()
        return contact - min((basis @ Vector(v)).z for v in points)

    keys = [(0, STILL, STILL), (1.0, STILL, STILL)]
    for tick in range(1, 26):
        t = tick / 24
        roll = min(1.0, tick / 14)
        angles = (0.237 * roll, roll * pi / 2, 0.319 * roll)
        h = resting_height(angles)
        if tick < 10:
            height = max(h + 0.004, -0.5 * 9.81 * t * t)
        else:
            lf = tick - 10
            bounce = (
                0.061 * (1 - (lf / 3.0 - 1) ** 2)
                if lf <= 6
                else 0.011 * (1 - ((lf - 6) / 1.5 - 1) ** 2)
                if lf <= 9
                else 0.0
            )
            height = h + 0.00034 + max(0, bounce)
        keys.append((1.0 + t, (0.124 * t, -0.314 * t, height), angles))
    return keys


def vigilance(rng, z):
    from civilian import person

    x, y = -3.713, 3.177
    for i, u in enumerate((x, x - 1.071)):
        label = "Zhao Ying" if i else "Lin"
        neck = joint(
            label + " | look upward",
            (u, y, z + 1.469),
            [
                (0, STILL, (-0.341, 0, 0.177)),
                (1.311, STILL, (-0.456, 0.071, 0.311)),
                (1.927, STILL, (-0.391, 0.017, 0.39) if i else (0.383, 0.073, 0.131)),
                (2.963, STILL, (-0.473, 0.013, 0.511) if i else (0.181, 0.081, -0.317)),
                (4.073, STILL, (-0.319, -0.014, 0.629) if i else (-0.037, -0.041, -0.714)),
                (6.236, STILL, (-0.479, 0.017, 0.587)),
                (8.361, STILL, (-0.396, -0.021, 1.133)),
            ],
        )
        arms = {}
        if not i:
            arms[-1] = joint(
                "Lin | reach across",
                (x - 0.196, y, z + 1.338),
                [
                    (0, STILL, STILL),
                    (2.711, STILL, STILL),
                    (3.283, STILL, (0.027, 1.133, 0.023)),
                    (3.623, STILL, (-0.061, 1.297, -0.1894)),
                    (3.876, STILL, (-0.061, 1.19, -0.043)),
                    (4.117, STILL, (-0.061, 1.297, -0.1894)),
                    (4.986, STILL, (0.113, 0.413, 0.137)),
                    (5.49, STILL, STILL),
                ],
            )
            arms[1] = joint(
                "Lin | hand recoils",
                (x + 0.196, y, z + 1.338),
                [
                    (0, STILL, STILL),
                    (1.0, STILL, STILL),
                    (1.337, STILL, (-0.113, -0.137, 0.071)),
                    (1.613, STILL, (0.047, -0.079, 0.074)),
                    (2.611, STILL, STILL),
                ],
            )
        person(
            label,
            (u, y, z),
            0,
            rng,
            role="mender" if i else "dyer",
            coat="indigo" if i else "teal",
            trim="vinyl",
            pose="idle" if i else "vigil",
            neck=neck,
            arms=arms,
        )
    fallen_prop((x, y, z))


def bronze_gate(m, d, z):
    for s in (-1, 1):
        x = s * 9.321
        m.box("verdigris", (x, d, z + 13.0), (12.294, 1.237, 26.19))
        for face in (-1, 1):
            v = d + face * 0.651
            for k in range(6):
                h = z + 0.53 + 4.973 * k
                m.box("bronze", (x, v, h), (12.09, 0.227, 0.349))
                for i in range(13):
                    m.cushion(
                        "gold", (x + (i - 6) * 0.823, v + face * 0.163, h), (0.119, 0.089, 0.123), loops=5, sides=11
                    )
            for i in (-1, 1):
                m.box("bronze", (x + i * 5.417, v, z + 12.991), (0.379, 0.321, 25.591))
                for j in range(26):
                    u = x + i * 5.417
                    m.cushion(
                        "gold",
                        (u, v + face * 0.167, z + 0.523 + j * 0.986),
                        (0.154, 0.103, 0.147),
                        loops=5,
                        sides=9,
                    )
            for j in range(5):
                h = z + 3.046 + j * 4.979
                for k in range(10):
                    u = x + (k - 4.5) * 0.997
                    m.rim("bronze", (u, v + face * 0.027, h), 0.361, 0.043, width=4.33, sides=19)
            ring_seal(m, (x, v + face * 0.247, z + 13.12), 5.041, key="bronze", count=18, vertical=True)
            m.rim("bronze", (x, v + face * 0.557, z + 9.31), 2.691, 0.316, sides=57)
            m.cushion("verdigris", (x, v + face * 0.361, z + 12.419), (1.574, 1.316, 1.731), loops=17, sides=29)
            for sign in (-1, 1):
                m.cable(
                    "gold",
                    [
                        (x + sign * 0.126, v + face * 1.697, z + 12.68),
                        (x + sign * 0.629, v + face * 1.837, z + 13.261),
                        (x + sign * 1.837, v + face * 1.21, z + 13.711),
                    ],
                    0.211,
                    end_radius=0.067,
                    sides=11,
                )
                m.cushion("edge", (x + sign * 0.514, v + face * 1.613, z + 12.661), (0.217, 0.137, 0.096))
                for i in range(4):
                    m.pole(
                        "bronze",
                        (x + sign * (0.691 + 0.213 * i), v + face * 1.451, z + 13.09),
                        (x + sign * (2.446 + 0.049 * i), v + face * (1.337 - i * 0.111), z + 14.671 - i * 0.731),
                        0.281,
                        0.031,
                        8,
                    )
        m.lathe(
            "obsidian",
            (s * 16.661, d, z),
            [(2.337, -3.43), (2.337, 0.791), (1.91, 1.413), (1.751, 23.513), (2.041, 25.427), (2.767, 27.224)],
            sides=17,
        )
        for j in range(4):
            for h in (2.471, 21.617):
                m.hoop("gold", (s * 16.661, d, z + h + j * 0.447), 1.834, 0.134, sides=29)
        m.box("charcoal", (s * 37.336, d, z + 8.369), (39.31, 2.071, 19.847))
    m.box("bronze", (0, d, z + 27.361), (39.137, 5.071, 3.547))
    roof(m, (0, d, z + 29.33), 46.15, 11.97, 6.59, colour="verdigris", frame="bronze", accent="gold")
    for j in range(9):
        a = tau * j / 9
        m.cushion("edge", (2.614 * cos(a), d - 2.573, z + 27.331 + 1.14 * sin(a)), (0.217, 0.113, 0.173), sides=13)


def heaven_gate(p, rng):
    from voyage import field
    from white_cranes import crossing

    z = 11.81
    watershed(rng, base=-41, radii=(93, 186, 297), heights=(61, 119, 171), columns=243, rows=22, window=1.0)
    m = Model("Nine skies | drifting mountains")
    field(m, "cloudSea", 223, 267, 133, 129, -13.741)
    sanctuary_mountains(m, rng, floating=True)
    m.build()
    m = Model("Nine skies | stair and landing")
    track(
        m,
        p,
        -54,
        -7,
        keys=("old", "shingle", "quartz", "grey", "jet"),
        span=0.641,
        columns=9,
        apron=3.13,
        base=2.56,
        bed="coal",
        rng=rng,
    )
    m.box("midnight", (0, 14.167, z - 4.573), (64.379, 42.264, 8.881))
    for j in range(24):
        y = -6.12 + j * 1.767
        for i in range(-17, 18):
            k = "wet" if abs(i) > 7 else "grey" if abs(i) not in (3, 4) else "old"
            m.panel(k, (1.77 * i, y, z - 0.111), (1.764, 1.763, 0.221), spacing=0.583)
    for s in (-1, 1):
        last = None
        for j in range(20):
            y = -50.461 + 2.26 * j
            h = p.elevation(y)
            x = p.edge(y, s) + s * 2.367
            m.lathe(
                "grey",
                (x, y, h),
                [(0.491, -0.661), (0.366, 0.291), (0.236, 0.394), (0.214, 1.263), (0.279, 1.384)],
                sides=8,
            )
            m.cushion("bronze", (x, y, h + 1.471), (0.243, 0.249, 0.241))
            if last is not None:
                m.pole("grey", last, (x, y, h + 1.151), 0.144, 0.144, sides=9)
                m.pole("grey", (last[0], last[1], last[2] - 0.581), (x, y, h + 0.57), 0.111, 0.111, sides=9)
            last = x, y, h + 1.151
            if j % 4 == 1:
                stone_lamp(m, x + s * 2.17, y, h, 2.39, lit=True)
                m.pole("coal", (x + s * 2.17, y, -27.1), (x + s * 2.17, y, h), 1.371, 0.873, 9)
        for j in range(9):
            y = rng.uniform(-41, 1.3)
            x = s * rng.uniform(18.4, 69.37)
            h = rng.uniform(7.71, 27.79)
            mesa(m, (x, y, h), (7.13, 9.347, 42.13), rng, resolution=23)
            distant_grove(m, (x, y, h), 5.431, rng, 4)
        for j in range(6):
            x = s * (8.31 + 3.171 * j)
            stone_lamp(m, x, 30.141, z, 1.713, lit=False)
    bronze_gate(m, 4.413, z)
    ring_seal(m, (0, 19.156, z - 0.011), 9.168, key="bronze", count=27)
    weather(m, "stars", ((-20, 20), (-44, 51), (9.197, 30.71)), 2146, 0.021, rng)
    m.build()
    clip(12.0, (-4.031, 3.051, z + 0.817), 2.417, still=3.621)
    # A raised step at the heel of the bronze leaf. Its top is also the
    # contact plane of the falling prop. It ends outside the walking lane.
    sill = Model("Nine skies | gate steps")
    for s in (-1, 1):
        sill.box("coal", (s * 9.031, 2.966, z + 0.043), (12.187, 2.129, 0.087))
        sill.box("grey", (s * 9.123, 3.036, z + 0.141), (12.131, 1.653, 0.109))
        sill.box("verdigris", (s * 9.174, 3.577, z + 1.119), (11.876, 0.521, 1.911))
        for j in range(12):
            sill.box("bronze", (s * (3.339 + 0.981 * j), 3.291, z + 1.113), (0.099, 0.094, 1.741))
    sill.build()
    vigilance(rng, z + 0.1955)
    light("Nine skies | stair", (-3.746, 0.937, z + 2.471), 4.136, color=(0.919, 0.674, 0.364), landmark=True)
    # Front files drift past the opening just as a walking visitor reaches
    # the far side. A second group stays over the mountain, in deep space.
    for i in range(7):
        crossing(
            (-37.68 - 11.83 * i, 38.74 + 6.631 * (i % 3) + 2.71 * i, 19.911 + 2.461 * (i % 4)),
            pi * 0.553,
            1.581 - i * 0.041,
            i,
            12.0,
            10.631,
            mounted=True,
        )
    for j in range(3):
        crossing((44 + 12 * j, -17 - 6 * j, 27.781 - 2.51 * j), -pi * 0.469, 1.27, 7 + j, 12.0, 9.14, mounted=True)
