"""Near foothills and pine silhouettes for the camera inside the training terrace."""

from pathlib import Path
import math
import random
import bpy
from mathutils import Vector
from build_wanqing_region_study import mesh_object, scatter_object, terrain_tree
from build_wanqing_hut_study import surface

HERE = Path(__file__).resolve().parent
HDR = HERE.parent / "Candidates/yueying-and-north-gate-2026-11-16/Textures/kloppenheim_01_puresky_4k.hdr"


def conifer(mesh_id, *, terrace=False):
    obj = bpy.data.objects["Ridge pine " + str(mesh_id)]
    if terrace:
        obj = obj.copy()
        obj.data = obj.data.copy()
        obj.name = obj.data.name = f"Courtyard pine {mesh_id + 1}"
    mesh = obj.data
    rng = random.Random(4299 + mesh_id)
    vertices, faces, slots = [], [], []

    def tube(path, radii, slot, sides=7):
        base = len(vertices)
        for i, (point, radius) in enumerate(zip(path, radii)):
            axis = (path[min(len(path) - 1, i + 1)] - path[max(0, i - 1)]).normalized()
            e = axis.cross(Vector((0, 1, 0)))
            if e.length < 0.0001:
                e = axis.cross(Vector((1, 0, 0)))
            e.normalize()
            q = axis.cross(e)
            for j in range(sides):
                a = math.tau * j / sides
                vertices.append(tuple(point + radius * (e * math.cos(a) + q * math.sin(a))))
        for i in range(len(path) - 1):
            for j in range(sides):
                a = base + i * sides + j
                b = base + i * sides + (j + 1) % sides
                faces.append((a, b, b + sides, a + sides))
                slots.append(slot)

    def tuft(ctr, d, cross, sz, slot):
        k = len(vertices)
        vertices.append(tuple(ctr + Vector((0, 0, 0.28)) * sz + d * 0.13 * sz))
        vertices.append(tuple(ctr - Vector((0, 0, 0.33)) * sz))
        for j in range(13):
            a = j * math.tau / 13
            r = sz * rng.uniform(0.67, 1.12)
            vertices.append(
                tuple(
                    ctr
                    + d * (r * math.cos(a) * 1.22)
                    + cross * (r * math.sin(a) * 0.74)
                    + Vector((0, 0, rng.uniform(-0.16, 0.09) * sz))
                )
            )
        if terrace:
            # Groups of needles break the hard edges of the older, distant
            # crowns. Each group grows out of the rim of the same bough.
            for j in range(13):
                start = Vector(vertices[k + 2 + j])
                other = Vector(vertices[k + 2 + (j + 1) % 13])
                root = start.lerp(other, .39)
                direction = (root - ctr).normalized()
                normal = Vector((0, 0, 1)).cross(direction).normalized()
                for branch in (-1, 1):
                    tip = root + sz * (direction * rng.uniform(.21, .52) + normal * (.19 * branch))
                    tip.z += sz * rng.uniform(.08, .39)
                    a = len(vertices)
                    vertices.extend((tuple(start), tuple(other), tuple(tip)))
                    faces.append((a, a + 1, a + 2))
                    slots.append(slot if branch < 0 else 2)
        for j in range(13):
            a = k + 2 + j
            b = k + 2 + (j + 1) % 13
            faces.extend(((k, a, b), (k + 1, b, a)))
            slots.extend((slot, 1))

    h = rng.uniform(3.75, 5.45)
    up = Vector((0, 0, 1))
    lean = Vector((rng.uniform(-0.37, 0.52), rng.uniform(-0.26, 0.32), 0))

    def trunk(t):
        turn = .38 * math.sin(5 * t + .45 * mesh_id) * t if terrace else 0
        return (
            up * (t * h - 0.32) + Vector((turn, turn * .37, 0))
            + lean * t * t
            + Vector((0.11 * math.sin(t * 5), 0.08 * math.sin(7 * t), 0)) * t
        )

    tube([trunk(i / 9) for i in range(10)], [0.035 + 0.17 * (1 - i / 9) ** 1.4 for i in range(10)], 0, 10)
    for j in range(7):
        a = math.tau * j / 7
        d = Vector((math.cos(a), math.sin(a), 0))
        tube([trunk(0.13), d * 0.25 - up * 0.03, d * 0.56 - up * 0.40], [0.095, 0.071, 0.014], 0)
    for j in range(24):
        t = (0.33 + 0.65 * j / 24) if terrace else (0.20 + 0.78 * j / 24)
        a = j * 2.39996 + rng.uniform(-0.33, 0.33)
        d = Vector((math.cos(a), math.sin(a), 0))
        cross = up.cross(d)
        reach = (1.75 - 0.98 * t) * rng.uniform(0.71, 1.22)
        if terrace:
            reach *= 1.08 + .29 * math.cos(a)
        root = trunk(t)
        joint = root + d * reach * 0.40 - up * 0.13
        end = root + d * reach + up * (0.09 + 0.19 * t)
        tube([root, joint, end], [0.058 * (1 - 0.65 * t), 0.034, 0.008], 0)
        for n in range(5):
            f = 0.40 + 0.13 * n
            center = joint.lerp(end, f)
            side = 1 if n % 2 else -1
            sprig = center + side * cross * (0.16 + 0.25 * (1 - t)) + d * 0.16 + up * 0.055
            tube([center, sprig], [0.022, 0.009], 0, 5)
            tuft(
                sprig,
                d,
                cross,
                (0.26 + 0.25 * (1 - t)) * rng.uniform(0.71, 1.06),
                2 + (n + j + mesh_id) % 2,
            )
    tuft(trunk(0.95), Vector((1, 0, 0)), Vector((0, 1, 0)), 0.36, 3)
    mesh.clear_geometry()
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    mesh.polygons.foreach_set("material_index", slots)
    for p in mesh.polygons:
        p.use_smooth = True
    return obj


def terrace_grove():
    """Frame the paved court without introducing trunks on the walkable floor."""
    mountains = bpy.data.collections["Three ranges beyond the practice terrace"]
    # These authored trees belong to the first horizon layer. Leave a
    # window onto the lookout and frame the open side of the practice ring.
    sites = (
        (-11.1, -8.1, 1.74, 1.17), (-13.2, -4.8, 1.36, -.73),
        (-15.2, -.9, 1.82, .21), (-12.6, 5.1, 1.51, .97),
        (-10.9, 8.3, 1.95, 2.46), (-8.3, 11.7, 1.32, -2.4),
        (10.9, 9.8, 1.68, 1.41), (13.8, 5.9, 1.75, -1.72),
        (13.1, -2.5, 1.35, .36), (11.8, -7.8, 1.76, -.34),
        (5.0, -12.7, 1.64, -1.13), (-5.6, -13.4, 1.82, .32),
    )
    trees = [conifer(k, terrace=True) for k in range(4)]
    for i, (x, y, scale, yaw) in enumerate(sites):
        prototype = trees[i % len(trees)]
        tree = prototype if i < len(trees) else prototype.copy()
        if not all(m.get("horizon") for m in tree.data.materials):
            raise ValueError("The pine and every crown layer must share the horizon transform")
        mountains.objects.link(tree)
        tree.location = (x, y, -.08)
        tree.rotation_euler = (0, 0, yaw)
        tree.scale = (scale,) * 3

    # Gather windblown needles in the joints on the sheltered side of the
    # outer flags. The slightly folded blades are lit from their own normals.
    edge = bpy.data.collections["Practice floor and brass corner marks"]
    dry = surface("Copper pine litter", (.37, .18, .052), .71)
    green = surface("Fallen juniper tips", (.139, .162, .067), .86)
    rng = random.Random(8238)
    vertices, faces, slots = [], [], []
    for _ in range(112):
        x = rng.uniform(-6.97, 6.97)
        y = -5.0 + rng.choice((1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12)) * 1.08
        if math.hypot(x, y - 1.9) < 3.7:
            continue
        for _ in range(rng.randrange(4, 11)):
            root = Vector((x + rng.uniform(-.13, .13), y + rng.uniform(-.085, .085), .0016))
            angle = rng.uniform(-.75, 1.74)
            axis = Vector((math.cos(angle), math.sin(angle), 0))
            side = Vector((-axis.y, axis.x, 0))
            length = rng.uniform(.058, .126)
            middle = root + axis * (.43 * length) + Vector((0, 0, rng.uniform(.003, .009)))
            tip = root + axis * length + side * rng.uniform(-.024, .024)
            k = len(vertices)
            vertices.extend((root, middle - side * .006, tip, middle + side * .006, middle + Vector((0, 0, .003))))
            faces.extend((k + j, k + (j + 1) % 4, k + 4) for j in range(4))
            slots.extend([int(rng.random() < .37)] * 4)
    litter = mesh_object("Needles in the joints", vertices, faces, edge, dry, "litter")
    litter.data.materials.append(green)
    litter.data.polygons.foreach_set("material_index", slots)


def model():
    mountains = bpy.data.collections["Three ranges beyond the practice terrace"]
    for i in range(4):
        conifer(i)
    earth = surface("Granite shoulders below the forest", (0.23, 0.27, 0.21), 0.88)
    earth["horizon"] = True
    pts, faces = [], []
    angles = 208
    for row in range(27):
        u = row / 26
        for j in range(angles):
            t = math.tau * j / angles
            r = 15 + u * 31 + (1.1 * math.sin(5 * t) + 1.34 * math.cos(2 * t)) * u
            ridge = (2.7 + 1.6 * math.sin(5 * t) + 0.85 * math.sin(13 * t + 0.8)) * math.sin(
                0.95 * math.pi * u
            ) ** 0.95
            fold = (0.58 * math.sin(19 * t + u * 6) + 0.31 * math.cos(t * 31 - u * 7)) * math.sin(
                0.98 * math.pi * u
            )
            z = -0.36 + ridge + fold + 0.27 * math.cos(u * 13 - t * 5) * u
            pts.append((r * math.sin(t), r * math.cos(t), z))
            if row:
                a = (row - 1) * angles + j
                b = (row - 1) * angles + (j + 1) % angles
                faces.append((a, b, b + angles, a + angles))
    apron = mesh_object("Weathered foothills meeting the earth", pts, faces, mountains, earth, "foothill")
    for p in apron.data.polygons:
        p.use_smooth = True
    slopes = [apron] + [o for o in mountains.objects if o.name.startswith("Folded mountain range")]
    bpy.context.view_layer.update()
    bvh = terrain_tree(slopes).tree
    old = bpy.data.objects["Pines rooted on the ridge slopes"]
    for item in old.data.vertices:
        x, y, z = item.co
        hit = bvh.ray_cast(Vector((x, y, 80)), Vector((0, 0, -1)), 110)[0]
        if hit is None:
            raise ValueError("Root outside the mountain")
        item.co.z = hit.z - 0.19
    rng = random.Random(29147)
    grove = []
    for _ in range(146):
        t = rng.uniform(0, math.tau)
        r = rng.uniform(20, 37)
        x, y = r * math.sin(t), r * math.cos(t)
        hit = bvh.ray_cast(Vector((x, y, 80)), Vector((0, 0, -1)), 110)[0]
        if hit and hit.z > 0:
            grove.append(
                dict(
                    position=(x, y, hit.z - 0.17),
                    scale=rng.uniform(0.58, 1.08),
                    rotation=rng.uniform(0, math.tau),
                    variant=rng.randrange(4),
                )
            )
    scatter_object(
        "Pines rising through the near granite",
        grove,
        bpy.data.collections["Ridge pine models"],
        mountains,
    )

    # Reuse the scanned outcrop silhouette. Bury the fractured base of each group in
    # the local slope so the trees and stone share one continuous ground surface.
    scan = bpy.data.objects["Scanned outcrop"]
    rockdata = scan.data.copy()
    rockdata.name = "Fractured rock occupied by the lower woods"
    rockdata.materials.clear()
    rockmat = surface("Forest bedrock clay", (0.22, 0.245, 0.21), 0.87)
    rockmat["horizon"] = True
    rockdata.materials.append(rockmat)
    from mathutils import Matrix

    library = bpy.data.collections.new("Scanned lower woodland outcrops")
    for k in range(3):
        data = rockdata if k == 0 else rockdata.copy()
        if k:
            data.transform(
                Matrix.Rotation((-0.16 if k == 1 else 0.22), 4, "X")
                @ Matrix.Diagonal((1.07 if k == 1 else 0.85, 0.84 if k == 1 else 1.12, 0.80, 1))
            )
        proto = bpy.data.objects.new("Granite ledge in pine woodland " + str(k), data)
        library.objects.link(proto)
    sites = []
    for _ in range(62):
        angle = rng.uniform(-math.pi, math.pi)
        radius = rng.uniform(15, 52)
        x = radius * math.sin(angle)
        y = radius * math.cos(angle)
        contact = bvh.ray_cast(Vector((x, y, 80)), Vector((0, 0, -1)), 105)[0]
        z = max(0, contact.z) if contact else 0
        scale = rng.uniform(0.24, 0.64)
        sites.append(
            dict(
                position=(x, y, z - scale * rng.uniform(1.2, 2.2)),
                scale=scale,
                rotation=angle + rng.uniform(-0.78, 0.73),
                variant=rng.randrange(3),
            )
        )
    scatter_object("Granite breaking through the foothills", sites, library, mountains)


def dress():
    from build_valley import vertex_tint
    import numpy as np

    # The library's continuous rock surface and the forest loam have no masonry joints.
    rock = bpy.data.materials["Lookout bedrock"]
    earth = bpy.data.materials["Open mountain earth"]
    mapped = set()
    for obj in bpy.data.objects:
        hill = obj.name.startswith("Folded mountain range")
        apron = obj.name == "Weathered foothills meeting the earth"
        outcrop = obj.name.startswith("Granite ledge in pine woodland")
        if not (hill or apron or outcrop) or obj.data in mapped:
            continue
        mapped.add(obj.data)
        mesh = obj.data
        source = earth if apron else rock
        mat = source.copy()
        mat.name = mesh.name + " · forest floor" if apron else mesh.name + " · weathered rock"
        mat["horizon"] = True
        gain = next(n for n in mat.node_tree.nodes if n.type == "MIX_RGB" and n.blend_type == "MULTIPLY")
        gain.inputs[2].default_value = (
            (0.49, 0.62, 0.45, 1)
            if apron
            else ((0.72, 0.79, 0.73, 1) if outcrop else (0.45, 0.56, 0.52, 1))
        )
        mesh.materials[0] = mat
        uv = mesh.uv_layers.get("Surface metres") or mesh.uv_layers.new(name="Surface metres")
        for face in mesh.polygons:
            n = face.normal
            axes = (
                (1, 2)
                if abs(n.x) > max(abs(n.y), abs(n.z))
                else ((0, 2) if abs(n.y) > abs(n.z) else (0, 1))
            )
            for idx in face.loop_indices:
                p = mesh.vertices[mesh.loops[idx].vertex_index].co
                uv.uv[idx].vector = (p[axes[0]], p[axes[1]])
        if apron:
            tones = []
            for v in mesh.vertices:
                x, y, z = v.co
                sun = 0.5 + 0.5 * math.sin(0.41 * x + 0.31 * math.cos(y * 0.7)) * math.cos(
                    y * 0.31 - x * 0.12
                )
                tones.append((0.076 + 0.072 * sun, 0.107 + 0.062 * sun, 0.062 + 0.039 * sun))
            vertex_tint(obj, np.asarray(tones), "Pine needle floor and lichen")
    world = bpy.context.scene.world
    if world.node_tree is None:
        world.use_nodes = True
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    env = nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(HDR), check_existing=True)
    env.image.pack()
    bg = next((node for node in nodes if node.type == "BACKGROUND"), None) or nodes.new(
        "ShaderNodeBackground"
    )
    dest = next((node for node in nodes if node.type == "OUTPUT_WORLD"), None) or nodes.new(
        "ShaderNodeOutputWorld"
    )
    links.new(env.outputs[0], bg.inputs[0])
    links.new(bg.outputs[0], dest.inputs["Surface"])
