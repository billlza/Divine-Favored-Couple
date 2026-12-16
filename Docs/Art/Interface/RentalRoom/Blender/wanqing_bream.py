"""Braised bream with a scored flank, forked tail and curled ginger and scallion slivers."""

import math

import numpy as np
import wanqing_braise as braise
import wanqing_fins
from blender_occlusion import occlusion
from mathutils import Vector
from surface_image import coat, glaze
from wanqing_platter import (
    interpolate,
    serving,
    skin,
    surface_tree,
    triangles,
    upper_surface,
)
from wanqing_stack import landing, settle
from workshop import MAT, ellipsoid, material, tube


def finish():
    material("Gilt iris", (.492, .266, .076), .234, .083)
    material("Fried crust", (.16, .056, .019), .378)


def cheek(plate, surface):
    """A shallow socket, and the small lower lip at the tip of the curved jaw."""
    x, y = .0527, .0014
    z = surface(x, y)
    step = .00036
    normal = Vector((surface(x - step, y) - surface(x + step, y),
                     surface(x, y - step) - surface(x, y + step), 2 * step)).normalized()
    for name, radius, depth, rise, finish in (("Socket", .0046, .00142, -.00032, "Fried crust"),
                                              ("Bream eye", .00347, .00115, .00035, "Gilt iris"),
                                              ("Pupil", .00231, .00136, .00073, "Ink")):
        point = Vector((x, y, z)) + rise * normal
        part = ellipsoid(name, point, (radius, radius * 1.14, depth), finish, plate, 28, 14)
        part.rotation_euler = normal.to_track_quat("Z", "Y").to_euler()
    path = []
    for t in np.linspace(0., 1., 18):
        u, v = .0586 + .00832 * t, -.01552 + .00782 * t ** 1.64
        path.append((u, v, surface(u, v) - .000093))
    thickness = .000156 + .00039 * np.sin(np.linspace(0., math.pi, len(path)))
    tube("Mouth", path, thickness.tolist(), "Fried crust", plate, 7, guide=(0., 1., 0.))


def directions(rng):
    """Lay successive pinches across the preceding one to keep the tender tips from piling up."""
    for count, span, angle in ((14, .022, .92), (11, .019, -.82), (6, .016, .39)):
        for x in rng.permutation(np.linspace(-span, span, count)):
            yield x + rng.uniform(-.0016, .0016), rng.uniform(-.0068, .0077), angle + rng.uniform(-.42, .48)


def lay_strip(piece, support, grid):
    """Sections are contiguous rings with one common height correction at each station."""
    item = triangles(piece)
    rows, columns, _ = grid.shape
    indices = np.empty((len(item), 3), np.int32)
    piece.data.loop_triangles.foreach_get("vertices", indices.ravel())
    spans = np.minimum(indices.min(axis=1) // columns, rows - 2)
    rise = settle(landing(support, item, spans))
    grid[:, :, 2] += rise[:, None] + .000046
    piece.data.vertices.foreach_set("co", grid.astype(np.float32).ravel())
    piece.data.update()
    return triangles(piece)


def garnish(plate, body, surface):
    """Bridge the score lines with thin, curled cuts of spring onion, ginger and chilli."""
    rng = np.random.default_rng(772)
    support = triangles(body)
    colour, roughness, relief = braise.slivers()
    dressing = glaze("Aromatics", colour, roughness, height=relief, repeat=False)
    for i, (x, y, az) in enumerate(directions(rng)):
        width = rng.uniform(.00052, .00116)
        length = rng.uniform(.0077, .0127)
        curl = rng.uniform(.00034, .00146)
        turn = rng.uniform(-.0031, .004)
        t = np.linspace(-1., 1., 15)
        s = t * length
        sweep = t ** 2 * turn
        a = x + s * math.cos(az) - sweep * math.sin(az)
        b = y + s * math.sin(az) + sweep * math.cos(az)
        h = np.array([surface(u, v) for u, v in zip(a, b, strict=True)])
        z = np.polyval(np.polyfit(t, h, 2), t) + curl * t ** 2 * (1. + .78 * t)
        roll = (rng.uniform(-.47, .47) + rng.uniform(-.87, .97) * t)[:, None]
        side = np.array([-.74, .74, 1., 1., .74, -.74, -1., -1.])
        wall = np.array([-1., -1., -.64, .64, 1., 1., .64, -.64])
        taper = 1. - t * .189 - .204 * t ** 6 + .068 * np.sin(9.14 * t + .61 * i)
        across = side * width * taper[:, None]
        depth = wall * .000184
        span = across * np.cos(roll) - depth * np.sin(roll)
        lift = across * np.sin(roll) + depth * np.cos(roll)
        grid = np.stack((a[:, None] - span * math.sin(az), b[:, None] + span * math.cos(az), z[:, None] + lift), axis=2)
        lane = (0, 1, 2, 3, 1)[i % 5]
        u = .5 + (.419 + .038 * math.sin(i * 1.83)) * t
        v = (lane + np.linspace(.1, .9, len(side) + 1)) / len(braise.AROMATICS)
        cut = (lane + .209 + .064 * wall) / len(braise.AROMATICS)
        ends = tuple(np.column_stack((end + .013 * side, cut)) for end in (.021, .979))
        piece = skin("Slivered aromatics", grid, dressing, plate, (u, v), caps=ends)
        support = np.concatenate((support, lay_strip(piece, support, grid)))


def dressing_shadow(plate, body, grid, u, size):
    """Sample the actual overlying fins, slivers and cheek from the unwrapped upper flank."""
    objects = [obj for obj in serving(plate) if obj != body]
    tree = surface_tree(objects, scale=plate.scale)
    # The seam is on the underside. Stay inside the X range of the mesh
    # to avoid duplicate points around the end caps.
    column = np.linspace(u[0], u[-1], 224)
    row = np.linspace(.175, .825, 173)
    points = np.empty((len(row), len(column), 3))
    meridians = np.arange(grid.shape[1]) / grid.shape[1]
    for i in range(3):
        bands = np.array([np.interp(column, u, values) for values in grid[:, :, i].T])
        points[:, :, i] = np.array([np.interp(row, meridians, band) for band in bands.T]).T
    points *= plate.scale
    around, along = np.gradient(points, axis=(0, 1))
    normals = np.cross(around, along)
    normals /= np.linalg.norm(normals, axis=2, keepdims=True)
    shade = occlusion(tree, points.reshape(-1, 3), normals.reshape(-1, 3), radius=.037, offset=.000039, count=48)
    shade = shade.reshape(len(row), len(column))
    texels = (np.arange(size) + .5) / size
    bands = np.array([np.interp(texels, column, line, left=0., right=0.) for line in shade])
    return np.array([np.interp(texels, row, line, left=0., right=0.) for line in bands.T]).T


def serve(plate):
    line = interpolate(braise.PROFILE, 8)
    grid, u = braise.flank(line, 72)
    colour, roughness, relief = braise.fin()
    coat(MAT["Fin"], colour, roughness, height=relief, repeat=False)
    v = np.linspace(0., 1., grid.shape[1] + 1)
    angle = v[:-1] * math.tau
    ends = tuple(np.column_stack((end + .002 * np.cos(angle), .5 + .01 * np.sin(angle))) for end in (u[0], u[-1]))
    body = skin("Bream", grid, "Fish skin", plate, (u, v), caps=ends)
    surface = upper_surface(body)
    wanqing_fins.drape(plate, surface)
    cheek(plate, surface)
    garnish(plate, body, surface)
    colour, roughness, relief = braise.skin(line)
    shadow = dressing_shadow(plate, body, grid, u, len(colour))
    colour *= (1. - .67 * shadow[..., None]) ** (1. / 2.4)
    coat(MAT["Fish skin"], colour, roughness, height=relief, repeat=False)
