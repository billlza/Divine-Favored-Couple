"""Instanced mountain pines and small ground plants."""

import math
import random
from dataclasses import dataclass

import bpy
from mathutils import Vector

from landscape import mesh_object, require
from build_valley import prism, tree_template
from build_wanqing_region_study import scatter_object

PINE_ROOT_SINK = .11


@dataclass(frozen=True)
class WoodlandPatch:
    center: tuple[float, float]
    radii: tuple[float, float]
    count: int
    scale: tuple[float, float] = (.57, 1.08)


def woodland_sites(patches, seed):
    rng = random.Random(seed)
    for patch in patches:
        x, y = patch.center
        rx, ry = patch.radii
        for _ in range(patch.count):
            angle = rng.uniform(0, math.tau)
            radius = math.sqrt(rng.random())
            yield (x + rx * radius * math.cos(angle), y + ry * radius * math.sin(angle),
                   rng.uniform(*patch.scale), rng.randrange(4))


def needle_spray(vertices, faces, colors, tip, direction, scale, rng):
    up = Vector((0, 0, 1))
    cross = direction.cross(up).normalized()
    for _ in range(91):
        angle = rng.uniform(0, math.tau)
        radius = math.sqrt(rng.random())
        along = .59 * math.cos(angle) * radius * scale
        side = .54 * math.sin(angle) * radius * scale
        crown = .29 * (1 - radius**2) + rng.uniform(-.12, .11)
        center = tip + direction * along + cross * side + up * crown * scale
        stem = center - direction * (.074 * scale)
        needle = (direction * rng.uniform(.14, .29) + cross * rng.uniform(-.20, .20)
                  + up * rng.uniform(-.14, .25)) * scale
        roll = rng.uniform(-1.25, 1.25)
        width = (math.cos(roll) * cross + math.sin(roll) * up) * rng.uniform(.016, .035) * scale
        idx = len(vertices)
        vertices.extend((tuple(stem - width), tuple(stem + width), tuple(center + needle)))
        faces.append((idx, idx + 1, idx + 2))
        colors.append(rng.choices((1, 2, 3), (4, 7, 2 if crown < .18 else 4))[0])


def ledge_pine(name, library, materials, seed):
    rng = random.Random(seed)
    vertices, faces, colors = [], [], []
    up = Vector((0, 0, 1))
    height = rng.uniform(8.0, 11.3)
    lean = Vector((rng.uniform(1.7, 3.3), rng.uniform(-.90, .90), 0))
    stations = [i / 11 for i in range(12)]
    trunk = [
        up * (height * t - .17) + lean * t ** 1.5
        + Vector((.38 * math.sin(7 * t), .25 * math.sin(9 * t), 0)) * t
        for t in stations
    ]
    radii = [.35 * (1 - t) ** 1.26 + .011 for t in stations]
    prism(vertices, faces, colors, trunk, radii, 11, 0, seed)
    for root in range(5):
        a = math.tau * root / 5 + rng.uniform(-.24, .24)
        point = Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(.60, 1.48)
        prism(vertices, faces, colors, [trunk[1], .6 * point + .1 * up, point - .23 * up],
              [.19, .105, .019], 7, 0, a)
    for branch in range(15):
        t = .32 + .66 * branch / 15
        index = t * (len(trunk) - 1)
        low = int(index)
        origin = trunk[low].lerp(trunk[low + 1], index - low)
        azimuth = branch * 2.399963 + rng.uniform(-.28, .28)
        direction = Vector((math.cos(azimuth), math.sin(azimuth), 0))
        cross = direction.cross(up)
        reach = rng.uniform(2.55, 3.92) * (1.22 - .55 * t)
        elbow = origin + .47 * reach * direction - .32 * up
        tip = origin + reach * direction + rng.uniform(.38, .83) * up
        prism(vertices, faces, colors, [origin, elbow, tip],
              [.145 * (1 - .58 * t), .070, .008], 8, 0, azimuth)
        for number, fraction in enumerate((.20, .37, .51, .66, .84, 1.0)):
            start = elbow.lerp(tip, fraction)
            sign = -1 if number % 2 else 1
            heading = (direction + sign * .72 * cross).normalized()
            end = start + heading * rng.uniform(.56, 1.14) + up * rng.uniform(.14, .40)
            prism(vertices, faces, colors, [start, end], [.027, .0038], 5, 0)
            for offset in (.32, .61, .86, 1.0):
                needle_spray(vertices, faces, colors, start.lerp(end, offset), heading,
                             rng.uniform(.66, 1.12), rng)
    tree = mesh_object(name, vertices, faces, library, materials[0], "near_pine")
    for material in materials[1:]:
        tree.data.materials.append(material)
    tree.data.polygons.foreach_set("material_index", colors)
    tree.data.polygons.foreach_set("use_smooth", [color == 0 for color in colors])
    return tree


def grove(ground, collection, materials, hero, distant, seed):
    rng = random.Random(seed)
    palette = [materials[f"pine{i}"] for i in range(3)]
    near_library = bpy.data.collections.new("Near pine prototypes")
    far_library = bpy.data.collections.new("Distant pine prototypes")
    for i in range(4):
        ledge_pine(f"Near pine {i + 1}", near_library, [materials["bark"], *palette], 522 + i * 39)
        tree_template(f"Distant pine {i + 1}", far_library, materials["bark"], palette, 522 + i * 39, detail=False)

    count = 0
    for name, source, library, slope_limit, authored in (("Near pines", hero, near_library, .46, True),
                                                         ("Distant pine stands", distant, far_library, .33, False)):
        records = []
        for x, y, scale, variant in source:
            p, normal, _, _ = ground.ray_cast(Vector((x, y, 2200)), Vector((0, 0, -1)), 4000)
            if p is None or normal.z < slope_limit:
                require(not authored, f"Near pine at ({x:.2f}, {y:.2f}) has no stable root surface")
                continue
            records.append({"position": (x, y, p.z - PINE_ROOT_SINK), "scale": scale,
                            "variant": variant, "rotation": rng.uniform(0, math.tau)})
        require(bool(records), f"No trees rooted for {name}")
        scatter_object(name, records, library, collection)
        count += len(records)
    return count


def fern_bank(name, ground, patches, collection, materials, seed):
    """Place paired leaflets on curved fronds and root every plant to the shelf."""
    rng = random.Random(seed)
    vertices, faces, shades = [], [], []
    up = Vector((0, 0, 1))
    for x, y, scale, _ in woodland_sites(patches, seed):
        root, normal, _, _ = ground.ray_cast(Vector((x, y, 2200)), -up, 4000)
        if root is None or normal.z < .50:
            continue
        root -= .018 * up
        for _ in range(rng.randrange(5, 9)):
            angle = rng.uniform(0, math.tau)
            direction = Vector((math.cos(angle), math.sin(angle), 0))
            across = up.cross(direction)
            reach = scale * rng.uniform(.40, .93)
            rise = scale * rng.uniform(.25, .53)
            for i in range(1, 9):
                t = i / 9
                spine = root + direction * (reach * t) + up * (rise * math.sin(t * 2.06))
                width = reach * (.12 + .13 * math.sin(t * math.pi)) * (1 - t) ** .50
                for sign in (-1, 1):
                    tip = spine + across * (sign * width) + direction * (.12 * reach) + up * (.056 * rise)
                    base = len(vertices)
                    vertices.extend((tuple(spine - .024 * direction), tuple(spine + .046 * direction), tuple(tip)))
                    faces.append((base, base + 1, base + 2))
                    shades.append(rng.randrange(len(materials)))
    require(bool(faces), f"No grounded ferns for {name}")
    obj = mesh_object(name, vertices, faces, collection, materials[0], "fern_bank")
    for material in materials[1:]:
        obj.data.materials.append(material)
    obj.data.polygons.foreach_set("material_index", shades)
    return obj


def grasses(name, points, collection, mats, seed):
    rng=random.Random(seed)
    vertices,faces,indices=[],[],[]
    for x,y,z,scale in points:
        for j in range(rng.randint(8,16)):
            a=rng.uniform(0,math.tau)
            dx,dy=math.cos(a),math.sin(a)
            reach=scale*rng.uniform(.17,.61)
            h=scale*rng.uniform(.25,.82)
            w=scale*rng.uniform(.018,.047)
            k=len(vertices)
            vertices.extend(((x-dy*w,y+dx*w,z),(x+dy*w,y-dx*w,z),
                             (x+dx*reach*.5+dy*w*.75,y+dy*reach*.5-dx*w*.75,z+h*.62),
                             (x+dx*reach*.5-dy*w*.75,y+dy*reach*.5+dx*w*.75,z+h*.62),
                             (x+dx*reach,y+dy*reach,z+h)))
            faces.extend(((k,k+1,k+2,k+3),(k+3,k+2,k+4)))
            indices.extend([rng.randrange(len(mats))]*2)
    if faces:
        obj=mesh_object(name,vertices,faces,collection,mats[0],"grass_tufts")
        for mat in mats[1:]:
            obj.data.materials.append(mat)
        obj.data.polygons.foreach_set("material_index",indices)


def broadleaf_cover(name, sites, collection, materials, seed):
    """Build leaf rosettes with a raised midrib and varied lean."""
    rng = random.Random(seed)
    vertices, faces, colors = [], [], []
    for x, y, z, scale in sites:
        spread = rng.uniform(.31, .58) * scale
        rotation = rng.uniform(0, math.tau)
        root = Vector((x, y, z))
        for index in range(rng.randint(9, 16)):
            a = index * 2.399963 + rotation + rng.uniform(-.29, .29)
            along = Vector((math.cos(a), math.sin(a), 0))
            across = Vector((-along.y, along.x, 0))
            start = root + along * rng.uniform(.03, .50) * spread
            start.z += scale * rng.uniform(.09, .42)
            length = scale * rng.uniform(.24, .69)
            offset = len(vertices)
            shade = rng.randrange(len(materials))
            width = length * rng.uniform(.135, .253)
            tip_rise = length * rng.uniform(-.27, .38)
            vertices.append(tuple(start))
            for t, breadth in ((.21, .53), (.46, 1), (.73, .77)):
                midrib = start + along * (length * t)
                midrib.z += tip_rise * t + math.sin(math.pi * t) * (.19 * length)
                edge = Vector((0, 0, -width * breadth * .37))
                span = across * (width * breadth)
                vertices.extend(tuple(p) for p in (midrib - span + edge, midrib, midrib + span + edge))
            vertices.append(tuple(start + along * length + Vector((0, 0, tip_rise))))
            cuts = ((0, 1, 2), (0, 2, 3), (1, 4, 5, 2), (2, 5, 6, 3),
                    (4, 7, 8, 5), (5, 8, 9, 6), (7, 10, 8), (8, 10, 9))
            faces.extend(tuple(offset + v for v in cut) for cut in cuts)
            colors.extend([shade] * len(cuts))
    require(bool(faces), f"No groundcover planted for {name}")
    obj = mesh_object(name, vertices, faces, collection, materials[0], "broadleaf_groundcover")
    for material in materials[1:]:
        obj.data.materials.append(material)
    obj.data.polygons.foreach_set("material_index", colors)
    return obj
