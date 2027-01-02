"""Measure the costume in the final armature, including the half ticks."""

from base64 import b64decode
from itertools import combinations

import numpy as np
from mathutils.bvhtree import BVHTree

from meditation import BREATH, ORIGIN
from seated_fitting import PANELS, fit, sculpt

LAYERS = PANELS + ("shoe_L", "shoe_R", "Forearms_0", "robe_0", "back_0")
# A continuous edge of the robe is intentionally covered at the waist,
# collar and sleeve head. Never filter a loose sleeve against a lap panel.
SEWN = {frozenset(("robe_0", part)) for part in ("back_0", "Forearms_0", *PANELS[:3])}


def seam(sleeve, cloth, vertices):
    if sleeve not in ("sleeve_L", "sleeve_R") or cloth != "robe_0":
        return False
    x, y, z = vertices.T
    side = -1 if sleeve == "sleeve_L" else 1
    return (
        len(vertices) <= 148
        and np.all((x * side > 0.098) & (x * side < 0.16))
        and y.min() > 0.457
        and y.max() < 0.66
        and z.min() > -0.116
        and z.max() < 0.076
    )


def check_palms(layer, points, tick):
    """The two hands share one skinned mesh. Split by bind side so an
    interpenetrating pair cannot pass the check as a single arm surface."""
    sides = {}
    separation = []
    for s in (-1, 1):
        faces = layer.faces[np.all(layer.rest[layer.faces, 0] * s > 0, axis=1)]
        used, lookup = np.unique(faces, return_inverse=True)
        sides[s] = BVHTree.FromPolygons(
            points[used], lookup.reshape(-1, 3), all_triangles=True, epsilon=0.000035
        )
    if sides[-1].overlap(sides[1]):
        raise ValueError(f"Overlapping hands at {tick}")
    for s in (-1, 1):
        tips = points[(layer.rest[:, 0] * s > 0) & (np.abs(points[:, 0]) < 0.071)]
        for vertex in tips:
            hit = sides[-s].find_nearest(vertex, 0.0011)
            if hit[3] is not None:
                separation.append(hit[3])
    if not separation or not 0.0002 < min(separation) < 0.001:
        raise ValueError(f"Palms no longer rest together at {tick}")
    return min(separation)


def check_props(actor, shapes, groups, boxes, props, tick):
    for part, (lower, upper) in boxes.items():
        # Transform the box into the same world axes as the moving props.
        centre = actor.place((lower + upper) * 0.5)
        extent = ((upper - lower) * 0.5) @ np.abs(actor.axes) + 0.0001
        skin = None
        for obj in props:
            lo, hi = obj.bound
            if np.any(centre - extent > hi) or np.any(centre + extent < lo):
                continue
            if skin is None:
                skin = groups[part].geometry(actor.place(shapes[part]))
            if skin.overlap(obj.geometry):
                raise ValueError(f"Intersecting {part} and {obj.name} at {tick}")


def check_surface(groups, actor, pose, tick, pad, *, props=(), sewing=False):
    shapes = {key: layer.skin(pose) for key, layer in groups.items()}
    if sewing:
        from hanging_sleeve import hanging_sleeve

        for side in ("L", "R"):
            label = "sleeve_" + side
            shapes[label] = hanging_sleeve(actor, tick, shapes[label], sewing=side)
    low = {key: np.min(actor.place(vertices)[:, 2]) - pad for key, vertices in shapes.items()}
    if min(low.values()) < 0.0002 or low["shoe_R"] > 0.001 or low["skirt_0"] > 0.003:
        raise ValueError(f"Skirt or shoe off the cushion at {tick}: {low}")
    for key in ("skirt_0", "sheer_0", "shoe_L", "shoe_R"):
        radii = np.linalg.norm(actor.place(shapes[key])[:, :2] - actor.origin[:2], axis=1)
        if radii.max() > 0.99:
            raise ValueError(f"Seat edge at {tick}: {key}")
    trees = {}
    boxes = {key: (p.min(0), p.max(0)) for key, p in shapes.items()}
    if props:
        check_props(actor, shapes, groups, boxes, props, tick)
    for a, b in combinations(groups, 2):
        if frozenset((a, b)) in SEWN:
            continue
        if any(np.any(boxes[x][0] > boxes[y][1] + 0.00021) for x, y in ((a, b), (b, a))):
            continue
        for key in (a, b):
            if key not in trees:
                trees[key] = groups[key].geometry(shapes[key])
        hits = trees[a].overlap(trees[b])
        if not hits:
            continue
        faces = groups[a].faces[np.unique([i for i, _ in hits])]
        points = shapes[a][faces].mean(1)
        if not seam(a, b, points):
            raise ValueError(f"Intersecting {a} and {b} at {tick}, {points[0]}")
    return low["skirt_0"], low["shoe_R"], shapes["Forearms_0"]


def folded_palms(groups, actor, pose, tick, pad):
    hem, shoe, hands = check_surface(groups, actor, pose, tick, pad)
    return hem, shoe, check_palms(groups["Forearms_0"], hands, tick)


def fitted_seat(scene, actor, doc, origin, drape):
    """Recalculate only to compare. All collision tests use the saved costume."""
    if np.linalg.norm(actor.origin - origin) >= 0.0002:
        raise ValueError("Changed seated armature position")
    source = np.frombuffer(b64decode(doc["correctives"], validate=True), dtype="<f4").reshape(-1, 10)
    refreshed = fit(actor, drape)
    ids = source[:, 0].view("<u4")
    if not np.array_equal(refreshed[:, 0].view("<u4"), ids) or not np.allclose(
        refreshed[:, 1:], source[:, 1:], rtol=0, atol=0.00001
    ):
        raise ValueError("Saved silk differs from the seated fitting")
    # Use the packed garment, not the newly calculated one.
    actor.points = actor.points.copy()
    actor.points[ids] = source[:, 1:4]
    groups = {key: actor.surface(key) for key in LAYERS}
    seat = scene.objects["Stillness | rush cushion"]
    vertices = np.asarray([seat.matrix_world @ v.co for v in seat.data.vertices])
    pad = vertices[:, 2].max()
    edge = vertices[vertices[:, 2] > pad - 0.0001, :2] - np.array(origin[:2])
    if (
        len(edge) < 64
        or np.min(np.linalg.norm(edge, axis=1)) < 0.99
        or np.linalg.norm(np.mean(edge, axis=0)) > 0.001
    ):
        raise ValueError("Misplaced or undersized cushion")
    return groups, pad, len(ids)


def verify_seat(scene, actor, doc):
    groups, pad, count = fitted_seat(scene, actor, doc, ORIGIN, sculpt)
    period = 48 * BREATH
    if len(actor.skin) != period * 4 + 1 or not np.allclose(
        actor.skin[period:], actor.skin[:-period], atol=0.00001, rtol=0
    ):
        raise ValueError("The seated breaths are not periodic")
    gaps = np.asarray(
        [folded_palms(groups, actor, pose, i, pad) for i, pose in enumerate(actor.skin[: period + 1])]
    )
    print(
        f"  seated silk: {count} corrections, {period + 1} samples x 4 cycles; "
        f"hem, foot and hands {gaps.min(0) * 1000} to {gaps.max(0) * 1000} mm"
    )
