"""Closed food surfaces for the three dishes. Work in the plate's local metres."""

import math

import numpy as np
import wanqing_jus as jus
from blender_occlusion import occlusion
from mathutils.bvhtree import BVHTree
from surface_image import chart, glaze
from wanqing_lacquer import centre_grid
from wanqing_mesh import points
from wanqing_pottery import SEGMENTS, base
from workshop import mesh

SAUCE_RADIUS = .057
LEVEL = float(base(SAUCE_RADIUS, 0.)) + .00035


POOL_CHART = .118


def serving(plate):
    return [obj for obj in plate.children if obj.type == "MESH" and not obj.name.startswith(("Wheel thrown", "Cobalt slip"))]


def shadow(plate):
    """Sample hemispheres from the liquid, in metres after accounting for the oval platter."""
    tree = surface_tree(serving(plate), scale=plate.scale)
    side = 96
    line = (np.arange(side) + .5) / side
    u, v = centre_grid(side, side)
    x, y = np.broadcast_arrays((u - .5) * POOL_CHART, (v - .5) * POOL_CHART)
    samples = np.column_stack((x.ravel(), y.ravel(), np.full(side * side, LEVEL))) * plate.scale
    normals = np.broadcast_to((0., 0., 1.), samples.shape)
    shade = occlusion(tree, samples, normals, radius=.11, offset=.00035, count=32).reshape(side, side)
    full = centre_grid(jus.SIZE, jus.SIZE)[0].ravel()
    rows = np.stack([np.interp(full, line, row) for row in shade])
    return np.column_stack([np.interp(full, line, column) for column in rows.T])


def sauce(plate, name):
    """Pour after plating so the highlights and shadow follow the actual serving."""
    profile = []
    for r in (.007, .018, .032, .042, .054, SAUCE_RADIUS):
        profile.append((r, float(base(r, 0.)) + .000063))
    profile.extend(((.057, LEVEL + .00012), (.0568, LEVEL + .00027), (.056, LEVEL),
                    (.054, LEVEL - .000046), (.05, LEVEL), (.033, LEVEL), (.01, LEVEL)))
    theta = np.arange(SEGMENTS) * (math.tau / SEGMENTS)
    grid = np.array([np.stack((r * np.cos(theta), r * np.sin(theta), np.full_like(theta, z)), axis=1)
                     for r, z in profile])
    colour, height, roughness = jus.surface(name, shadow(plate))
    finish = glaze(name, colour, roughness, height=height, repeat=False)
    pool = skin("Soy pool", grid, finish, plate)
    return chart(pool, .5 + grid.reshape(-1, 3)[:, :2] / POOL_CHART, "Pool")


def skin(name, grid, finish, plate, uv=None, *, caps=None):
    """A continuous, capped sweep. Split the wrap in UVs only."""
    rows, count, _ = grid.shape
    indices = np.arange(rows * count).reshape(rows, count)
    after = np.roll(indices, -1, axis=1)
    quads = np.stack((indices[:-1], after[:-1], after[1:], indices[1:]), axis=2)
    faces = quads.reshape(-1, 4).tolist() + [indices[0, ::-1].tolist(), indices[-1].tolist()]
    obj = mesh(name, grid.reshape(-1, 3), faces, finish, plate, smooth=True)
    for cap in obj.data.polygons[-2:]:
        cap.use_smooth = False
    if caps is not None and uv is None:
        raise ValueError(f"Missing surface chart around the caps of {name}")
    if uv is not None:
        u, v = uv
        s, t = np.meshgrid(u, v, indexing="ij")
        chart = np.stack((s, t), axis=-1)
        loops = np.stack((chart[:-1, :-1], chart[:-1, 1:], chart[1:, 1:], chart[1:, :-1]), axis=2)
        if caps is None:
            angle = math.tau * np.arange(count) / count
            cut = .5 + .12 * np.column_stack((np.cos(angle), np.sin(angle)))
            caps = (cut, cut)
        if np.shape(caps) != (2, count, 2):
            raise ValueError(f"Incomplete UV caps on {name}")
        data = np.vstack((loops.reshape(-1, 2), caps[0][::-1], caps[1]))
        layer = obj.data.uv_layers.new(name="Skin")
        layer.uv.foreach_set("vector", data.astype(np.float32).ravel())
    return obj


def interpolate(drawing, steps):
    """Uniform cubic B-spline through sections sketched in millimetres."""
    points = np.array(drawing, dtype=float) * .001
    controls = np.vstack((points[0], points[0], points, points[-1], points[-1]))
    t = np.linspace(0, 1, steps, endpoint=False)
    weights = np.stack(((1 - t) ** 3, 4 - 6 * t ** 2 + 3 * t ** 3,
                        1 + 3 * t + 3 * t ** 2 - 3 * t ** 3, t ** 3), axis=1) / 6
    spans = np.lib.stride_tricks.sliding_window_view(controls, 4, axis=0)
    result = np.einsum("ij,abj->aib", weights, spans)
    return np.vstack((result.reshape(-1, points.shape[1]), points[-1]))


def carve(plate, name, finish, sections, *, sides=32, steps=4, deform=None, repeats=2):
    """Each section specifies a centre, half width across the spine and half height."""
    line = interpolate(sections, steps)
    x, y, z, width, depth = line.T
    dx, dy = np.gradient(x), np.gradient(y)
    norm = np.hypot(dx, dy)
    chord = line[-1, :2] - line[0, :2]
    if norm.min() <= 1.e-10 or np.linalg.norm(chord) <= 1.e-10 or min(width.min(), depth.min()) <= 0:
        raise ValueError(f"Collapsed section on {name}")
    # Ease the frame towards the common chord. A fully normal section can
    # double back where the joint bends more tightly than its own width.
    tangent = .44 * np.stack((dx / norm, dy / norm)) + .56 * (chord / np.linalg.norm(chord))[:, None]
    dx, dy = tangent
    norm = np.hypot(dx, dy)
    theta = np.arange(sides) * math.tau / sides
    span = width[:, None] * np.sin(theta)
    px = x[:, None] - (dy / norm)[:, None] * span
    py = y[:, None] + (dx / norm)[:, None] * span
    pz = z[:, None] - depth[:, None] * np.cos(theta)
    if deform:
        deform(px, py, pz, theta)
    # Where the dish supports the weight of the food, the underside flattens into the sauce.
    pz = np.maximum(pz, base(px, py) + .000089)
    grid = np.stack((px, py, pz), axis=-1)
    length = np.r_[0., np.cumsum(np.linalg.norm(np.diff(line[:, :3], axis=0), axis=1))]
    uv = (length / .076, np.linspace(0., repeats, sides + 1))
    return skin(name, grid, finish, plate, uv)


def triangles(piece):
    """Transform a direct child into the plate's coordinates before moving the platter to the table."""
    piece.data.calc_loop_triangles()
    indices = np.empty((len(piece.data.loop_triangles), 3), np.int32)
    piece.data.loop_triangles.foreach_get("vertices", indices.ravel())
    basis = np.asarray(piece.matrix_basis)
    return (points(piece.data) @ basis[:3, :3].T + basis[:3, 3])[indices]


def surface_tree(pieces, scale=1.):
    data = np.concatenate([triangles(piece) for piece in pieces]) * scale
    index = np.arange(len(data) * 3).reshape(-1, 3)
    return BVHTree.FromPolygons(data.reshape(-1, 3).tolist(), index.tolist(), all_triangles=True)


def upper_surface(*pieces):
    """Sample the final triangulated skin. Trimmings follow the same ribs as the rendered dish."""
    tree = surface_tree(pieces)

    def hit(x, y):
        point = tree.ray_cast((x, y, .12), (0., 0., -1.))[0]
        if point is None:
            raise ValueError(f"Unsupported garnish at {x:.5f}, {y:.5f}")
        return point.z

    return hit
