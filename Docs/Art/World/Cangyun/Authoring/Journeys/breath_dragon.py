"""A coiled golden spirit. The throat, jaw and barbels pivot on the moving
skull, while the ribs and the four clawed limbs turn together about the core.
"""

from math import cos, pi, sin, tau

from mathutils import Matrix, Vector

from geometry import Model
from movement import bind, joint

CENTRE = Vector((5.067, 21.81, 11.06))
UP = Vector((0, 0, 1))
ZERO = (0, 0, 0)
END = 19
YAW = 0.37
FACING = Matrix.Rotation(YAW, 3, "Z")


def vertebra(t):
    a = 1.941 - 11.87 * t
    r = 0.91 + 0.073 * sin(6.3 * t) - 0.61 * t**4
    return CENTRE + Vector((r * cos(a), r * sin(a), 0.55 - 1.317 * t + 0.083 * sin(5 * a) * sin(pi * t)))


def radius(t):
    return 0.113 * (1 - 0.931 * t**2.77)


def frame(t):
    tangent = (vertebra(t + 0.00037) - vertebra(t - 0.00037)).normalized()
    side = tangent.cross(UP).normalized()
    normal = side.cross(tangent)
    return tangent, side, normal


def bands(mesh):
    # Each row alternates the centre of the shingled scales. The
    # dorsal ridge follows the body, even over the rise at the shoulder.
    previous = None
    for j in range(325):
        t = j / 324
        p, r = vertebra(t), radius(t)
        _, side, normal = frame(t)
        row = []
        for k in range(26):
            a = tau * k / 26
            q = p + r * (side * cos(a) + normal * sin(a))
            row.append(mesh.point(q))
        if previous:
            for k in range(26):
                mesh.smooth.append(len(mesh.faces))
                mesh.face("ormolu" if k < 15 else "gold", previous[k - 1], previous[k], row[k], row[k - 1])
        previous = row
    for j in range(189):
        t = (j + 0.47) / 189
        p, r = vertebra(t), radius(t)
        axis, side, normal = frame(t)
        if j % 2 == 0:
            sweep = 0.81 + 0.19 * cos(13 * t) + 0.123 * sin(11.473 * j)
            root = p + normal * (r * 0.893)
            mesh.cable(
                "gilt",
                [
                    root,
                    root + normal * r * 0.767 * sweep + axis * r * 0.637,
                    root
                    + normal * r * 1.187 * sweep
                    + axis * r * (1.217 + 0.287 * sweep)
                    + side * r * 0.157 * sin(21 * t),
                ],
                r * 0.251,
                end_radius=r * 0.031,
                sides=6,
            )
        for k in range(11):
            theta = (k + 0.5 * (j % 2)) * tau / 11
            tangent = normal * cos(theta) - side * sin(theta)
            rise = side * cos(theta) + normal * sin(theta)
            origin = p + rise * (r * 0.971)
            prev = None
            for u, w in ((-0.181, 0.241), (0.117, 0.297), (0.303, 0.211), (0.436, 0.037)):
                row = [
                    mesh.point(
                        origin + r * (u * axis + v * w * tangent + (0.086 - 0.117 * abs(v) + 0.117 * u) * rise)
                    )
                    for v in (-1, -0.41, 0, 0.41, 1)
                ]
                # A dark root at the buried edge, then a lit ridge on
                # the exposed end. The tint advances with each scale.
                phase = 0.87 + 0.117 * sin(2.413 * j + k * 3.331)
                for n, idx in enumerate(row):
                    glow = (1 - 0.046 * abs(n - 2)) * phase
                    pigment = (
                        (0.343 + 0.413 * u, 0.126 + 0.274 * u, 0.031 + 0.079 * u)
                        if k < 6
                        else (0.761, 0.549, 0.201)
                    )
                    mesh.paint[idx] = (*(value * glow for value in pigment), 0.71 if u < 0 else 0.43)
                if prev:
                    mesh.band("gold" if k >= 6 else "ormolu", prev, row, smooth=True)
                prev = row
        if j in range(2, 175, 4):
            start = p - 0.85 * r * normal
            mesh.cable(
                "gilt",
                [
                    start + side * r * v * 0.79 - normal * r * (0.229 - 0.571 * v * v)
                    for v in (-1, -0.57, 0, 0.57, 1)
                ],
                0.0047,
                sides=4,
            )
    # Split, tapering fin at the end of the coil.
    v, s, n = frame(1.0)
    for i in range(-3, 4):
        root = vertebra(0.983)
        tip = vertebra(1.0) + v * 0.163 + n * (i * 0.021) + s * (i * i * 0.011)
        mesh.cable(
            "gilt" if i % 2 else "gold",
            [root, vertebra(1.0) + n * (i * 0.01), tip, tip + v * 0.127 + n * 0.071],
            0.017,
            end_radius=0.00091,
            sides=6,
        )


def paw(mesh, t, side):
    origin = vertebra(t)
    axis, u, v = frame(t)
    cross = side * u
    elbow = origin + 0.246 * cross + 0.103 * axis - 0.124 * v
    wrist = elbow - 0.216 * axis + 0.147 * cross - 0.137 * v
    heel = wrist - 0.117 * axis - 0.041 * v
    mesh.cable("gold", [origin, elbow, wrist, heel], 0.056, end_radius=0.033, sides=12)
    mesh.cushion("ormolu", heel, (0.073, 0.067, 0.039), loops=7, sides=12)
    for i in range(-2, 3):
        direction = -axis * cos(i * 0.61) + cross * sin(i * 0.61)
        base = heel + direction * 0.041
        knuckle = base + direction * 0.074
        tip = knuckle + direction * 0.031 - v * 0.049
        mesh.cable("ormolu", [base, knuckle, tip], 0.019, end_radius=0.011, sides=9)
        mesh.cable(
            "enamel",
            [tip, tip - v * 0.029, tip - direction * 0.032 - v * 0.039],
            0.013,
            end_radius=0.00087,
            sides=7,
        )
    for j in range(4):
        tip = elbow + v * (0.071 + 0.039 * j) + axis * (0.287 - j * 0.021)
        mesh.cable("gilt", [elbow, elbow + axis * 0.107 + v * 0.03, tip], 0.009, end_radius=0.0009, sides=6)


def local(x, y, z):
    return vertebra(0) + FACING @ Vector((x, y, z))


def head(mesh, side):
    def pt(x, y, z):
        return local(x, side * y, z)

    # Brow and cheek meet the main skull. Keep a narrow dark rim visible
    # around the iris under the upswept brow.
    mesh.cushion("ink", pt(-0.177, 0.142, 0.029), (0.073, 0.038, 0.059), loops=9, sides=21, yaw=YAW)
    mesh.cushion("emberGaze", pt(-0.193, 0.163, 0.031), (0.054, 0.023, 0.041), loops=9, sides=19, yaw=YAW)
    mesh.cushion("ink", pt(-0.202, 0.184, 0.031), (0.011, 0.006, 0.036), loops=7, sides=13, yaw=YAW)
    mesh.cushion("moonstone", pt(-0.219, 0.179, 0.049), (0.009, 0.005, 0.009), loops=5, sides=10)
    mesh.cable(
        "ormolu",
        [pt(-0.253, 0.107, 0.059), pt(-0.187, 0.159, 0.09), pt(-0.073, 0.216, 0.133), pt(0.091, 0.247, 0.21)],
        0.037,
        end_radius=0.004,
        sides=11,
    )
    mesh.cushion("blackSteel", pt(-0.383, 0.068, 0.011), (0.037, 0.021, 0.019), loops=9, sides=15, yaw=YAW)
    mesh.cable(
        "bronze",
        [
            pt(-0.421, 0.07, -0.007),
            pt(-0.411, 0.079, 0.021),
            pt(-0.387, 0.071, 0.037),
            pt(-0.351, 0.071, 0.029),
        ],
        0.011,
        end_radius=0.005,
    )
    # The upper lip carries the teeth. The canines sit a little
    # farther out than the lower jaw so that it can close between them.
    lip = [
        pt(-0.429, 0, -0.066),
        pt(-0.412, 0.063, -0.069),
        pt(-0.388, 0.077, -0.077),
        pt(-0.304, 0.099, -0.086),
        pt(-0.224, 0.107, -0.084),
        pt(-0.143, 0.117, -0.061),
        pt(-0.084, 0.137, -0.033),
    ]
    mesh.cable("gold", lip, 0.024, end_radius=0.029, sides=13)
    mesh.cable("bronze", [p - 0.023 * UP for p in lip[:-1]], 0.0051, end_radius=0.0037, sides=7)
    for n in range(5):
        q = pt(-0.389 + 0.05 * n, 0.079 + 0.0077 * n, -0.076 - 0.01 * sin(n * pi / 4))
        mesh.put(
            "enamel",
            q,
            (0.087, 0.19 * side, -1),
            [
                (0.013, -0.007),
                (0.016, 0.011),
                (0.012, 0.031),
                (0.0051, 0.041 if n else 0.059),
                (0.0011, 0.049 if n else 0.079),
            ],
            sides=11,
        )
    for j in range(5):
        t = j / 4
        mesh.cable(
            "ormolu" if j % 2 else "gold",
            [
                pt(-0.216 + 0.026 * t, 0.12, -0.047),
                pt(-0.169 + 0.022 * t, 0.149, -0.033 - 0.031 * t),
                pt(-0.117, 0.169, -0.017 - 0.047 * t),
                pt(-0.041, 0.176, 0.041 - 0.093 * t),
                pt(0.071 - 0.063 * t, 0.147, 0.107 - 0.169 * t),
            ],
            0.009,
            end_radius=0.0021,
            sides=7,
        )
    mesh.cable(
        "bronze",
        [
            pt(-0.247, 0.141, 0.016),
            pt(-0.208, 0.178, -0.011),
            pt(-0.164, 0.177, -0.017),
            pt(-0.113, 0.171, 0.016),
        ],
        0.0079,
        end_radius=0.0041,
        sides=8,
    )
    antler = [
        pt(-0.013, 0.096, 0.117),
        pt(0.076, 0.141, 0.267),
        pt(0.138, 0.173, 0.371),
        pt(0.327, 0.197, 0.467),
        pt(0.416, 0.183, 0.574),
    ]
    mesh.cable("ormolu", antler, 0.047, end_radius=0.003, sides=12)
    for j in range(1, 4):
        stem = antler[j]
        mesh.cable(
            "gold",
            [stem, stem + Vector((-0.017, 0.041 * side, 0.076)), stem + Vector((-0.11, 0.073 * side, 0.126))],
            0.021,
            end_radius=0.003,
            sides=9,
        )
    for j in range(23):
        t = j / 22
        q = pt(-0.151 + 0.153 * t, 0.094 + 0.021 * sin(5 * t), -0.101 + 0.227 * t)
        a = pt(0.153, 0.197 + 0.047 * sin(9 * t), -0.14 + 0.41 * t)
        tip = pt(
            0.211 + 0.193 * sin(pi * t) + 0.053 * sin(j * 4.1),
            0.193 + 0.091 * sin(9 * t) + 0.027 * sin(j * 5.7),
            -0.183 + 0.51 * t + 0.017 * sin(j * 3.4),
        )
        mesh.cable(
            "gilt" if j % 4 == 1 else "gold",
            [q, q.lerp(a, 0.54) + UP * 0.041, a, tip],
            0.0117 + 0.003 * cos(j * 2.9),
            end_radius=0.00087,
            sides=6,
        )


def lower_face(m):
    """Both ascending rami pass through the pivot, so the hinge stays
    inside the cheek as the lower jaw and tongue follow the breath.
    """
    m.cushion("gold", local(-0.283, 0, -0.164), (0.151, 0.095, 0.036), loops=11, sides=29, yaw=YAW)
    m.cushion("oxblood", local(-0.289, 0, -0.142), (0.128, 0.077, 0.018), loops=10, sides=26, yaw=YAW)
    m.cushion("plum", local(-0.278, 0, -0.137), (0.103, 0.053, 0.017), loops=8, sides=22, yaw=YAW)
    for side in (-1, 1):

        def at(x, y, z, side=side):
            return local(x, side * y, z)

        m.cushion("bronze", at(-0.124, 0.076, -0.102), (0.052, 0.043, 0.049), loops=10, sides=20, yaw=YAW)
        m.cable(
            "gold",
            [
                at(-0.112, 0.079, -0.079),
                at(-0.143, 0.081, -0.118),
                at(-0.177, 0.078, -0.151),
                at(-0.247, 0.067, -0.164),
                at(-0.331, 0.051, -0.166),
            ],
            0.041,
            end_radius=0.021,
            sides=13,
        )
        m.cable(
            "bronze",
            [
                at(-0.143, 0.111, -0.123),
                at(-0.187, 0.107, -0.153),
                at(-0.271, 0.093, -0.155),
                at(-0.36, 0.069, -0.152),
                at(-0.403, 0.037, -0.147),
                at(-0.421, 0, -0.146),
            ],
            0.009,
            end_radius=0.0037,
            sides=7,
        )
        for j in range(4):
            q = at(-0.205 - 0.043 * j, 0.078 - 0.003 * j, -0.149)
            m.put(
                "enamel",
                q,
                (0.021, -0.037 * side, 1),
                [(0.011, 0), (0.008, 0.021), (0.001, 0.037 if j else 0.041)],
                sides=9,
            )
    for i in range(-6, 7):
        w = abs(i) / 6
        reach = 0.184 * (1 - 0.55 * w) + 0.031 * cos(3.1 * i)
        hair = []
        for j in range(16):
            t = j / 15
            hair.append(
                local(
                    -0.336 + 0.076 * t + 0.083 * t * t + 0.017 * sin(t * 6 + i) * t,
                    0.011 * i * (1 + 0.8 * t) + 0.011 * t * sin(5 * t + i),
                    -0.183 - reach * t + 0.029 * t * t * sin(i + t * 5),
                )
            )
        m.cable("ormolu" if i % 3 else "gold", hair, 0.008 - 0.002 * w, end_radius=0.00067, sides=6)


def face(axis):
    m = Model("Golden dragon | antlers and muzzle")
    m.cushion("gold", local(-0.083, 0, 0), (0.207, 0.176, 0.159), loops=16, sides=36, yaw=YAW)
    m.cushion("ormolu", local(-0.279, 0, -0.039), (0.163, 0.114, 0.089), loops=12, sides=25, yaw=YAW)
    m.cushion("ink", local(-0.278, 0, -0.109), (0.138, 0.071, 0.011), loops=9, sides=17, yaw=YAW)
    neck = joint(
        "Golden dragon | turn",
        vertebra(0),
        [
            (0, ZERO, ZERO),
            (7, ZERO, ZERO),
            (8.73, ZERO, (0.027, 0.119, 0.277)),
            (10.16, ZERO, (0.093, 0.227, 0.413)),
            (11.7, ZERO, (-0.073, -0.281, 0.417)),
            (13.3, ZERO, (0.023, -0.057, 0.177)),
            (15.21, ZERO, (0, 0.171, -0.113)),
            (17.91, ZERO, (0.03, 0.117, 0.311)),
            (19, ZERO, (0, 0.037, 0.297)),
        ],
        parent=axis,
    )
    for side in (-1, 1):
        head(m, side)
        start = local(-0.392, 0.081 * side, -0.059)
        b = Model(f"Golden dragon | whiskers {side}")
        for i in range(3):
            path = []
            for j in range(54):
                t = j / 53
                path.append(
                    start
                    + FACING
                    @ Vector(
                        (
                            0.614 * t**2 - 0.277 * sin((3.51 + 0.12 * i) * t),
                            side * ((0.637 + 0.057 * i) * t + 0.151 * sin(pi * t)),
                            (0.081 * i - 0.291) * t
                            - 0.093 * sin(t * pi) ** 2
                            + 0.081 * sin(10.1 * t + side + 0.4 * i) * t,
                        )
                    )
                )
            b.cable(
                "gold" if i == 1 else "ormolu", path, 0.0059 if i == 1 else 0.0037, end_radius=0.00061, sides=7
            )
        whisker = joint(
            f"Golden dragon | whisker {side}",
            start,
            [(0, ZERO, ZERO), (7, ZERO, ZERO)]
            + [
                (
                    7 + j * 0.25,
                    ZERO,
                    (
                        side * 0.069 * sin(j * 0.537),
                        0.043 * sin(0.713 * j + 0.31 * side),
                        0.047 * sin(j * 0.371),
                    ),
                )
                for j in range(1, 49)
            ],
            parent=neck,
        )
        bind(b.build(), whisker)
    bind(m.build(), neck)
    jaw = Model("Golden dragon | open jaw")
    lower_face(jaw)
    lower = joint(
        "Golden dragon | breath",
        local(-0.123, 0, -0.107),
        [
            (s, ZERO, (0, a, 0))
            for s, a in (
                (0, 0),
                (7, 0),
                (9.23, -0.171),
                (10.73, -0.038),
                (11.31, -0.371),
                (13.11, -0.057),
                (14.731, -0.411),
                (16.19, -0.177),
                (18.71, 0),
                (19, 0),
            )
        ],
        parent=neck,
    )
    bind(jaw.build(), lower)


def coil():
    body = Model("Golden dragon | dorsal ridges and claws")
    bands(body)
    for t in (0.077, 0.497):
        for side in (-1, 1):
            paw(body, t, side)
    axis = joint(
        "Golden dragon | coil",
        CENTRE,
        [
            (0, ZERO, ZERO),
            (7, ZERO, ZERO),
            (8.67, (0.031, 0.04, 0.11), (0.063, 0.021, -0.17)),
            (10.67, (0, 0, 0.23), (0.11, -0.077, -0.31)),
            (12.31, (0, 0, 0.11), (0.014, 0.061, 0.19)),
            (15.31, (0, 0, 0.149), (-0.033, 0.014, 0.46)),
            (17.07, (0, 0, 0.093), (0.023, -0.067, 0.211)),
            (19, ZERO, ZERO),
        ],
    )
    bind(body.build(), axis)
    face(axis)
    return axis
