"""Check the shared tree prototypes in local space and each planted instance in the scene."""

from collections import Counter
from itertools import pairwise

import numpy as np
import wanqing_needles as needles
from lib.paths import require
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from wanqing_grove import SPRAY
from wanqing_mesh import components, points


def pieces(mesh):
    """The prototype is shared by all placements. Check the individual joints once in local space."""
    bounds = components(mesh)
    xyz = points(mesh)
    faces = [[] for _ in bounds[:-1]]
    for poly in mesh.polygons:
        i = np.searchsorted(bounds, poly.vertices[0], side="right") - 1
        faces[i].append(tuple(v - bounds[i] for v in poly.vertices))
    for (a, b), face in zip(pairwise(bounds), faces, strict=True):
        yield b - a, BVHTree.FromPolygons(xyz[a:b].tolist(), face)


def pine_model(data, near, bark):
    """Follow every painted stem into its own twig, not a neighbouring spray crossing the same plane."""
    require([m.name for m in data.materials] == [bark, SPRAY], f"Missing the pine material on {data.name}")
    require(len(data.uv_layers) == 1, f"Missing the pine chart on {data.name}")
    parts = pieces(data)
    trunk_size, trunk = next(parts)
    require(trunk_size == (300 if near else 102), "Incomplete pine trunk")
    for _ in range(5 if near else 0):
        size, root = next(parts)
        require(size == 35 and root.overlap(trunk), "Separate pine root")
    boughs = []
    for _ in range(15 if near else 9):
        size, limb = next(parts)
        require(size == (91 if near else 50) and limb.overlap(trunk), "Loose pine limb")
        boughs.extend([limb] * 6)
    shoots = []
    for parent in boughs + [trunk] * 5:
        size, twig = next(parts)
        require(size == (8 if near else 6) and twig.overlap(parent), "Loose pine twig")
        shoots.extend([twig] * (16 if near else 6))

    # Each fan uses the same four quads. Check mapping and attachments on the reopened vertices.
    xyz = points(data)
    count = len(shoots)
    fans = xyz[-9 * count:].reshape(count, 9, 3)
    uv = np.empty((len(data.loops), 2), np.float32)
    data.uv_layers.active.uv.foreach_get("vector", uv.ravel())
    cells = uv[-16 * count:].reshape(count, 16, 2) * (needles.COLUMNS, needles.ROWS)
    origin = np.rint(cells[:, 0])
    require(np.all(origin >= 0) and np.all(origin < (needles.COLUMNS, needles.ROWS)), "Pine spray outside the chart")
    u, v = np.meshgrid((0., .5, 1.), (0., needles.JOINT, 1.))
    pattern = np.column_stack((u.ravel(), v.ravel()))[[0, 1, 4, 3, 1, 2, 5, 4, 3, 4, 7, 6, 4, 5, 8, 7]]
    require(np.allclose(cells - origin[:, None], pattern, rtol=0., atol=1.e-6), "Pine UVs miss the stem")
    for i, ((size, spray), shoot, fan) in enumerate(zip(parts, shoots, fans, strict=True)):
        require(size == 9 and shoot.overlap(spray), f"Loose pine spray {i}")
        anchor = Vector(fan[1] + (fan[4] - fan[1]) * (needles.BASE / needles.JOINT))
        hit, normal, _, _ = shoot.find_nearest(anchor)
        require(hit is not None and (hit - anchor).dot(normal) > 0., f"Pine stem {i} outside its twig on {data.name}")
    return trunk_size, count


def pines(stage, ground, stand):
    trees = [o for o in stage.objects if o.name.startswith(stand.names)]
    models = Counter(tree.data for tree in trees)
    require(len(models) == 4 and len(trees) == stand.total, f"Missing pines in {stand.names}")
    require(sum(count for m, count in models.items() if m.name.startswith("Near pine ")) == stand.near, "Lost the near pines")
    sprays = 0
    for data, count in models.items():
        size, attached = pine_model(data, data.name.startswith("Near pine "), stand.bark)
        sprays += count * attached
        faces = [p.vertices[:] for p in data.polygons if p.vertices[0] < size]
        for tree in trees:
            if tree.data != data:
                continue
            trunk = BVHTree.FromPolygons([tree.matrix_world @ p.co for p in data.vertices[:size]], faces)
            require(any(trunk.overlap(soil) for soil in ground), f"Floating pine on {tree.name}")
    print(f"Checked {len(trees)} planted pines, {sprays} sprays joined to their twigs")
