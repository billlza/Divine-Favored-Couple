"""Per-vertex masks the skin shader paints with: the lips, round the eyes the liner with its wing, the fold of the
double lid, the shadow over the lids and the flush below the eyes, and the scalp under the hair.

They are found on the head base's own mesh, so they move with every identity and expression. Pure numpy:
the shader that reads them is in ``skin``.
"""
import heapq

import numpy as np

from . import ict, lids, measure
from .ease import smoothstep
from .paths import require

L = ict.LANDMARKS_68
# The liner runs on past the outer corner of each eye as a short wing, as in both reference paintings: this long,
# rising this much for every unit it runs outward, and this wide at the corner, tapering to nothing at its tip
# (metres at life size, measured on the face seen from the front).
WING_LENGTH = 0.0065
WING_RISE = 0.40
WING_WIDTH = 0.0012
# The shadow over the lids runs on past the outer corner too, longer, wider and rising more steeply than the liner,
# so that the eye reads longer and lifted at its outer end, as in both paintings: a smudge of colour rather than a line.
SHADOW_WING_LENGTH = 0.010
SHADOW_WING_RISE = 0.55
SHADOW_WING_WIDTH = 0.0045
# Which rings of lid skin (``measure.lid_rings``, innermost first) each line of make-up lies on, and how heavily. On
# the head base, over the pupil and seen from the front, rings 0 to 3 wrap round the margin of the lid within about
# 0.6 mm of its edge, the next six lie about a millimetre apart, and those beyond 1.5 to 2 mm apart: ring 6, the fold,
# lies 3.3 mm above the edge, and ring 12 11.6 mm, half way to the brow.
# The liner draws the margin itself and a millimetre or so above it under the lashes: the rings that wrap round the
# margin face down and forward, so from the front they show as a hairline, and the line needs the next two as well.
LINER = {0: 1.0, 1: 1.0, 2: 1.0, 3: 1.0, 4: 0.92, 5: 0.6}
# The fold of a double lid, about 3.3 mm above the edge over the pupil: a narrow line, as both paintings draw it.
CREASE = {5: 0.35, 6: 1.0, 7: 0.35}
# A warm shadow over the lid, deepest along the lashes, and on above the fold, fading out half way to the brow. Seen
# from the front, the lashes cover most of the lid between its edge and the fold, and there the liner and the fold
# are laid over the shadow: a shadow that stopped just above the fold could not be seen (journal, 2026-11-21).
SHADOW = {1: 1.0, 2: 1.0, 3: 1.0, 4: 1.0, 5: 0.95, 6: 0.9, 7: 0.8, 8: 0.65, 9: 0.5, 10: 0.35, 11: 0.2, 12: 0.08}
# A rosy flush over the roll of skin a style raises under the lower lashes (``lids.roll``), as both paintings have it:
# deepest on ring 5, where the roll stands out most below the pupil, two rings below the line the lashes grow from
# (``lids.LASH_RING``); lighter on that line, and fading out on the cheek below the roll.
FLUSH = {2: 0.3, 3: 0.6, 4: 0.9, 5: 1.0, 6: 0.8, 7: 0.35, 8: 0.1}
RINGS = 1 + max(max(LINER), max(CREASE), max(SHADOW), max(FLUSH))
# The scalp region's hairline is one edge wide; softened along the edges this many times, the skin fades into the scalp
# under the first hairs.
SCALP_PASSES = 3
# Skin further in front of or behind the corner than this is not beside it (metres).
WING_DEPTH = 0.006


def _adjacency(edge_list, count):
    neighbours = [[] for _ in range(count)]
    for a, b in edge_list:
        neighbours[a].append(b)
        neighbours[b].append(a)
    return neighbours


def _shortest_path(neighbours, points, start, goal):
    """Dijkstra along mesh edges; returns the vertex path."""
    best, previous, queue = {start: 0.0}, {}, [(0.0, start)]
    while queue:
        distance, vertex = heapq.heappop(queue)
        if vertex == goal:
            break
        if distance > best.get(vertex, np.inf):
            continue
        for other in neighbours[vertex]:
            candidate = distance + float(np.linalg.norm(points[other] - points[vertex]))
            if candidate < best.get(other, np.inf):
                best[other], previous[other] = candidate, vertex
                heapq.heappush(queue, (candidate, other))
    require(goal in best, f"No edge path between vertices {start} and {goal}")
    path = [goal]
    while path[-1] != start:
        path.append(previous[path[-1]])
    return path[::-1]


def lip_mask(model, points):
    """1 on the lips (inside the outer lip contour), 0 elsewhere, softened by two smoothing passes."""
    skin_stop = ict.REGIONS["mouth_socket"][1]
    edge_list = ict.edges(model)
    edge_list = edge_list[(edge_list < skin_stop).all(axis=1)]
    neighbours = _adjacency(edge_list, skin_stop)
    contour = [L[index] for index in range(48, 60)]
    border = set()
    for a, b in zip(contour, contour[1:] + contour[:1]):
        border.update(_shortest_path(neighbours, points, a, b))
    inside, frontier = set(), [L[62], L[66]]
    while frontier:
        vertex = frontier.pop()
        if vertex in inside or vertex in border:
            continue
        inside.add(vertex)
        frontier.extend(neighbours[vertex])
    require(len(inside) < 0.25 * skin_stop, "Lip flood fill escaped the lip contour")
    mask = np.zeros(len(points), dtype=np.float64)
    mask[list(inside)] = 1.0
    mask[list(border)] = 0.6
    return softened(mask, edge_list, 2)


def softened(mask, edge_list, passes):
    """``mask`` averaged with its neighbours along the mesh edges, ``passes`` times."""
    for _ in range(passes):
        total = mask.copy()
        degree = np.ones(len(mask))
        np.add.at(total, edge_list[:, 0], mask[edge_list[:, 1]])
        np.add.at(total, edge_list[:, 1], mask[edge_list[:, 0]])
        np.add.at(degree, edge_list[:, 0], 1.0)
        np.add.at(degree, edge_list[:, 1], 1.0)
        mask = total / degree
    return mask


def scalp_mask(model, scalp):
    """The scalp region's weight ``scalp`` at every vertex of the head base ``model``, softened along its edges
    SCALP_PASSES times: where the skin shader shades the scalp dark and matt under the hair (``skin.paint``)."""
    return softened(np.asarray(scalp, dtype=np.float64), ict.edges(model), SCALP_PASSES)


def lid_masks(model):
    """Eye make-up per vertex, by the names the skin shader reads it by: the liner, the fold of the double lid and the
    shadow above the eye, and the flush below it.

    Each lies along rings of lid skin (``measure.lid_rings``, the rings ``LINER``, ``CREASE``, ``SHADOW`` and ``FLUSH``
    name), and a vertex's place along a ring half is its share of the half's length from the inner corner to the outer,
    the two corners the halves of a ring share. The lines above the eye lie between those corners. The liner covers
    the margin of the upper lid and is heavier towards the outer corner, past which it runs on as a short rising wing.
    The fold is a narrow line about 3.3 mm above the edge over the pupil, seen from the front, fading in from the inner
    corner. The shadow fills the lid from the lashes to well above the fold and fades out half way to the brow, fading
    in from the inner corner and deepening towards the outer one, past which it runs on as a wider wing than the
    liner's. Round both corners of the eye the rings bend down; the lines above the eye stop at the line through the
    corners (``lids.above_the_corners``), as it runs on the head base, and only the wings cross it. The flush lies over
    the roll of skin under the lower lashes, deepest on its crest and fading out on the cheek below it, deepening
    towards the outer corner and fading out just short of it. It keeps below the line through the corners and reaches
    every vertex of its rings there: on their lower halves, on the stretches of their upper halves that bend down below
    the line and on the corners the two halves share, as deep on either half the same share of the way along.
    """
    points = model.neutral
    liner, crease, shadow, flush = (np.zeros(len(points)) for _ in range(4))
    for side in ("L", "R"):
        rings = measure.lid_rings(model, side, RINGS)
        for upper, lower in rings:
            require(upper[0] == lower[0] and upper[-1] == lower[-1], f"The {side} lid rings do not run between two shared corners")
        margin = rings[0][0]
        upper_lid = lids.above_the_corners(points, margin) > 0.0
        for mask, layout, along_the_lid in (
                (liner, LINER, lambda along: 0.5 + 0.5 * along),
                (crease, CREASE, lambda along: np.clip(along / 0.25, 0.0, 1.0)),
                (shadow, SHADOW, lambda along: (0.45 + 0.55 * along) * np.clip(along / 0.15, 0.0, 1.0))):
            for index, weight in layout.items():
                run, along = _between_the_corners(points, rings[index][0])
                kept = upper_lid[run]
                mask[run[kept]] = np.maximum(mask[run[kept]], weight * along_the_lid(along[kept]))
        liner[:] = np.maximum(liner, wing(points, margin))
        shadow[:] = np.maximum(shadow, wing(points, margin, SHADOW_WING_LENGTH, SHADOW_WING_RISE, SHADOW_WING_WIDTH))
        # The flush keeps below the line through the corners as the lines above the eye keep above it: on the lower
        # halves of its rings, where their upper halves bend down below the line beside the corners, and on the corners
        # the two halves share, which lie the same share of the way along both.
        for index, weight in FLUSH.items():
            for half in rings[index]:
                below = ~upper_lid[half]
                run, along = half[below], measure.along(points, half)[below]
                flush[run] = np.maximum(flush[run], weight * (0.35 + 0.65 * along) * np.clip((1.0 - along) / 0.08, 0.0, 1.0))
    return {"liner": liner, "crease": crease, "shadow": shadow, "flush": flush}


def _between_the_corners(points, half):
    """The vertices of a ring half (from ``measure.lid_rings``) between its two corners, and how far along the half each
    lies (``measure.along``), from 0 at the inner corner to 1 at the outer.

    The corners belong to the other half of the ring as well. The length is summed in the order ``lid_rings`` gives,
    round the eye, so it is the length of the lid itself.
    """
    return half[1:-1], measure.along(points, half)[1:-1]


def wing(points, margin, length=WING_LENGTH, rise=WING_RISE, width=WING_WIDTH):
    """Weight of a wing of make-up beside one eye at every vertex of ``points``: the liner's, unless told otherwise.

    ``margin`` is the upper lid's edge, inner corner first (a ring half from ``measure.lid_rings``). The wing
    leaves the outer corner along the line of the lid's corners (``lids.corner_line``), turned up by ``rise``, and
    tapers from ``width`` to nothing over ``length``, all measured on the face seen from the front.
    """
    corner, run = lids.corner_line(points, margin)
    heading = run + rise * np.array([0.0, 0.0, 1.0])
    heading /= np.linalg.norm(heading)
    offset = points - corner
    along = offset @ heading
    across = np.linalg.norm((offset - along[:, None] * heading) * lids.FRONT, axis=1)
    # Only the skin beside the corner: the frontal measure alone would also take in skin far behind it.
    beside = (along >= 0.0) & (along < length) & (np.abs(offset[:, 1]) < WING_DEPTH)
    reach = width * (1.0 - along[beside] / length)
    weight = np.zeros(len(points))
    weight[beside] = smoothstep(across[beside], reach, 0.4 * reach)
    return weight
