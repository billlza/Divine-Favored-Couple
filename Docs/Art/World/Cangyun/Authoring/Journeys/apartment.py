"""Human-scale reference points for the park, street and moving-day apartment."""

from math import cos, pi, sin

from garden import blades, tree, tuft
from geometry import light


def frontage(m, x, y, z, width, depth, floors, rng):
    """Recessed openings, louvres and slab balconies on the near buildings."""
    for side in (-1, 1):
        near_side = y + side * (depth * 0.5 + 0.089)
        for row in range(floors):
            h = z + 1.62 + row * 3.08
            for column in range(6):
                a = x + width * (column - 2.5) * 0.168
                for offset in (-0.059, 0.021, 0.059):
                    m.box("ink", (a + offset * width, near_side, h), (0.064, 0.134, 1.913))
                for delta in (-0.905, 0.507, 0.905):
                    m.box("ink", (a, near_side, h + delta), (0.123 * width, 0.122, 0.067))
                if column == 2 and row > 0:
                    # Split-unit grille set in the space between two window bays.
                    g = a + width * 0.082
                    m.box("concrete", (g, near_side + side * 0.177, h - 0.39), (0.592, 0.381, 0.604))
                    for k in range(6):
                        m.box("vinyl", (g, near_side + side * 0.374, h - 0.585 + 0.076 * k), (0.481, 0.023, 0.024))
            for bay in (-1, 1):
                u = x + width * 0.331 * bay
                a = near_side + side * 0.906
                m.box("cement", (u, near_side + 0.49 * side, h - 1.366), (width * 0.329, 1.076, 0.191))
                m.box("concrete", (u, a, h - 0.973), (width * 0.317, 0.143, 0.68))
                m.box("ink", (u, a, h - 0.316), (width * 0.32, 0.086, 0.077))
                for j in range(9):
                    m.box("ink", (u + 0.038 * width * (j - 4), a, h - 0.461), (0.029, 0.049, 0.296))
                for sign in (-1, 1):
                    m.box("vinyl", (u + sign * width * 0.156, a - side * 0.427, h - 0.777), (0.071, 0.92, 1.017))
                if rng.random() < 0.43:
                    for k in range(2):
                        b = u + (k - 0.5) * 0.617
                        m.lathe(
                            "sienna",
                            (b, a - 0.277 * side, h - 1.27),
                            [(0.143, 0), (0.207, 0.351), (0.211, 0.386)],
                            sides=8,
                        )
                        blades(m, (b, a - 0.277 * side, h - 0.924), rng.uniform(0.77, 1.19), rng, stems=7)
            m.box("vinyl", (x + side * (width * 0.5 + 0.091), y, h - 1.248), (0.177, depth, 0.176))
            for j in range(4):
                v = y + depth * (j - 1.5) * 0.239
                for k in (-1, 0, 1):
                    m.box("ink", (x + side * (width * 0.5 + 0.096), v + k * depth * 0.071, h), (0.091, 0.058, 1.83))
                m.box("ink", (x + side * (width * 0.5 + 0.081), v, h + 0.421), (0.091, 0.148 * depth, 0.063))
        for sign in (-1, 1):
            m.box(
                "plasterwork",
                (x + width * 0.474 * sign, near_side, z + 1.54 * floors),
                (0.373, 0.419, 3.08 * floors),
            )


def grounds(m, rng):
    for side in (-1, 1):
        # Flower beds step down from the pavement into the wetland.
        for i in range(5):
            x = side * (6.304 + 3.983 * i)
            h = rng.uniform(4.311, 7.812)
            m.box("limestone", (x, -8.833, 0.646), (3.87, 2.476, 1.681))
            m.box("earth", (x, -8.833, 1.438), (3.645, 2.297, 0.142))
            tree(m, (x, -8.86, 1.491), h, rng, species="willow" if i in (1, 4) else "pine", full=i < 2)
            for _ in range(11):
                a = x + rng.uniform(-1.759, 1.749)
                y = -8.87 + rng.uniform(-0.963, 0.89)
                tuft(m, (a, y, 1.648), (0.416, 0.457, 0.311), rng, density=22, palette=("spruce", "willow", "pine"))
        for j in range(4):
            x = (10.37 + j * 4.71) * side
            m.box("limestone", (x, -0.51, 0.291), (4.732, 2.49, 2.04))
            tree(m, (x, -0.489, 1.223), rng.uniform(6.631, 9.153), rng, full=False)
        for i in range(2):
            x = (4.593 + 4.32 * i) * side
            for k in range(7):
                m.box("cedar", (x, -6.77 + 0.077 * k, 1.517), (2.09, 0.07, 0.064))
            for k in range(4):
                m.box("cedar", (x, -6.29, 1.668 + 0.103 * k), (2.09, 0.066, 0.094))
            for sign in (-1, 1):
                u = x + sign * 0.819
                for y in (-6.697, -6.271):
                    m.box("iron", (u, y, 1.302), (0.056, 0.073, 0.483))
                m.box("iron", (u, -6.238, 1.792), (0.059, 0.067, 0.531))
                m.box("iron", (u, -6.522, 1.457), (0.071, 0.624, 0.053))
        for i in range(8):
            x = side * (5.711 + 2.13 * i)
            m.box("cement", (x, -4.314, 1.087), (2.117, 6.534, 0.041))
        for i in range(7):
            # Reed islands break up the skyline reflected in the water.
            y = -17.41 - i * 6.33
            x = side * rng.uniform(11.46, 16.99)
            m.cushion("fern", (x, y, -0.19), (3.91, 6.47, 1.03), loops=7, sides=12)
            tree(m, (x, y, 0.724), rng.uniform(3.782, 8.178), rng, species="willow", full=False)
            for n in range(19):
                u, v = x + rng.uniform(-2.0, 2.0), y + rng.uniform(-3.11, 3.111)
                blades(m, (u, v, 0.513), rng.uniform(0.524, 1.432), rng, flower="wheat", stems=6)


def entry(m, z):
    for side in (-1, 1):
        for i in range(21):
            x = side * (1.526 + i * 0.216)
            m.box("elm", (x, -1.197, z + 0.317), (0.201, 0.09, 0.634))
            m.box("cedar", (x, -1.194, z + 3.066), (0.201, 0.081, 0.859))
        m.box("plasterwork", (side * 3.72, -1.172, z + 4.67), (4.577, 0.127, 2.341))
        m.box("vinyl", (side * 3.66, -1.281, z + 4.634), (3.162, 0.177, 1.62))
        for k in range(4):
            x = side * 3.66 + (k - 1.5) * 0.763
            m.box("slateGlass", (x, -1.383, z + 4.639), (0.718, 0.064, 1.452))
        for x in (side * 1.97, side * 5.59):
            m.box("ink", (x, -1.328, z + 1.683), (0.203, 0.236, 0.54))
            m.box("studio", (x, -1.461, z + 1.683), (0.141, 0.057, 0.431))
            light("Entry sconce", (x, -1.691, z + 1.69), 3.216)
        m.box("ink", (side * 1.252, -1.1, z + 1.391), (0.061, 0.266, 2.782))
        for dy in (-1.072, -0.731):
            m.pole("silver", (side * 1.232, dy, z + 0.887), (side * 1.232, dy, z + 1.537), 0.026, sides=9)
    m.box("vinyl", (0.0, -1.275, z + 2.759), (2.64, 0.076, 0.091))
    m.box("ink", (1.644, -1.284, z + 1.269), (0.221, 0.074, 0.319))
    m.box("blueglass", (1.644, -1.327, z + 1.332), (0.161, 0.021, 0.094))
    for j in range(3):
        for k in range(3):
            m.box("silver", (1.644 + (j - 1) * 0.043, -1.329, z + 1.236 - 0.036 * k), (0.022, 0.014, 0.017))


def curtains(m, z):
    m.pole("silver", (-5.92, 17.511, z + 5.787), (5.92, 17.511, z + 5.787), 0.052, sides=10)
    for side in (-1, 1):
        prev = None
        for j in range(16):
            row = []
            f = j / 15.0
            pinch = sin(pi * f) ** 2
            width = 2.59 - 0.93 * pinch
            for k in range(85):
                s = k / 84.0
                ripple = sin(39.18 * s + 0.3 * f) + 0.219 * cos(77.12 * s + 0.51 * f)
                x = side * (5.874 - width * s + 0.057 * ripple)
                y = 17.392 + 0.132 * ripple + 0.112 * pinch
                h = z + 0.037 + 5.731 * f + 0.043 * sin(s * 11.0) * (1.0 - f)
                row.append(m.point((x, y, h)))
            if prev is not None:
                m.band("fibre", prev, row, smooth=True)
            prev = row
        for i in range(16):
            m.rim("gold", (side * (5.813 - 0.161 * i), 17.504, z + 5.778), 0.077, 0.009, angle=pi * 0.5, sides=9)


def seat(m, x, y, z, side):
    for sign in (-1, 1):
        for k in (-1, 1):
            m.pole(
                "cedar",
                (x + 0.221 * sign, y + k * 0.192, z + 0.021),
                (x + 0.18 * sign, y + k * 0.173, z + 0.473),
                0.024,
                0.031,
                sides=8,
            )
        m.pole(
            "cedar",
            (x + 0.181 * sign, y + side * 0.176, z + 0.409),
            (x + 0.19 * sign, y + side * 0.263, z + 0.887),
            0.023,
            sides=8,
        )
    m.box("elm", (x, y, z + 0.451), (0.481, 0.496, 0.067))
    m.cushion("fibre", (x, y, z + 0.499), (0.261, 0.241, 0.062))
    m.box("cedar", (x, y + side * 0.257, z + 0.799), (0.449, 0.061, 0.18))


def cases(m, z, rng):
    for shelf in range(3):
        y = 11.774 + 1.113 * shelf
        for sign in (-1, 1):
            m.box("elm", (-5.69, y + sign * 0.537, z + 1.481), (0.552, 0.041, 2.967))
        m.box("cedar", (-5.921, y, z + 1.467), (0.029, 1.018, 2.937))
        for row in range(8):
            h = z + 0.178 + 0.391 * row
            m.box("cedar", (-5.662, y, h), (0.533, 1.047, 0.041))
            if row == 7:
                continue
            if row in (0, 1):
                m.box("fibre", (-5.612, y, h + 0.179), (0.483, 0.937, 0.29))
                m.box("vinyl", (-5.356, y, h + 0.223), (0.035, 0.231, 0.024))
            elif (row + shelf) % 3 == 0:
                m.lathe(
                    "pearl",
                    (-5.567, y, h + 0.021),
                    [(0.083, 0), (0.119, 0.093), (0.064, 0.151), (0.057, 0.234)],
                    sides=11,
                )
                m.lathe(
                    "bronze", (-5.567, y - 0.268, h + 0.021), [(0.073, 0), (0.071, 0.158), (0.032, 0.194)], sides=12
                )
            elif shelf == 1 or row == 3:
                for i in range(7):
                    dy = y - 0.447 + 0.058 * i
                    size = rng.uniform(0.215, 0.319)
                    cover = rng.choice(("fibre", "teal", "indigo", "linen", "plum", "brocade"))
                    m.box(cover, (-5.584, dy, h + 0.023 + 0.5 * size), (0.226, 0.049, size))
                    m.box("sand", (-5.466, dy, h + 0.151), (0.016, 0.037, 0.035))
        light("Shelf fill", (-5.028, y, z + 2.441), 1.336)


def furniture(m, z, rng):
    curtains(m, z)
    cases(m, z, rng)
    for sign in (-1, 1):
        for x in (-2.535, -1.368):
            seat(m, x, 12.66 + 0.821 * sign, z, sign)
        for j in range(12):
            x = -2.818 + j * 0.213
            m.box("teal", (x, 12.66 + sign * 1.749, z + 0.028), (0.177, 0.024, 0.006))
        m.box("teal", (-1.661 + 1.477 * sign, 12.661, z + 0.029), (0.021, 3.421, 0.005))
        for j in range(5):
            y = 6.63 + 2.319 * j
            m.box("plasterwork", (sign * 5.918, y, z + 2.94), (0.083, 2.294, 5.681))
            m.box("elm", (sign * 5.848, y, z + 2.811), (0.12, 0.051, 5.491))
    m.box("elm", (-1.48, 12.7, z + 0.851), (0.498, 0.311, 0.043), 0.127)
    m.box("linen", (-1.479, 12.7, z + 0.879), (0.467, 0.299, 0.024), 0.127)
    for k in range(4):
        m.box("iron", (-1.421, 12.619 + k * 0.038, z + 0.894), (0.229, 0.009, 0.008), 0.127)
    for i, y in enumerate((12.711, 12.907)):
        x = -2.351 + 0.478 * i
        m.lathe("pearl", (x, y, z + 0.828), [(0.041, 0), (0.052, 0.127), (0.047, 0.127), (0.044, 0.023)], sides=14)
        m.rim("pearl", (x - 0.047, y, z + 0.896), 0.034, 0.009, width=1.21, sides=10)
        m.lathe("sienna", (x, y, z + 0.919), [(0.044, 0), (0.044, 0.003)], sides=14)
    for x in (-3.112, 3.411):
        m.box("studio", (x, 10.537, z + 5.921), (0.121, 7.32, 0.064))
        light("Ceiling strip", (x, 10.531, z + 4.12), 14.51)
        light("Window fill", (x, 15.43, z + 3.89), 10.19)
    for y in (8.127, 14.354):
        m.lathe("iron", (4.731, y, z), [(0.266, 0), (0.274, 0.051), (0.03, 0.09), (0.023, 1.548)], sides=12)
        m.lathe("studio", (4.731, y, z + 1.413), [(0.236, 0), (0.159, 0.337)], sides=14)
        light("Fabric lamp", (4.728, y, z + 1.372), 5.93)
    # The apartment has not been unpacked. A half-open carton below the stairs.
    for sign in (-1, 1):
        m.box("carton", (-4.491 + 0.388 * sign, 4.614, z + 0.372), (0.029, 0.693, 0.742))
        m.box("carton", (-4.491, 4.617 + 0.331 * sign, z + 0.372), (0.779, 0.022, 0.742))
        m.box("carton", (-4.493 + 0.563 * sign, 4.623, z + 0.743), (0.356, 0.68, 0.02))
    m.box("brocade", (-4.491, 4.61, z + 0.431), (0.61, 0.536, 0.496))
    for j in range(4):
        y = 4.461 + j * 0.181
        m.lathe(
            "pearl", (5.154, y, z + 1.021), [(0.058, 0), (0.067, 0.16), (0.052, 0.166), (0.051, 0.032)], sides=11
        )
        m.lathe("iron", (5.154, y, z + 1.176), [(0.069, 0), (0.071, 0.016)], sides=11)
    for k in range(3):
        y = 8.746 + 1.633 * k
        m.box("elm", (5.837, y, z + 2.336), (0.103, 1.219, 1.682))
        m.box("linen", (5.778, y, z + 2.335), (0.016, 1.107, 1.579))
        m.box("fibre", (5.754, y, z + 2.213), (0.024, 0.967, 1.177))
        for j in range(10):
            m.box(
                "brocade",
                (5.736, y + (j - 4.5) * 0.09, z + 2.369 + 0.086 * sin(0.61 * j + 1.173 * k)),
                (0.019, 0.072, 0.48),
            )
        light("Wall wash", (5.193, y, z + 3.24), 1.657)
