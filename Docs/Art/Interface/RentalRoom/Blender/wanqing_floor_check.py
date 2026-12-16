"""Physical contact and interlacing on the leaking side of the shelter."""

from itertools import combinations

import bpy
import numpy as np
from lib.paths import require
from wanqing_mat import CORDS, LOOSE, ROWS
from wanqing_mesh import assembly
from wanqing_mesh_check import children, surface
from wanqing_rubble import COUNT, NAME
from wanqing_seepage import EXTENT, FLOOR, WATER


def weave(root, graph, shapes):
    mat = children(root, "Reed", ROWS)
    cords = children(root, "Mat binding", len(CORDS))
    core, = children(root, "Rush core", 1)
    foundation, base = assembly([core.evaluated_get(graph)])
    require(0 < min(p.z for p in foundation) - FLOOR < .0001, "Unsupported mat")
    shapes[core.name] = base
    for cord in cords:
        shapes[cord.name], _ = surface(cord, graph)
    for i, reed in enumerate(mat):
        tree, xyz = surface(reed, graph)
        shapes[reed.name] = tree
        gap = min(base.find_nearest(p)[-1] for p in xyz)
        require(0 < gap < .0002, f"{reed.name} above the core by {gap}")
        # Measure the sign and separation on the actual flattened outside faces.
        for j, cord in enumerate(cords):
            distance, vertex = min((shapes[cord.name].find_nearest(p)[-1], p) for p in xyz)
            hit = shapes[cord.name].find_nearest(vertex)[0]
            require(.00004 < distance < .0006 and (-1) ** (i + j) * (vertex.z - hit.z) > 0,
                    f"Incorrect weave at {reed.name} / {cord.name}, gap {distance}")
    print(f"Checked {len(mat) * len(cords)} woven mat crossings against the underlying rushes")


def floor(stage):
    graph = bpy.context.evaluated_depsgraph_get()
    root = stage.objects["Leaking"]
    bed = stage.objects["Damp earth"]
    _, earth = assembly([bed])
    film = stage.objects["DripPool"]
    surface_points, water = assembly([film])
    require(len(surface_points) == 4 and all(abs(p.z - WATER) < 1.e-6 for p in surface_points), "Tilted roof pool")
    xy = np.asarray(surface_points)[:, :2]
    bounds = np.stack((xy.min(axis=0), xy.max(axis=0)), axis=1)
    require(np.allclose(bounds.ravel(), EXTENT, atol=1.e-6, rtol=0.), "Pool no longer matches the shoreline map")
    require(earth.overlap(water), "No cut shoreline under the leak")
    _, roof = assembly(children(root, "Roof board", 12))
    drip, = children(root, "Leaking thatch", 1)
    for straw in [drip, *children(root, "Stray thatch", 85)]:
        _, fibre = assembly([straw])
        require(roof.overlap(fibre), f"Detached roof straw: {straw.name}")
    shapes = {}
    weave(root, graph, shapes)
    clods = children(root, NAME, COUNT)
    scraps = children(root, "Shed straw", LOOSE)
    for obj in clods + scraps:
        tree, points = surface(obj, graph)
        require(not tree.overlap(earth), f"{obj.name} cuts through the floor")
        gap = min(earth.find_nearest(p)[-1] for p in points)
        require(.00001 < gap < .0002, f"{obj.name} unseated by {gap}")
        shapes[obj.name] = tree
    for (a, first), (b, second) in combinations(shapes.items(), 2):
        require(not first.overlap(second), f"{a} crosses {b}")
    print(f"Checked {len(clods)} clods and {len(scraps)} scraps on the ground")
