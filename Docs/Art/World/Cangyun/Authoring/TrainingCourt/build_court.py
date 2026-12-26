"""A level flagstone practice terrace framed by three modeled mountain ranges."""

import math
from pathlib import Path
import random
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
CANDIDATES = HERE.parent / "Candidates"
ROAD = CANDIDATES / "pingxi-woodland-road"
sys.path[:0] = [
    str(ROAD),
    str(CANDIDATES / "mountain-sect-and-cliff-2026-11-12"),
    str(CANDIDATES / "wanqing-valley-2026-11-12"),
    str(CANDIDATES / "youdu-lantern-quay-2026-11-17"),
    str(HERE.parent),
    str(HERE),
]
import court_landscape
from architecture import beam, box, roof
from build_wanqing_hut_study import camera, surface
from build_wanqing_region_study import group, mesh_object, scatter_object, terrain_tree
from mathutils import Vector
from joinery import bearing_column
from pingxi_materials import metric_uvs
from vegetation import grasses
from build_valley import vertex_tint
from workshop_props import fibre_palette, finish, practice_post


def wooded_slopes(terrain, group, rng):
    needles = [
        surface("Distant pine foliage " + str(i), c, 0.84)
        for i, c in enumerate(((0.068, 0.117, 0.092), (0.106, 0.159, 0.114), (0.158, 0.189, 0.129)))
    ]
    bark = surface("Distant pine trunks", (0.14, 0.105, 0.070), 0.84)
    for m in [bark, *needles]:
        m["horizon"] = True
    library = bpy.data.collections.new("Ridge pine models")
    for variant in range(4):
        verts, faces, slots = [], [], []

        def limb(a, b, r1, r2, slot):
            start = len(verts)
            axis = (b - a).normalized()
            side = axis.cross(Vector((0, 1, 0))).normalized()
            up = axis.cross(side)
            for pos, r in ((a, r1), (b, r2)):
                for k in range(6):
                    t = math.tau * k / 6
                    verts.append(tuple(pos + r * (side * math.cos(t) + up * math.sin(t))))
            for k in range(6):
                j = (k + 1) % 6
                faces.append((start + k, start + j, start + 6 + j, start + 6 + k))
                slots.append(slot)

        height = rng.uniform(3.2, 4.8)
        limb(Vector((0, 0, -0.14)), Vector((0.08, 0.12, height)), 0.16, 0.025, 0)
        for j in range(18):
            t = j / 18
            angle = j * 2.40 + variant * 0.54
            reach = (1 - 0.78 * t) * rng.uniform(0.82, 1.33)
            root = Vector((0.08 * t, 0.12 * t, height * (0.22 + 0.76 * t)))
            end = root + Vector((math.cos(angle) * reach, math.sin(angle) * reach, 0.16 + 0.21 * t))
            limb(root, end, 0.042 * (1 - 0.5 * t), 0.013, 0)
            center = root.lerp(end, 0.72)
            start = len(verts)
            verts.extend(
                (
                    tuple(center + Vector((0, 0, 0.24 * reach))),
                    tuple(center - Vector((0, 0, 0.15 * reach))),
                )
            )
            for k in range(9):
                a = math.tau * k / 9
                r = reach * rng.uniform(0.47, 0.73)
                verts.append(
                    tuple(center + Vector((r * math.cos(a), r * math.sin(a), rng.uniform(-0.05, 0.09))))
                )
            for k in range(9):
                a = start + 2 + k
                b = start + 2 + (k + 1) % 9
                faces.extend(((start, a, b), (start + 1, b, a)))
                slots.extend((1 + (j + variant) % 3, 1))
        tree = mesh_object("Ridge pine " + str(variant), verts, faces, library, bark, "pine")
        for m in needles:
            tree.data.materials.append(m)
        tree.data.polygons.foreach_set("material_index", slots)
    trees = []
    for _ in range(330):
        a = rng.uniform(0, math.tau)
        r = rng.choice((38, 42, 54, 59)) + rng.uniform(-3.4, 3.8)
        x, y = r * math.sin(a), r * math.cos(a)
        if abs(x) < 7 and 32 < y < 48:
            continue
        hit = terrain.ray_cast(Vector((x, y, 75)), Vector((0, 0, -1)), 90)[0]
        if hit and hit.z > 0.4:
            trees.append(
                {
                    "position": (x, y, hit.z - 0.04),
                    "scale": rng.uniform(0.48, 1.20),
                    "rotation": rng.uniform(0, math.tau),
                    "variant": rng.randrange(4),
                }
            )
    scatter_object("Pines rooted on the ridge slopes", trees, library, group)


def lookout_spur(center, group, rock):
    x, y, z = center
    radii = (
        (0.99, -0.2),
        (1.05, 0.18),
        (0.92, 0.38),
        (0.97, 0.48),
        (0.77, 0.55),
        (0.81, 0.68),
        (0.65, 0.86),
        (0.57, 1),
    )
    verts, faces = [], []
    for j, (radius, h) in enumerate(radii):
        for k in range(26):
            a = math.tau * k / 26
            fault = 1 + 0.091 * math.cos(5 * a + 0.4 * j) + 0.046 * math.sin(9 * a - j * 0.12)
            verts.append(
                (
                    x + 9.6 * radius * fault * math.cos(a),
                    y + 8.5 * radius * fault * math.sin(a),
                    -2 + (z + 2) * h + 0.28 * math.cos(5 * a + j),
                )
            )
            if j:
                i = (j - 1) * 26 + k
                q = (j - 1) * 26 + (k + 1) % 26
                faces.append((i, q, q + 26, i + 26))
    faces.append(tuple(range(len(verts) - 26, len(verts))))
    return mesh_object("Weathered spur beneath the lookout", verts, faces, group, rock, "lookout_rock")


def bedrock_faces(center, collection, rock, rng):
    scan = CANDIDATES / "cangbo-gorge-2026-11-17/Textures/rock_face_01/rock_face_01_2k.blend"
    with bpy.data.libraries.load(str(scan), link=False) as (_, data):
        data.objects = ["rock_face_01"]
    source = data.objects[0]
    source.name = "Scanned outcrop"
    source.data.materials.clear()
    source.data.materials.append(rock)
    collection.objects.link(source)
    lod = source.modifiers.new("Ridge viewing distance", "DECIMATE")
    lod.ratio = 0.19
    bpy.context.view_layer.objects.active = source
    bpy.ops.object.modifier_apply(modifier=lod.name)
    x, y, z = center
    for i in range(15):
        o = source if i == 0 else source.copy()
        if i:
            collection.objects.link(o)
        tier = i % 3
        a = -math.pi + (i // 3 + 0.31 * tier) * math.pi / 4.65
        radius = (0.88, 0.75, 0.66)[tier]
        o.location = (
            x + 9.2 * radius * math.cos(a),
            y + 7.8 * radius * math.sin(a),
            z * (0.16 + 0.26 * tier) - 0.7,
        )
        o.rotation_euler = (
            rng.uniform(-0.22, 0.26),
            rng.uniform(-0.23, 0.33),
            a + rng.uniform(-0.7, 0.7),
        )
        o.scale = (rng.uniform(0.56, 0.82), rng.uniform(0.42, 0.73), rng.uniform(0.58, 0.91))


def field_rings():
    """Keep the field clear of the paved terrace and its nearby triangles small."""
    vertices, faces = [], []
    for reach in (0, 2, 8, 24, 64, 256, 1024, 4096, 9000):
        half_x = 7.12 + reach
        south, north = -4.97 - reach, 9.01 + reach
        base = len(vertices)
        vertices.extend((x, y, -0.010) for x, y in (
            (-half_x, south), (half_x, south), (half_x, north), (-half_x, north)
        ))
        if base:
            for i in range(4):
                j = (i + 1) % 4
                faces.append((base + i, base + j, base - 4 + j, base - 4 + i))
    return vertices, faces


def model(output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    deck = group("Practice floor and brass corner marks")
    mountains = group("Three ranges beyond the practice terrace")
    temple = group("Timber lookout on the ridge")
    stone = surface("Practice flagstone", (0.25, 0.26, 0.24), 0.83)
    grout = surface("Sheltered paving joints", (0.14, 0.15, 0.13), 0.91)
    bronze = surface("Octagonal brass markers", (0.44, 0.28, 0.10), 0.44, 0.55)
    # The player stands at y=0 in Metal. All stone tops share that plane.
    rng = random.Random(3107)
    for row in range(13):
        y = -5.0 + (row + 0.5) * 1.08
        boundaries = (
            [-7.15]
            + [x + 0.55 * (row % 2) + rng.uniform(-0.055, 0.055) for x in np.arange(-6.2, 6.4, 1.22)]
            + [7.15]
        )
        for a, b in zip(boundaries, boundaries[1:]):
            box(
                "Dressed practice flag",
                ((a + b) / 2, y, -0.064),
                (b - a - 0.016, 1.065, 0.128),
                deck,
                stone,
                0.011,
            )
    box("Ground under joints", (0, 1.9, -0.109), (14.4, 14.2, 0.20), deck, grout, 0.003)
    for x in (-6.44, 6.44):
        for y in (-4.32, 8.26):
            beam("Octagonal corner boss", (x, y, -0.003), (x, y, 0.002), 0.135, deck, bronze, vertices=8)
    ground = surface("Open mountain earth", (0.21, 0.245, 0.17), 0.89)
    mesh_object(
        "Level earth beyond the flags",
        *field_rings(),
        deck,
        ground,
        "level_ground",
    )

    blades = [
        surface("Grass beside the stone " + str(i), c, 0.87)
        for i, c in enumerate(((0.09, 0.15, 0.077), (0.18, 0.22, 0.12), (0.27, 0.23, 0.14)))
    ]
    sites = []
    for _ in range(90):
        t = rng.uniform(0, math.tau)
        radius = rng.uniform(10, 32)
        cx, cy = radius * math.sin(t), radius * math.cos(t)
        for _ in range(9):
            x, y = rng.gauss(cx, 0.76), rng.gauss(cy, 0.76)
            if abs(x) > 7.3 or y < -5.1 or y > 9.2:
                sites.append((x, y, -0.012, rng.uniform(0.23, 0.68)))
    grasses("Sedges at the field edge", sites, deck, blades, 1843)

    def ridge(t, band):
        return (
            4.8
            + band * 3.6
            + (2.8 + band) * math.sin(t * 5 + 0.8 * band)
            + 2.6 * math.cos(t * 9 - 1.2 * band)
            + 1.3 * math.sin(17 * t + 0.7)
        )

    ranges = []
    for band, (distance, color) in enumerate(
        ((40, (0.113, 0.166, 0.154)), (59, (0.219, 0.283, 0.286)), (81, (0.39, 0.47, 0.49)))
    ):
        rock = surface(f"Mountain ridge {band + 1}", color, 0.89)
        rock["horizon"] = True
        verts, faces = [], []
        count = 320
        tones = []
        for j, depth in enumerate(np.linspace(-9, 8, 28)):
            rise = np.interp(depth, (-9, -5, -3, 0, 2, 5, 8), (-0.15, 0.23, 0.62, 1, 0.79, 0.41, -0.20))
            for i in range(count):
                t = math.tau * i / count
                s = t + 0.013 * math.sin(t * 13 + band + depth * 0.12)
                fold = math.sin(22 * t + 0.37 * depth + 0.51 * band) + 0.61 * math.sin(
                    43 * t - 0.29 * depth
                )
                r = (
                    distance
                    + depth
                    + 2.4 * math.sin(3 * t + 0.9 * band)
                    + 1.25 * math.sin(7 * t)
                    + 0.45 * fold
                )
                z = -2.4 + rise * (5 + ridge(s, band)) + 0.58 * math.sin(19 * t + 0.31 * depth)
                z += rise * (
                    1.12 * fold + 0.59 * math.sin(53 * t + band) + 0.28 * math.sin(81 * t + 0.6 * depth)
                )
                verts.append((r * math.sin(s), r * math.cos(s), z))
                exposed = np.clip((rise - 0.26) * 0.86 + 0.20 * fold, 0, 1)
                soil = np.asarray(color) * (0.49 + 0.20 * (1 + math.cos(8 * t - depth * 0.41)))
                stone = np.asarray(color) * np.array([1.40, 1.26, 1.16])
                tones.append(soil * (1 - exposed) + stone * exposed)
                if j:
                    a = (j - 1) * count + i
                    b = (j - 1) * count + (i + 1) % count
                    faces.append((a, b, b + count, a + count))
        obj = mesh_object(f"Folded mountain range {band + 1}", verts, faces, mountains, rock, "ridge")
        vertex_tint(obj, np.asarray(tones), "Court slope tint")
        ranges.append(obj)
        for f in obj.data.polygons:
            f.use_smooth = True

    # The lookout sits on the same first ridge surface as the layered cliffs.
    ground_tree = terrain_tree(ranges).tree
    x, y, z = ground_tree.ray_cast(Vector((0, 40, 70)), Vector((0, 0, -1)), 90)[0]
    footing = surface("Lookout cut granite", (0.31, 0.32, 0.29), 0.83)
    wood = surface("Lookout cypress", (0.27, 0.125, 0.069), 0.76)
    tile = surface("Lookout glazed tiles", (0.105, 0.151, 0.16), 0.49)
    for mat in (footing, wood, tile):
        mat["horizon"] = True
    rock = surface("Lookout bedrock", (0.23, 0.25, 0.24), 0.84)
    rock["horizon"] = True
    lookout_spur((x, y, z), temple, rock)
    bedrock_faces((x, y, z), temple, rock, rng)
    wooded_slopes(ground_tree, mountains, rng)
    box("Stone seat under the plinth", (x, y, z - 0.15), (8.8, 6.5, 0.32), temple, footing, 0.05)
    box("Lookout plinth", (x, y, z + 0.12), (9, 6.7, 0.24), temple, footing, 0.06)
    for xx in (-3.1, 0, 3.1):
        for yy in (-1.95, 1.95):
            bearing_column(
                "Lookout column",
                xx,
                y + yy,
                z + 0.24,
                3.25,
                0.18,
                temple,
                {"stone": footing, "wood": wood, "oldwood": wood},
            )
    for yy in (-1.95, 1.95):
        box("Horizontal tie", (0, y + yy, z + 3.46), (7.7, 0.29, 0.34), temple, wood, 0.018)
    roof("Lookout pantiles", (x, y, z + 3.58), (9.3, 6.9), 1.88, 0.41, temple, tile, wood)
    practice_post()
    court_landscape.model()
    scene.camera = camera("Practice terrace", (0.25, -5.5, 1.8), (0, 12, 2.9), 32, temple)
    light = bpy.data.lights.new("Afternoon sun", "SUN")
    light.energy = 3.0
    sun = bpy.data.objects.new(light.name, light)
    temple.objects.link(sun)
    sun.rotation_euler = (0.74, -0.42, -0.65)
    scene.render.engine = "CYCLES"
    scene.world = bpy.data.worlds.new("Open sky")
    scene.world.color = (0.32, 0.39, 0.46)
    scene.render.resolution_x, scene.render.resolution_y = 1280, 760
    scene.render.resolution_percentage = 100
    bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)


def dress(source, output):
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    bpy.context.preferences.filepaths.save_version = 0
    scans = {
        "Practice flagstone": "Uneven grey kiln-fired pantiles",
        "Open mountain earth": "Compact wet loam with leaf litter",
        "Lookout cut granite": "Moss-dark field stone",
        "Lookout bedrock": "Uneven grey kiln-fired pantiles",
        "Lookout cypress": "Hand-hewn and worn timber",
        "Lookout glazed tiles": "Uneven grey kiln-fired pantiles",
    }
    with bpy.data.libraries.load(str(ROAD / "Cangyun_Pingxi.blend"), link=False) as (_, data):
        data.materials = list(dict.fromkeys(scans.values()))
    for name, scan in scans.items():
        clay = bpy.data.materials[name]
        finished = bpy.data.materials[scan].copy()
        horizon = clay.get("horizon", False)
        clay.user_remap(finished)
        bpy.data.materials.remove(clay)
        finished.name = name
        finished["horizon"] = horizon
        # Grain is projected in object metres on each fitted component.
        finished["scan_uv"] = "Surface metres"
        for node in finished.node_tree.nodes:
            if node.type == "UVMAP":
                node.uv_map = "Surface metres"
    # The moving post and the lookout can share the scan, but only the lookout
    # moves with the horizon. Keep the post's original lengthwise timber UVs.
    from surface_scans import TIMBER_UV
    post = bpy.data.collections["Replaceable rope-wrapped training post"]
    post_wood = bpy.data.materials["Hand-hewn and worn timber"]
    dark = post_wood.copy()
    dark.name = "Oiled socket and end grain"
    gain = next(n for n in dark.node_tree.nodes if n.type == "MIX_RGB" and n.blend_type == "MULTIPLY")
    gain.inputs[2].default_value = (.41,.30,.20,1)
    if post_wood.get("scan_uv") != TIMBER_UV:
        raise ValueError("Practice timber is missing its lengthwise grain coordinates")
    finish(post, dict(fibre_palette(), wood=post_wood, darkwood=dark, stone=bpy.data.materials["Practice flagstone"]))
    # Each cut slab receives its own piece of the stone scan.
    metric_uvs()
    uv_rng = random.Random(8401)
    for slab in sorted(
        (o for o in bpy.context.scene.objects if o.name.startswith("Dressed practice flag")),
        key=lambda o: o.name,
    ):
        layer = slab.data.uv_layers["Surface metres"]
        shift = np.array((uv_rng.uniform(0, 7), uv_rng.uniform(0, 7)), dtype="f")
        uv = np.empty((len(layer.uv), 2), dtype="f")
        layer.uv.foreach_get("vector", uv.ravel())
        angle = uv_rng.choice((0, math.pi * 0.5, math.pi))
        rotation = np.array(
            ((math.cos(angle), -math.sin(angle)), (math.sin(angle), math.cos(angle))), dtype="f"
        )
        layer.uv.foreach_set("vector", np.ascontiguousarray(uv @ rotation + shift).ravel())
    court_landscape.dress()
    court_landscape.terrace_grove()
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)


if __name__ == "__main__":
    action, *paths = sys.argv[sys.argv.index("--") + 1 :]
    if action == "model":
        model(Path(paths[0]).resolve())
    elif action == "dress":
        dress(*(Path(p).resolve() for p in paths))
    elif action == "export":
        from export_pingxi import export

        source, target = (Path(p).resolve() for p in paths)
        from walk_surfaces import export_sky
        export(source, target, name="training_court", shared_sky="training_sky.png")
        export_sky(bpy.context.scene, target, filename="training_sky.png", width=4096)
    else:
        raise ValueError(action)
