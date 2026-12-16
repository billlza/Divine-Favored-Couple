"""Verify the packed bank against the evaluated performance and the saved surface topology."""

from collections import Counter

import bpy
import numpy as np
import wanqing_clasts as clasts
from lib.paths import require
from mathutils.bvhtree import BVHTree
from wanqing_bank import WATER, Bank
from wanqing_grove import BANK
from wanqing_mesh import components, points
from wanqing_reeds import GRASS, SEDGE
from wanqing_rockwork import LEDGES, SHINGLE
from wanqing_sward import EARTH, LEAVES
from wanqing_tree_check import pieces, pines
from wanqing_willow import BARK, LEAF


def planted(stage, name, floor):
    """Identify the connected pieces intersecting actual soil faces, even on the undercut lips."""
    obj = stage.objects[name]
    require(np.allclose(obj.matrix_world, np.eye(4)), f"Unexpected local frame on {name}")
    mesh = obj.data
    bounds = components(mesh)
    tree = BVHTree.FromPolygons(points(mesh).tolist(), [face.vertices[:] for face in mesh.polygons])
    hit = {mesh.polygons[i].vertices[0] for soil in floor for i, _ in tree.overlap(soil)}
    owners = set(np.searchsorted(bounds, list(hit), side="right") - 1)
    return tree, bounds, owners


def willow(stage, soil):
    trees = [o for o in stage.objects if o.name.startswith("Bank willow ")]
    require(len(trees) == 5 and len({o.data for o in trees}) == 1, "Missing bank willow")
    data = trees[0].data
    require([m.name for m in data.materials] == [BARK, LEAF], "Missing bark or willow veins")
    source = pieces(data)
    count, trunk = next(source)
    require(count == 41 * 32, "Broken willow leader")
    limb, shoot = None, None
    arms = stems = leaves = 0
    for size, piece in source:
        if size == 9 * 12:
            require(trunk.overlap(piece), f"Willow limb {arms} does not emerge from its trunk")
            arms += 1
            limb, shoot = piece, None
        elif size == 11 * 6:
            require(limb and limb.overlap(piece), f"Loose hanging stem {stems}")
            stems += 1
            shoot = piece
        else:
            require(size == 11 and shoot and shoot.overlap(piece), f"Loose willow leaf {leaves}")
            leaves += 1
    require((arms, stems, leaves) == (24, 176, 3168), "Incomplete willow crown")
    for tree in trees:
        root = [tree.matrix_world @ p.co for p in data.vertices[:64]]
        ground = [max(sample.z for part in soil if (sample := part.ray_cast((p.x, p.y, 2.8), (0, 0, -1), 5)[0]) is not None)
                  for p in root]
        require(any(p.z < g for p, g in zip(root, ground, strict=True)), f"{tree.name} misses the soil")
    print(f"Attached {arms} boughs, {stems} stems and {leaves} willow leaves on {len(trees)} trees")


def chart(obj):
    mesh = obj.data
    require(len(mesh.uv_layers) == 1, f"Unexpected number of UV layers on {obj.name}")
    uv = np.empty((len(mesh.loops), 2), dtype="f")
    mesh.uv_layers.active.uv.foreach_get("vector", uv.ravel())
    require(np.isfinite(uv).all() and uv.min() >= 0 and uv.max() <= 1, f"Unmapped portion of {obj.name}")
    return uv


def islands(obj, bounds):
    mesh = obj.data
    uv = chart(obj)
    mesh.calc_loop_triangles()
    tri = np.empty((len(mesh.loop_triangles), 3), np.int32)
    mesh.loop_triangles.foreach_get("loops", tri.ravel())
    a, b, c = uv[tri].transpose(1, 0, 2)
    ab, ac = b - a, c - a
    require(np.min(ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]) > 0, f"Folded rock UVs on {obj.name}")
    vertices = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", vertices)
    labels = np.searchsorted(bounds, vertices, side="right") - 1
    lo = np.full((len(bounds) - 1, 2), np.inf)
    hi = np.full_like(lo, -np.inf)
    np.minimum.at(lo, labels, uv)
    np.maximum.at(hi, labels, uv)
    require(np.all(hi > lo), f"Absent rock island on {obj.name}")
    return lo, hi


def stone_profiles(mesh, tree, bounds):
    """Each separate stone has a closed, smooth surface. Neighbouring stones can overlap in the bed."""
    size = np.diff(bounds)
    if mesh.name == SHINGLE:
        main = size[:clasts.NEAR:clasts.GROUP]
        require(len(main) == clasts.CLUSTERS and min(main) >= 2900 and min(size[:clasts.NEAR]) >= 330,
                "Coarse silhouettes on the group of emergent stones")
    else:
        require(mesh.name == LEDGES and np.all(size == 162), "Missing rounded shoulders on the low shelves")
    require(all(face.use_smooth for face in mesh.polygons), f"Flat facets on {mesh.name}")
    faces = [set(face.vertices) for face in mesh.polygons]
    owners = np.searchsorted(bounds, [next(iter(face)) for face in faces], side="right") - 1
    require(not any(i < j and owners[i] == owners[j] and faces[i].isdisjoint(faces[j]) for i, j in tree.overlap(tree)),
            f"A stone folds through itself in {mesh.name}")


def banks(stage):
    bank = Bank(stage)
    water = stage.objects[WATER]
    idx = np.empty(len(water.data.loops), np.int32)
    water.data.loops.foreach_get("vertex_index", idx)
    require(np.allclose(chart(water), bank.tide.texture_coordinates()[idx], atol=1.e-7), "Flow misses the banks")
    require(np.min(bank.tide.grid[:, :, 2]) - .0039 > stage.objects["WaterReflectionDatum"].location.z,
            "Waves dip through the reflection")
    require(len(chart(stage.objects[EARTH])), "Missing meadow finish")
    wet = BVHTree.FromObject(water, bpy.context.evaluated_depsgraph_get())
    rocks, boxes = [], []
    soaked = 0
    for name, count in ((SHINGLE, 860), (LEDGES, 112)):
        tree, bounds, seated = planted(stage, name, bank.soil)
        require(len(bounds) - 1 == count == len(seated), f"Unseated bank stones on {name} ({len(seated)}/{count})")
        obj = stage.objects[name]
        stone_profiles(obj.data, tree, bounds)
        boxes.append(islands(obj, bounds))
        roots = [obj.data.polygons[i].vertices[0] for i, _ in tree.overlap(wet)]
        soaked += len(np.unique(np.searchsorted(bounds, roots, side="right")))
        rocks.append(tree)
    lo, hi = [np.concatenate(pair) for pair in zip(*boxes, strict=True)]
    overlap = np.all(np.minimum(hi[:, None], hi[None]) > np.maximum(lo[:, None], lo[None]), axis=2)
    require(not np.triu(overlap, k=1).any(), "Two different stones share a tide chart")
    require(soaked > 250, "The shoreline no longer meets the shingle")
    print(f"{len(lo)} individual stone charts seated, {soaked} at the waterline")
    rooted = 0
    for name in (SEDGE, GRASS, LEAVES):
        tree, bounds, planted_ids = planted(stage, name, bank.soil)
        require(not any(tree.overlap(rock) for rock in rocks), f"{name} crosses the bank stones")
        sizes = np.diff(bounds)
        expected = set(np.flatnonzero(sizes != 4))
        require(planted_ids == expected, f"Unexpected soil contacts on {name}: {len(planted_ids ^ expected)}")
        rooted += len(expected)
        obj = stage.objects[name]
        chart(obj)
        if name == GRASS:
            require(Counter(sizes) == {20: 2288, 29: 171, 4: 1539}, "Missing reeds or seed heads")
            stem = None
            for size, piece in pieces(obj.data):
                if size == 4:
                    require(stem and stem.overlap(piece), "Floret no longer connected to its stem")
                else:
                    stem = piece if size == 29 else None
        elif name == SEDGE:
            require(Counter(sizes) == {13: 1225}, "Missing sedge")
        else:
            require(np.all(sizes == 5) and len(expected) >= 16000, "Sparse shoreline vegetation")
    print(f"{rooted} plants rooted in the banks, all 1539 florets connected, clear of the rocks")
    willow(stage, bank.soil)
    ground = list(bank.soil)
    for i in range(1, 4):
        ridge = stage.objects[f"Wooded ridge {i}"].data
        ground.append(BVHTree.FromPolygons(points(ridge).tolist(), [p.vertices[:] for p in ridge.polygons]))
    pines(stage, ground, BANK)
    soles(stage, bank.soil[0])


def soles(stage, bed):
    """Measure the actual linked shoe meshes throughout the complete flute loop."""
    reference = {}
    expected = {"Tailored shoe_L", "Tailored shoe_R"}
    worst = 0.
    first = stage.frame_current
    try:
        for frame in range(stage.frame_start, stage.frame_end + 1):
            stage.frame_set(frame)
            seen = set()
            for instance in bpy.context.evaluated_depsgraph_get().object_instances:
                obj = instance.object
                if obj.name not in expected:
                    continue
                require(obj.name not in seen, f"Duplicate {obj.name}")
                seen.add(obj.name)
                transform = np.asarray(instance.matrix_world)
                p = points(obj.data) @ transform[:3, :3].T + transform[:3, 3]
                low = p[p[:, 2] < p[:, 2].min() + .0025]
                require(len(low) == 145, f"Bad sole contact patch on {obj.name} at {frame}")
                base = reference.setdefault(obj.name, low)
                require(np.linalg.norm(low - base, axis=1).max() < .00001, f"Drifting foot at {frame}")
                if frame == stage.frame_start:
                    for x, y, z in low:
                        hit = bed.ray_cast((x, y, 1.), (0, 0, -1), 1.5)[0]
                        require(hit is not None, f"No ground beneath {obj.name}")
                        worst = max(worst, abs(z - hit.z))
            require(seen == expected, f"Missing shoes at {frame}")
    finally:
        stage.frame_set(first)
    require(worst < .00001, f"Distance to ground on the bank: {worst} m")
    print(f"Both shoes held on the bank for {stage.frame_end} frames, initial error {worst * 1.e6:.3f} µm")
