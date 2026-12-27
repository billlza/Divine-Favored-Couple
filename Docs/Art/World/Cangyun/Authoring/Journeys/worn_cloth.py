"""Danyun's worn outer layer and loose threads. The darker lining stays
closed under each split. All work here is in the corresponding bone's rest frame.
"""

from math import sin, cos, exp, pi
from random import Random
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
from geometry import Model, OVERLAY
from felines import rigid
from garment import smooth

CLOTH = {"oldLinen", "fadedIndigo", "iceSilk", "seaThread", "linen"}


def patch(m, surface, x, z, w, slope, height, rng):
    """Place each thread on the nearest fold along its own line of sight."""

    def point(u, v):
        wave = sin(pi * u)
        dx = w * (u - 0.5)
        dz = slope * dx + wave * (0.0023 * sin(u * 13.031) + 0.0016 * sin(u * 31.73))
        h = z + dz + v * height * wave * (1 + 0.184 * sin(33.7 * u))
        hit = surface.ray_cast((x + dx, -0.87, h), (0, 1, 0), 1.33)[0]
        if hit is None:
            raise ValueError(f"Missed cloth surface at {x + dx:.3f}, {h:.3f}")
        return hit - Vector((0, 0.00178 + 0.00048 * abs(v), 0))

    last = None
    for i in range(27):
        u = 0.026 + 0.948 * i / 26
        row = [m.point(point(u, v)) for v in (-1.18, -0.93, -0.51, 0.91, 1.17)]
        if last:
            m.band("fadedIndigo", last[:2], row[:2])
            m.band("ink", last[1:3], row[1:3])
            m.band("ebony", last[2:4], row[2:4])
            m.band("oldLinen", last[3:], row[3:])
        last = row
    for sign in (-1, 1):
        m.cable(
            "elm",
            [point(0.007 + 0.986 * j / 28, sign * 0.931) for j in range(29)],
            0.00091,
            sides=5,
            end_radius=0.00033,
        )
        for j in range(21):
            u = rng.uniform(0.063, 0.913)
            direction = rng.uniform(-0.037, 0.027)
            length = rng.uniform(0.13, 0.81)
            way = []
            for k in range(6):
                t = k / 5
                p = point(u + t * direction, sign * (1 - t * length))
                p.y -= 0.0043 * t
                way.append(p)
            m.cable("linen" if j % 4 else "fadedIndigo", way, 0.00053, sides=4, end_radius=0.000096)


def fray(part, slits):
    mesh = part.data
    surface = BVHTree.FromPolygons([v.co for v in mesh.vertices], [p.vertices[:] for p in mesh.polygons])
    wear = Model(part.name + " | loose threads")
    rng = Random(part.name)
    for seam in slits:
        patch(wear, surface, *seam, rng)
    rigid(wear, part.location, 0, 1, part.parent)


def damage(part, *, sleeve=False):
    mesh = part.data
    if sleeve:
        import bmesh

        cloth = bmesh.new()
        try:
            cloth.from_mesh(mesh)
            # Subdivide only the cloth, never the separate turned cuff
            # plugs. Splitting a 13-sided cap introduces collinear ears.
            plugs = {v for face in cloth.faces if len(face.verts) > 4 for v in face.verts}
            cloth_edges = [e for e in cloth.edges if not any(v in plugs for v in e.verts)]
            bmesh.ops.subdivide_edges(cloth, edges=cloth_edges, cuts=2, use_grid_fill=True)
            cloth.to_mesh(mesh)
        finally:
            cloth.free()
    ids = {v for p in mesh.polygons if mesh.materials[p.material_index].name in CLOTH for v in p.vertices}
    if not ids:
        raise ValueError("Missing captive robe on " + part.name)
    tint = mesh.color_attributes.get(OVERLAY)
    if not tint:
        tint = mesh.color_attributes.new(name=OVERLAY, domain="POINT", type="FLOAT_COLOR")
        tint.data.foreach_set("color", np.zeros(4 * len(tint.data), dtype=np.float32))
    mesh.color_attributes.active_color = tint
    for i in ids:
        v = mesh.vertices[i]
        x, y, z = v.co
        chip = 0.5 + 0.5 * sin(173 * x + 91 * y + 13 * z) * cos(63 * x - 87 * y + 17 * z)
        tear = 0.5 + 0.5 * sin(137 * x - 41 * y) * cos(211 * x + 23 * y)
        foot = 1 - smooth(0.041, 0.281, z)
        side = smooth(0.15, 0.331, abs(x))
        ground = 0.327 + 0.22 * cos(x * 42 - z * 19) * sin(23 * z + 44 * y)
        stain = 0.614 * exp(-(((x + 0.091) / 0.041) ** 2) - ((z - 0.821) / 0.139) ** 2)
        frayed = 0.56 * exp(-(((z - 0.952 + 0.364 * x) / 0.031) ** 2)) if not sleeve else 0.319
        wear = min(0.947, (ground + 0.524 * foot + 0.327 * side + frayed + stain + 0.184 * chip) * tear + 0.037)
        tint.data[i].color = (0.057 + 0.039 * chip, 0.023 + 0.031 * chip, 0.013 + 0.021 * chip, wear)
        if z < 0.161:
            v.co.z += 0.073 * tear**4 * (1 - smooth(0.037, 0.161, z))
            v.co.y += 0.024 * chip * foot
    mesh.update()


def tunic(pieces):
    for part in pieces:
        damage(part)
        if part.name == "Danyun":
            fray(
                part,
                (
                    (-0.039, 0.922, 0.084, 0.347, 0.0043),
                    (-0.031, 0.906, 0.061, 0.31, 0.0021),
                    (0.104, 0.809, 0.081, -0.743, 0.0067),
                    (-0.092, 0.698, 0.069, 0.421, 0.0051),
                ),
            )


def sleeves(upper, cuff):
    damage(upper, sleeve=True)
    damage(cuff, sleeve=True)
    # Resting arms have different reach on the two days. Fit the seams to
    # the real shoulder rather than painting them at a fixed world X.
    points = np.array([v.co for v in upper.data.vertices])
    x, _, z = points.mean(axis=0)
    s = 1 if x > 0 else -1
    fray(upper, ((x, z + 0.009, 0.113, 0.68 * s, 0.011), (x + 0.007 * s, z - 0.019, 0.083, 0.451 * s, 0.0047)))
