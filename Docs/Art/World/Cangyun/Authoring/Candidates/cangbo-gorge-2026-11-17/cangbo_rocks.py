"""Closed shale relief, stepped gorge walls, and a walkable wet shelf."""

from dataclasses import dataclass
import math
import random

import bmesh
import bpy
from mathutils import Vector, geometry
import numpy as np

from architecture import flagstone
from cangbo_layout import CAMERA, LEDGE, LEFT_EDGE, NEAR_LEFT, RIGHT_EDGE, ROCKS, height_point, point, rays
from cangbo_materials import FISSURE_UV, SLATE_FILE, rock_scan
from landscape import grid, mesh_object, mix, noise, smooth, stone_fragments, terrain_tree, vertex_tint
from vegetation import broadleaf_cover


def subdivided_outline(outline, divisions):
    """Subdivide the triangulated profile with shared edge vertices."""
    corners = [Vector((x, y, 0)) for x, y in outline]
    vertices, faces, lookup = [], [], {}

    def add(vector):
        key = tuple(round(float(value), 7) for value in vector)
        if key not in lookup:
            lookup[key] = len(vertices)
            vertices.append(key)
        return lookup[key]

    points = np.asarray(outline, dtype=np.float64)
    for triangle in geometry.tessellate_polygon([corners]):
        a, b, c = points[list(triangle)]
        rows = [[add(a + ((b - a) * i + (c - a) * j) / divisions)
                 for i in range(divisions + 1 - j)] for j in range(divisions + 1)]
        for top, bottom in zip(rows, rows[1:]):
            for i in range(len(bottom)):
                faces.append((top[i], top[i + 1], bottom[i]))
                if i + 1 < len(bottom):
                    faces.append((top[i + 1], bottom[i + 1], bottom[i]))

    rim = [add(a + (b - a) * i / divisions) for a, b in zip(points, np.roll(points, -1, axis=0))
           for i in range(divisions)]
    return np.asarray(vertices), faces, rim


def layered_solid(name, upper, lower, triangles, rim, collection, material, role):
    offset = len(upper)
    faces = list(triangles)
    faces.extend(tuple(offset + i for i in reversed(tri)) for tri in triangles)
    faces.extend((i, i + offset, j + offset, j) for i, j in zip(rim, rim[1:] + rim[:1]))
    obj = mesh_object(name, np.concatenate((upper, lower)).tolist(), faces, collection, material, role)
    mesh = bmesh.new()
    try:
        mesh.from_mesh(obj.data)
        bmesh.ops.recalc_face_normals(mesh, faces=list(mesh.faces))
        mesh.to_mesh(obj.data)
    finally:
        mesh.free()
    return obj


def suspended_slabs(collection, m):
    for plan in ROCKS:
        coords, corners, rim = subdivided_outline(plan.outline, 11)
        x, y = coords.T
        left, right = x.min(), x.max()
        top, bottom = y.min(), y.max()
        u, v = (x - left) / (right - left), (y - top) / (bottom - top)
        streaks = noise(x + .25 * y, y, 31, plan.seed)
        joints = noise(x + y * .33, y * .52, 24, plan.seed + 1)
        layers = (v + .49 * u) * 5.7 + .31 * streaks + .18 * joints
        course = layers - np.floor(layers)
        beds = smooth(.72, .99, course) - .57 * course
        face = smooth(.25, .62, u + .085 * streaks)
        wedge = .57 * (1 - smooth(.17, .68, u)) + .18 * smooth(.39, .92, v)
        cuts = wedge + (.31 - .23 * face) * beds + (.065 - .048 * face) * streaks + .047 * joints
        front = point(x, y, plan.depth + plan.thickness * cuts)
        back = point(x, y, plan.depth + plan.thickness * (1.02 + .27 * streaks + .33 * v))
        obj = layered_solid(plan.name, front, back, corners, rim, collection, m["face"], "suspended_slab")
        worn = mix(np.array((.035, .046, .042)), np.array((.30, .33, .35)), face[..., None])
        mineral = .41 * smooth(.11, .62, joints - .34 * beds) * smooth(.20, .81, v)
        worn = mix(worn, np.array((.37, .295, .159)), mineral[..., None])
        vertex_tint(obj, np.concatenate((worn, worn * .67)), "Cleavage tint")


@dataclass(frozen=True)
class Wall:
    name: str
    edge: tuple
    side: int
    near: float
    far: float
    seed: int


WALLS = (
    Wall("East stepped rock wall below the waterfall", RIGHT_EDGE, 1, 35, 310, 177),
    Wall("West wall with deep roots and clefts", LEFT_EDGE, -1, 41, 282, 711),
    Wall("Weathered slate buttress beside the path", NEAR_LEFT, -1, 5.8, 15.5, 394),
)


def wall_relief(x, y, plan):
    """Cut long fissures first, then break their faces with smaller flakes."""
    warp = noise(x, y, 116, plan.seed + 1)
    along = x + .252 * y + 20 * warp
    pillars = noise(along, y * .19, 78, plan.seed + 6)
    seam = noise(along + .14 * y, y * .23, 39, plan.seed)
    clefts = 1 - smooth(.016, .292, abs(seam))
    plates = noise(along + .092 * y, y * .57, 14.4, plan.seed + 4)
    fault = noise(along, y * .84, 52, plan.seed + 2)
    bedding = y * .085 + x * .028 + 4.5 * fault
    ledges = .0045 * np.tanh(4.55 * np.sin(bedding)) + .0016 * np.sin(bedding * 3.4)
    ledges *= .2 + .8 * smooth(-.65, .61, warp)
    spall = noise(along, y, 6.7, plan.seed + 3)
    step = (along + 12 * seam + 6 * fault) / 40.5
    band = np.floor(step) * 40.5
    strips = noise(band, y * .18, 40.5, plan.seed + 9)
    adjoining = noise(band + 40.5, y * .18, 40.5, plan.seed + 9)
    strip = mix(strips, adjoining, smooth(.82, 1, step % 1))
    depth = .060 * pillars + .019 * clefts + .019 * seam + .0093 * plates + .0040 * spall + ledges + .066 * strip
    mineral = .35 * fault + .31 * warp + .22 * plates - .29 * clefts + .26 * spall
    return depth, smooth(-.53, .64, mineral)


def cliff_uv(base, plan):
    segments = np.linalg.norm(np.diff(base, axis=1), axis=-1)
    surface_span = np.pad(segments.cumsum(axis=1), ((0, 0), (1, 0)))
    width, height = (8.5, 8.9) if plan.near < 20 else (46.0, 35.0)
    return np.stack((surface_span / width + plan.seed * .017, base[..., 2] / height + .31), axis=-1)


def image_relief(image):
    """Average the tile to the scale of flakes resolved by the wall mesh."""
    width, height = image.size
    block = 6
    values = np.empty(width * height * image.channels, dtype=np.float32)
    image.pixels.foreach_get(values)
    color = values.reshape(height, width, image.channels)[..., :3]
    luma = color @ np.array((.2126, .7152, .0722), dtype=np.float32)
    small = luma.reshape(height // block, block, width // block, block).mean(axis=(1, 3))
    return np.clip(small - np.median(small), -.14, .21)


def walls(collection, m):
    flakes = image_relief(bpy.data.images[SLATE_FILE])
    for plan in WALLS:
        stations, edge = np.asarray(plan.edge).T
        u, y = np.meshgrid(np.linspace(0, 1, 257), np.linspace(stations[0], stations[-1], 369))
        inner = np.interp(y, stations, edge)
        fracture = noise(y, plan.seed, 10.45, plan.seed + 1)
        inner += (5.5 if plan.near > 20 else 3.3) * fracture
        outside = 1803 if plan.side > 0 else -137
        x = inner + (outside - inner) * u
        footprint = (1 - u) ** 1.28
        depth = plan.near + (plan.far - plan.near) * footprint
        scale = (.9 + .45 * u) * depth
        incision, rim_light = wall_relief(x, y, plan)
        uv = cliff_uv(point(x, y, depth), plan)
        mirror = 1 - abs(1 - np.remainder(uv, 2))
        ui, vi = np.moveaxis(np.rint(mirror * (np.array(flakes.shape[::-1]) - 1)).astype(int), -1, 0)
        texture_relief = .014 if plan.near < 20 else .029
        depth += scale * (incision - texture_relief * flakes[vi, ui])
        lows, highs = ((.071, .088, .078), (.32, .35, .33)) if plan.name == WALLS[1].name else (
            (.027, .033, .038), (.116, .125, .128))
        tint = mix(np.array(lows), np.array(highs), rim_light[..., None])
        p = point(x, y, depth)
        if plan.side > 0:
            p = p[::-1]
            tint = tint[::-1]
            uv = uv[::-1]
        material = m["near_wall"] if plan.near < 20 else m["wall"]
        obj = grid(plan.name, *np.moveaxis(p, -1, 0), collection, material, "cleft_wall")
        indices = np.empty(len(obj.data.loops), dtype=np.int32)
        obj.data.loops.foreach_get("vertex_index", indices)
        layer = obj.data.uv_layers.new(name=FISSURE_UV)
        layer.uv.foreach_set("vector", np.ascontiguousarray(uv.reshape(-1, 2)[indices], dtype=np.float32).ravel())
        obj.data.set_sharp_from_angle(angle=math.radians(58))
        vertex_tint(obj, tint.reshape(-1, 3), "Gorge minerals")
        obj.modifiers.new("Solid bed of the cliff face", "SOLIDIFY").thickness = .46 if plan.near < 20 else 1.38


def ledge(collection, m):
    coords, triangles, rim = subdivided_outline(LEDGE, 15)
    x, y = coords.T
    uneven = .20 * noise(x, y, 44, 313) + .087 * noise(x, y, 16, 416)
    z = .27 + .74 * smooth(955, 518, y) + uneven
    top = height_point(x, y, z)
    pools = np.zeros(x.shape)
    for px, py, width, height in ((253, 812, 60, 14), (259, 863, 44, 17), (350, 920, 62, 12)):
        edge = np.hypot((x - px) / width, (y - py) / height) + .21 * noise(x, y, 6.6, 326)
        pools = np.maximum(pools, 1 - smooth(.64, 1.12, edge))
    top[:, 2] -= .055 * pools
    bottom = top - (0, 0, 2.6)
    ground = layered_solid("Walkable granite shelf above the chasm", top, bottom, triangles, rim,
                           collection, m["trail"], "ledge_surface")
    wetness = ground.data.attributes.new("Rain pooling", "FLOAT", "POINT")
    wetness.data.foreach_set("value", np.concatenate((pools, np.zeros_like(pools))))
    return ground


def land_dressing(ground, collection, m):
    rng = random.Random(8412)
    tree = terrain_tree([ground]).tree
    turf, stones = [], []
    for _ in range(1560):
        px = rng.uniform(-20, 659)
        py = rng.uniform(501, 980)
        x, y, _ = height_point(px, py, .54)
        hit, normal, _, _ = tree.ray_cast(Vector((x, y, 8)), Vector((0, 0, -1)), 20)
        if hit is None or normal.z < .46 or hit.z < .08:
            continue
        scale = .037 + .24 * rng.random() ** 3.2
        stones.append((x, y, hit.z - .35 * scale, scale))
        if rng.random() < .045:
            turf.append((x, y, hit.z - .033, rng.uniform(.16, .42)))
        if rng.random() < .058:
            slab = flagstone("Weathered shale flag broken off the path edge", (x, y, hit.z - .031),
                             (rng.uniform(.33, .79), rng.uniform(.24, .63), .104),
                             collection, m["flake"], rng)
            slab.rotation_euler.z = rng.uniform(0, math.tau)
    stone_fragments("Broken chips scattered over the approach shelf", stones, collection, [m["flake"]], rng)
    broadleaf_cover("Patches of green on walkable rock", turf, collection, m["needles"], 543)
    for px, py, width, span in ((71, 772, 1.22, .87), (329, 708, 1.11, .57), (410, 830, 1.35, .53),
                                (285, 914, 1.54, .74), (510, 925, 1.88, .67), (29, 900, 1.45, .84)):
        x, y, _ = height_point(px, py, .54)
        hit, _, _, _ = tree.ray_cast(Vector((x, y, 15)), Vector((0, 0, -1)), 26)
        if hit is not None and hit.z > .05:
            slab = flagstone("Sharp grey sheared paving remnant", (x, y, hit.z + .045),
                             (width, span, .22), collection, m["flake"], rng)
            slab.rotation_euler.z = rng.uniform(-.95, .55)


def cliff_outcrops(collection, wall_objects):
    rng = random.Random(55107)
    prototype = rock_scan()
    bounds = np.asarray([tuple(p) for p in prototype.bound_box])
    center = Vector((bounds.min(axis=0) + bounds.max(axis=0)) * .5)
    for side, samples in (
        (WALLS[2], ((20, 45, 112), (61, 143, 106), (33, 252, 104), (4, 348, 83), (55, 443, 88))),
        (WALLS[0], ((1594, 124, 191), (1667, 302, 214), (1576, 411, 187), (1466, 535, 131),
                    (1572, 626, 196), (1527, 791, 188), (1396, 866, 106), (1371, 168, 62))),
        (WALLS[1], ((363, 174, 112), (460, 344, 83), (485, 508, 69), (523, 700, 82))),
    ):
        surface = terrain_tree([wall_objects[side.name]]).tree
        for i, (px, py, width) in enumerate(samples, 1):
            ray = Vector(rays(px, py)).normalized()
            hit, _, _, depth = surface.ray_cast(Vector(CAMERA), ray, 1600)
            if hit is None:
                raise ValueError(f"Missing cliff attachment at {px},{py}")
            obj = bpy.data.objects.new(f"{side.name} · scanned ledge {i}", prototype.data)
            collection.objects.link(obj)
            obj["asset_role"] = "rooted_scan"
            scale = .74 * width * depth / (1672 * 7.108)
            obj.scale = (scale * .99, scale * .65, scale * 1.24)
            obj.rotation_euler = (rng.uniform(-.28, .24), rng.uniform(-.33, .33), rng.uniform(-1.45, .91))
            offset = obj.rotation_euler.to_matrix() @ Vector(tuple(a * b for a, b in zip(center, obj.scale)))
            obj.location = hit + ray * (1.28 * scale) - offset
