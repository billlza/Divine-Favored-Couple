"""The foreground pine's sculpted root flare, serpentine limbs and needles."""

import math
import random

import bpy
from mathutils import Vector
import numpy as np

from build_valley import prism, tree_template
from build_wanqing_region_study import scatter_object
from cangbo_layout import CAMERA, FORWARD, TREE_SPINE, height_point, point, rays
from landscape import ground_at, mesh_object, noise, terrain_tree
from vegetation import broadleaf_cover, needle_spray


BRANCHES = (
    (10, ((361, 207), (334, 185), (289, 172), (224, 166), (175, 170)), .237),
    (9, ((324, 261), (282, 232), (267, 204), (254, 185), (207, 181), (166, 199)), .23),
    (9, ((385, 281), (431, 291), (472, 310), (511, 325), (568, 338)), .199),
    (10, ((441, 253), (492, 253), (552, 273), (610, 259)), .173),
    (10, ((426, 227), (453, 215), (492, 210), (536, 218)), .122),
    (8, ((264, 273), (232, 259), (190, 251), (164, 246)), .131),
    (7, ((221, 323), (198, 333), (165, 344), (119, 351)), .144),
    (6, ((262, 330), (301, 346), (351, 352)), .132),
    (3, ((140, 397), (103, 379), (79, 344)), .11),
)

# Crown pads at the actual branch tips and the lower exposed rails of the pine.
PADS = (
    (214, 132, 105, 24, 55), (285, 109, 105, 22, 62), (332, 142, 89, 21, 54),
    (183, 179, 76, 26, 47), (294, 178, 121, 27, 75), (405, 192, 108, 24, 67),
    (474, 220, 93, 20, 49), (555, 245, 76, 26, 58), (442, 248, 75, 15, 35),
    (206, 247, 56, 17, 26), (319, 255, 77, 22, 42), (407, 290, 77, 22, 31),
    (493, 315, 78, 21, 53), (569, 333, 51, 17, 37), (306, 337, 58, 11, 25),
    (126, 333, 52, 15, 24),
)


def grooved_trunk(path, radii, vertices, faces):
    sides = 54
    offset = len(vertices)
    for i, (p, radius) in enumerate(zip(path, radii, strict=True)):
        tangent = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        cross = tangent.cross(Vector((0, 1, 0))).normalized()
        normal = tangent.cross(cross)
        for j in range(sides):
            angle = math.tau * j / sides
            flute = .20 * math.sin(angle * 9 + .38 * i) - .22 * math.cos(angle * 15 - .29 * i) ** 4
            flute += .085 * math.sin(angle * 21 + .24 * i)
            radius_here = float(radius) * (1 + flute + .08 * math.sin(3 * angle - .51 * i))
            v = p + radius_here * (cross * math.cos(angle) + normal * math.sin(angle))
            vertices.append(tuple(v))
    for i in range(len(path) - 1):
        a = offset + i * sides
        faces.extend((a + j, a + (j + 1) % sides, a + sides + (j + 1) % sides, a + sides + j)
                     for j in range(sides))
    faces.extend((tuple(range(offset + sides - 1, offset - 1, -1)),
                  tuple(range(len(vertices) - sides, len(vertices)))))


def old_pine(ground, collection, m):
    rng = random.Random(917)
    floor = terrain_tree([ground]).tree
    x, y, _ = height_point(*TREE_SPINE[0], .78)
    root = Vector((x, y, ground_at(floor, x, y) - .17))
    near = float((np.asarray(root) - CAMERA) @ FORWARD)
    spine = [root]
    for i, (px, py) in enumerate(TREE_SPINE[1:], 1):
        spine.append(Vector(point(px, py, near + .31 * i + .41 * math.sin(i * .93))))
    vertices, faces, shades = [], [], []
    grooved_trunk(spine, (.77, .65, .54, .46, .39, .35, .32, .259, .221, .17, .119, .053),
                  vertices, faces)
    shades.extend([0] * len(faces))
    joints = list(spine)
    for index, line, radius in BRANCHES:
        start = spine[index]
        depth = float((np.asarray(start) - CAMERA) @ FORWARD)
        limb = [start, *(Vector(point(px, py, depth + rng.uniform(-1.14, 1.2))) for px, py in line)]
        grooved_trunk(limb, list(np.linspace(radius, .029, len(limb))), vertices, faces)
        shades.extend([0] * (len(faces) - len(shades)))
        for a, b in zip(limb, limb[1:]):
            joints.extend(a.lerp(b, t) for t in (.25, .55, .82))
    for px, py in ((21, 592), (67, 618), (104, 631), (184, 620), (219, 633), (252, 629), (285, 650)):
        a, b, _ = height_point(px, py, .76)
        hit, _, _, _ = floor.ray_cast(Vector((a, b, 15)), Vector((0, 0, -1)), 25)
        if hit is None or hit.z < .08:
            continue
        shoulder = root.lerp(hit, .38) + Vector((0, 0, .47))
        tip = hit - Vector((0, 0, .10))
        grooved_trunk([spine[1].lerp(root, .54), shoulder, hit.lerp(shoulder, .21), tip], [.28, .19, .076, .034],
                      vertices, faces)
        shades.extend([0] * (len(faces) - len(shades)))

    for px, py, rx, ry, count in PADS:
        depth = near + rng.uniform(.72, 4.25)
        for _ in range(round(.79 * count)):
            t = rng.uniform(0, math.tau)
            r = rng.random() ** .67
            b = Vector(point(px + rx * r * math.cos(t), py + ry * r * math.sin(t), depth + rng.uniform(-1.9, 1.7)))
            a = min(joints, key=lambda p: (p - b).length_squared)
            reach = (b - a).length
            if reach > 3.35:
                continue
            direction = Vector(((b - a).x + .17, (b - a).y, .13)).normalized()
            if reach > .16:
                prism(vertices, faces, shades, [a, a.lerp(b, .63) - Vector((0, 0, .17)), b],
                      [.026, .014, .0045], 5, 0, rng.uniform(0, 3))
            needle_spray(vertices, faces, shades, b, direction, rng.uniform(.26, .59), rng)
    tree = mesh_object("Old wind-shaped pine with exposed roots", vertices, faces, collection, m["bark"], "hero_pine")
    for color in m["needles"]:
        tree.data.materials.append(color)
    tree.data.polygons.foreach_set("material_index", shades)
    tree.data.polygons.foreach_set("use_smooth", [color == 0 for color in shades])
    tree["root_point"] = list(root)


def cliff_canopy(collection, walls, m):
    rng = random.Random(7751)
    library = bpy.data.collections.new("Cliff pine prototypes")
    for i in range(4):
        tree_template(f"Cliff tree {i + 1}", library, m["bark"], m["needles"], 72991 + 81 * i,
                      detail=False, broadleaf=i == 3)
    records = []
    zones = (("West wall with deep roots and clefts", (180, 658, 47, 774), 1720),
             ("East stepped rock wall below the waterfall", (1117, 1667, 26, 895), 925))
    for name, (x0, x1, y0, y1), count in zones:
        surface = terrain_tree([walls[name]]).tree
        for _ in range(count):
            px, py = rng.uniform(x0, x1), rng.uniform(y0, y1)
            if name.startswith("East") and 1100 < px < 1500 and 78 < py < 872:
                continue
            growth = .56 + .47 * noise(px + .28 * py, py * .44, 55, 779)
            if rng.random() > growth:
                continue
            hit, normal, _, depth = surface.ray_cast(Vector(CAMERA), Vector(rays(px, py)).normalized(), 1200)
            if hit is None or normal.z < .11:
                continue
            size = depth * rng.uniform(.0011, .0029)
            records.append({"position": tuple(hit - Vector((0, 0, .24 * size))), "scale": size,
                            "variant": rng.randrange(4), "rotation": rng.uniform(0, math.tau)})
    scatter_object("Cliff-grown pines and low crowns", records, library, collection)


def ledge_groundcover(collection, wall, colors):
    """Root low leaf clusters in the west cliff's two sheltered alcoves."""
    rng = random.Random(909)
    surface = terrain_tree([wall]).tree
    sites = []
    for x, y, width, height in ((397, 490, 139, 151), (521, 651, 118, 79)):
        for _ in range(190):
            angle, radius = rng.uniform(0, math.tau), math.sqrt(rng.random())
            px = x + width * radius * math.cos(angle)
            py = y + height * radius * math.sin(angle)
            hit, normal, _, depth = surface.ray_cast(Vector(CAMERA), Vector(rays(px, py)).normalized(), 1200)
            if hit is not None and normal.z > .13:
                scale = depth * rng.uniform(.0045, .011)
                sites.append((hit.x, hit.y, hit.z - .11, scale))
    broadleaf_cover("Groundcover rooted in the west cliff", sites, collection, colors, 844)
