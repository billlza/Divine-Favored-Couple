"""Weight-bearing and sleeve checks on Zhou Xuanzi's editable stage."""

import numpy as np

from drape_checks import check_bows
from gratitude import PAVEMENT
from prop_contact import cloth_poses, moving_meshes

HEM = "Zhou | hem and shoes"
FACE = "Zhou | visage"


def surfaces(scene):
    meshes, count = moving_meshes(scene, lambda name: name.startswith("Zhou"))
    dense = cloth_poses(scene, meshes[HEM], count)
    check_bows(dense[::2], scene.render.fps)
    return meshes, count, dense


def floor_gap(mesh):
    return mesh.bound[0][2] - PAVEMENT


def verify_thanks(scene):
    """Evaluate the same half frames as the shipped player, including
    linear cloth interpolation and the rigid motion of the boot and wrist."""
    from mathutils.bvhtree import BVHTree
    from gratitude import ZHOU
    from tomb_checks import arm, expect, sleeve

    meshes, count, weights = surfaces(scene)
    floor = scene.objects["Danzong | broken gate and furnace court"]
    slab = BVHTree.FromPolygons(
        [floor.matrix_world @ v.co for v in floor.data.vertices], [p.vertices[:] for p in floor.data.polygons]
    )
    for x in (-0.61, 0, 0.61):
        for y in (-0.956, -0.44, 0, 0.32):
            hit = slab.ray_cast((ZHOU.x + x, ZHOU.y + y, PAVEMENT + 0.38), (0, 0, -1), 0.74)
            if hit[0] is None or abs(hit[0].z - PAVEMENT) > 0.001:
                raise ValueError("Missing stone under the bow")
    left, right = [arm(meshes, f"Zhou | {s}") for s in ("left", "right")]
    boots = [meshes[f"Zhou | boot {s}"] for s in (-1, 1)]
    coat = meshes[HEM]
    face = meshes[FACE]
    low = []
    held = None
    held_hands = 0.0
    minimum = 1.0
    for tick in range(count):
        for mesh in meshes.values():
            mesh.step(tick)
        minimum = min(minimum, min(map(floor_gap, meshes.values())))
        if minimum < -0.0001:
            raise ValueError(f"Below the abbey floor at {tick}/48")
        if min(map(floor_gap, boots)) > 0.0041:
            raise ValueError(f"Neither sole is planted at {tick}/48")
        expect(meshes["Zhou"], coat, tick, True)
        for boot in boots:
            expect(boot, coat, tick)
        for pieces in (left, right):
            palm, cuff, upper, wrist = pieces
            sleeve(meshes, tick, pieces, "Zhou")
            for part in pieces:
                expect(part, face, tick)
            for part in (upper, wrist):
                expect(part, coat, tick)
            expect(wrist, meshes["Zhou"], tick)
            expect(wrist, cuff, tick, True)
        expect(left[0], right[0], tick)
        if weights[tick].sum() > 0.99 and floor_gap(coat) > 0.009:
            raise ValueError(f"The folded garment lost the stone at {tick}/48")
        if floor_gap(face) < 0.01:
            low.append(tick)
            if max(floor_gap(left[0]), floor_gap(right[0])) > 0.0036:
                raise ValueError(f"Hands have no purchase at {tick}/48")
        if weights[tick, 1] > 0.997:
            if floor_gap(face) > 0.011:
                raise ValueError(f"Forehead is suspended at {tick}/48")
            centres = np.array([m.points.mean(0) for m in (left[0], right[0])])
            if held is None:
                held = centres
            held_hands = max(held_hands, float(np.max(np.linalg.norm(centres - held, axis=1))))
        else:
            held = None
    if held_hands > 0.001:
        raise ValueError(f"Palms slide {held_hands:.6f} m on the paving")
    groups = np.split(low, np.flatnonzero(np.diff(low) > 1) + 1)
    if len(groups) != 3 or min(map(len, groups)) < 10:
        raise ValueError("Missing forehead contact")
    if min(floor_gap(face), floor_gap(left[0]), floor_gap(right[0])) < 0.7 or floor_gap(coat) < 0.055:
        raise ValueError("Zhou failed to get up after giving thanks")
    print(
        f"Danzong | {count} poses; brow at {[(int(g[0]), int(g[-1])) for g in groups]}/48; "
        f"palm travel {held_hands * 1000:.3f} mm, minimum clearance {minimum * 1000:.3f} mm"
    )
