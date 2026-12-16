"""Branch sprays, rooted grove instances and field boundaries beyond the playable lane."""

import math
import random
from itertools import pairwise
from pathlib import Path

import bpy
import numpy as np
from build_valley import prism
from build_wanqing_region_study import scatter_object
from landscape import grid, ground_at, mesh_object, noise, smooth, surface
from mathutils import Matrix, Vector
from pingxi_herb_maps import PIN

# The first fully opaque stem lies 16 px above the bottom of the 1536 by 1024 bough.
STEM = (.418, .016)


def leafy_material():
    material = surface("Elm branch sprays", (0.10, 0.14, 0.05), 0.81)
    image = bpy.data.images.load(str(Path(__file__).resolve().parent / "Textures/pingxi_elm_bough.png"), check_existing=True)
    image.pack()
    material["walk_cutout"] = True
    material["walk_attachment"] = PIN
    material["stem_uv"] = STEM
    nodes, links = material.node_tree.nodes, material.node_tree.links
    photo = nodes.new("ShaderNodeTexImage")
    photo.image, photo.label = image, "Foliage color and coverage"
    shader = nodes["Principled BSDF"]
    links.new(photo.outputs["Color"], shader.inputs["Base Color"])
    links.new(photo.outputs["Alpha"], shader.inputs["Alpha"])
    return material


def add_spray(vertices, faces, base, direction, width, length, roll=0.):
    axis = direction.normalized()
    across = axis.cross(Vector((0, 0, 1)))
    if across.length_squared < 0.0001:
        across = Vector((1, 0, 0))
    across.normalize()
    across = math.cos(roll) * across + math.sin(roll) * axis.cross(across)
    pivot = len(vertices)
    mid = base + axis * length * 0.47
    tip = base + axis * length + Vector((0, 0, -0.17 * length))
    centre = base + (1 - 2 * STEM[0]) * .82 * width * across
    for center, half in ((centre, width * 0.82), (mid, width), (tip, width * 0.92)):
        vertices.extend((tuple(center - across * half), tuple(center + across * half)))
    faces.extend(((pivot, pivot + 1, pivot + 3, pivot + 2), (pivot + 2, pivot + 3, pivot + 5, pivot + 4)))


def tree(name, collection, wood, leaves, bark, foliage):
    """One instance per trunk. Painted branch roots stay on the branch during the breeze."""
    trunk, polygons = wood
    sprays, faces = leaves
    if len(sprays) != 3 * len(faces) or not sprays or len(sprays) % 6:
        raise ValueError(f"Missing paired sprays on {name}")
    offset = len(sprays)
    timber = [tuple(offset + i for i in face) for face in polygons]
    obj = mesh_object(name, sprays + trunk, faces + timber, collection, foliage, "leaf_sprays")
    obj.data.materials.append(bark)
    slots = np.r_[np.zeros(len(faces), np.int32), np.ones(len(timber), np.int32)]
    obj.data.polygons.foreach_set("material_index", slots)
    smooth = np.r_[np.zeros(len(faces), bool), [len(face) == 4 for face in timber]]
    obj.data.polygons.foreach_set("use_smooth", smooth)
    pins = obj.data.attributes.new(PIN, "FLOAT", "POINT")
    weight = np.ones(len(obj.data.vertices), np.float32)
    weight[:offset].reshape(-1, 6)[:] = (1., 1., .74, .74, .0, .0)
    pins.data.foreach_set("value", weight)
    layer = obj.data.uv_layers.new(name="Branch spray")
    for face in obj.data.polygons[:len(faces)]:
        v, w = (STEM[1], .5) if face.index % 2 == 0 else (.5, 1.)
        for loop, uv in zip(face.loop_indices, ((0, v), (1, v), (1, w), (0, w)), strict=True):
            layer.uv[loop].vector = uv
    return obj


def crown_templates(bark, leaves):
    collection = bpy.data.collections.new("Distant coppice crowns")
    for variant in range(3):
        rng = random.Random(527 + variant)
        verts, polygons, shades, sprays, faces = [], [], [], [], []
        top = rng.uniform(5.3, 6.0)
        trunk = [Vector((0.15 * math.sin(t * 5 + variant), 0.14 * math.sin(t * 8), top * t - 0.22)) for t in np.linspace(0, 1, 7)]
        prism(verts, polygons, shades, trunk, (0.20, 0.185, 0.14, 0.11, 0.088, 0.062, 0.022), 9, 0, variant)
        for i in range(19):
            a = i * 2.39996 + rng.uniform(-0.31, 0.31)
            level = 1 + i / 19 * 4
            span = (2.1 - abs(level - 3) * 0.37) * rng.uniform(0.80, 1.18)
            root = trunk[round(level)]
            out = Vector((math.cos(a), math.sin(a), rng.uniform(0.40, 0.93)))
            tip = root + out * span
            prism(verts, polygons, shades, (root, root.lerp(tip, 0.54), tip), (0.065, 0.034, 0.009), 5, 0, a)
            for j in range(4):
                side = (j - 1.5) * 0.70
                direction = Vector((math.cos(a + side), math.sin(a + side), rng.uniform(0.24, 1.25)))
                add_spray(
                    sprays,
                    faces,
                    root.lerp(tip, rng.uniform(0.38, 0.90)),
                    direction,
                    rng.uniform(0.67, 0.97),
                    rng.uniform(1.2, 1.82),
                )
        tree(f"Elm crowns {variant}", collection, (verts, polygons), (sprays, faces), bark, leaves)
    return collection


def curved_limb(points, faces, slots, limb, angle, growth):
    """Keep the profile transverse as the branch changes from drooping to rising.

    The shared prism builder uses Y to orient a section. Work along local X so
    the branch never turns through the reference direction, even on a steep fork.
    """
    frame = Matrix.Rotation(angle, 3, "Z")
    inverse = frame.transposed()
    local = [inverse @ (p - limb[0]) for p in limb]
    if any(a.x >= b.x for a, b in pairwise(local)):
        raise ValueError("Branch doubled back on the trunk")
    start = len(points)
    prism(points, faces, slots, local, (.073 - .026 * growth, .045, .038, .031, .023, .015, .008), 6, 0, angle)
    for index in range(start, len(points)):
        points[index] = tuple(limb[0] + frame @ Vector(points[index]))


def roadside(bark, leaves):
    """A forked canopy for the grove the player sees against the sky when looking back."""
    library = bpy.data.collections.new("Background broadleaf instances")
    for variant in range(3):
        rng = random.Random(854 + variant * 72)
        height = rng.uniform(7.05, 9.55)
        width = rng.uniform(2.53, 3.31)
        lean = Vector((rng.uniform(-.86, .86), rng.uniform(-.78, .79), 0))

        points, faces, slots, twigs, cards = [], [], [], [], []
        trunk = []
        for step in range(15):
            t = step / 14
            base = Vector((.21 * math.sin(6 * t + variant), .14 * math.sin(t * 8), height * t - .224))
            trunk.append(base + lean * t**2)
        radii = [.018 + .238 * (1 - j / 14)**1.23 + .123 * math.exp(-1.42 * j) for j in range(15)]
        prism(points, faces, slots, trunk, radii, 9, 0, variant * .72)
        for i in range(18):
            angle = i * 2.39996 + variant * 1.13 + rng.uniform(-.304, .276)
            radial = Vector((math.cos(angle), math.sin(angle), 0))
            side = Vector((-radial.y, radial.x, 0))
            t = i / 18
            station = 6.32 + 7.31 * t
            j = int(station)
            root = trunk[j].lerp(trunk[j + 1], station - j)
            reach = width * (.23 + .76 * math.sin(math.pi * (.34 + t * .66))) * rng.uniform(.73, 1.12)
            drift, lift = rng.uniform(-.53, .51), rng.uniform(.39, 1.08)
            shoulder = root + .42 * reach * radial + Vector((0, 0, rng.uniform(-.31, .34)))
            knuckle = root + .77 * reach * radial + .49 * drift * side + Vector((0, 0, lift * .47))
            tip = root + reach * radial + drift * side + Vector((0, 0, lift))
            # Use the very same five cross sections for the wood and its painted shoots.
            limb = []
            for j in range(7):
                u = j / 6
                v = 1 - u
                limb.append(v**3 * root + 3 * v**2 * u * shoulder + 3 * v * u**2 * knuckle + u**3 * tip)
            curved_limb(points, faces, slots, limb, angle, t)
            for k, elbow in enumerate(limb[2:]):
                sign = -1 if k % 2 else 1
                direction = radial * rng.uniform(.35, .87) + sign * side * rng.uniform(.1, 1.11)
                direction.z = rng.uniform(.088, .853)
                length = rng.uniform(1.13, 1.86) * (1 - .28 * t)
                add_spray(twigs, cards, elbow, direction, length * rng.uniform(.58, .752), length, rng.uniform(-.96, .93))
        tree(f"Woodland elm {variant + 1}", library, (points, faces), (twigs, cards), bark, leaves)
    return library


def hillside_copses(records, hill, distance, spread, seed, rng):
    for _ in range(150):
        cx, cy = rng.uniform(-spread, spread), rng.uniform(distance - 28, distance + 100)
        if float(noise(cx, cy, 28, seed)) < -0.24:
            continue
        for _ in range(rng.randint(5, 11)):
            x, y = cx + rng.gauss(0, 4.2), cy + rng.gauss(0, 3.1)
            records.append(
                {
                    "position": (x, y, ground_at(hill, x, y) - 0.10),
                    "scale": rng.uniform(0.61, 1.20),
                    "rotation": rng.uniform(0, math.tau),
                    "variant": rng.randrange(3),
                }
            )


def return_slope(x, y):
    edge = smooth(11, 24, -y)
    return -0.40 + edge * (
        2.1
        + 0.089 * np.maximum(0, -y - 17)
        + 1.1 * noise(x, y, 14, 878)
        + 0.7 * noise(x, y, 5.8, 251)
        + 0.14 * noise(x, y, 2.13, 516)
    )


def field_edges(collection, prototypes, records, ground):
    from landscape import vertex_tint

    rng = random.Random(9774)
    x, y = np.meshgrid(np.linspace(-73, 75, 168), np.linspace(-75, -10, 100))
    base = grid("Wooded rising land behind the clearing", x, y, return_slope(x, y), collection, ground, "return_slope")
    scattered = noise(x, y, 3.8, 116) + 0.54 * noise(x, y, 1.21, 7217)
    tint = np.asarray((0.079, 0.110, 0.047)) * (1 + 0.59 * scattered[..., None])
    vertex_tint(base, tint.reshape(-1, 3), "Loam and field edges")
    for row in range(5):
        for i in range(57):
            xx = i * 1.48 - 39.5 + rng.uniform(-1.1, 1.1)
            yy = -20 - row * 8 + 2.6 * math.sin(xx * 0.11) + rng.uniform(-2.1, 1.8)
            records.append(
                {
                    "position": (xx, yy, float(return_slope(xx, yy)) - 0.13),
                    "scale": rng.uniform(0.72, 1.25),
                    "rotation": rng.uniform(0, math.tau),
                    "variant": rng.randrange(3),
                }
            )
    scatter_object("Copses and layered woodland around Pingxi", records, prototypes, collection)
