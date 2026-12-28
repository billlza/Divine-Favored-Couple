"""Joinery, hanging lamps, textiles and temple furnishings in metres."""

from math import cos, sin, pi, tau

from geometry import light


def column(m, x, y, z, height, radius=0.19, timber="lacquer", metal="bronze", stone="grey"):
    r = radius
    m.lathe(
        stone,
        (x, y, z),
        [
            (1.64 * r, 0),
            (1.64 * r, 0.09),
            (1.46 * r, 0.115),
            (1.43 * r, 0.185),
            (1.33 * r, 0.22),
            (1.13 * r, 0.235),
        ],
        sides=12,
    )
    m.pole(timber, (x, y, z + 0.2), (x, y, z + height), r, r * 0.904, 16)
    for dz in (0.32, height - 0.197, height - 0.61):
        m.lathe(metal, (x, y, z + dz), [(r * 1.01, 0), (1.077 * r, 0.012), (1.046 * r, 0.063), (1.009 * r, 0.076)])
    for dz, span in [(0.39, 0.94), (0.23, 1.32), (0.07, 1.89)]:
        for a in (0, pi / 2):
            m.box(timber, (x, y, z + height - dz), (span, 0.18, 0.14), a)
            for side in (-1, 1):
                m.box(
                    metal,
                    (x + cos(a) * span * 0.4 * side, y + sin(a) * span * 0.4 * side, z + height - dz + 0.05),
                    (0.138, 0.206, 0.097),
                    a,
                )


def lantern(m, xyz, size=1.0, shade="redlamp", *, illuminated=False, frame="bronze", fringe="cerise", oval=1.0, fitted=False):
    """Sixteen silk pleats on a turned base with metal ribs, cap and tassel."""
    x, y, z = xyz
    r = 0.252 * size
    profile = [
        (0.57, -1.01),
        (0.83, -0.91),
        (1.0, -0.63),
        (1.055, -0.29),
        (1.055, 0.29),
        (1.0, 0.63),
        (0.83, 0.91),
        (0.57, 1.01),
    ]
    m.lathe(shade, xyz, [(r * a, r * b * oval) for a, b in profile], sides=16)
    ribs = 16 if fitted else 8
    outer = r + .0027 * size if fitted else r
    for i in range(ribs):
        theta = tau * i / ribs
        pts = [
            (x + outer * a * cos(theta), y + outer * a * sin(theta), z + r * b * oval)
            for a, b in (profile if fitted else profile[::2] + [profile[-1]])
        ]
        m.cable(frame, pts, 0.0055 * size, sides=4)
    for side in (-1, 1):
        h = z + r * side * oval * 0.994
        m.lathe(frame, (x, y, h), [(r * 0.68, -r * 0.092), (r * 0.68, r * 0.071), (r * 0.49, r * 0.145)], sides=12)
        m.hoop("gold", (x, y, h), r * 0.675, 0.009 * size, sides=12)
    m.pole("gold", (x, y, z - r * oval), (x, y, z - r * (oval + 0.25)), 0.029 * size, 0.056 * size, 8)
    m.pole(
        fringe,
        (x, y, z - r * (oval + 0.24)),
        (x - 0.026 * size, y, z - r * (oval + 1.10)),
        0.023 * size,
        0.044 * size,
        8,
    )
    m.pole("ebony", (x, y, z + r * oval), (x, y, z + r * (oval + 1.62)), 0.009 * size, sides=5)
    if illuminated:
        light("Lantern spill", xyz, 1.95 * size * size)


def stone_lamp(m, x, y, z, size=1.0, lit=True):
    m.lathe(
        "grey",
        (x, y, z),
        [
            (r * size, h * size)
            for r, h in [
                (0.32, 0),
                (0.32, 0.118),
                (0.24, 0.16),
                (0.194, 0.165),
                (0.126, 0.245),
                (0.107, 0.67),
                (0.28, 0.72),
                (0.301, 0.81),
            ]
        ],
        sides=8,
    )
    c = z + 1.029 * size
    m.lathe("lamp", (x, y, c), [(0.173 * size, -0.218 * size), (0.178 * size, 0.226 * size)], sides=6)
    for j in range(6):
        a = j * pi / 3
        u, v = x + 0.185 * size * cos(a), y + 0.185 * size * sin(a)
        m.pole("ebony", (u, v, c - 0.22 * size), (u, v, c + 0.23 * size), size * 0.016, sides=5)
    m.lathe(
        "tile",
        (x, y, z + 1.244 * size),
        [
            (size * r, size * h)
            for r, h in [
                (0.35, 0),
                (0.35, 0.061),
                (0.255, 0.105),
                (0.098, 0.216),
                (0.065, 0.265),
                (0.058, 0.337),
                (0.032, 0.39),
            ]
        ],
        sides=8,
    )
    if lit:
        light("Courtyard flame", (x, y, c), 2.58 * size)


def standard(m, x, y, z, side, *, cloth="banner", height=4.0, span=1.19):
    m.lathe("grey", (x, y, z), [(0.232, 0), (0.232, 0.19), (0.12, 0.32)], sides=8)
    m.pole("ebony", (x, y, z + 0.17), (x, y, z + height + 0.35), 0.059, 0.037, 8)
    m.pole("gold", (x, y, z + height + 0.31), (x, y, z + height + 0.78), 0.085, 0.004, 6)
    m.pole("bronze", (x - 0.21 * side, y, z + height), (x + side * (span + 0.23), y, z + height), 0.043, sides=7)
    prev = None
    for i in range(21):
        f = i / 20
        row = []
        for j in range(13):
            a = j / 12
            p = (
                x + side * (0.125 + a * (span - 0.11)) + 0.07 * f * sin(6 * f + 2 * a),
                y + (0.032 + 0.168 * f) * sin(12 * a + 3 * f),
                z + height - 0.04 - height * 0.597 * f - 0.17 * f * abs(a - 0.5) - 0.088 * f * cos(8 * a),
            )
            row.append(m.mapped(p, f, a))
        if prev:
            for j in range(1, len(row)):
                trim = j in (1, 12) or i in (1, 20)
                m.face("gold" if trim and i == 1 else cloth, prev[j - 1], prev[j], row[j], row[j - 1])
        prev = row


def roof(m, xyz, width, depth, rise, *, colour="tile", frame="ebony", accent="bronze", pitch=0.265):
    """Separate concave roof wings, lifted corners, tile rolls and fascia."""
    x, y, z = xyz
    n = max(12, round(width / pitch))

    def surface(u, v, sign):
        corner = abs(u) ** 4
        return (
            x + u * width * 0.5 * (0.956 + 0.044 * v),
            y + sign * v * depth * 0.5,
            z + rise * ((1 - v) ** 1.52 + 0.28 * corner * (v**2) + 0.063 * corner),
        )

    for sign in (-1, 1):
        for j in range(n + 1):
            u = 2 * j / n - 1
            rib = [surface(u, i / 8, sign) for i in range(9)]
            m.cable(colour, rib, 0.067 if j not in (0, n) else 0.099, sides=6)
            end = rib[-1]
            m.pole(
                colour,
                (end[0], end[1] - 0.04 * sign, end[2]),
                (end[0], end[1] + 0.07 * sign, end[2]),
                0.081,
                sides=8,
            )
            if j % 3 == 0:
                m.pole(
                    accent,
                    (end[0], end[1] + 0.069 * sign, end[2]),
                    (end[0], end[1] + 0.076 * sign, end[2]),
                    0.037,
                    sides=6,
                )
        last = None
        for i in range(9):
            v = i / 8
            row = [m.point(surface(2 * j / n - 1, v, sign)) for j in range(n + 1)]
            if last is not None:
                m.band(colour, last, row, smooth=True)
            last = row
        for key, dz, r in [(frame, -0.115, 0.114), (accent, -0.207, 0.033)]:
            rail = [(a, b, c + dz) for a, b, c in [surface(2 * j / n - 1, 1, sign) for j in range(n + 1)]]
            m.cable(key, rail, r, sides=7)
    spine = [surface(2 * j / n - 1, 0, 1) for j in range(n + 1)]
    m.cable(colour, spine, 0.143, sides=9)
    for sign in (-1, 1):
        u = x + sign * width * 0.478
        m.cable(
            colour,
            [
                (u + sign * a, y, z + rise * 1.063 + b)
                for a, b in [
                    (-0.65, 0),
                    (-0.2, 0.04),
                    (0.13, 0.18),
                    (0.3, 0.48),
                    (0.18, 0.7),
                    (-0.035, 0.665),
                    (-0.03, 0.538),
                ]
            ],
            0.146,
            sides=8,
            end_radius=0.052,
        )


def hall(m, xyz, width, depth, h, *, timber="lacquer", roof_key="tile", gate=False, lit=False, aged=False):
    x, y, z = xyz
    frame = "elm" if aged else "ebony"
    m.box("brick", (x, y, z - 0.318), (width + 0.96, depth + 0.72, 0.56))
    m.box("grey", (x, y, z - 0.064), (width + 1.04, depth + 0.83, 0.129))
    for sf in (-1, 1):
        cross = y + depth * 0.45 * sf
        for off in (-0.459, -0.259, 0.259, 0.459):
            column(m, x + off * width, cross, z, h, 0.16, timber, "bronze" if not aged else "elm")
        for height, thick in [(h - 0.565, 0.24), (h - 0.32, 0.175), (h - 0.103, 0.132)]:
            m.box(frame, (x, cross, z + height), (width + 0.47, 0.26, thick))
        for j in range(31):
            m.box(timber, (x + (j / 30 - 0.5) * width, cross, z + h - 0.45), (0.085, 0.311, 0.45))
        if lit:
            for side in (-1, 1):
                lantern(m, (x + width * 0.35 * side, cross + 0.147 * sf, z + h - 1.14), 0.91, illuminated=True)
    for side in (-1, 1):
        u = x + width * 0.45 * side
        m.box("putty", (u, y, z + h * 0.47), (0.18, depth * 0.81, h * 0.94))
        for dz in (0.21, h * 0.34, h * 0.79):
            m.box(frame, (u, y, z + dz), (0.27, depth * 0.91, 0.158))
        for j in range(13):
            m.box(timber, (u, y + depth * 0.39 * (j / 6 - 1), z + h * 0.55), (0.218, 0.049, h * 0.435))
    if not gate:
        m.box("putty", (x, y + depth * 0.4, z + h * 0.48), (width * 0.91, 0.19, h * 0.96))
        for j in range(10):
            u = x + width * 0.086 * (j - 4.5)
            v = y - depth * 0.323
            m.box(frame, (u, v, z + h * 0.411), (width * 0.083, 0.14, h * 0.824))
            m.box("amberglass" if lit else "ink", (u, v - 0.078, z + h * 0.54), (width * 0.071, 0.024, h * 0.437))
            for i in range(-2, 3):
                m.box(timber, (u + i * 0.013 * width, v - 0.112, z + h * 0.54), (0.022, 0.036, h * 0.45))
            for i in range(-1, 2):
                m.box(timber, (u, v - 0.117, z + h * (0.54 + i * 0.15)), (width * 0.074, 0.036, 0.026))
            m.box(timber, (u, v - 0.084, z + h * 0.165), (width * 0.068, 0.024, h * 0.253))
    roof(
        m,
        (x, y, z + h + 0.07),
        width + 2.57,
        depth + 2.07,
        h * 0.49,
        colour=roof_key,
        frame=frame,
        accent="elm" if aged else "bronze",
    )


def screen(m, x, y, z, width, depth, h, angle=0.0, key="ebony"):
    ca, sa = cos(angle), sin(angle)
    for i in range(-3, 4):
        dz = z + h * (0.5 + 0.153 * i)
        m.box(key, (x, y, dz), (width, depth, 0.048), angle)
    for i in range(-10, 11):
        shift = i * width * 0.049
        m.box(key, (x + shift * ca, y + shift * sa, z + h * 0.5), (0.034, depth * 0.82, h), angle)


def moon_gate(m, xyz, radius, *, width, frame="cedar", band="bronze", lit=False, cap="tile"):
    """A cylindrical opening with radial ashlar, a deep reveal and a tiled coping."""
    x, y, z = xyz
    # Spring line below the crown; a portion of the arc is embedded in the terrace.
    h = z + 0.763 * radius
    depth = 0.66
    for j in range(64):
        curves = []
        for i in (j, j + 1):
            t = tau * (i + (0.007 if i == j else -0.007)) / 64
            dx, dz = cos(t), sin(t)
            run = 1.133 * radius / max(abs(dx), abs(dz))
            curves.append(((x + dx * radius, h + dz * radius), (x + dx * run, h + dz * run)))
        ends = []
        for sign in (-1, 1):
            first, second = curves
            pts = [m.point((a, y + sign * 0.5 * depth, b)) for a, b in (first[0], first[1], second[1], second[0])]
            m.face("putty", *(pts if sign < 0 else reversed(pts)))
            ends.append(pts)
        m.join("limestone", *ends)
    for side in (-1, 1):
        span = 0.5 * width - radius * 1.133
        u = x + side * (0.5 * width - 0.5 * span)
        m.box("putty", (u, y, h), (span, depth, 2.266 * radius))
        m.box("brick", (u, y, z + 0.27), (span, depth + 0.13, 0.722))
        for i in range(3):
            a = u + span * 0.417 * (i - 1)
            m.box(frame, (a, y, z + 0.94 * radius), (0.14, depth + 0.086, 1.9 * radius))
        for v in (y - 0.37, y + 0.37):
            m.rim(frame, (x, v, h), radius + 0.013, 0.119, sides=64)
            m.rim(band, (x, v + (-0.1 if v < y else 0.1), h), radius + 0.11, 0.034, sides=64)
            m.box(frame, (u, v, z + 1.71 * radius), (span, 0.164, 0.19))
        if lit:
            lantern(m, (x + side * 1.36 * radius, y - 0.631, z + 1.431 * radius), 0.983, "lamp", illuminated=True)
    roof(m, (x, y, h + radius * 1.178), width + 0.628, 1.99, 0.46, colour=cap, accent=band, pitch=0.271)
