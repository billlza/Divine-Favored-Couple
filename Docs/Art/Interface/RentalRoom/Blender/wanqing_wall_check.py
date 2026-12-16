"""Check the actual wall and woven supports on the reopened shelter. All distances are in metres."""

from itertools import combinations

import bpy
import numpy as np
from lib.paths import require
from wanqing_daub import BREACHES, CORE, NAME
from wanqing_mesh import assembly
from wanqing_mesh_check import children, surface
from wanqing_wattle import COURSES, LATH, SIDES, STAKE, UPRIGHTS


def crosses(path, pole):
    """Interpolate both centre lines in the XZ plane, allowing for the lean of the uprights."""
    x, y, z = path.T
    px, py, pz = pole.T
    dx = x - np.interp(z, pz, px)
    hits = np.flatnonzero((dx[:-1] * dx[1:] < 0) | (dx[:-1] == 0))
    if not len(hits):
        return None
    i, = hits
    t = dx[i] / (dx[i] - dx[i + 1])
    gap = y - np.interp(z, pz, py)
    return gap[i] + t * (gap[i + 1] - gap[i])


def verify(stage):
    graph = bpy.context.evaluated_depsgraph_get()
    wall = stage.objects[NAME]
    skin, _ = surface(wall, graph, 2 - 2 * len(BREACHES))
    require([m.name for m in wall.data.materials] == ["Plaster", CORE], "Missing exposed clay")
    require({f.material_index for f in wall.data.polygons} == {0, 1}, "Unpainted cross-section")
    supports = children(wall.parent, STAKE, len(UPRIGHTS))
    strips = children(wall.parent, LATH, 2 * len(COURSES))
    _, columns = assembly(children(wall.parent, "Split post", 3))
    shapes, axes = {}, {}
    for part in supports + strips:
        tree, points = surface(part, graph, 2)
        require(tree.overlap(skin), f"Unseated or hidden wattle on {part.name}")
        require(not tree.overlap(columns), f"{part.name} cuts a timber post")
        shapes[part.name] = tree
        # The final vertex supports the cut fan. Recover each centre from the preceding rings.
        axes[part] = np.asarray(points[:-1]).reshape(-1, SIDES, 3).mean(axis=1)
        if part in strips:
            for tip in points[-SIDES - 1:]:
                nearest, normal, _, _ = skin.find_nearest(tip)
                require((tip - nearest).dot(normal) > .004, f"Buried splinter on {part.name}")
    for (first, a), (second, b) in combinations(shapes.items(), 2):
        require(not a.overlap(b), f"{first} crosses {second}")
    count = 0
    for i, strip in enumerate(strips):
        for index, post in zip(UPRIGHTS, supports, strict=True):
            gap = crosses(axes[strip], axes[post])
            if gap is not None:
                require(gap * (-1) ** (index + i // 2) > .024, f"{strip.name} on wrong side of {post.name}")
                count += 1
    require(count == 24, f"Expected 24 woven crossings, got {count}")
    print(f"Two clear openings, {len(supports)} uprights, {len(strips)} cut ends and {count} woven crossings")
