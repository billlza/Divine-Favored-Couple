"""A continuous road surface, rooted trees, raised field edges and woodland litter."""

import math
import random

from mathutils import Vector
import numpy as np

from architecture import dressed_stone
from build_valley import prism, tree_template
from build_wanqing_region_study import scatter_object
import bpy
from landscape import grid, ground_at, mesh_object, noise, smooth, stone_fragments, terrain_tree, vertex_tint
from pingxi_coppices import landing_sprays
from pingxi_layout import OLD_TREES, STATIONS, road
from vegetation import broadleaf_cover, grasses


def terrain_height(x, y):
    left, right, height = road(y)
    fringe = np.maximum(left - x, x - right)
    # Carry the exact walking profile beyond the collision line before the verge rises.
    shoulder = smooth(.38, 2.4, fringe)
    falloff = 1 - smooth(5.0, 58.0, y)
    turf = .34 * noise(x, y, 3.66, 565) + .095 * noise(x, y, .98, 509)
    banks = .32 * falloff + .38 * np.exp(-((x + 7.3) / 7.1) ** 2) * falloff
    return height + shoulder * (banks + turf)


def ground(collection, m):
    rows = np.unique(np.concatenate((np.linspace(-14, 168, 405), STATIONS[:, 0])))
    x, y = np.meshgrid(np.linspace(-29, 32, 261), rows)
    z = terrain_height(x, y)
    obj = grid("Continuous woodland, footpath and town street", x, y, z, collection, m["ground"], "walk_surface")
    left, right, _ = road(y)
    w = smooth(-.18, .95, np.maximum(left - x, x - right) + .26 * noise(x, y, 1.29, 914))
    rgb = np.array((.226, .171, .116)) + w[..., None] * np.array((-.099, -.025, -.042))
    rgb *= (1.0 + .20 * noise(x, y, 3.72, 846))[..., None]
    vertex_tint(obj, rgb.reshape(-1, 3), "Loam and field edges")
    material = m["ground"]
    nodes, links = material.node_tree.nodes, material.node_tree.links
    tint = nodes.new("ShaderNodeAttribute")
    tint.attribute_name = "Loam and field edges"
    from surface_scans import mix_color
    base = nodes["Principled BSDF"].inputs["Base Color"]
    links.new(mix_color(nodes, links, .38, base.links[0].from_socket, tint.outputs["Color"]), base)
    return obj


def dry_wall(collection, m, floor, rng):
    for i in range(23):
        y = -.92 + .325 * i
        x = -3.06 + .118 * y + .10 * math.sin(y * .77)
        for level in range(2 + (i < 17)):
            zz = ground_at(floor, x, y) + .038 + .181 * level
            stone = dressed_stone("Uneven courses in the low woodland field wall",
                                  (x - .031 * level, y + .052 * (level % 2), zz),
                                  (rng.uniform(.32, .48), rng.uniform(.27, .36), rng.uniform(.175, .225)),
                                  collection, m["stone"], rng, turn=rng.uniform(-.27, .28))
            stone["walk_obstacle"] = True


def leaf_litter(collection, m, floor, rng):
    vertices, faces, shades = [], [], []
    for _ in range(1620):
        y = rng.uniform(-5.9, 26.0)
        left, right, _ = road(y)
        x = rng.choice((left, right)) + rng.uniform(-1.3, 1.4)
        z = ground_at(floor, x, y) + rng.uniform(.006, .013)
        angle = rng.uniform(0, math.tau)
        axis = Vector((math.cos(angle), math.sin(angle), 0))
        across = Vector((-axis.y, axis.x, 0))
        length = rng.uniform(.025, .087)
        p = Vector((x, y, z))
        i = len(vertices)
        vertices.extend(tuple(v) for v in (p - axis * length, p + across * length * .41,
                                            p + axis * length, p - across * length * .37,
                                            p + Vector((0, 0, .013))))
        faces.extend(((i, i + 1, i + 4), (i + 1, i + 2, i + 4),
                      (i + 2, i + 3, i + 4), (i + 3, i, i + 4)))
        shades.extend([rng.randrange(len(m["litter"]))] * 4)
    obj = mesh_object("Curled fallen leaves", vertices, faces, collection, m["litter"][0], "leaf_litter")
    for material in m["litter"][1:]:
        obj.data.materials.append(material)
    obj.data.polygons.foreach_set("material_index", shades)


def verge(collection, land, m):
    floor = terrain_tree([land]).tree
    rng = random.Random(98422)
    herbs, chips, spare_stones = [], [], []
    for _ in range(1430):
        y = rng.uniform(-8.9, 38.5)
        left, right, _ = road(y)
        sign = rng.choice((-1, 1))
        edge = left if sign == -1 else right
        x = edge + sign * rng.uniform(.67, 2.25)
        z = ground_at(floor, x, y)
        if rng.random() < .68:
            herbs.append((x, y, z - .016, rng.uniform(.12, .46) * (.7 if y > 10 else 1)))
        if rng.random() < .25:
            chips.append((x, y, z - .023, rng.uniform(.042, .145)))
        if rng.random() < .04 and y < 5 and abs(x - edge) > .58:
            spare_stones.append((x, y, z - .067, rng.uniform(.17, .41)))
    grasses("Grass blades emerging from the roadside", herbs, collection, m["grass"], 391)
    broadleaf_cover("Low broadleaf plants around the stones", herbs[::5], collection, m["grass"], 445)
    stone_fragments("Small chips and half-buried stones", chips + spare_stones, collection, [m["stone"]], rng)
    dry_wall(collection, m, floor, rng)
    leaf_litter(collection, m, floor, rng)
    for x, y, w, d in ((-1.87, 3.66, .31, .64), (2.43, 3.31, .26, .67),
                       (-1.26, 9.57, .26, .48), (4.19, 19.36, .23, .33)):
        z = ground_at(floor, x, y) + .012
        vertices = [(x, y, z)]
        for i in range(17):
            a = i * math.tau / 17
            radius = rng.uniform(.71, 1.11)
            vertices.append((x + w * radius * math.cos(a), y + d * radius * math.sin(a), z))
        mesh_object("Small roadside rain puddle", vertices, [(0, i + 1, (i + 1) % 17 + 1) for i in range(17)],
                    collection, m["water"], "puddle")


def landing_tree(collection, m, floor, x, y, radius, height, seed):
    rng = random.Random(seed)
    vertices, faces, shades = [], [], []
    z = ground_at(floor, x, y)
    origin = Vector((x, y, z))
    facing = 1 if x < 0 else -1
    trunk = [origin + Vector((facing * (-.63 * t + .30 * math.sin(t * 6)), .41 * math.sin(t * 5), height * t))
             for t in np.linspace(0, 1, 22)]
    trunk[0].z -= .16
    radii = [float(radius * (.055 + (1 - t) ** .89) * (1 + .53 * math.exp(-t * 18))) for t in np.linspace(0, 1, 22)]
    prism(vertices, faces, shades, trunk, radii, 32, 0, seed)
    for i in range(9):
        a = i * math.tau / 9 + rng.uniform(-.22, .24)
        dx, dy = math.cos(a), math.sin(a)
        length = rng.uniform(.62, 1.48)
        end_x, end_y = x + length * dx, y + length * dy
        left, right, _ = road(end_y)
        end_x = min(end_x, left - .15) if x < 0 else max(end_x, right + .15)
        root_end = Vector((end_x, end_y, ground_at(floor, end_x, end_y) - .068))
        root_high = origin.lerp(root_end, .35) + Vector((0, 0, .18))
        prism(vertices, faces, shades, (origin + Vector((0, 0, .32)), root_high, root_end),
              (.21, .111, .027), 12, 0, seed + i)
    spray_sites = []
    for index in range(18):
        start = trunk[round(7 + 9 * index / 18)]
        turn = index * 2.399963 + rng.uniform(-.44, .44)
        span = rng.uniform(1.40, 2.90)
        along = Vector((math.cos(turn), math.sin(turn), 0))
        tip = start + along * span + Vector((0, .68, rng.uniform(.07, .34)))
        bend = start.lerp(tip, .48) - Vector((0, 0, .08))
        prism(vertices, faces, shades, (start, bend, tip), (.144, .077, .012), 11, 0, turn)
        spray_sites.append((tip,along))
        for _ in range(8):
            spread = tip + along * rng.uniform(-.47, .56)
            spread += Vector((-along.y, along.x, .46)) * rng.uniform(-.56, .63)
            twig = bend.lerp(tip, rng.uniform(.4, .90))
            prism(vertices, faces, shades, (twig, twig.lerp(spread, .64), spread), (.022, .012, .003), 6, 0, turn)

    landing_sprays(collection, m, spray_sites, rng)
    tree = mesh_object("Rooted old tree beside the flying-sword landing", vertices, faces, collection, m["bark"], "hero_tree")
    tree["root"] = (x, y, trunk[0].z)
    for material in m["leaves"]:
        tree.data.materials.append(material)
    tree.data.polygons.foreach_set("material_index", shades)
    tree.data.polygons.foreach_set("use_smooth", [i == 0 for i in shades])


def trees(collection, land, m):
    floor = terrain_tree([land]).tree
    for item in OLD_TREES:
        landing_tree(collection, m, floor, *item)
    prototypes = bpy.data.collections.new("Background broadleaf instances")
    for i in range(3):
        tree_template(f"Broadleaf {i + 1}", prototypes, m["bark"], m["leaves"][:3],
                      854 + 72 * i, detail=False, broadleaf=True)
    rng = random.Random(11618)
    records = []
    for _ in range(180):
        y = rng.uniform(-10.5, 64.5)
        x = rng.choice((-1, 1)) * rng.uniform(4.25 if y < 4 else 12.0, 27.0)
        z = ground_at(floor, x, y) - .07
        records.append({"position": (x, y, z), "variant": rng.randrange(3),
                        "scale": rng.uniform(.39, .92), "rotation": rng.uniform(0, math.tau)})
    scatter_object("Woodland backdrop around the village", records, prototypes, collection)
