"""Food travelling from Earth to Cangyun. The seams, kernels, torn ends
and curved printing belong to the geometry, including the reverse side.
"""

from math import cos, sin, tau

from geometry import Model

FLAVOURS = ("warmred", "turquoise", "sienna", "vermillion")


def pouch(mesh, origin, *, flavour=0, yaw=0, size=1, noodles=False):
    # Rest on the broad unprinted panel. The pinch at the two crimped
    # ends and the pillow in the centre change the highlights as we pass.
    x, y, z = origin
    ca, sa = cos(yaw), sin(yaw)
    w, d, h = (0.069, 0.084, 0.028) if noodles else (0.048, 0.091, 0.015)
    coat = "ink" if noodles else FLAVOURS[flavour]

    def place(u, v, side, dz=0):
        pinch = min(1, (1 - abs(v)) / 0.21)
        ridge = 0.0006 * sin(46 * u + 1.9 * side) * max(0, 1 - pinch * 1.7)
        thickness = h * (0.052 + 0.948 * pinch * (1 - 0.711 * abs(u) ** 3))
        a = w * u * (1 + 0.027 * cos(v * 6) + 0.042 * pinch)
        b = d * v + 0.00056 * sin(23 * u) * v**6
        c = (
            h * 1.02
            + side * thickness
            + ridge
            + 0.00057 * cos(14 * u + 6 * v) * pinch
            + dz
        )
        return (
            x + size * (a * ca - b * sa),
            y + size * (a * sa + b * ca),
            z + size * c,
        )

    # Front, back and narrow foil selvedges. Reuse the boundary vertices.
    strips = []
    for side in (1, -1):
        rows = []
        for j in range(21):
            v = j / 10 - 1
            row = [mesh.point(place(i / 8 - 1, v, side)) for i in range(17)]
            if rows:
                dye = "creamShell" if j in (4, 18) else "gold" if j in (2, 20) else coat
                low, high = (rows[-1], row) if side > 0 else (row, rows[-1])
                mesh.band(dye, low, high, smooth=True)
            rows.append(row)
        strips.append(
            rows[0][:-1]
            + [r[-1] for r in rows[:-1]]
            + rows[-1][:0:-1]
            + [r[0] for r in rows[::-1][:-1]]
        )
    mesh.join(coat, strips[1], strips[0])
    for v in (-0.95, 0.95):
        mesh.cable(
            coat,
            [place(i / 8 - 1, v, 1, 0.00049) for i in range(17)],
            size * 0.00057,
            sides=4,
        )
    if noodles:
        for j in range(5):
            mesh.cable(
                "gold",
                [
                    place(
                        -0.42 + i * 0.07,
                        0.04 * (j - 2) + 0.097 * sin(i * 1.23),
                        1,
                        0.00091,
                    )
                    for i in range(13)
                ],
                size * 0.00123,
                sides=5,
            )
    else:
        for k in range(3):
            mesh.cable(
                "gold",
                [
                    place(
                        (k - 1) * 0.23 + 0.093 * sin(i * 1.32),
                        -0.361 + i * 0.073,
                        1,
                        0.00078,
                    )
                    for i in range(11)
                ],
                size * 0.0016,
                sides=5,
            )
    mesh.cable(
        "creamShell",
        [
            place(0.67 * cos(i * tau / 38), 0.463 * sin(i * tau / 38), 1, 0.00081)
            for i in range(38)
        ],
        size * 0.00107,
        sides=5,
        closed=True,
    )


def offered(label, palm, *, flavour=0, noodles=False):
    """Orient the base along the palm. Solve the offset using the high
    points of the hand and the low points of the inflated wrapper."""
    m = Model(label)
    pouch(m, (0, 0, 0), flavour=flavour, noodles=noodles)
    # Local +X is the palm normal. The thumb points off the narrow
    # edge. Solve the tilt against both surfaces in the shared YZ plane.
    # The wrapper flexes slightly at the ends under its own weight.
    from math import hypot

    import numpy as np
    from mathutils.bvhtree import BVHTree

    along, across = -0.067, 0.016
    points = [
        (z - 0.0024 * (y / 0.091) ** 2, y + along, -x + across) for x, y, z in m.points
    ]
    hand = BVHTree.FromPolygons(palm.points, palm.faces)
    shell = BVHTree.FromPolygons(points, m.faces)
    constraints = []
    for target, source, sign in ((hand, points, 1), (shell, palm.points, -1)):
        for x, y, z in source:
            hit = target.ray_cast((0.19 * sign, y, z), (-sign, 0, 0), 0.38)[0]
            if hit is not None:
                constraints.append((sign * (hit.x - x), y - along, z - across))
    if not constraints:
        raise ValueError(f"No support for {label}")
    deficit, u, v = np.asarray(constraints).T
    # Minimise the height of the centre with a bounded angular search.
    # This puts weight on opposing fingers instead of balancing on the thumb.
    tilt = roll = 0.0
    for scale in (0.08, 0.016, 0.0032, 0.00064):
        bottom, tilt, roll = min(
            (np.max(deficit - a * u - b * v), a, b)
            for a in (tilt + scale * k for k in range(-4, 5))
            for b in (roll + scale * j for j in range(-4, 5))
            if hypot(a, b) < 0.32
        )
    m.points = [
        (x + bottom + 0.00048 + tilt * (y - along) + roll * (z - across), y, z)
        for x, y, z in points
    ]
    fitted = BVHTree.FromPolygons(m.points, m.faces)
    if hand.overlap(fitted):
        raise ValueError(f"Crossed foil at {label}")
    return m


def caddy(m, xyz, rng, *, scale=1):
    x, y, z = xyz
    r = scale * rng.uniform(0.099, 0.132)
    glaze = rng.choice(("ceramic", "celadon", "porcelain", "pearlGlaze"))
    m.lathe(
        glaze,
        xyz,
        [
            (r * a, r * b)
            for a, b in (
                (0.63, 0),
                (0.64, 0.097),
                (0.741, 0.131),
                (1, 1.07),
                (0.991, 1.333),
                (0.771, 1.534),
                (0.687, 1.557),
                (0.681, 1.713),
            )
        ],
        sides=18,
    )
    m.hoop("gold", (x, y, z + r * 1.23), r * 1.006, r * 0.021, sides=18)
    m.lathe(
        "walnut",
        (x, y, z + 1.691 * r),
        [
            (0.73 * r, 0),
            (0.74 * r, 0.121 * r),
            (0.271 * r, 0.174 * r),
            (0.159 * r, 0.241 * r),
        ],
        sides=16,
    )
    m.box(
        "oldLinen", (x - r * 0.967, y, z + r * 0.854), (r * 0.079, r * 0.494, r * 0.718)
    )
    for i in range(3):
        m.box(
            "ink",
            (x - r * 1.011, y, z + r * (0.631 + 0.183 * i)),
            (r * 0.011, r * rng.uniform(0.13, 0.31), r * 0.051),
        )
