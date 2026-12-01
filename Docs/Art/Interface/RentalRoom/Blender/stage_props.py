"""Close-range props for the clinic slip, the supper fire and the parcel at the door."""

import math

from workshop import box, empty, lathe, material, mesh, metric_uv, rod, tube


def tablet_strip():
    strip = empty("Tablets beside the clinic slip", (-0.37, 0.124, 0.785))
    material("Pressed aluminium", (0.54, 0.55, 0.51), 0.43, 0.78)
    # Foil side up. Each ring meets its neighbour at the square stamped margin.
    for row in range(2):
        for col in range(4):
            x, y = (col - 1.5) * 0.021, (row - 0.5) * 0.025
            spent = (col, row) in ((0, 1), (2, 0))
            rings = []
            count = 24
            profile = (
                (1, 0.0018),
                (0.93, 0.0025),
                (0.79, 0.0024),
                (0.68, 0.0011 if spent else 0.0043),
                (0.49, 0.0007 if spent else 0.0061),
                (0.20, 0.0007 if spent else 0.0068),
            )
            for band, (r, z) in enumerate(profile):
                for i in range(count):
                    a = math.tau * i / count
                    dx, dy = math.cos(a), math.sin(a)
                    square = 1 / max(abs(dx), abs(dy)) if band == 0 else 1
                    crimp = 0.00023 * math.sin(8 * a + col) * math.sin(math.pi * r)
                    rings.append((x + 0.0105 * r * dx * square, y + 0.0125 * r * dy * square, z + crimp))
            faces = []
            for j in range(len(profile) - 1):
                for i in range(count):
                    a = j * count + i
                    b = j * count + (i + 1) % count
                    faces.append((a, b, b + count, a + count))
            faces.append(tuple(range((len(profile) - 1) * count, len(profile) * count)))
            mesh(
                "Opened tablet well" if spent else "Stamped foil dome",
                rings,
                faces,
                "Pressed aluminium",
                strip,
                smooth=True,
            )
            if spent:
                for j in range(5):
                    a = j * math.tau / 5 + 0.24 * row

                    def radial(t, r, z):
                        return (x + 0.0084 * r * math.cos(t), y + 0.0101 * r * math.sin(t), z)

                    verts = [
                        radial(a - 0.41, 1, 0.0024),
                        radial(a + 0.41, 1, 0.0024),
                        radial(a + 0.12, 0.71, 0.0051 + j % 2 * 0.0009),
                        radial(a - 0.23, 0.87, 0.0049),
                    ]
                    mesh("Torn foil lip", verts, [(0, 1, 2), (0, 2, 3)], "Nickel", strip)
    box("Pressed strip backing", (0, 0, 0.0007), (0.084, 0.050, 0.0014), "Nickel", 0.00055, strip)


def earthen_hearth():
    hearth = empty("Built clay hearth", (-1.26, 1.04, 0.018))
    material("Fired clay", (0.28, 0.115, 0.058), 0.94)
    material("Ash bed", (0.062, 0.052, 0.040), 0.94)
    for x in (-0.303, 0.303):
        box("Hearth cheek", (x, 0, 0.208), (0.236, 0.46, 0.416), "Fired clay", 0.013, hearth)
    box("Firebox rear", (0, 0.170, 0.194), (0.41, 0.10, 0.388), "Stone", 0.016, hearth)
    box("Ash on the floor", (0, -0.025, 0.016), (0.40, 0.39, 0.030), "Ash bed", 0.009, hearth)
    # A barrel vault built out of wedge-shaped voussoirs. The opening stays hollow all the way to the coals.
    for i in range(11):
        a = i * math.pi / 11 + 0.009
        b = (i + 1) * math.pi / 11 - 0.009
        pts = [
            (r * math.cos(t), y, 0.124 + r * math.sin(t))
            for y in (-0.241, 0.137)
            for r, t in ((0.184, a), (0.261, a), (0.261, b), (0.184, b))
        ]
        brick = mesh(
            "Vault wedge",
            pts,
            [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)],
            "Stone",
            hearth,
        )
        metric_uv(brick)
    for side in (-1, 1):
        box(
            "Vault springing",
            (side * 0.222, -0.048, 0.061),
            (0.077, 0.384, 0.122),
            "Stone",
            0.006,
            hearth,
        )
    box("Hob slab", (0, 0, 0.422), (0.88, 0.49, 0.060), "Stone", 0.015, hearth)
    for i in range(3):
        rod(
            "Split firewood",
            (-0.097 + i * 0.089, -0.24, 0.052),
            (i * 0.05 - 0.083, 0.115, 0.076),
            0.024,
            "Bark",
            hearth,
        )
    # A bent bail with two trunnions, a domed lid and a rising, hollow spout on the existing kettle.
    x, y, z = -1.48, 1.04, 0.470
    lathe(
        "Kettle lid", (x, y, z), [(0.001, 0.187), (0.032, 0.185), (0.071, 0.176), (0.088, 0.165)], "Ink"
    )
    lathe(
        "Lid knob",
        (x, y, z + 0.184),
        [(0.009, 0), (0.013, 0.009), (0.011, 0.017), (0.001, 0.019)],
        "Walnut",
    )
    for s in (-1, 1):
        rod(
            "Handle trunnion",
            (x + s * 0.096, y, z + 0.124),
            (x + s * 0.118, y, z + 0.124),
            0.012,
            "Nickel",
        )
    points = [
        (x + 0.116 * math.cos(i * math.pi / 20), y, z + 0.124 + 0.125 * math.sin(i * math.pi / 20))
        for i in range(21)
    ]
    tube("Hinged kettle bail", points, 0.008, "Ink")
    # Reversed inner rings close the lip while leaving the mouth open.
    spout_points = [
        (x - 0.086, y - 0.025, z + 0.075),
        (x - 0.132, y - 0.033, z + 0.089),
        (x - 0.157, y - 0.04, z + 0.143),
        (x - 0.183, y - 0.044, z + 0.158),
    ]
    from mathutils import Vector

    vertices = []
    for j, r in ((0, 0.029), (1, 0.030), (2, 0.019), (3, 0.022), (3, 0.016), (2, 0.012), (1, 0.020)):
        axis = (Vector(spout_points[min(j + 1, 3)]) - Vector(spout_points[max(j - 1, 0)])).normalized()
        side = axis.cross(Vector((0, 1, 0))).normalized()
        other = axis.cross(side)
        for k in range(16):
            a = math.tau * k / 16
            vertices.append(
                tuple(Vector(spout_points[j]) + r * (side * math.cos(a) + other * math.sin(a)))
            )
    faces = [
        (j * 16 + k, j * 16 + (k + 1) % 16, (j + 1) * 16 + (k + 1) % 16, (j + 1) * 16 + k)
        for j in range(6)
        for k in range(16)
    ]
    mesh("Raised hollow kettle spout", vertices, faces, "Ink", smooth=True)


def folded_parcel(parent):
    for side in (-1, 1):
        x = side * 0.111
        for end in (-1, 1):
            tip = 0.21 + end * 0.009
            y = 0.21 + end * 0.082
            verts = [
                (x, y, 0.005),
                (x, y, 0.119),
                (x + side * 0.001, tip, 0.062),
                (x + side * 0.0035, 0.21 + end * 0.051, 0.068),
            ]
            mesh("Tucked end gusset", verts, [(0, 2, 3), (0, 3, 1), (1, 3, 2)], "Paper", parent)
    # Two complete turns of twine are held in tension around the sides and under the parcel.
    for across in (False, True):
        half = 0.114 if across else 0.086

        def point(t, z):
            return (t, 0.219, z) if across else (0.034, 0.21 + t, z)

        outline = [
            (-half + 0.007, 0.124),
            (half - 0.006, 0.124),
            (half, 0.119),
            (half, 0.007),
            (half - 0.006, 0.002),
            (-half + 0.006, 0.002),
            (-half, 0.007),
            (-half, 0.119),
            (-half + 0.007, 0.124),
        ]
        tube("Wrapped parcel string", [point(t, z) for t, z in outline], 0.00145, "Cord", parent, n=8)
    knot = (0.034, 0.219, 0.128)
    for sign in (-1, 1):
        path = []
        for i in range(25):
            a = math.tau * i / 24
            path.append(
                (
                    knot[0] + sign * 0.010 * (1 - math.cos(a)),
                    knot[1] + 0.005 * math.sin(a),
                    knot[2] + 0.004 * (1 - math.cos(a)) + 0.002 * math.sin(a),
                )
            )
        tube("Loop in the tied bow", path, 0.0014, "Cord", parent, n=8)
        tube(
            "Cut twine end",
            [knot, (0.034 + sign * 0.009, 0.209, 0.126), (0.034 + sign * 0.026, 0.202, 0.125)],
            0.0013,
            "Cord",
            parent,
            n=8,
        )


def opened_wrapper(parent):
    nx, ny = 24, 20
    vertices = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = 2 * i / nx - 1, 2 * j / ny - 1
            rim = max(abs(x), abs(y))
            crease = 0.005 * math.exp(-(((abs(x) - 0.62) / 0.055) ** 2)) * (abs(y) ** 1.5)
            lifted = max(0, (rim - 0.60) / 0.40) ** 2
            z = 0.013 + crease + lifted * (0.011 + 0.007 * math.sin(5 * x - 3 * y) + 0.015 * (x * y) ** 2)
            vertices.append((0.17 * x, 0.20 + 0.123 * y, z))
    faces = [
        (j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i)
        for j in range(ny)
        for i in range(nx)
    ]
    sheet = mesh("Creased unwrapped paper", vertices, faces, "Paper", parent, smooth=True)
    edge = sheet.modifiers.new("Paper edge", "SOLIDIFY")
    edge.thickness = 0.00055
