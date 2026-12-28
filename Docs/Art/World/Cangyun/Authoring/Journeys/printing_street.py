"""One continuous ascent, landing and rooftop walk past the print shop."""

from math import cos, pi, sin
from random import Random

from avenue import office
from earth import block
from garden import blades, tree
from geometry import Model, light, track
from intercept_actors import Z
from lettering import lettering
from mathutils import Vector
from underpass import underpass

WHITE = (0.471, 0.721, 0.97)
AMBER = (1.0, 0.543, 0.273)


def pin_lamp(m, where, size, power, *, cool=False):
    x, d, h = where
    m.lathe(
        "bronze",
        where,
        [
            (0.09 * size, 0.173 * size),
            (0.17 * size, 0.113 * size),
            (0.291 * size, 0.017 * size),
            (0.297 * size, 0.0),
        ],
        sides=22,
    )
    m.cushion("office" if cool else "lamp", (x, d, h - 0.013), (0.171 * size, 0.17 * size, 0.036 * size), sides=24)
    m.pole("iron", (x, d, h + 0.15 * size), (x, d, h + 0.23 * size), 0.036 * size, sides=9)
    light("Lamp | enamel shade", (x, d, h - 0.196 * size), power, color=WHITE if cool else AMBER)


def standard(m, p, y, side, h):
    x = p.edge(y, side) + side * 0.473
    z = p.elevation(y)
    tip = x - side * 0.571
    m.lathe("ink", (x, y, z - 0.097), [(0.136, 0.0), (0.136, 0.371), (0.071, 0.419), (0.053, h + 0.117)], sides=12)
    m.pole("bronze", (x, y, z + h - 0.191), (tip, y, z + h + 0.23), 0.033, sides=8)
    m.pole("iron", (x, y, z + h + 0.117), (tip, y, z + h + 0.23), 0.023, sides=8)
    pin_lamp(m, (tip, y, z + h), 0.877, 4.37, cool=side > 0)


def stairway(m, p):
    for a, b in p.bands(-29, -16, 0.381):
        y = (a + b) * 0.5
        x = p.centre(y)
        h = p.elevation(y)
        width = p.edge(y, 1) - p.edge(y, -1) + 1.413
        m.box("concrete", (x, y, h - 0.231), (width, b - a, 0.46))
        m.box("stoneSteps", (x, y, h - 0.047), (width, b - a - 0.001, 0.094))
        for j in range(3):
            m.box("midnight", (x, a + 0.037 + j * 0.023, h + 0.0009), (width - 0.11, 0.008, 0.0027))
        m.box("bronze", (x, a + 0.011, h - 0.009), (width - 0.077, 0.013, 0.026))
    for side in (-1, 1):
        for a, b in p.bands(-29, -16, 1.31):
            x, g = p.edge(a, side) + side * 0.33, p.edge(b, side) + side * 0.33
            z, h = p.elevation(a), p.elevation(b)
            m.pole("ink", (x, a, z - 0.137), (x, a, z + 1.041), 0.039, sides=9)
            for k in range(6):
                u = k / 5
                r = 0.16
                low = Vector((x, a, z)).lerp(Vector((g, b, h)), u)
                m.pole("iron", low + Vector((0, 0, r)), low + Vector((0, 0, 0.946)), 0.013, sides=5)
            for key, gap, r in (("ink", 0.16, 0.023), ("iron", 0.946, 0.023), ("walnut", 1.041, 0.047)):
                m.pole(key, (x, a, z + gap), (g, b, h + gap), r, sides=11)


def shopfront(m, p, rng):
    for sign in (-1, 1):
        for j in range(3):
            d = -43.34 + j * 5.91
            x = -2.14 + sign * 6.971
            z = 4.97
            at = x + sign * 2.471
            m.box("wornWall", (at, d, z + 5.39), (4.941, 5.89, 10.78))
            m.box("ink", (x, d, z + 1.83), (0.31, 5.11, 3.23))
            for k in range(5):
                u = d + (k - 2) * 0.983
                m.box(
                    "amberglass" if (j + k) % 4 else "night",
                    (x - sign * 0.167, u, z + 1.871),
                    (0.049, 0.937, 2.61),
                )
                m.box("walnut", (x - sign * 0.191, u - 0.491, z + 1.711), (0.097, 0.063, 2.99))
                for r in range(7):
                    m.box("vinyl", (x - sign * 0.187, u, z + 2.61 + r * 0.079), (0.069, 0.963, 0.037))
                for floor in (4.831, 7.917):
                    key = rng.choice(("night", "blueglass", "amberglass"))
                    m.box("slateGlass", (x, u, z + floor), (0.07, 0.931, 2.057))
                    m.box(key, (x - sign * 0.031, u, z + floor), (0.083, 0.811, 1.89))
                    m.box("iron", (x - sign * 0.133, u, z + floor - 0.277), (0.067, 0.883, 0.057))
            for h in (0.531, 3.39, 6.314, 9.61):
                m.box("midnight", (x - sign * 0.217, d, z + h), (0.711, 5.87, 0.22))
            # Shallow sloping cloth awning, scalloped stitched valance.
            for k in range(17):
                u = d - 2.414 + k * 0.303
                key = "redFelt" if k % 4 < 3 else "linen"
                rim = []
                for r in range(5):
                    t = r / 4
                    v = x - sign * (0.097 + t * 1.617)
                    h = z + 3.531 - 0.57 * t * t
                    row = [m.point((v, u + 0.156 * s, h - 0.023 * cos(pi * t))) for s in (-1, 1)]
                    if rim:
                        m.band(key, rim, row, smooth=True)
                    rim = row
                m.cushion(key, (v, u, h - 0.067), (0.036, 0.157, 0.177), sides=9)
            for j2 in (-1, 1):
                m.pole("bronze", (x, d + j2 * 2.536, z + 2.591), (v, d + j2 * 2.536, h), 0.031, sides=7)
            if sign > 0:
                tree(m, (x - 2.013, d - 1.13, p.elevation(d - 1.13) - 0.033), 4.127, rng, full=True, fine=True)
    # Overhead service lines sag from side to side above the stair.
    for j in range(4):
        for k in range(3):
            a = Vector((-9.189, -45.2 + j * 4.83 + k * 0.137, 12.773 + 0.39 * k))
            b = Vector((4.911, a.y + 0.613, 13.571 - 0.27 * k))
            line = [a.lerp(b, i / 31) + Vector((0, 0, -(1.13 + 0.11 * j) * sin(pi * i / 31))) for i in range(32)]
            m.cable("ink", line, 0.0091, sides=5)


def porch(m, p):
    for side in (-1, 1):
        x = p.edge(-16, side) + side * 0.537
        m.box("brick", (x + 2.57 * side, -15.903, Z - 1.99), (4.94, 0.54, 11.69))
        for j in range(9):
            m.box("walnut", (x + side * (0.237 + 0.493 * j), -16.217, Z + 1.729), (0.117, 0.137, 3.46))
        m.box("ink", (x + side * 2.31, -16.261, Z + 0.37), (4.17, 0.27, 0.731))
        m.box("iron", (x + side * 2.31, -16.261, Z + 2.71), (4.17, 0.24, 0.071))
    m.box("vinyl", (0.11, -15.867, Z + 3.814), (5.617, 0.633, 0.733))
    lettering(m, "印务", (0.217, -16.247, Z + 3.83), 0.517, "paperLight")
    m.box("cement", (0.0, -15.907, Z + 4.547), (16.09, 1.313, 0.307))
    for side in (-1, 1):
        x = 2.731 * side
        m.pole("ink", (x, -15.61, Z + 3.613), (x, -16.637, Z + 3.613), 0.029, sides=9)
        pin_lamp(m, (x, -16.637, Z + 3.377), 1.07, 8.87)


def rail(m, p, a, b, side):
    for i, (u, v) in enumerate(p.bands(a, b, 2.117)):
        first = Vector((p.edge(u, side) + side * 0.291, u, p.elevation(u)))
        last = Vector((p.edge(v, side) + side * 0.291, v, p.elevation(v)))
        cap = Vector((0, 0, 1.137))
        m.pole("iron", first, first + cap, 0.046, sides=9)
        m.pole("vinyl", first - cap * 0.071, last - cap * 0.071, 0.171, sides=8)
        m.pole("ink", first + cap, last + cap, 0.051, sides=12)
        for h in (0.137, 0.346, 0.553, 0.759, 0.977):
            m.pole("iron", first + cap * h, last + cap * h, 0.011, sides=5)
        for j in range(5):
            end = first.lerp(last, (j + 0.5) / 5)
            m.pole("bronze", end, end + cap, 0.014, sides=6)
        if i % 4 == 1:
            m.cushion("office", first + cap * 0.43, (0.079, 0.093, 0.18), sides=11)
        if i % 5 == 0:
            z = p.elevation(u)
            m.pole("concrete", (first.x, u, -3), (first.x, u, z - 0.241), 0.227, sides=8)


def foundation(m, p):
    """Tie the arcade into the lower road instead of ending at a pavement edge."""
    for a, b in p.bands(-46, -29, 0.913):
        for s in (-1, 1):
            wall = -2.14 + s * 7.11

            def across(v, s=s, wall=wall):
                edge = p.edge(v, s) + s * 2.673
                return [edge, wall] if s > 0 else [wall, edge]

            profile = []
            for v, i in ((a, 0), (a, 1), (b, 1), (b, 0)):
                profile.append((across(v)[i], v, p.elevation(v) - 0.037))
            m.slab("stoneWalk", profile, 2.41, bevel=0.013)
    for a, b in p.bands(-29, -16, 0.471):
        v = (a + b) * 0.5
        z = p.elevation(v) - 0.173
        x = p.centre(v)
        w = p.edge(v, 1) - p.edge(v, -1) + 1.121
        m.box("brick", (x, v, (z + 2.377) * 0.5), (w, b - a, z - 2.377))
        for s in (-1, 1):
            m.box("walnut", (x + s * (w / 2 - 0.15), v, z - 0.31), (0.324, b - a, 0.23))
    # A narrow terrace carries the shop lamps. The pools are warm along the
    # glass, with cool highlights on the shaded side of the road.
    for s in (-1, 1):
        x = -2.14 + s * 9.441
        m.box("brick", (x, -37.43, 3.636), (4.941, 17.771, 2.79))
        for j in range(3):
            d = -43.34 + j * 5.91
            x = -2.14 + s * 6.971
            light("Awning | soffit", (x - s * 0.713, d, 7.331), 6.13, color=AMBER)
            for k in (-1, 1):
                m.box("bronze", (x - s * 0.223, d + 0.071 * k, 6.331), (0.079, 0.063, 0.493))
                m.box("vinyl", (x - s * 0.263, d + 0.071 * k, 6.331), (0.039, 0.047, 0.611))
            m.box("iron", (x - s * 0.313, d, 5.149), (0.611, 1.283, 0.11))
            if s < 0:
                # Curved drain and rain chain, down from the cloth awning.
                v = d - 2.211
                m.cable(
                    "bronze",
                    [
                        (x + 0.211, v, 9.181),
                        (x + 0.163, v, 8.717),
                        (x + 1.317, v, 7.957),
                        (x + 1.479, v, 7.891),
                        (x + 1.477, v, 7.771),
                    ],
                    0.049,
                    sides=8,
                )
                for k in range(24):
                    base = (x + 1.477, v, 7.71 - 0.101 * k)
                    m.rim("bronze", base, 0.057, 0.009, sides=12, angle=(pi / 2 if k % 2 else 0.449))
                m.lathe(
                    "ink",
                    (x + 1.477, v, 5.123),
                    [(0.271, 0.0), (0.334, 0.253), (0.31, 0.271), (0.283, 0.21)],
                    sides=21,
                )


def transfer(m, p):
    """The next landing continues beyond the selectable part of the walk."""
    start = p.centre(62)
    top = p.elevation(62)
    m.box("slateGlass", (start, 66.283, top - 0.241), (8.61, 8.57, 0.483))
    for side in (-1, 1):
        x = start + 4.137 * side
        m.box("wornWall", (x, 66.29, (top + 6.27) / 2), (0.343, 8.543, top + 1.53))
        m.box("brick", (x - side * 0.39, 62.12, top + 0.683), (0.741, 0.237, 1.393))
        for j in range(8):
            h = top + 0.741 + j * 0.301
            m.box("walnut", (x, 66.271, h), (0.731, 8.611, 0.173))
    for j in range(4):
        y = 62.731 + j * 2.213
        m.box("iron", (start, y, top + 3.357), (8.741, 0.233, 0.234))
        m.box("office", (start, y, top + 3.221), (2.173, 0.111, 0.041))
        light("Transfer | bay", (start, y, top + 2.971), 5.63, color=WHITE)
    for j in range(17):
        x = start + (j - 8) * 0.513
        m.box("vinyl", (x, 66.287, top + 3.611), (0.357, 8.771, 0.277))
    m.box("concrete", (start, 70.471, top + 0.387), (8.73, 0.313, 0.813))
    for j in range(23):
        x = start + (j - 11) * 0.371
        m.box("walnut", (x, 70.47, top + 2.011), (0.139, 0.214, 2.693))


def highwalk(p, rng):
    m = Model("Foundry | raised catwalk")
    track(
        m, p, 17, 62, rng=rng, apron=0.673, keys=("stoneWalk", "stoneSteps"), span=0.817, columns=5, bed="midnight"
    )
    for side in (-1, 1):
        rail(m, p, 17, 62, side)
    for j in range(9):
        standard(m, p, 18.71 + j * 5.183, 1 if j % 2 else -1, 2.87)
    for j in range(4):
        d = 20.317 + j * 10.19
        z = p.elevation(d)
        for a, b in p.bands(d - 1.237, d + 1.237, 0.93):

            def footprint(inset, h, a=a, b=b, z=z):
                return [
                    (p.edge(v, 1) + offset, v, z + h)
                    for offset, v in (
                        (0.514 + inset, a),
                        (1.411 - inset, a),
                        (1.411 - inset, b),
                        (0.514 + inset, b),
                    )
                ]

            m.slab("concrete", footprint(0.0, 0.571), z - 0.314, bevel=0.019)
            m.slab("earth", footprint(0.053, 0.607), z + 0.531, bevel=0.013)
            x = p.edge(a, 1)
            m.pole("iron", (x - 0.11, a, p.elevation(a) - 0.117), (x + 1.143, a, z - 0.314), 0.071, sides=8)
        for i in range(15):
            v = d - 1.07 + 0.15 * i
            x = p.edge(v, 1) + 0.961
            blades(m, (x + rng.uniform(-0.31, 0.31), v, z + 0.577), rng.uniform(0.271, 0.817), rng, stems=11)
    transfer(m, p)
    m.build()


def town(p, rng):
    m = Model("Foundry | lane")
    track(
        m,
        p,
        -46,
        -29,
        rng=rng,
        keys=("stoneSteps", "stoneWalk"),
        apron=3.17,
        span=0.793,
        columns=7,
        bed="concrete",
    )
    for a, _ in p.bands(-46, -29, 1.1):
        for side in (-1, 1):
            m.box("iron", (p.edge(a, side) + side * 0.433, a, p.elevation(a)), (0.107, 0.161, 0.009))
    for j in range(4):
        standard(m, p, -43.3 + j * 3.737, 1 if j % 2 else -1, 3.21)
    stairway(m, p)
    shopfront(m, p, rng)
    porch(m, p)
    foundation(m, p)
    m.build()
    highwalk(p, rng)
    underpass()
    m = Model("City | rooftops under the catwalk")
    m.box("asphalt", (0, 0, 2.171), (373, 341, 0.631))
    rand = Random("Foundry lights")
    for side in (-1, 1):
        for row in range(3):
            for j in range(10):
                x = side * (21.77 + row * 24.93 + rand.uniform(-3.73, 4.31))
                d = -62.47 + j * 15.07 + rand.uniform(-1.13, 1.13)
                w = rand.uniform(10.71, 16.97)
                if row == 0 and j % 3:
                    block(m, x, d, 2.41, w, 12.313, rand.randint(3, 7), rand, frontage_distance=49)
                else:
                    office(m, x, d, 2.41, w, 12.313, rand.randint(5, 11 + 3 * row), rand)
    for y in (-77.0, 91.0):
        for i in range(7):
            x = (i - 3) * 21.71 + rand.uniform(-1.0, 1.0)
            office(m, x, y, 2.41, 16.91, 12.41, rand.randint(6, 17), rand)
    m.build()
