"""Lay closed clasts on the sculpted bank and paint one separate tide chart per stone."""

import math
from itertools import pairwise, product

import bpy
import numpy as np
import wanqing_clasts as clasts
from illustration_paint import srgb
from mathutils.bvhtree import BVHTree
from surface_image import glaze
from uv_fields import bleed, raster
from wanqing_mesh import components, points
from wanqing_tide import slate
from workshop import GRAIN_UV, MAT

SHINGLE = "Graded shingle and emergent boulders"
LEDGES = "Rounded ledge stones"
WIDTH = 2048
SLATE = "Riverstone 0"


def stone_tree(stage):
    positions, faces = [], []
    for key in (SHINGLE, LEDGES):
        data = stage.objects[key].data
        offset = len(positions)
        faces.extend([offset + v for v in f.vertices] for f in data.polygons)
        positions.extend(points(data).tolist())
    return BVHTree.FromPolygons(positions, faces)


def refinish(surfaces, name, colour, roughness, height):
    """Replace a finish in the opened copy while retaining its public USD material name."""
    prior = MAT[name]
    if prior.users != sum(prior.name in obj.data.materials for obj in surfaces):
        raise ValueError(f"{name} is shared by another surface")
    for obj in surfaces:
        obj.data.materials.clear()
    if prior.users:
        raise ValueError(f"Unexpected references to {name}")
    bpy.data.materials.remove(prior)
    glaze(name, srgb(colour), roughness, height=height, repeat=False)
    for obj in surfaces:
        obj.data.materials.append(MAT[name])


def round_shoals(obj):
    """Keep every connected piece contiguous for placement, UVs and shoreline checks."""
    mesh = obj.data
    base = points(mesh)
    bounds = components(mesh)
    if len(bounds) != 861 or not mesh.uv_layers.active:
        raise ValueError("Incomplete registered shingle")
    faces = [[] for _ in bounds[:-1]]
    for face in mesh.polygons:
        owner = np.searchsorted(bounds, face.vertices[0], side="right") - 1
        faces[owner].append(face.vertices[:])
    vertices, polygons = [], []
    for index, (lo, hi) in enumerate(pairwise(bounds)):
        part = base[lo:hi]
        if index < clasts.NEAR:
            sides = sum(hi - 2 in face for face in faces[index])
            steps = 4 if index % clasts.GROUP == 0 else 3
            part = clasts.worn(part, sides, steps)
            local = clasts.topology(len(part), sides * steps)
            start = len(vertices)
        else:
            local = faces[index]
            start = len(vertices) - lo
        polygons.extend([v + start for v in face] for face in local)
        vertices.extend(part.tolist())
    mesh.clear_geometry()
    mesh.from_pydata(vertices, [], polygons, shade_flat=False)
    mesh.update()
    if not mesh.uv_layers:
        mesh.uv_layers.new(name=GRAIN_UV)
    print(f"Refined {clasts.NEAR} foreground stones, {len(base):,} to {len(vertices):,} shingle points", flush=True)


def settle(bank, mesh):
    """Sample the physical bed rather than the analytical height used to scatter the shingle."""
    xyz = points(mesh)
    ground = np.asarray([bank.height(x, y) for x, y, _ in xyz])
    delta = ground - xyz[:, 2]
    starts = components(mesh)
    for i, j in pairwise(starts):
        heights = delta[i:j]
        margin = min(.006, .12 * np.ptp(xyz[i:j, 2]))
        if np.ptp(heights) < 2 * margin:
            raise ValueError(f"Collapsed stone at {i}")
        lift = min(0., heights.max() - margin) + max(0., heights.min() + margin)
        xyz[i:j, 2] += lift
    mesh.vertices.foreach_set("co", xyz.ravel())
    mesh.update()


def disk(angle, radius, bottom, triangles):
    """Cut the basal fan into its own mirrored island inside an unused corner."""
    direction = np.column_stack((np.cos(angle), np.sin(angle)))
    face = (.5 + direction * radius[:, None])[triangles]
    south = (triangles == bottom).any(axis=1)
    fan = .077 + direction * (.059, -.059)
    fan[bottom] = .077
    face[south] = fan[triangles[south]]
    a, b, c = face.transpose(1, 0, 2)
    ab, ac = b - a, c - a
    if np.min(ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]) <= 1e-9:
        raise ValueError("Inverted grain on the river stones")
    return face


def round_chart(sphere, triangles):
    """Use the directions of the original icosphere before shearing and fracturing the ledge."""
    normals = sphere / np.linalg.norm(sphere, axis=1, keepdims=True)
    angle = np.arctan2(normals[:, 1], normals[:, 0])
    bottom = normals[:, 2].argmin()
    # A linear chart folds the five triangles inside the basal pentagon. Blend in
    # stereographic projection near the cut, reserving texels for the visible crown.
    polar = np.arccos(np.clip(normals[:, 2], -1., 1.))
    polar[bottom] = 0.
    edge = polar.max()
    radius = .451 * (.64 * polar / edge + .36 * np.tan(.5 * polar) / np.tan(.5 * edge))
    return disk(angle, radius, bottom, triangles)


def gravel_chart(count, triangles):
    """The number of faces meeting the bottom pole gives the new meridian count."""
    sides = int(np.count_nonzero(triangles == count - 2))
    rings = clasts.dimensions(count, sides)
    angle = np.arange(count) % sides * (math.tau / sides)
    radius = np.r_[np.repeat(np.linspace(.449, .449 / rings, rings), sides), 0., 0.]
    return disk(angle, radius, count - 2, triangles)


def unwrap(obj, tide, round_uv):
    data = obj.data
    xyz = points(data)
    height = tide.height_above(xyz)
    bounds = components(data)
    data.calc_loop_triangles()
    tri = np.empty((len(data.loop_triangles), 3), np.int32)
    corners = np.empty_like(tri)
    data.loop_triangles.foreach_get("vertices", tri.ravel())
    data.loop_triangles.foreach_get("loops", corners.ravel())
    owners = np.searchsorted(bounds, tri[:, 0], side="right") - 1
    if np.any(np.diff(owners) < 0):
        raise ValueError(f"Interleaved stone faces on {obj.name}")
    first = np.searchsorted(owners, np.arange(len(bounds)))
    for n, (i, j) in enumerate(pairwise(bounds)):
        sl = slice(first[n], first[n + 1])
        faces = tri[sl] - i
        if not len(faces) or faces.min() != 0 or faces.max() != j - i - 1:
            raise ValueError(f"Triangle does not belong to stone {n} in {obj.name}")
        span = np.ptp(xyz[i:j], axis=0).max()
        if obj.name == LEDGES:
            uv = round_uv
            size = 128 if span > .3 else 64
        else:
            uv = gravel_chart(j - i, faces)
            size = (512 if n % clasts.GROUP == 0 else 128) if n < clasts.NEAR else (64 if span > .245 else 32)
        yield size, obj.name, corners[sl], uv, faces, height[i:j, None]


def squares(sizes):
    """Pack dyadic islands, largest first, with no dependence on an interactive UV operator."""
    free = [(WIDTH, 0, 0)]
    for size in sizes:
        if not free:
            raise ValueError("Rock atlas capacity exceeded")
        side, x, y = free.pop()
        while side > size:
            side //= 2
            free.extend((side, x + a, y + b) for a, b in product((0, side), repeat=2) if a or b)
        if size != side:
            raise ValueError("Expected descending power-of-two tile sizes")
        yield x, y


def paint(scene, tide, sphere, triangles):
    surfaces = (scene.objects[SHINGLE], scene.objects[LEDGES])
    chart = round_chart(sphere, triangles)
    sheets = sorted((tile for obj in surfaces for tile in unwrap(obj, tide, chart)), key=lambda item: -item[0])
    assigned = {obj.name: np.full((len(obj.data.loops), 2), np.nan, dtype="f") for obj in surfaces}
    color = np.full((WIDTH, WIDTH, 3), .08, dtype="f")
    rough = np.full((WIDTH, WIDTH), .57, dtype="f")
    relief = np.zeros_like(rough)
    placements = squares([sheet[0] for sheet in sheets])
    for seed, (tile, (x, y)) in enumerate(zip(sheets, placements, strict=True)):
        side, name, corners, uv, faces, profile = tile
        if uv.shape != (*corners.shape, 2):
            raise ValueError(f"Missing stone charts for {name}")
        assigned[name][corners] = ((x, y) + uv * side) / WIDTH
        elevation = raster(profile, faces, uv, side)[:, :, 0]
        covered = np.isfinite(elevation)
        if not covered.any():
            raise ValueError(f"Empty stone chart at {x}, {y}")
        bleed(elevation, covered, min(12, side // 16))
        # The unassigned corners are outside the UV islands and their mip gutters.
        elevation[~np.isfinite(elevation)] = profile.mean()
        target = np.s_[y:y + side, x:x + side]
        color[target], rough[target], relief[target] = slate(side, elevation, 11271 + seed)
    refinish(surfaces, SLATE, color, rough, relief)
    for obj in surfaces:
        data = obj.data
        uv = assigned[obj.name]
        if not np.isfinite(uv).all() or uv.min() < 0 or uv.max() > 1:
            raise ValueError(f"Unmapped bank stones on {obj.name}")
        data.uv_layers.active.uv.foreach_set("vector", uv.ravel())
        data.update()
    print(f"Painted {len(sheets)} tide charts on {WIDTH} × {WIDTH} slate", flush=True)
