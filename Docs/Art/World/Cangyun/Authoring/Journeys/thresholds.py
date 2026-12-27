"""The wedding square, the Yantun audience hall and the bridge between peaks."""

from random import Random
from math import sin, cos, pi, tau, hypot

from company import attendant, gaze_at
from craft import column, hall, lantern, roof, screen, standard
from garden import tree
from geometry import Model, light, track, weather
from lettering import lettering
from thermal import brazier, eruption
from mountains import watershed
from stonework import boulder, ring_seal


def swag(m, a, b, sag, depth=0.642):
    """Pleated hanging silk with fastened ends. Actual thickness comes from overlapping folds."""
    span = hypot(b[0] - a[0], b[1] - a[1])
    normal = (-(b[1] - a[1]) / span, (b[0] - a[0]) / span)

    def point(t, u):
        x, y, h = [first + t * (last - first) for first, last in zip(a, b)]
        attachment = 4 * t * (1 - t)
        length = attachment * (sag + depth * u)
        pleat = sin(44.0 * u + 0.77 * sin(17 * t)) * 0.071 + cos(13.0 * u + 7 * t) * 0.114
        wave = pleat * attachment
        return ((x + normal[0] * wave, y + normal[1] * wave, h - length - 0.042 * u), attachment, u)

    last = None
    for i in range(45):
        t = i / 44
        row = [m.mapped(*point(t, j / 19)) for j in range(20)]
        if last:
            for j in range(1, len(row)):
                m.smooth.append(len(m.faces))
                m.face("sash" if j > 1 else "satin", last[j - 1], row[j - 1], row[j], last[j])
        last = row


def knot(m, xyz, size=1.0):
    x, y, z = xyz
    for j in range(14):
        angle = j * 2.399
        s = size * (1.0 - 0.027 * j)
        centre = (x + 0.161 * cos(angle) * s, y - 0.021 * j * s, z + 0.161 * sin(angle) * s)
        m.cushion("cerise" if j % 2 else "vermillion", centre, (0.168 * s, 0.131 * s, 0.166 * s), loops=5, sides=8)
    m.cushion("gold", (x, y - 0.297 * size, z), (0.068 * size, 0.063 * size, 0.068 * size))
    for sign in (-1, 1):
        prev = None
        for i in range(21):
            t = i / 20
            u = x + sign * size * (0.086 + 0.137 * t + 0.047 * sin(11 * t))
            v = y - 0.043 - 0.048 * cos(11 * t)
            h = z - size * (1.413 + 0.217 * sign) * t
            row = [m.mapped((u + size * offset, v, h + 0.59 * offset * t), t, v) for offset in (-0.069, 0.069)]
            if prev:
                m.band("satin", prev, row, smooth=True)
            prev = row


def bell(m, x, y, z, r=0.964):
    m.lathe(
        "bronze",
        (x, y, z),
        [
            (r * w, r * h)
            for w, h in (
                (0.966, 0.007),
                (1.0, 0.078),
                (0.995, 0.117),
                (0.893, 0.173),
                (0.792, 0.571),
                (0.791, 1.441),
                (0.726, 1.573),
                (0.53, 1.71),
                (0.24, 1.811),
                (0.166, 1.831),
            )
        ],
        sides=32,
    )
    for h, w in ((0.141, 0.979), (0.381, 0.867), (0.711, 0.807), (1.147, 0.803), (1.42, 0.798)):
        m.hoop("gold", (x, y, z + h * r), w * r, 0.032 * r, sides=29)
    for i in range(20):
        a = tau * i / 20
        for h in (0.784, 0.921, 1.066):
            m.cushion(
                "gold",
                (x + 0.799 * r * cos(a), y + 0.799 * r * sin(a), z + h * r),
                (0.062 * r, 0.062 * r, 0.064 * r),
                loops=4,
                sides=6,
            )
    m.rim("gold", (x, y, z + r * 1.91), 0.227 * r, 0.051 * r)
    m.pole("iron", (x, y, z + 1.82 * r), (x, y, z + 3.169 * r), r * 0.034, sides=6)
    m.cushion("iron", (x, y, z - 0.077), (0.137 * r, 0.136 * r, 0.227 * r))


def carpet(m, p, rng):
    """Cover the sloping flights on both treads and risers, without cutting through a step."""
    strips = [(0.0, 1.967, "velvet"), (-2.05, 0.091, "warmred"), (2.05, 0.091, "warmred")]
    for start, end, flight in (
        (-35.4, -17.0, False),
        (-17.0, -10.32, True),
        (-10.32, 15.88, False),
        (15.88, 20.18, True),
        (20.18, 32.0, False),
    ):
        last = None
        for a, b in p.bands(start, end, 0.417):
            rise = p.elevation((a + b) * 0.5)
            floor = rise + 0.014
            for x, w, key in strips:
                if flight:
                    # A continuous folded strip. The excess hangs over the nosing.
                    lower = min(rise - 0.126, (last if last is not None else rise) - 0.026)
                    m.box(key, (x, (a + b) * 0.5, (floor + lower) * 0.5), (w * 2, b - a + 0.018, floor - lower))
                else:
                    corners = [
                        (x + w * u, d, p.elevation(d) + 0.014) for u, d in ((-1, a), (1, a), (1, b), (-1, b))
                    ]
                    m.slab(key, corners, rise - 0.47, bevel=0.0014)
            for side in (-1, 1):
                for border in (1.645, 1.887, 2.014):
                    x = border * side
                    near = rise if flight else p.elevation(a)
                    far = rise if flight else p.elevation(b)
                    m.pole("gold", (x, a, near + 0.018), (x, b, far + 0.018), 0.008, sides=4)
                    if flight and last is not None and abs(last - rise) > 0.005:
                        m.pole("gold", (x, a, last + 0.019), (x, a, rise + 0.019), 0.008, sides=4)

                def pearl(j):
                    x = side * (1.769 + 0.087 * sin(pi * j / 2))
                    y = a + (b - a) * j / 4
                    return (x, y, (rise if flight else p.elevation(y)) + 0.019)

                m.cable("gold", [pearl(j) for j in range(5)], 0.011, sides=4)
            if not flight and rng.random() < 0.076:
                m.hoop("warmred", (0.0, (a + b) * 0.5, rise + 0.033), 0.281, 0.011, sides=22)
            last = rise


def wedding(p, rng):
    watershed(rng, radii=(76.0, 172.0, 266.0), heights=(58.0, 119.0, 141.0))
    ground = Model("Moonshadow | rosewood passage and reception terrace")
    ground.box("brick", (0.0, 1.311, -0.047), (76.0, 117.0, 3.386))
    ground.box("limestone", (0.0, -28.0, 2.384), (30.0, 21.916, 2.222))
    # The platforms stop at the exact nosing and follow the same slope as
    # the runner. Even a 2 mm protrusion appears white at a glancing angle.
    for lo, hi, half in ((-39.71, -17.0, 14.79), (20.18, 38.31, 18.0)):
        for a, b in p.bands(lo, hi, 4.0):
            corners = [(u * half, v, p.elevation(v) - 0.008) for u, v in ((-1, a), (1, a), (1, b), (-1, b))]
            ground.slab("limestone", corners, min(c[2] for c in corners) - 0.184, bevel=0.005)
    ground.box("shingle", (0.0, 3.02, 1.731), (54.13, 26.37, 0.176))
    ground.box("brick", (0.0, 28.626, 1.949), (36.112, 17.444, 1.391))
    for start, end in ((-17.0, -10.32), (15.88, 20.18)):
        for a, b in p.bands(start, end, 0.417):
            h = p.elevation((a + b) * 0.5)
            ground.box("limestone", (0.0, (a + b) * 0.5, h - 0.266), (27.39, b - a + 0.009, 0.529))
    carpet(ground, p, rng)
    for side in (-1, 1):
        for i in range(37):
            x = side * rng.uniform(2.31, 3.69)
            y = rng.uniform(-14.2, 18.771)
            ground.cushion(
                "bud",
                (x, y, p.elevation(y) + 0.015),
                (0.043, 0.071, 0.009),
                loops=4,
                sides=6,
                yaw=rng.random() * tau,
            )
    weather(ground, "petals", ((-13, 13), (-32, 30), (2.47, 11.444)), 2461, 0.081, rng)
    ground.build()

    hallset = Model("Bridal hall | ribbons, folding screens and the bronze chime")
    for side in (-1, 1):
        for j in range(4):
            y = -34.0 + 5.06 * j
            x = 5.276 * side
            column(hallset, x, y, 3.488, 6.09, 0.266)
            lantern(hallset, (x - 0.731 * side, y, 8.214), 1.39, illuminated=True)
            knot(hallset, (x, y + 0.314, 7.673), 1.42)
            if j:
                swag(hallset, (x, y - 5.06, 8.643), (x, y, 8.643), 0.84, 0.936)
        for j in range(5):
            screen(hallset, side * 6.926, -32.926 + 3.611 * j, 3.468, 3.527, 0.127, 4.031, pi * 0.5, "lacquer")
        for y in (-31.2, -22.664):
            ring_seal(hallset, (9.51 * side, y, 5.856), 1.43, key="gold", count=13, vertical=True, angle=pi * 0.5)
        hallset.box("lacquer", (side * 8.396, -27.0, 6.407), (0.33, 20.0, 5.891))
        bell(hallset, side * 6.131, -16.112, 5.779)
        for off in (-1, 1):
            x = side * 6.131 + off * 1.516
            column(hallset, x, -16.112, 3.242, 5.627, 0.156)
        hallset.box("ebony", (side * 6.131, -16.112, 8.714), (4.837, 0.266, 0.317))
        hallset.pole("cedar", (side * 5.116, -15.218, 6.234), (side * 5.116, -13.061, 6.234), 0.181, sides=12)
    hallset.box("ebony", (0.0, -35.669, 6.473), (18.328, 0.237, 6.186))
    roof(hallset, (0.0, -27.0, 9.623), 20.59, 20.816, 3.87, colour="celadon")
    for y in (-33.8, -28.64, -23.81, -18.81):
        hallset.box("lacquer", (0, y, 9.223), (18.37, 0.38, 0.527))
        swag(hallset, (-5.27, y, 9.013), (0.0, y, 9.041), 0.726, 0.741)
        swag(hallset, (0.0, y, 9.041), (5.27, y, 9.013), 0.726, 0.741)
        knot(hallset, (0.0, y - 0.143, 8.791), 1.42)
    hallset.build()
    aisle = Model("Assembly | wedding canopy and rosewood dais")
    for side in (-1, 1):
        for j in range(8):
            x = 3.627 * side
            y = -11.48 + j * 4.33
            z = p.elevation(y)
            column(aisle, x, y, z - 0.18, 4.779, 0.151)
            lantern(aisle, (x - 0.303 * side, y - 0.423, z + 3.68), 1.41, illuminated=True)
            knot(aisle, (x, y - 0.198, z + 2.79), 0.984)
            if j:
                swag(aisle, (x, y - 4.33, p.elevation(y - 4.33) + 4.327), (x, y, z + 4.327), 0.787, 0.44)
        for k in range(3):
            hall(
                aisle,
                (22.164 * side, -10.91 + k * 12.476, 1.839),
                11.326,
                8.63,
                5.289,
                lit=True,
                roof_key="celadon",
            )
        for j in range(7):
            tree(
                aisle,
                (side * rng.uniform(10.677, 15.236), -14.827 + 6.307 * j, 1.598),
                rng.uniform(6.82, 11.73),
                rng,
                species="plum",
                full=j % 3 == 0,
            )
        for j in range(4):
            standard(aisle, side * 9.451, -7.481 + 6.071 * j, 1.79, -side, cloth="satin", height=6.72)
    hall(aisle, (0.0, 40.14, 2.711), 26.0, 13.98, 8.773, lit=True, roof_key="celadon")
    for side in (-1, 1):
        x = 5.787 * side
        column(aisle, x, 29.938, 2.695, 7.816, 0.314)
        lamp = (x - 0.714 * side, 29.45, 8.628)
        lantern(aisle, lamp, 1.844, illuminated=True)
        swag(aisle, (x, 29.82, 9.61), (0, 29.82, 10.117), 1.284, 1.171)
        knot(aisle, (x, 29.511, 9.26), 1.72)
    roof(aisle, (0.0, 29.938, 10.697), 15.448, 5.136, 2.58, colour="celadon")
    aisle.box("lacquer", (0.0, 31.71, 6.345), (8.186, 0.47, 7.268))
    for i in range(13):
        aisle.box("velvet", ((i - 6) * 0.637, 31.421, 6.284), (0.414, 0.092, 7.146))
    aisle.rim("gold", (0.0, 31.29, 6.535), 2.824, 0.11, sides=64)
    for s in (-1, 1):
        lettering(aisle, "喜", (s * 1.014, 31.074, 6.523), 2.036)
    knot(aisle, (0.0, 29.438, 9.872), 2.163)
    for row in range(3):
        for side in (-1, 1):
            x = side * (6.02 + row * 1.416)
            for j in range(5):
                y = -9.186 + j * 5.139 + (0.741 if row % 2 else 0.0)
                attendant(
                    "Witnesses | %d %d %d" % (side, row, j),
                    (x, y, 1.821),
                    gaze_at(x, y, (0.0, y + 1.53)),
                    rng,
                    coat=rng.choice(("linen", "brocade", "teal", "indigo", "mulberry", "sienna")),
                    trim=rng.choice(("pearl", "bronze", "linen")),
                    ranked=row == 0,
                    weapon=row > 0,
                    together=True,
                )
    aisle.build()
    attendant(
        "Senior disciple | supporting the bride",
        (-0.676, 0.09, 0.003),
        pi,
        rng,
        role="dyer",
        ranked=True,
        together=False,
        coat="indigo",
        trim="teal",
        belt="gold",
        height=1.739,
        anchor="escort",
    )


def chair(m, x, y, z, yaw, *, high=False):
    side = (cos(yaw), sin(yaw))

    def at(a, b, h):
        return (x + side[0] * a - side[1] * b, y + side[1] * a + side[0] * b, z + h)

    h = 1.684 if high else 1.316
    m.box("ebony", at(0, 0, 0.417), (0.92, 0.891, 0.127), yaw)
    m.box("mulberry", at(0, -0.068, 0.513), (0.791, 0.67, 0.093), yaw)
    m.box("cedar", at(0, 0.397, (h + 0.523) * 0.5), (0.86, 0.091, h - 0.523), yaw)
    for u in (-1, 1):
        for v in (-1, 1):
            m.pole(
                "ebony", at(u * 0.443, v * 0.361, -0.005), at(u * 0.377, v * 0.321, 0.792), 0.073, 0.051, sides=8
            )
            m.pole("bronze", at(u * 0.428, v * 0.35, 0.114), at(u * 0.426, v * 0.351, 0.146), 0.075, sides=8)
        m.pole("ebony", at(u * 0.406, 0.364, 0.43), at(u * 0.41, 0.384, h + 0.171), 0.058, sides=8)
        m.pole("bronze", at(u * 0.41, -0.38, 0.772), at(u * 0.416, 0.391, 0.772), 0.062, sides=8)
    m.pole("gold", at(-0.48, 0.397, h), at(0.48, 0.397, h), 0.041, sides=7)
    m.rim("bronze", at(0, 0.326, h - 0.217), 0.194, 0.027, angle=yaw, sides=22)


def teatable(m, x, y, z, yaw=0.0, size=1.0):
    def at(a, b, h):
        return (x + size * (cos(yaw) * a - sin(yaw) * b), y + size * (sin(yaw) * a + cos(yaw) * b), z + h)

    m.box("elm", at(0, 0, 0.681), (size * 1.723, size * 0.923, 0.136), yaw)
    m.box("bronze", at(0, 0, 0.756), (size * 1.731, size * 0.929, 0.024), yaw)
    m.box("lacquer", at(0, 0, 0.781), (size * 1.71, size * 0.913, 0.034), yaw)
    for i in (-1, 1):
        for j in (-1, 1):
            m.pole("ebony", at(i * 0.758, j * 0.358, 0.008), at(i * 0.733, j * 0.349, 0.697), 0.069, 0.057, sides=9)
        m.pole("ebony", at(-0.696, i * 0.343, 0.191), at(0.696, i * 0.343, 0.191), 0.031, sides=7)
    for a in (-0.382, 0.396):
        x1, y1, _ = at(a, 0.116, 0.809)
        m.lathe(
            "pearl",
            (x1, y1, z + 0.811),
            [(0.052, 0), (0.081, 0.015), (0.094, 0.119), (0.089, 0.123), (0.075, 0.105), (0.063, 0.018)],
        )
        m.lathe("sienna", (x1, y1, z + 0.885), [(0.077, 0), (0.078, 0.009)])
        m.hoop("gold", (x1, y1, z + 0.907), 0.092, 0.007, sides=16)
    m.cushion("celadon", at(-0.086, -0.097, 0.915), (0.141, 0.12, 0.123), loops=9, sides=16)
    m.pole("celadon", at(-0.077, -0.097, 0.898), at(0.116, -0.106, 1.048), 0.062, 0.021, sides=9)
    m.lathe("celadon", at(-0.086, -0.097, 1.04), [(0.074, 0), (0.074, 0.027), (0.025, 0.037), (0.021, 0.064)])
    m.rim("bronze", at(-0.079, -0.098, 1.013), 0.13, 0.013, angle=yaw, width=1.29, sides=16)


def canglan(p, rng):
    watershed(rng, base=-5.0, radii=(52.0, 114.0, 216.0), heights=(69.0, 111.0, 162.0), terrain="valley")
    entrance = Model("Canglan | the flame totems")
    entrance.box("shale", (0.0, 0.0, -0.136), (141.0, 143.0, 1.437))
    track(entrance, p, -31.0, -13.0, columns=6, apron=1.63, span=0.716, bed="shale", rng=rng)
    for side in (-1, 1):
        for i in range(3):
            y = -24.0 + 3.87 * i
            column(entrance, side * 3.78, y, p.elevation(y), 5.71, 0.318, "ebony", "gold", "jet")
            standard(entrance, side * 4.64, y, p.elevation(y), -side, cloth="saffron", height=4.78)
        for j in range(4):
            tree(
                entrance,
                (side * rng.uniform(8.93, 13.21), -25.0 + 3.021 * j, 0.411),
                rng.uniform(6.63, 9.34),
                rng,
                species="maple",
                full=j % 2 == 0,
            )
        ring_seal(entrance, (side * 7.483, -15.281, 6.551), 2.242, key="bronze", count=10, vertical=True)
    entrance.build()

    court = Model("Yantun | high seat, guest benches and flame screen")
    z = 2.16
    court.box("jet", (0.0, 3.561, 0.769), (23.612, 35.821, 2.548))
    court.box("shingle", (0.0, 3.561, 2.078), (23.73, 35.941, 0.129))
    track(court, p, -13.63, 13.2, columns=6, apron=0.617, span=0.741, bed="jet", rng=rng)
    court.box("emberwood", (0.0, 20.0, 6.386), (21.978, 0.478, 9.826))
    court.box("cedar", (0.0, 3.161, 11.24), (24.722, 36.778, 0.248))
    for side in (-1, 1):
        court.box("putty", (side * 6.8, -13.341, 6.322), (8.214, 0.431, 8.392))
        for j in range(6):
            y = -12.119 + 5.799 * j
            column(court, side * 8.19, y, z - 0.041, 8.68, 0.483, "emberwood", "gold", "jet")
            column(court, side * 5.719, y, z - 0.041, 8.68, 0.372, "lacquer", "bronze", "jet")
            if j < 5:
                screen(court, side * 10.094, y + 2.786, z, 5.614, 0.141, 8.672, pi * 0.5)
                court.box("amberglass", (side * 10.242, y + 2.785, z + 4.386), (0.123, 5.627, 8.769))
            lantern(court, (side * 5.199, y - 0.733, 8.461), 1.376, "lamp", illuminated=True, frame="bronze")
            court.box("ebony", (0.0, y, 10.61), (22.479, 0.489, 0.624))
        for j in range(4):
            x = 4.56 * side
            y = -8.82 + 6.19 * j
            court.lathe(
                "bronze",
                (x, y, z),
                [
                    (0.497, 0),
                    (0.48, 0.077),
                    (0.261, 0.161),
                    (0.213, 0.761),
                    (0.429, 0.879),
                    (0.546, 1.11),
                    (0.449, 1.128),
                    (0.351, 0.978),
                ],
                sides=15,
            )
            brazier(court, x, y, z + 1.033, rng)
            light("Fire bowl", (x, y, z + 1.798), 5.46)
    roof(court, (0.0, 3.171, 11.29), 25.13, 38.326, 5.267, colour="ochre", accent="bronze")
    for i in range(3):
        court.box(
            "jet", (0.0, 16.782 + i * 0.219, z + 0.087 + i * 0.169), (11.851 - i * 0.547, 7.267 - i * 0.527, 0.173)
        )
    for j in range(9):
        x = (j - 4) * 1.615
        court.box("lacquer", (x, 19.287, 6.179), (0.709, 0.297, 6.839))
        for side in (-1, 1):
            court.box("gold", (x + side * 0.357, 19.12, 6.23), (0.043, 0.052, 6.782))
    for i in range(5):
        y = 18.927 - 0.028 * i
        r = 4.663 - 0.131 * i
        court.rim("gold" if i % 2 else "bronze", (0.0, y, 6.493), r, 0.039, vertical=True, sides=64)
    for sign in (-1, 1):
        for layer in range(4):
            start = 1.046 + 0.19 * layer
            court.cable(
                "gilt",
                [
                    (sign * (start + u), 18.797, 4.021 + v)
                    for u, v in (
                        (0.0, 0.0),
                        (0.661, 0.632),
                        (0.402, 1.21),
                        (-0.261, 1.881),
                        (0.483, 2.628),
                        (0.17, 3.817),
                        (-0.56, 4.724),
                    )
                ],
                0.091,
                end_radius=0.014,
                sides=7,
            )
    ring_seal(court, (0.0, -0.842, 2.186), 2.513, key="bronze", count=20)
    chair(court, 0.0, 16.86, z + 0.521, 0.0, high=True)
    teatable(court, 0.0, 15.328, z + 0.521, size=1.621)
    attendant(
        "Yantun | host",
        (0.0, 16.687, z + 0.521),
        0.0,
        rng,
        role="porter",
        coat="sienna",
        trim="gold",
        belt="ebony",
        ranked=True,
        together=True,
        seated=True,
    )
    chair(court, 5.063, 5.671, z, -pi * 0.5)
    teatable(court, 3.671, 5.671, z, -pi * 0.5)
    attendant(
        "Leibao | blue-haired guest",
        (4.932, 5.671, z),
        -pi * 0.5,
        rng,
        role="porter",
        coat="indigo",
        trim="brocade",
        belt="gold",
        ranked=True,
        together=True,
        tint="lapis",
        seated=True,
    )
    for x, y in ((-6.741, -8.649), (6.77, -8.649), (-6.87, 13.16), (6.92, 13.1)):
        attendant(
            "Yantun | hall keeper",
            (x, y, z),
            gaze_at(x, y, (0.0, 3.821)),
            rng,
            role="porter",
            coat="mulberry",
            trim="bronze",
            weapon=True,
        )
    attendant(
        "Yantun | anxious hostess",
        (0.0, 0.0, 0.0),
        pi,
        rng,
        role="mender",
        coat="mulberry",
        trim="linen",
        belt="gold",
        height=1.671,
        ranked=True,
        together=True,
        anchor="speaker",
    )
    court.build()


def chain(m, a, b, x, p, h):
    """Matched long axes along the span, alternating the plane of each link."""
    n = int((b - a) / 0.239)
    for j in range(n + 1):
        y = a + (b - a) * j / n
        z = p.elevation(y) + h
        if j % 2:
            m.rim("iron", (x, y, z), 0.174, 0.027, vertical=True, angle=pi * 0.5, sides=12, width=0.55)
        else:
            m.rim("iron", (x, y, z), 0.096, 0.018, vertical=False, sides=12, width=1.831)


def fire_bridge(p, rng):
    from sanctuary import island

    watershed(
        rng,
        base=-14.81,
        radii=(76.0, 141.0, 241.0),
        heights=(72.0, 149.0, 226.0),
        terrain="spires",
        surface="basalt",
    )
    vents = Random("Cangyun.fire_bridge.thermal")
    gorge = Model("Lava channel | twin islands and erupting vents")
    gorge.box("magma", (0.0, 0.0, -8.717), (420.0, 427.0, 0.681))
    island(gorge, (0.0, -46.336, 4.636), 17.451, 27.0, rng, stone="basalt", rim="coal")
    island(gorge, (1.0, 47.234, 4.541), 18.79, 26.617, rng, stone="basalt", rim="coal")
    for j in range(28):
        x = rng.choice((-1, 1)) * rng.uniform(12.37, 59.12)
        y = rng.uniform(-37.0, 41.0)
        h = rng.uniform(2.741, 25.467)
        width = min(abs(x) - 5.819, rng.uniform(3.671, 9.73))
        boulder(gorge, "basalt", (x, y, -8.616), (width, 0.845 * width, h), rng, sides=12, lean=0.34)
        if j % 3 == 1:
            boulder(
                gorge,
                "basalt",
                (x + 0.31 * width, y + 0.97 * width, -5.341 + h),
                (0.431 * width, 0.352 * width, 3.412),
                rng,
            )
    for side in (-1, 1):
        for j in range(8):
            x = side * rng.uniform(5.611, 12.881)
            y = -26.6 + 7.417 * j + rng.uniform(-2.571, 2.28)
            eruption(
                gorge,
                (x, y, -8.541),
                rng.uniform(14.81, 32.433),
                rng.uniform(0.792, 1.773),
                j + side * 1.274,
                vents,
            )
            light("Reflected heat", (x * 0.414, y, p.elevation(y) - 0.258), 8.963)
            for k in range(34):
                a = rng.uniform(0, tau)
                r = rng.uniform(1.617, 5.497)
                size = rng.uniform(0.139, 0.94)
                boulder(
                    gorge,
                    "basalt",
                    (x + cos(a) * r, y + sin(a) * r, -8.319),
                    (size, 0.86 * size, size * 0.742),
                    rng,
                    sides=7,
                )
    weather(gorge, "embers", ((-12.0, 12.0), (-33.0, 34.0), (-8.2, 9.4)), 4387, 0.059, rng)
    gorge.build()
    bridge = Model("Fire poison crossing | linked iron and scorched boards")
    hall(bridge, (0.0, -43.178, 4.694), 11.816, 14.61, 5.811, aged=True, gate=True, timber="ebony")
    track(bridge, p, -49.0, -30.0, keys=("shale", "coal", "shale"), columns=3, apron=0.667, rng=rng, bed="jet")
    track(
        bridge,
        p,
        -30.0,
        30.0,
        keys=("ebony", "elm", "ebony"),
        span=0.398,
        columns=1,
        apron=0.119,
        base=0.21,
        bevel=0.017,
        split=0.032,
        rng=rng,
    )
    track(
        bridge,
        p,
        30.0,
        49.0,
        keys=("shale", "coal", "shale"),
        span=0.738,
        columns=4,
        apron=0.62,
        base=2.861,
        rng=rng,
        bed="jet",
    )
    for a, b in p.bands(-30.0, 30.0, 1.019):
        for side in (-1, 1):
            x = side * 1.191
            bridge.pole("iron", (x, a, p.elevation(a) - 0.246), (x, b, p.elevation(b) - 0.246), 0.103, sides=8)
    for side in (-1, 1):
        chain(bridge, -30.0, 30.0, side * 1.251, p, 1.116)
        chain(bridge, -30.0, 30.0, side * 1.227, p, 0.514)
        for i in range(37):
            y = -30.0 + i * (60 / 36)
            x = side * 1.223
            z = p.elevation(y)
            bridge.pole("iron", (x, y, z - 0.285), (x, y, z + 1.214), 0.053, sides=7)
            bridge.box("bronze", (x, y, z + 0.089), (0.166, 0.129, 0.247))
            bridge.pole("iron", (x, y, z + 1.108), (x, y, z + 1.344), 0.081, 0.013, sides=6)
            for n in (-1, 1):
                bridge.pole("bronze", (x + n * 0.127, y, z - 0.03), (x + n * 0.127, y, z + 0.014), 0.039, sides=7)
        for y in (-31.214, 31.456):
            h = p.elevation(y)
            column(bridge, side * 1.914, y, h, 4.027, 0.27, "ebony", "bronze", "shale")
            bridge.pole(
                "iron",
                (side * 1.884, y, h + 1.47),
                (side * 1.231, 30.0 * (1 if y > 0 else -1), h + 1.112),
                0.084,
                sides=8,
            )
            lantern(bridge, (side * 1.924, y - 0.431, h + 2.796), 1.197, "redlamp", illuminated=True)
    hall(bridge, (1.373, 55.442, 6.869), 19.481, 11.578, 7.721, lit=True, timber="ebony", roof_key="ochre")
    for a in (-1, 1):
        for j in range(7):
            y = 35.0 + j * 2.36
            clearance = max(a * p.edge(y + delta, a) for delta in (-3.3, 0.0, 3.3))
            x = a * (clearance + rng.uniform(3.31, 6.21))
            boulder(bridge, "basalt", (x, y, 4.52), (2.196, 3.089, rng.uniform(3.013, 6.933)), rng)
    bridge.build()
