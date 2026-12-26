"""Timber lattice and paired, vented stone lamps on the lookout platform."""

import math

from harvest_mesh import Mesh


def fretwork():
    """Mortised rails with a repeating key pattern and a carved corner brace."""
    mesh = Mesh()
    for z in (0.0, -0.294):
        mesh.box("beam", (0, 0, z), (3.54, 0.092, 0.063))
        mesh.box("bronze", (0, -0.048, z + 0.011), (3.41, 0.008, 0.009))
    for j in range(-5, 6):
        x = j * 0.303
        mesh.box("lacquer", (x, 0, -0.15), (0.029, 0.047, 0.298))
        for sign in (-1, 1):
            mesh.box("lacquer", (x + sign * 0.065, 0, -0.148), (0.135, 0.048, 0.026))
            mesh.box("lacquer", (x + sign * 0.114, 0, -0.148 + sign * 0.046), (0.025, 0.048, 0.114))
            mesh.box("lacquer", (x + sign * 0.091, 0, -0.148 + sign * 0.094), (0.067, 0.048, 0.023))
        mesh.pole("bronze", (x, -0.021, -0.15), (x, -0.042, -0.15), 0.024, 0.016, 8)
    for sign in (-1, 1):
        mesh.pole("beam", (1.724 * sign, 0, -0.895), (1.02 * sign, 0, -0.291), 0.052, 0.044, 8)
        mesh.pole("lacquer", (1.687 * sign, 0, -0.69), (1.215 * sign, 0, -0.297), 0.026, 0.029, 8)
        for i in range(4):
            mesh.box("lacquer", ((1.625 - 0.092 * i) * sign, 0, -0.464 + 0.042 * i), (0.031, 0.063, 0.294 - 0.084 * i))
    return mesh.finish("Carved key fret and corner braces")


def lantern():
    """Hexagonal lamp body with paper screens, curved cap and a lotus finial."""
    mesh = Mesh()

    def stone(profile):
        mesh.lathe("stone", (0, 0, 0), profile, sides=6)

    stone(
        [
            (0.211, -0.019),
            (0.216, 0.043),
            (0.188, 0.053),
            (0.177, 0.103),
            (0.111, 0.133),
            (0.096, 0.158),
            (0.092, 0.432),
            (0.117, 0.47),
            (0.154, 0.49),
            (0.19, 0.545),
            (0.211, 0.557),
            (0.214, 0.598),
        ]
    )
    for j in range(6):
        a = j * math.tau / 6
        x, y = math.cos(a), math.sin(a)
        mesh.pole("beam", (0.166 * x, 0.166 * y, 0.599), (0.166 * x, 0.166 * y, 0.904), 0.016, sides=6)
        tangent = a + math.pi / 6
        u, v = math.cos(tangent), math.sin(tangent)
        mesh.box("amber", (0.131 * u, 0.131 * v, 0.752), (0.017, 0.164, 0.287), tangent)
        for sign in (-1, 1):
            mesh.pole(
                "lacquer",
                (0.144 * u, 0.144 * v, 0.832 + sign * 0.059),
                (0.144 * u - 0.054 * v, 0.144 * v + 0.054 * u, 0.832),
                0.007,
                sides=5,
            )
            mesh.pole(
                "lacquer",
                (0.144 * u, 0.144 * v, 0.832 + sign * 0.059),
                (0.144 * u + 0.054 * v, 0.144 * v - 0.054 * u, 0.832),
                0.007,
                sides=5,
            )
        mesh.pole("bronze", (0.14 * u, 0.14 * v, 0.596), (0.14 * u, 0.14 * v, 0.772), 0.009, sides=5)
        # Swept ribs of the cap.
        for start, end in (((0.29, 0.968), (0.194, 0.989)), ((0.194, 0.989), (0.079, 1.076))):
            mesh.pole(
                "bronze", (x * start[0], y * start[0], start[1]), (x * end[0], y * end[0], end[1]), 0.009, sides=5
            )
    stone(
        [(0.175, 0.895), (0.201, 0.929), (0.281, 0.918), (0.284, 0.957), (0.194, 0.989), (0.081, 1.071), (0.055, 1.12)]
    )
    mesh.lathe("bronze", (0, 0, 0), [(0.066, 1.109), (0.052, 1.135), (0.057, 1.172), (0.032, 1.207), (0.012, 1.248)])
    return mesh.finish("Hexagonal stone lamp with lotus finial")


def dress(farm, x, y, floor):
    for sign in (-1, 1):
        farm.put(fretwork, x, y + sign * 1.636, floor + 2.756, yaw=math.pi if sign > 0 else 0.0)
        farm.put(lantern, x + sign * 1.268, y - 1.551, floor + 0.42, yaw=sign * math.pi / 6)
