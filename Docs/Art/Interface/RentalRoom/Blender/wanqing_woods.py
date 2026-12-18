"""The rain-soaked threshold and the five mountain wolves seen from the eaves."""

import math
import random

import bpy
import numpy as np
import wanqing_grove
import wanqing_seepage
from bank_flora import WILLOW
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from surface_image import chart, glaze
from wanqing_forest import Coat
from wanqing_mesh import assembly
from wanqing_muzzle import Muzzle
from wanqing_pelage import garnet
from wanqing_trail import EXTENT, LEVEL, sampling
from wanqing_wash import washing
from wanqing_wolves import breathing, paw_centres
from wanqing_woodland import ALDER, Cedars, ferns, litter
from workshop import (
    GRAIN_UV,
    MAT,
    ROOT,
    ellipsoid,
    empty,
    material,
    mesh,
    metric_uv,
)

WOLF = ROOT / "Docs/Art/World/Cangyun/Authoring/MountainWolf/MountainWolf.blend"


def head_turn(mesh, yaw, pitch):
    centre = Vector((0, -.35, .71))
    rotation = Matrix.Rotation(yaw, 3, "Z") @ Matrix.Rotation(pitch, 3, "X")
    for vertex in mesh.vertices:
        p = vertex.co
        w = min(1, max(0, (-p.y - .26) / .285)) * min(1, max(0, (p.z - .377) / .26))
        p += (rotation @ (p - centre) - (p - centre)) * (w * w * (3 - 2 * w))
    mesh.update()


def pack(terrain):
    """The local CC0 mountain wolf, with different alert and stride poses baked into each silhouette."""
    with bpy.data.libraries.load(str(WOLF), link=False) as (library, selected):
        if len(library.objects) != 1:
            raise ValueError("The mountain wolf source must contain a single animal")
        selected.objects = library.objects
    body, = selected.objects
    bpy.context.scene.collection.objects.link(body)
    keys = body.data.shape_keys.key_blocks
    muzzle = Muzzle(body.data)
    coat = Coat(body.data)
    material("Wet whiskers", (.20, .21, .193), .396)
    glaze("Garnet iris", garnet(), .226, repeat=False, emit=.74)
    material("Sky glint", (.54, .49, .39), .14, emission=1.17)
    camera = Vector((2.68, -2.35, 1.01))
    # Three in the clearing, with the last two emerging from the mist behind them.
    formation = ((4.03, 2.24, 1.48, .131), (5.859, 2.66, 1.37, -.47), (2.627, 3.04, 1.34, .336),
                 (6.096, 4.54, 1.368, -.435), (3.377, 4.78, 1.33, -.13))
    paws = []
    for i, (x, y, scale, turn) in enumerate(formation):
        root = empty("Wolf" + str(i), (x, y, -.013))
        root.rotation_euler.z = math.atan2(camera.x - x, y - camera.y) + turn
        root.scale = (scale,) * 3
        keys["Alert breath"].value = (.84, .2, .75, .22, .39)[i]
        keys["Stride right"].value = (.26, 0, 0, .36, .18)[i]
        keys["Stride left"].value = (0, .32, .49, 0, 0)[i]
        deps = bpy.context.evaluated_depsgraph_get()
        posed = bpy.data.meshes.new_from_object(body.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps)
        head_turn(posed, (-.103, .336, -.229, .176, .35)[i], (.206, .355, .294, .14, .15)[i])
        muzzle.eyes(root, posed)
        muzzle.whiskers(root, posed, 936 + i)
        posed.name = "Winter pelage " + str(i)
        obj = bpy.data.objects.new("Black-backed wolf", posed)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = root
        bpy.context.view_layer.update()
        coat.guard(posed, i)
        breathing(obj, terrain)
        paws.extend((root.matrix_world @ pad).xy for pad in paw_centres(root))
    bpy.data.objects.remove(body, do_unlink=True)
    return paws


def grove(rng, terrain):
    names = ["Near pine 1", "Near pine 2", "Distant pine 1", "Distant pine 2"]
    with bpy.data.libraries.load(str(WILLOW), link=False) as (library, selected):
        if not set(names) <= set(library.objects):
            raise ValueError("The Cangyun pine meshes are missing")
        selected.objects = names
    for i, hue in enumerate(((.021, .062, .042), (.038, .087, .065), (.078, .127, .086))):
        material(f"Rain needles {i}", hue, .69)
    trees = []
    for source in selected.objects:
        trees.append(source.data.copy())
        bpy.data.objects.remove(source, do_unlink=True)
    for i in range(wanqing_grove.FOREST.total):
        near = i < wanqing_grove.FOREST.near
        x = (1.32, 2.47, 4.81, 7.22, -1.18, -.04)[i] if near else rng.uniform(-4, 12)
        y = rng.uniform(5.9, 7.1) if near else rng.uniform(7.2, 12.79)
        model = trees[i % 2 + (0 if near else 2)]
        obj = bpy.data.objects.new(wanqing_grove.FOREST.names[0], model)
        bpy.context.scene.collection.objects.link(obj)
        hit = terrain.ray_cast((x, y, 3), (0, 0, -1), 6)[0]
        if hit is None:
            raise ValueError(f"No forest ground at {(x, y)}")
        obj.location = (x, y, hit.z - .075)
        obj.rotation_euler.z = rng.random() * math.tau
        scale = rng.uniform(.31, .56)
        obj.scale = (scale, scale, scale * rng.uniform(.93, 1.14))
    wanqing_grove.grow(bpy.context.scene, wanqing_grove.FOREST)
    cedars = Cedars()
    for i in range(27):
        cedars.tree(rng.uniform(-3, 11), rng.uniform(5.62, 11), rng.uniform(5, 8), rng.uniform(-.37, .36), rng.uniform(.065, .18))
    for x, y in ((1.72, 4.12), (7.12, 1.4), (1.627, 3.519), (6.553, 4.063), (-1.287, 4.034)):
        cedars.tree(x, y, 6.2, rng.uniform(-.37, .36), rng.uniform(.065, .18))
    for x, y in ((7.35, 3.94), (7.84, 5.11), (7.073, 4.46), (8.33, 4.935), (8.716, 5.8)):
        cedars.tree(x, y, 5.33, rng.uniform(-.53, .41), rng.uniform(.049, .108))
    cedars.finish()


def floor():
    verts, faces = [], []
    domain, rows, basins = sampling()
    n = len(domain) - 1
    x0, x1, y0, y1 = wanqing_seepage.EXTENT
    for j, y in enumerate(rows):
        for i, x in enumerate(domain):
            raised = min(1, max(0, (y - 5.46) * .57))
            z = -.009 + .012 * noise.noise(Vector((3 * x, 3 * y, 0)))
            z += raised * (.4 + .58 * noise.fractal(Vector((.47 * x, .39 * y, 1)), 1, 2, 3))
            z += basins[j, i] * (LEVEL - .026 - z)
            verts.append((x, y, z))
            # The hut has its own floor in both states. No duplicate terrain behind its reflection.
            if not (i and j) or (x > x0 and domain[i - 1] < x1 and y > y0 and rows[j - 1] < y1):
                continue
            k = len(verts) - 1
            # The same diagonal for planting, collision checks and runtime tessellation.
            faces.extend(((k - n - 2, k - n - 1, k), (k - n - 2, k, k - 1)))
    use, indices = np.unique(np.ravel(faces), return_inverse=True)
    verts = np.asarray(verts)[use]
    obj = mesh("Saturated trail", verts, indices.reshape(-1, 3), "Rain soil", smooth=True)
    tile = MAT["Rain soil"]["uv_meters"]
    # Rain soil is shared with the hut floor. Both meshes must expose the
    # chart requested by the scan's colour, normal and roughness nodes.
    chart(obj, [(x / tile + .11, y / tile + .23) for x, y, _ in verts], name=GRAIN_UV)
    x0, x1, y0, y1 = EXTENT
    mark = empty("TrailRunoff", ((x0 + x1) / 2, (y0 + y1) / 2, LEVEL))
    dx, dy = (x1 - x0) / 2, (y1 - y0) / 2
    material("Standing water", (.066, .107, .166), .119)
    pool = mesh("Rain hollows", [(-dx, -dy, 0), (dx, -dy, 0), (dx, dy, 0), (-dx, dy, 0)], [(0, 1, 2, 3)], "Standing water", mark)
    chart(pool, [(0, 0), (1, 0), (1, 1), (0, 1)])
    return BVHTree.FromObject(obj, bpy.context.evaluated_depsgraph_get())


def stone_sites(rng):
    """Prefer the original track margins, reserving the largest spaces first."""
    sites = []
    for _ in range(51):
        radius = rng.uniform(.066, .321)
        x = rng.choice((rng.uniform(1.66, 2.22), rng.uniform(6.53, 8.26)))
        sites.append((radius, x, rng.uniform(-.5, 6.66)))
    return sorted(sites, reverse=True)


def stones(sites, paws, ground, cedar):
    """Embed each rock in the measured trail. Keep both walls and the washing bench clear."""
    rng = random.Random(1786)
    occupied = []
    for radius, x, y in sites:
        west = x < 4.
        for attempt in range(128):
            if attempt:
                x = rng.uniform(-.814, 2.195) if west else rng.uniform(6.59, 8.829)
                y = rng.uniform(2.414, 6.667) if west else rng.uniform(-.58, 6.667)
            if west and y - radius < 2.437:
                continue
            if any((x - a)**2 + (y - b)**2 < (1.22 * radius + .183)**2 for a, b in paws):
                continue
            if any((x - a)**2 + ((y - b) / .74)**2 < (1.16 * (radius + r))**2 for a, b, r in occupied):
                continue
            point = ground.ray_cast((x, y, 3), (0, 0, -1), 6)[0]
            if point is None:
                raise ValueError(f"Missing trail below stone at {(x, y)}")
            centre = point - Vector((0., 0., .174 * radius))
            if cedar.find_nearest(centre)[3] > 1.22 * radius:
                occupied.append((x, y, radius))
                break
        else:
            raise ValueError(f"No seat for stone of radius {radius}")
        rock = ellipsoid("Rain dark stone", centre, (radius, radius * .74, radius * .67), "Stone", segments=18, rings=11)
        # Use scalar noise. Blender offsets vector noise by a process-wide random seed.
        site = Vector((x, y, .41)) * 2.7
        for p in rock.data.vertices:
            p.co *= 1 + .19 * noise.noise(site + p.co * (1.56 / radius))
        rock.data.update()
        metric_uv(rock)


def grass(rng, paws, ground, obstacles):
    """Bend the outer bank's grasses into gaps between the rocks. Reuse the litter's leaf veins."""
    verts, faces, uv = [], [], []
    strips = [(i, i + 2, i + 3, i + 1) for i in range(0, 6, 2)] + [(6, 8, 7)]
    for i in range(450):
        x = rng.uniform(1.52, 6.86)
        y = rng.uniform(-.43, 5.1)
        if (x < 2.23 and y < 1.85) or (2.39 < x < 6.24 and -.21 < y < 3.75):
            continue
        base = Vector((x, y, 0.))
        for j in range(19):
            angle = rng.uniform(0, math.tau)
            out = Vector((math.cos(angle), math.sin(angle), 0))
            across = Vector((-out.y, out.x, 0))
            origin = base + out * rng.uniform(.003, .07)
            height = rng.uniform(.103, .53)
            width = rng.uniform(.003, .015)
            length = rng.uniform(.06, .34)
            lane = rng.choice((0, 0, 1, 1, 2))
            if any((origin.x - a)**2 + (origin.y - b)**2 < (.191 + .168 * height + length)**2 for a, b in paws):
                continue
            hit = ground.ray_cast((origin.x, origin.y, 1.), (0, 0, -1), 2)[0]
            if hit is None:
                raise ValueError("Sedge outside the trail")
            origin.z = hit.z - .019
            blade = []
            for t in (0., .25, .5, .75, 1.):
                p = origin + out * (length * t ** 1.7) + Vector((0, 0, height * t * (1 - .46 * t)))
                edge = across * (width * (1 - t ** 1.9))
                if t == 1.:
                    blade.append(p)
                else:
                    blade.extend((p - edge, p + edge))
            if any((v.x < 2.237 and v.y < 2.331) or (v.x < 3.08 and v.y < .341) for v in blade):
                continue
            shape = BVHTree.FromPolygons(blade, strips)
            if any(shape.overlap(tree) for tree in obstacles) or not shape.overlap(ground):
                continue
            start = len(verts)
            verts.extend(blade)
            faces.extend(tuple(index + start for index in quad) for quad in strips)
            uv.extend(((lane + u) / 4, t) for t in (.03, .26, .49, .72) for u in (.095, .905))
            uv.append(((lane + .5) / 4, .97))
    chart(mesh("Bent sedge", verts, faces, ALDER, smooth=True), uv, "Midrib")


def build(mended):
    rng = random.Random(713)
    terrain = floor()
    paws = pack(terrain)
    sites = stone_sites(rng)
    grove(rng, terrain)
    washing(mended, terrain)
    bpy.context.view_layer.update()
    objects = bpy.context.scene.objects
    _, cedar = assembly([objects["Rain cedar"]])
    stones(sites, paws, terrain, cedar)
    bpy.context.view_layer.update()
    _, rocks = assembly(o for o in objects if o.name.startswith("Rain dark stone"))
    litter(terrain, paws, (rocks, cedar))
    _, leaves = assembly([objects["Leaves on the path"]])
    grass(rng, paws, terrain, (rocks, cedar, leaves))
    ferns(terrain)
