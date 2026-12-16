"""Her skin weights (plan, appendix B.5), in plain numpy: each vertex of her figure (``s13_hero_figure``) and of her
garments (``s60_outfit``) bound to at most INFLUENCES bones of her skeleton (``s70_rig``, ``lib/skeleton.py``), by
weights that sum to one (``Influences``).

The figure (``figure_weights``). Its body's vertices take the body generator's own weights (``s12_hero_body``), each
of the generator's bones' given to the core bone that takes it (``skeleton.takes``, ``generator_weights``), made to
mirror across her midline as her body does (``symmetric``): the generator's do not, by up to 0.26 at her ankles, and a
few far from her midline weigh a little on the other side's bones (journal 189). The head base's skin and the bridge's
interior ring are carried rigidly by ``head`` from the jaw up, the figure's head being the head base's, which the head
carries (journal 187). Below the jaw, down her neck to where it meets the body, the neck bone carries her: how far up
her neck each vertex lies is solved for as the level that changes least over the figure's edges (``harmonic``, the edges
bound as ``stiffness`` binds them), 0 at the body and 1 at the jaw; over the lower part of the way the body's own
weights, carried up as they change least, give way to the neck's, and over the upper part the neck's to the head's
(NECK_MIDDLE, ``ease.smoothstep``); made to mirror as her skin does. The generator's surface is not read there: the
figure keeps none of its neck, and its own head, cut away, hangs 22 mm lower than hers, its chin 9.8 to 17.7 mm from
her throat (journal 189).

Along a chain of bones (``chain``) a point is weighted by where it lies along it (``placed``, ``tent``): wholly to the
bone it lies on at that bone's middle, shared with the next one towards either end of it, and wholly to the first or the
last bone beyond the middles of those.

The garments (``garment_weights``), each moving as what it lies on: the plan has neighbouring layers share their
weights (appendix B.4). The layers (``garments.LAYERS``) are weighted from the skin out, each piece's points taking the
weights at their nearest point on the skin and the layers under it (``layered``, ``Surface``), so that the sheer moves
as the skirt and the band as what it is tied over. The shirt and the robe, which reach the hollows of her armpits, where
that nearest point leaps between her arm and her chest, take them only where they match what they lie on, near it and
facing as it does, and elsewhere those that change least over their own surface (``Surface.matched``, MATCHED). What
hangs from her goes to the chains laid on it (``skeleton.laid_out``): the skirt as it is cut (``garments.skirt_rows``),
gathered under the band as what it lies on, over her hips from that onto its two chains either side of each column's
bearing, and down the flare on those chains alone (``skirt_weights``); each of the ribbon's tails wholly on its own
chain, nothing laid over them moving as they do (the bow moves as the ribbon it is tied in); and each sleeve, its root as
the robe it lies over, coming under its cap onto its arm's bones alone, matched to its arm as the shirt is to her skin,
and its bag, from the ring nearest the elbow, onto its two chains the further it hangs off the arm (``sleeve_weights``).
The shoes take the skin's.
"""
from dataclasses import dataclass

import numpy as np

from . import connected, fit, garments, ict, neck, outline, skeleton
from .ease import smoothstep
from .paths import require

INFLUENCES = 4              # bones a vertex is bound to at most: as many as the runtime's vertex holds (plan, appendix B.7)
BARYCENTRIC = 1e-9          # how far below zero rounding may take the barycentric share of a nearest point's corner
ROUNDING = 1e-12            # how far below zero rounding may take a weight ``harmonic`` solves for
# The vertices ``harmonic`` solves for at once, densely: so many take 128 MB (on her neck, 1164).
SOLVED_AT_MOST = 4000
GENERATOR_SUM = 1e-3        # the generator's weights of a vertex sum to one within this (on her, 0.9998 to 1.0000)
SUM = 1e-12                 # each vertex's weights as made sum to one within this
ALIKE = 1e-12               # bones whose weights on a vertex differ by no more than this weigh alike (``Influences``)
# Within this of her midline (metres) a vertex of the body generator may weigh on either side's bones: her middle, which
# her two sides share (on her, those that do lie within 6.2 mm of it); further off, the generator's weights on the other
# side's bones are strays (on her at most 0.0051, on 11 vertices: eight of her toes, one of each calf and one of a
# finger: journal 189).
MIDLINE = 0.025
# A point whose mirror image across her midline lies within this of another point (metres), or of itself, is that
# point's image (``images``): on her every point of her figure and of her body generator has one, within 0.261 mm, as
# rounding and fitting leave them, and the next nearest lies 6.3 times as far or more, never nearer than 0.337 mm to an
# image that misses its point by over 0.01 mm (journal 189). So many points are matched at once (of her figure's 23044,
# 500 take 92 MB).
MIRROR = 3e-4
MATCHED_AT_ONCE = 500
# What skin.npz binds, by name: the figure and each piece of the outfit.
PARTS = ("figure",) + garments.PIECES
# Down her neck, how far up (0 at the body's top, 1 at the jaw) the body's weights have given way wholly to the neck's,
# and from which the neck's give way to the head's (``figure_weights``): on her the neck bone so weighs most on 691 of
# the 1164 vertices solved for, and a nod of her head moves those below the neck's joint by 0.54 mm at most, not the
# 37.2 mm it did with no neck bone between (journal 189).
NECK_MIDDLE = 0.5
# A garment's point matches what it lies on (``Surface.matched``) within this of it (metres), its normal within this
# angle of that of a face of it its nearest point lies on (``facing``): on her the shirt lies a median 3.9 mm off her
# skin and the robe 3.4 mm off what it lies on, their normals a median 7.7 and 1.0 degrees from its. 1224 of the shirt's
# 7941 points do not match, among them an end of 20 of the 22 edges across which its weights leapt by over 0.5; and 390
# of the robe's 12474, among them an end of 8 of the 10 across which its weights, read off the nearest point of the
# shirt as it is now weighted, would still leap so, by up to 1.86 (journal 189).
MATCH_NEAR = 0.010
MATCH_TURN = np.radians(30.0)
# How near an edge of its triangle (metres) a garment's nearest point lies on it, and on each face that meets there
# (``facing``). Of the faces as near a point, neck.nearest takes the one listed first; and a point up to MATCH_NEAR off
# two faces that meet at an edge, all within 2 m of her head's origin, lies as near both in double precision when its
# nearest point lies within sqrt(2 MATCH_NEAR 2.2e-16 m) = 2.1 nm of the edge (on her skin's and her shirt's edges 1.8
# nm at most). Found within this of the edge on either face, a point faces as both do. On her the garments' nearest
# points within MATCH_NEAR lie within 4.7e-17 m of an edge or 6.8 nm or more from it: one of the robe's 6.8 nm, which
# faces as both faces there do (to 1e-4) and matches either way, then 26 nm (journal 189).
ON_EDGE = 1e-8
UNIT = 1e-12                # how far from unit length the normal of a garment's point may be (``facing``)
# The layers that read only what they match: the first two, which reach the hollows of her armpits. Those laid over
# them lie on cloth, which bridges the hollows, and read what lies nearest.
MATCHED = ("shirt", "robe")


@dataclass(frozen=True, eq=False)
class Influences:
    """Each vertex's bones (V, INFLUENCES), their places in the skeleton's list, and their weights (V, INFLUENCES), the
    largest first and summing to one; a slot left over holds bone 0 at weight 0."""
    bones: np.ndarray
    weights: np.ndarray

    @staticmethod
    def strongest(dense):
        """The INFLUENCES largest of each row of ``dense`` (V, B), each vertex's weight on every bone, scaled to sum to
        one, of equal weights the bone listed first; but bones weighing alike (ALIKE) are kept or left out together: those
        weighing as the largest left out are left out too, so that a vertex on her midline keeps its twin bones alike, and
        two that mirror each other keep twins. Refused unless every weight is finite and none is below zero, and every
        vertex keeps some."""
        dense = np.asarray(dense, dtype=np.float64)
        require(dense.ndim == 2 and dense.shape[1] >= 1 and bool(np.isfinite(dense).all()), "Weights are finite (V, B) rows")
        require(bool((dense >= 0.0).all()), f"{int((dense < 0.0).any(axis=1).sum())} vertices have a weight below zero")
        order = np.argsort(-dense, axis=1, kind="stable")
        ranked = np.take_along_axis(dense, order, axis=1)
        order, weights = order[:, :INFLUENCES], ranked[:, :INFLUENCES]
        if ranked.shape[1] > INFLUENCES:
            weights = np.where(weights - ranked[:, INFLUENCES:INFLUENCES + 1] <= ALIKE, 0.0, weights)
        total = weights.sum(axis=1)
        require(bool((total > 0.0).all()), f"{int((total <= 0.0).sum())} vertices keep no weight: none on any bone, or more "
                                           f"than {INFLUENCES} weighing alike as their strongest")
        weights = weights / total[:, None]
        if weights.shape[1] < INFLUENCES:
            spare = INFLUENCES - weights.shape[1]
            order = np.concatenate([order, np.zeros((len(order), spare), dtype=order.dtype)], axis=1)
            weights = np.concatenate([weights, np.zeros((len(weights), spare))], axis=1)
        return Influences(bones=np.where(weights > 0.0, order, 0).astype(np.int64), weights=weights)

    def dense(self, count):
        """Each vertex's weight on every one of ``count`` bones, (V, count)."""
        require(bool(np.all((self.bones >= 0) & (self.bones < count))), f"A vertex is bound to a bone not among the {count} given")
        made = np.zeros((len(self.bones), count))
        np.add.at(made, (np.arange(len(self.bones))[:, None], self.bones), self.weights)
        return made


def generator_weights(made, rig, arrays):
    """The body generator's weights of its body's vertices (``arrays``, s12_hero_body's: its ``points`` and, sparsely,
    the ``weight_values`` of the generator's bones ``weight_bones`` (``made``, ``skeleton.Generated``) at the vertices
    ``weight_vertices``), each bone's given to the core bone of ``rig`` (``skeleton.Skeleton``) that takes it
    (``skeleton.takes``): (V, B), each row scaled to sum to one. Refused unless every vertex's weights are finite, above
    zero and sum to one within GENERATOR_SUM."""
    count = len(np.asarray(arrays["points"]))
    vertices, bones = np.asarray(arrays["weight_vertices"]), np.asarray(arrays["weight_bones"])
    values = np.asarray(arrays["weight_values"], dtype=np.float64)
    require(vertices.ndim == bones.ndim == values.ndim == 1 and len(vertices) == len(bones) == len(values)
            and vertices.dtype.kind in "iu" and bones.dtype.kind in "iu", "The generator's weights are three lists of one length")
    require(bool(np.all((vertices >= 0) & (vertices < count))) and bool(np.all((bones >= 0) & (bones < len(made.names)))),
            "The generator's weights name its vertices and its bones")
    require(bool(np.isfinite(values).all()) and bool((values > 0.0).all()), "The generator's weights are finite and above zero")
    to_core = np.full(len(made.names), -1, dtype=np.int64)
    for name, taken in skeleton.takes(made).items():
        for source in taken:
            to_core[made.index(source)] = rig.index(name)
    dense = np.zeros((count, len(rig.names)))
    np.add.at(dense, (vertices, to_core[bones]), values)
    total = dense.sum(axis=1)
    off = np.abs(total - 1.0)
    require(bool(np.all(off <= GENERATOR_SUM)),
            f"{int((off > GENERATOR_SUM).sum())} of the generator's vertices have weights that do not sum to one within "
            f"{GENERATOR_SUM}, the furthest {float(off.max(initial=0.0)):.4g} off")
    return dense / total[:, None]


def twins(names):
    """For each of the bones ``names``, the place of its twin on her other side, ``<name>_R`` for ``<name>_L`` and
    the other way about, or its own if it has none: (B,)."""
    names = list(names)
    made = np.arange(len(names))
    for index, name in enumerate(names):
        for this, that in (("_L", "_R"), ("_R", "_L")):
            if name.endswith(this) and f"{name[:-2]}{that}" in names:
                made[index] = names.index(f"{name[:-2]}{that}")
    return made


def images(points):
    """For each of ``points`` (V, 3), the place of the one its mirror image across her midline (x to -x) lies within
    MIRROR of, or -1 (V,); a point on her midline is its own. Refused unless they pair up, each the other's."""
    points = np.asarray(points, dtype=np.float64)
    require(points.ndim == 2 and points.shape[1] == 3 and bool(np.isfinite(points).all()), "Points are finite (V, 3)")
    squared = (points * points).sum(axis=1)
    mirrored = points * np.array([-1.0, 1.0, 1.0])
    found = np.full(len(points), -1, dtype=np.int64)
    for start in range(0, len(points), MATCHED_AT_ONCE):
        apart = squared[start:start + MATCHED_AT_ONCE, None] + squared[None, :] - 2.0 * (mirrored[start:start + MATCHED_AT_ONCE] @ points.T)
        nearest = apart.argmin(axis=1)
        found[start:start + MATCHED_AT_ONCE] = np.where(apart[np.arange(len(nearest)), nearest] <= MIRROR ** 2, nearest, -1)
    paired = np.flatnonzero(found >= 0)
    require(bool(np.all(found[found[paired]] == paired)), "The points' mirror images do not pair up, each the other's")
    return found


def symmetric(points, dense, rig):
    """The body generator's weights ``dense`` (V, B) at its vertices ``points`` (V, 3), made to mirror across her
    midline: beyond MIDLINE of it none on the other side's bones (``rig``'s ``_L`` and ``_R``), each vertex's scaled back
    to sum to one; then each vertex with a mirror image (``images``) takes the mean of its own and its image's, each
    bone's given to its twin (``twins``). Refused unless every bone of one side that the weights reach has a twin, and
    every vertex keeps some weight."""
    points, dense = np.asarray(points, dtype=np.float64), np.asarray(dense, dtype=np.float64)
    require(dense.shape == (len(points), len(rig.names)), f"Weights for each of the {len(points)} points on each of the skeleton's bones")
    twin = twins(rig.names)
    left = np.array([name.endswith("_L") for name in rig.names])
    right = np.array([name.endswith("_R") for name in rig.names])
    lone = (left | right) & (twin == np.arange(len(twin)))
    reached = lone & dense.any(axis=0)
    lonely = sorted(rig.names[index] for index in np.flatnonzero(reached))
    require(not lonely, f"The weights reach bones with no twin: {lonely}")
    across = ((points[:, :1] > MIDLINE) & right[None, :]) | ((points[:, :1] < -MIDLINE) & left[None, :])
    kept = np.where(across, 0.0, dense)
    total = kept.sum(axis=1)
    require(bool(np.all(total > 0.0)), f"{int((total <= 0.0).sum())} vertices weigh only on the other side's bones")
    kept = kept / total[:, None]
    image = images(points)
    paired = image >= 0
    made = kept.copy()
    made[paired] = 0.5 * (kept[paired] + kept[image[paired]][:, twin])
    return made


def transferred(points, surface, triangles, weights):
    """The weights ``weights`` (S, B) of the surface of ``triangles`` (T, 3) over ``surface`` (S, 3) at its point nearest
    each of ``points`` (N, 3), which ``neck.nearest`` finds exactly: between the corners of the triangle it lies on, by
    their barycentric shares (``fit.barycentric``). Returns them (N, B), how far each point lies from the surface, and
    where its nearest point lies: the corners of the triangle it lies on (N, 3) and their shares (N, 3), by which what else
    the surface holds at its points is read there as its weights are."""
    surface, weights = np.asarray(surface, dtype=np.float64), np.asarray(weights, dtype=np.float64)
    triangles = np.asarray(triangles, dtype=np.int64)
    require(weights.ndim == 2 and len(weights) == len(surface), "The surface has weights for each of its points")
    found, which, distance = neck.nearest(points, surface, triangles)
    corners = triangles[which]
    shares = fit.barycentric(found, *(surface[corners[:, corner]] for corner in range(3)))
    require(float(shares.min(initial=0.0)) >= -BARYCENTRIC,
            f"A nearest point lies {float(-shares.min(initial=0.0)):.3g} of its triangle outside it, more than rounding")
    shares = np.clip(shares, 0.0, None)
    return np.einsum("nk,nkb->nb", shares, weights[corners]), distance, corners, shares


def facing(surface, triangles, corners, shares, normals):
    """How nearly each of ``normals`` (N, 3), of unit length, faces as the surface of ``triangles`` (T, 3) over
    ``surface`` (S, 3) does at a point of it, which lies on the triangle with the corners ``corners`` (N, 3) by the
    shares ``shares`` (N, 3) (``transferred``): the largest cosine between it and the normal of a face the point lies on.
    That is the triangle it lies inside, or each of those that meet at the edge or the corner it lies on, within ON_EDGE
    of it; so across a crease, as at a garment's folded hem, each side keeps its own normal, and the cosine does not hang
    on which of the faces there the point was found on, which for a point by an edge may be either (ON_EDGE says why).
    Refused unless the surface is points and triangles over them, none without area, and each point's corners are those
    of one of its triangles, its shares of them finite and none below zero, and its normal of unit length."""
    surface, triangles = np.asarray(surface, dtype=np.float64), np.asarray(triangles, dtype=np.int64)
    corners, shares, normals = (np.asarray(corners, dtype=np.int64), np.asarray(shares, dtype=np.float64),
                                np.asarray(normals, dtype=np.float64))
    require(surface.ndim == 2 and surface.shape[1] == 3 and triangles.ndim == 2 and triangles.shape[1] == 3
            and bool(np.all((triangles >= 0) & (triangles < len(surface)))), "A surface is points and triangles over them")
    require(corners.ndim == 2 and corners.shape[1] == 3 and shares.shape == corners.shape and normals.shape == corners.shape,
            "Each point has the three corners of its triangle, its shares of them and a normal")
    require(bool(np.all((corners >= 0) & (corners < len(surface)))), "The corners of a point's triangle are points of the surface")
    require(bool(np.all(np.isfinite(shares) & (shares >= 0.0))),
            "A point's shares of its triangle's corners are finite and none below zero")
    require(bool(np.all(np.abs(np.linalg.norm(normals, axis=1) - 1.0) <= UNIT)), "Each point's normal is of unit length")
    faces = np.cross(surface[triangles[:, 1]] - surface[triangles[:, 0]], surface[triangles[:, 2]] - surface[triangles[:, 0]])
    area = np.linalg.norm(faces, axis=1)
    require(bool(np.all(area > 0.0)), f"{int((area <= 0.0).sum())} triangles of the surface have no area")
    faces = faces / area[:, None]
    # The triangles that meet at each point of the surface, a row each, filled out with -1.
    listed = np.argsort(triangles.ravel(), kind="stable")
    at = triangles.ravel()[listed]
    count = np.bincount(at, minlength=len(surface))
    meeting = np.full((len(surface), int(count.max())), -1, dtype=np.int64)
    meeting[at, np.arange(len(at)) - (np.cumsum(count) - count)[at]] = listed // 3
    # Those that meet at the corner each point has the largest share of, which every face it lies on has; among them its
    # own triangle.
    near = meeting[corners[np.arange(len(corners)), np.argmax(shares, axis=1)]]
    found = np.maximum(near, 0)
    own = (np.sort(triangles[found], axis=2) == np.sort(corners, axis=1)[:, None, :]).all(axis=2) & (near >= 0)
    require(bool(own.any(axis=1).all()), "A point's corners are those of no triangle of the surface")
    # How far each point lies from each edge of its triangle, that opposite each corner: its share of the corner of the
    # triangle's height over the edge. Those that have every corner it lies further than ON_EDGE from the edge opposite.
    a, b, c = (surface[corners[:, corner]] for corner in range(3))
    height = np.linalg.norm(np.cross(b - a, c - a), axis=1)[:, None] / np.linalg.norm(np.stack([c - b, a - c, b - a], axis=1), axis=2)
    on = near >= 0
    for corner in range(3):
        on &= (shares[:, corner] * height[:, corner] <= ON_EDGE)[:, None] | (triangles[found] == corners[:, corner, None, None]).any(axis=2)
    return np.where(on, np.einsum("nkd,nd->nk", faces[found], normals), -np.inf).max(axis=1)


def stiffness(points, corners, starts):
    """The edges of the surface over ``points`` (V, 3) whose faces' corners are ``corners``, face by face from
    ``starts`` (F + 1,) as ``figure.Figure`` holds them, each once (E, 2), its lower vertex first; and how strongly each
    binds the weights at its ends (E,): each face lends each of its edges half its area over the edge's length squared.
    Over rectangles a weight changing at one rate so costs that rate squared times their area, the energy whose least,
    for weights held round a region, is the harmonic field over it; over triangles it is an energy over a graph whose
    every edge binds with a strength above zero, whose least keeps each weight between those held (``harmonic``) but is
    not the harmonic field. Refused unless every face has three corners or more and an area, and every edge a length."""
    points = np.asarray(points, dtype=np.float64)
    corners, starts = np.asarray(corners, dtype=np.int64), np.asarray(starts, dtype=np.int64)
    sizes = np.diff(starts)
    require(starts.ndim == 1 and len(starts) >= 2 and int(starts[0]) == 0 and int(starts[-1]) == len(corners)
            and bool(np.all(sizes >= 3)) and bool(np.all((corners >= 0) & (corners < len(points)))),
            "Faces of three corners or more, their corners among the points")
    ahead = corners[fit.following(starts)]
    edges, which = np.unique(np.sort(np.stack([corners, ahead], axis=1), axis=1), axis=0, return_inverse=True)
    which = which.reshape(-1)
    lengths = np.linalg.norm(points[edges[:, 1]] - points[edges[:, 0]], axis=1)
    first = np.repeat(points[corners[starts[:-1]]], sizes, axis=0)
    turned = np.cross(points[corners] - first, points[ahead] - first)
    areas = 0.5 * np.linalg.norm(np.add.reduceat(turned, starts[:-1], axis=0), axis=1)
    require(bool(np.all(lengths > 0.0)) and bool(np.all(areas > 0.0)), "Every edge of the surface has a length and every face an area")
    strength = np.zeros(len(edges))
    np.add.at(strength, which, np.repeat(areas, sizes) / (2.0 * lengths[which] ** 2))
    return edges, strength


def harmonic(edges, strength, held, values):
    """``values`` (V, B) at the vertices ``held`` (V,) marks, and at the rest the weights that change least across
    ``edges`` (E, 2): whose changes across them, squared and each by its edge's ``strength``, sum least. Each weight so
    solved for is the mean of its neighbours' by the strengths of the edges to them, so lies between the least and the
    most held, and a vertex's weights sum to one as those held do. Solved densely: refused for more than SOLVED_AT_MOST
    vertices; and unless the weights held are finite, every strength is above zero, and each group of the vertices solved
    for, as edges join them, meets one held."""
    values, held = np.asarray(values, dtype=np.float64), np.asarray(held)
    edges, strength = np.asarray(edges, dtype=np.int64), np.asarray(strength, dtype=np.float64)
    count = len(held)
    require(held.dtype == bool and held.ndim == 1 and values.ndim == 2 and len(values) == count and edges.ndim == 2
            and edges.shape[1] == 2 and strength.shape == (len(edges),) and bool(np.all((edges >= 0) & (edges < count))),
            "Weights (V, B), which of the V are held, and edges between them, a strength for each")
    require(bool(np.isfinite(values[held]).all()), "The weights held are finite")
    require(bool(np.isfinite(strength).all()) and bool(np.all(strength > 0.0)), "Every edge binds with a strength above zero")
    free = np.flatnonzero(~held)
    require(len(free) <= SOLVED_AT_MOST, f"{len(free)} vertices to solve for, more than the {SOLVED_AT_MOST} solved densely")
    loose = ~held[edges]
    groups = connected.components(count, edges[loose.all(axis=1)])
    meeting = set(groups[edges[loose[:, 0] & ~loose[:, 1], 0]].tolist()) | set(groups[edges[loose[:, 1] & ~loose[:, 0], 1]].tolist())
    alone = sorted(set(groups[free].tolist()) - meeting)
    require(not alone, f"{len(alone)} groups of the vertices to solve for meet none held: those of vertices {alone[:3]}")
    place = np.full(count, -1, dtype=np.int64)
    place[free] = np.arange(len(free))
    system, given = np.zeros((len(free), len(free))), np.zeros((len(free), values.shape[1]))
    for this, that in ((0, 1), (1, 0)):
        mine = loose[:, this]
        np.add.at(system, (place[edges[mine, this]], place[edges[mine, this]]), strength[mine])
        both = mine & loose[:, that]
        np.add.at(system, (place[edges[both, this]], place[edges[both, that]]), -strength[both])
        out = mine & ~loose[:, that]
        np.add.at(given, place[edges[out, this]], strength[out, None] * values[edges[out, that]])
    solved = np.linalg.solve(system, given)
    lowest = float(solved.min(initial=0.0))
    require(lowest >= -ROUNDING, f"A weight solved for lies {-lowest:.3g} below zero, more than rounding")
    made = values.copy()
    made[free] = np.clip(solved, 0.0, None)
    return made


def changes(points, edges, weights):
    """How much the weights ``weights`` (V, B) change across each of ``edges`` (E, 2) between ``points`` (V, 3), summed
    over the bones, per metre of the edge (E,)."""
    points, weights = np.asarray(points, dtype=np.float64), np.asarray(weights, dtype=np.float64)
    edges = np.asarray(edges, dtype=np.int64)
    return (np.abs(weights[edges[:, 0]] - weights[edges[:, 1]]).sum(axis=1)
            / np.linalg.norm(points[edges[:, 0]] - points[edges[:, 1]], axis=1))


def jaw_of(made):
    """The jaw's height on the figure ``made`` (``figure.Figure``): that of the chin's landmark (``ict.LANDMARKS_68``,
    its 9th, as ``groom.HeadField.jaw`` takes it), which lies on the head base's skin."""
    chin = np.flatnonzero(made.head_vertex == ict.LANDMARKS_68[8])
    require(len(chin) == 1, f"The figure holds the chin's landmark {len(chin)} times, not once")
    return float(made.points[chin[0], 2])


@dataclass(frozen=True, eq=False)
class Figure:
    """The figure's influences (``Influences``), and which of its vertices were solved for (V,): those of the head base's
    skin and the bridge's interior ring below the jaw."""
    influences: Influences
    solved: np.ndarray


def figure_weights(made, dense, rig):
    """The influences of the figure ``made`` (``figure.Figure``): of its body's vertices, the generator's weights of the
    body's vertex each is (``dense``, ``generator_weights``, ``symmetric``); of the rest, the head base's skin and the
    bridge's interior ring, the head's of ``rig`` wholly from the jaw up (``jaw_of``), and below it, down her neck, the
    neck bone's between the body's and the head's. Each vertex's level up her neck, 0 at the body and 1 from the jaw up,
    and the body's weights carried up, the jaw's side left free, are solved for as changing least over the figure's edges
    (``stiffness``, ``harmonic``); the body's share falls from 1 to 0 over the levels 0 to NECK_MIDDLE and the head's
    rises from 0 to 1 over NECK_MIDDLE to 1 (``ease.smoothstep``), the neck taking the rest. Each vertex so solved for
    then takes the mean of its own and its mirror image's (``images``), sides swapped (``twins``): her skin mirrors but for
    rounding and fitting, and the weights solved over it as nearly, which keeping each vertex's strongest would part where
    two bones weigh nearly alike (journal 189). Refused unless each vertex solved for has its mirror image among them.
    Each vertex keeps its INFLUENCES strongest (``Influences.strongest``)."""
    on_body = made.body_vertex >= 0
    weights = np.zeros((len(made.points), len(rig.names)))
    weights[on_body] = dense[made.body_vertex[on_body]]
    top = ~on_body & (made.points[:, 2] >= jaw_of(made))
    held = on_body | top
    head, neck_bone = rig.index("head"), rig.index("neck")
    weights[top, head] = 1.0
    edges, strength = stiffness(made.points, made.corners, made.starts)
    level = harmonic(edges, strength, held, top[:, None].astype(np.float64))[:, 0]
    below = ~top[edges].any(axis=1)
    carried = harmonic(edges[below], strength[below], held, weights)
    body_share = 1.0 - smoothstep(level, 0.0, NECK_MIDDLE)
    head_share = smoothstep(level, NECK_MIDDLE, 1.0)
    solved = np.flatnonzero(~held)
    made_up = weights.copy()
    made_up[solved] = body_share[solved, None] * carried[solved]
    made_up[solved, neck_bone] += 1.0 - body_share[solved] - head_share[solved]
    made_up[solved, head] += head_share[solved]
    image = images(made.points[solved])
    require(bool(np.all(image >= 0)), f"{int((image < 0).sum())} vertices solved for down her neck have no mirror image among them")
    made_up[solved] = 0.5 * (made_up[solved] + made_up[solved[image]][:, twins(rig.names)])
    return Figure(influences=Influences.strongest(made_up), solved=~held)


def chain(rig, name):
    """The bones of the chain ``name`` of ``rig`` (``skeleton.Skeleton``), ``name_0``, ``name_1``, ...: their places in
    its list, and its joints (N + 1, 3), each bone's head and the last one's tail. Refused unless each bone after the
    first is a child of the one before it, starting where it ends."""
    bones = []
    while f"{name}_{len(bones)}" in rig.names:
        bones.append(rig.index(f"{name}_{len(bones)}"))
    require(len(bones) >= 1, f"The skeleton has no chain {name}")
    for before, after in zip(bones, bones[1:]):
        require(rig.parents[after] == before and np.array_equal(rig.heads[after], rig.tails[before]),
                f"{rig.names[after]} does not go on from {rig.names[before]}")
    return np.array(bones, dtype=np.int64), np.concatenate([rig.heads[bones], rig.tails[bones[-1:]]])


def placed(points, joints):
    """Where each of ``points`` (N, 3) lies along the line through ``joints`` (J, 3), the joints of a chain of J - 1
    bones: k + t at the foot of its perpendicular t of the way along bone k, on the bone nearest it (of two as near, the
    first); 0 before the first joint and J - 1 past the last."""
    points, joints = np.asarray(points, dtype=np.float64), np.asarray(joints, dtype=np.float64)
    start, span = joints[:-1], np.diff(joints, axis=0)
    lengths = (span * span).sum(axis=1)
    require(bool(np.all(lengths > 0.0)), "A chain's bones have lengths")
    offset = points[:, None, :] - start[None, :, :]
    share = np.clip((offset * span[None]).sum(axis=2) / lengths[None], 0.0, 1.0)
    apart = np.linalg.norm(offset - share[..., None] * span[None], axis=2)
    nearest = np.argmin(apart, axis=1)
    return nearest + share[np.arange(len(points)), nearest]


def tent(places, count):
    """The weights (N, count) of a chain of ``count`` bones at ``places`` (N,) along it (``placed``): wholly the bone
    k's at its middle, k + 1/2, falling evenly to none at the middles of the bones either side; wholly the first bone's
    before its middle and the last one's past its middle."""
    places = np.clip(np.asarray(places, dtype=np.float64), 0.5, count - 0.5)
    return np.clip(1.0 - np.abs(places[:, None] - (np.arange(count) + 0.5)[None, :]), 0.0, 1.0)


# ------------------------------------------------------------------------------------------------------- the garments

# A sleeve's root lies over the robe round the armhole (``garments.SLEEVE_OVER``) and moves as what it lies on; over
# this many rings down the sleeve, under its cap, it comes to move with its arm alone: by the armpit the sleeve lies
# nearer her side than her arm (on her up to 42 mm nearer, journal 189) and, moving as her side, it would stay behind as
# the arm rose.
ARM_CAP = 8
# From the ring nearest the elbow to the opening the sleeve's bag goes to its chains: a point of it this near its arm
# (metres) moves with the arm, one this far off with the chains (on her the top of each ring rests on the arm, 3.9 to
# 6.3 mm off it, and the bag hangs up to 297 mm below it, journal 189); and it comes onto them over this many rings from
# the one nearest the elbow, where the arm bends.
BAG_NEAR, BAG_FAR = 0.015, 0.060
BAG_RAMP = 6


def arm_bones(rig, side):
    """The places in ``rig``'s list (``skeleton.Skeleton``) of the bones of the ``side`` arm and its fingers."""
    return [index for index, name in enumerate(rig.names) if name.endswith(f"_{side}") and rig.groups[index] in ("arm", "finger")]


@dataclass(frozen=True, eq=False)
class Surface:
    """A surface the garments read their weights off: its points (V, 3), the triangles (T, 3) of it that are read, and
    every point's weights (V, B)."""
    points: np.ndarray
    triangles: np.ndarray
    weights: np.ndarray

    @staticmethod
    def of(points, triangles, weights):
        """The surface of ``triangles`` (T, 3) over ``points`` (V, 3), each point weighted ``weights`` (V, B), every
        triangle read; refused unless they are so."""
        points, weights = np.asarray(points, dtype=np.float64), np.asarray(weights, dtype=np.float64)
        triangles = np.asarray(triangles, dtype=np.int64)
        require(points.ndim == 2 and points.shape[1] == 3 and weights.ndim == 2 and len(weights) == len(points)
                and triangles.ndim == 2 and triangles.shape[1] == 3 and bool(np.all((triangles >= 0) & (triangles < len(points)))),
                "A surface is points, each weighted on the same bones, and triangles over them")
        return Surface(points, triangles, weights)

    def at(self, queries):
        """The weights at the point of the surface nearest each of ``queries`` (N, 3), and how far it is
        (``transferred``)."""
        return transferred(queries, self.points, self.triangles, self.weights)[:2]

    def matched(self, points, corners, starts):
        """The weights (N, B) of the piece whose faces over ``points`` (N, 3) have the corners ``corners``, face by face
        from ``starts`` (``stiffness``): at each point that matches this surface, within MATCH_NEAR of it, its normal
        (``fit.vertex_normals``) within MATCH_TURN of that of a face of this surface its nearest point lies on
        (``facing``), the weights there (``transferred``); at the rest, those that change least over the piece's own
        surface between those (``harmonic``), as Abdrashitov et al. 2023 fill them in. They read the surface's normal off
        its points' normals, which blend across a crease, as at the folded hem of a garment another lies on, so that a
        point lying along one side of it would not match; and the normal of the one triangle the nearest point is found on
        would make whether a point by an edge matches hang on which of the triangles there is listed first. Returns the
        weights, how far each point lies from this surface, and which matched (N,)."""
        points = np.asarray(points, dtype=np.float64)
        corners, starts = np.asarray(corners, dtype=np.int64), np.asarray(starts, dtype=np.int64)
        weights, distance, nearest, shares = transferred(points, self.points, self.triangles, self.weights)
        normals = fit.vertex_normals(points, fit.triangulate(corners, starts[:-1]))
        cosine = facing(self.points, self.triangles, nearest, shares, normals)
        matching = (distance <= MATCH_NEAR) & (cosine >= np.cos(MATCH_TURN))
        edges, strength = stiffness(points, corners, starts)
        return harmonic(edges, strength, matching, weights), distance, matching

    def joined(self, points, triangles, weights):
        """This surface and that of ``triangles`` (T, 3) over ``points`` (V, 3), each point weighted ``weights`` (V, B) on
        the same bones, as one."""
        points, weights = np.asarray(points, dtype=np.float64), np.asarray(weights, dtype=np.float64)
        triangles = np.asarray(triangles, dtype=np.int64)
        require(points.ndim == 2 and points.shape[1] == 3 and weights.shape == (len(points), self.weights.shape[1])
                and triangles.ndim == 2 and triangles.shape[1] == 3 and bool(np.all((triangles >= 0) & (triangles < len(points)))),
                "A surface joined to another is points weighted on the same bones and triangles over them")
        return Surface(np.concatenate([self.points, points]), np.concatenate([self.triangles, triangles + len(self.points)]),
                       np.concatenate([self.weights, weights]))

    def arm(self, rig, side):
        """The surface of the ``side`` arm alone: the triangles each of whose corners has at least half its weight on
        that arm's bones in ``rig`` (``arm_bones``)."""
        kept = self.triangles[(self.weights[:, arm_bones(rig, side)].sum(axis=1)[self.triangles] >= 0.5).all(axis=1)]
        require(len(kept) > 0, f"No triangle of the figure lies on the {side} arm")
        return Surface(self.points, kept, self.weights)


def layered(skin, layers, count, hanging=()):
    """The layers ``layers`` ``[(name, points, triangles, weigh)]``, from the skin out, each weighted by ``weigh(under)``
    (N, ``count``) on what lies under it, ``under``: the ``skin`` (``Surface``) and the layers before it, as they are
    weighted, joined (``Surface.joined``); but for those named in ``hanging``, which hang from her on chains of their
    own, so that nothing laid over them moves as they do. Returns their influences, ``{name: Influences}``, and the skin
    with the layers that do not hang."""
    names = [name for name, _, _, _ in layers]
    require(set(hanging) <= set(names), f"The layers that hang, {sorted(hanging)}, are not all among {names}")
    made, under = {}, skin
    for name, points, triangles, weigh in layers:
        made[name] = Influences.strongest(weigh(under))
        require(len(made[name].bones) == len(points), f"The {name}'s weights are not one for each of its {len(points)} points")
        if name not in hanging:
            under = under.joined(points, triangles, made[name].dense(count))
    return made, under


def between(bearings, chains):
    """For each of ``bearings`` (N,) (radians: 0 ahead, growing towards her left, round the turn), the two of ``chains``
    (their bearings, rising, from 0 within one turn) either side of it and the share of the second, linear in angle:
    ``(first, second, share)``."""
    chains = np.asarray(chains, dtype=np.float64)
    require(chains.ndim == 1 and len(chains) >= 2 and float(chains[0]) >= 0.0 and float(chains[-1]) < 2.0 * np.pi
            and bool(np.all(np.diff(chains) > 0.0)), "The chains' bearings rise within one turn")
    bearings = np.mod(np.asarray(bearings, dtype=np.float64), 2.0 * np.pi)
    first = (np.searchsorted(chains, bearings, side="right") - 1) % len(chains)
    second = (first + 1) % len(chains)
    share = np.mod(bearings - chains[first], 2.0 * np.pi) / np.mod(chains[second] - chains[first], 2.0 * np.pi)
    return first, second, share


def on_chain(points, rig, name):
    """The weights (N, B) of ``points`` (N, 3) on ``rig``'s chain ``name``, by where each lies along it (``placed``,
    ``tent``)."""
    bones, joints = chain(rig, name)
    made = np.zeros((len(points), len(rig.names)))
    made[:, bones] = tent(placed(points, joints), len(bones))
    return made


def skirt_weights(grid, top, flare, rig, under):
    """The weights (R * C, B) of the skirt, its ``grid`` (R, C, 3) row by row, its columns at the garments' bearings
    (``outline.Table.bearings``), as it is cut (``garments.skirt_rows``): its rows above ``top``, gathered under the band,
    as what they lie on (``under``, ``Surface``); down the flare, from its row ``flare``, on the skirt's two chains either
    side of the column's bearing (``skeleton.SKIRT_CHAINS``, ``between``), each by where the point lies along it; and
    between, over her hips from the band's bottom, from what they lie on onto those chains, row by row
    (``ease.smoothstep``)."""
    grid = np.asarray(grid, dtype=np.float64)
    require(grid.ndim == 3 and grid.shape[2] == 3 and bool(np.isfinite(grid).all()), "A skirt is a finite grid of points (R, C, 3)")
    rows, columns = grid.shape[:2]
    require(0 < top < flare < rows,
            f"A skirt's rows under the band end at {top} and its flare starts at {flare}, not in order among its {rows} rows")
    made = np.zeros((rows, columns, len(rig.names)))
    first, second, share = between(outline.Table.bearings(columns), np.radians([degrees for _, degrees in skeleton.SKIRT_CHAINS]))
    for number, (name, _) in enumerate(skeleton.SKIRT_CHAINS):
        for which, weight in ((first, 1.0 - share), (second, share)):
            own = np.flatnonzero(which == number)
            if len(own) > 0:
                weights = on_chain(grid[:, own].reshape(-1, 3), rig, f"skirt_{name}").reshape(rows, len(own), -1)
                made[:, own] += weight[own][None, :, None] * weights
    onto = smoothstep(np.arange(flare, dtype=np.float64), float(top), float(flare))[:, None, None]
    near = under.at(grid[:flare].reshape(-1, 3))[0].reshape(flare, columns, -1)
    made[:flare] = (1.0 - onto) * near + onto * made[:flare]
    return made.reshape(rows * columns, -1)


def sleeve_weights(rings, corners, starts, side, rig, under, skin):
    """The weights (K * A, B) of the ``side`` sleeve, its ``rings`` (K, A, 3) ring by ring from the armhole's to the
    opening's, each from the opening's inner corner round (``garments.Opening``), its faces' corners ``corners`` over
    those points, face by face from ``starts``.

    Its root, the armhole's ring, moves as what it lies on (``under``, ``Surface``: the robe round the armhole); over
    ARM_CAP rings it comes to move with its arm's bones alone (``arm_bones``), as it matches its arm (``skin``'s,
    ``Surface.arm``, ``Surface.matched``: the sleeve rests on the arm along its top and hangs off it below). From the ring
    nearest the elbow (``skeleton.sleeve_bag``) to the opening its bag goes to its two chains (``skeleton.sleeve_chains``),
    the more the further a point hangs off the arm (BAG_NEAR, BAG_FAR), and coming onto them over BAG_RAMP rings: between
    the front chain, by the hand, on the points SLEEVE_TURN before the inner corner, and the back one on those SLEEVE_TURN
    after it, linear in the points' order, and so again over the SLEEVE_TURN either side of the ring's top, where the two
    meet halfway; along each by where the point lies along it. Refused unless the rings have four times SLEEVE_TURN points
    or more, and each point matches some weight on its arm's bones."""
    rings = np.asarray(rings, dtype=np.float64)
    start = skeleton.sleeve_bag(side, rings, rig.heads[rig.index(f"forearm_{side}")])
    count, around = rings.shape[:2]
    require(around >= 4 * skeleton.SLEEVE_TURN, f"A sleeve's rings have {around} points, fewer than {4 * skeleton.SLEEVE_TURN}")
    flat = rings.reshape(-1, 3)
    ring = np.repeat(np.arange(count), around).astype(np.float64)
    matched, off, _ = skin.arm(rig, side).matched(flat, corners, starts)
    own = arm_bones(rig, side)
    made = np.zeros_like(matched)
    made[:, own] = matched[:, own]
    total = made.sum(axis=1)
    require(bool(np.all(total > 0.0)), f"{int((total <= 0.0).sum())} points of the {side} sleeve match no weight on its arm's bones")
    made /= total[:, None]
    capped = ring < ARM_CAP
    cap = smoothstep(ring[capped], 0.0, float(ARM_CAP))[:, None]
    made[capped] = (1.0 - cap) * under.at(flat[capped])[0] + cap * made[capped]
    hanging = ring >= start
    onto = (smoothstep(ring, float(start), float(start + BAG_RAMP)) * smoothstep(off, BAG_NEAR, BAG_FAR))[hanging, None]
    turn = (np.tile(np.arange(around), count) + around // 2) % around - around // 2
    by_corner = np.clip((turn + skeleton.SLEEVE_TURN) / (2.0 * skeleton.SLEEVE_TURN), 0.0, 1.0)
    past_top = np.where(turn >= 0, turn, turn + around) - around / 2.0
    by_top = np.clip((skeleton.SLEEVE_TURN - past_top) / (2.0 * skeleton.SLEEVE_TURN), 0.0, 1.0)
    back = np.where(np.abs(turn) <= around // 4, by_corner, by_top)[hanging, None]
    chains = ((1.0 - back) * on_chain(flat[hanging], rig, f"sleeve_{side}_front")
              + back * on_chain(flat[hanging], rig, f"sleeve_{side}_back"))
    made[hanging] = (1.0 - onto) * made[hanging] + onto * chains
    return made


def garment_weights(outfit, made, influences, rig):
    """The influences of every piece of ``outfit`` (``garments.Outfit``), ``{piece: Influences}`` in
    ``garments.PIECES``'s order, on the figure ``made`` (``figure.Figure``) whose vertices' influences are ``influences``
    (``figure_weights``), its pieces read as the skeleton reads them (``skeleton.worn``).

    The layers (``garments.LAYERS``) are weighted from the skin out, so that each moves as what it lies on: a piece's
    points take the weights at their nearest point on the skin and the layers under it (``layered``), but the MATCHED
    layers' only where they match it, and elsewhere those that change least over the piece (``Surface.matched``). The
    skirt goes onto its chains over her hips (``skirt_weights``) and each of the ribbon's tails hangs wholly on its own
    chain (``on_chain``), nothing laid over them moving as they do: the bow moves as the ribbon it is tied in. The sleeves,
    which hang outside every layer, go from what their roots lie on onto the arm and their chains (``sleeve_weights``),
    and the shoes take the skin's. Each point keeps its INFLUENCES strongest."""
    count = len(rig.names)
    skin = Surface.of(made.points, fit.triangulate(made.corners, made.starts[:-1]), influences.dense(count))
    grids = skeleton.worn(outfit)

    def weigh(name):
        if name == "skirt":
            return lambda under: skirt_weights(grids.skirt, grids.skirt_top, grids.skirt_flare, rig, under)
        if name == "tails":
            return lambda under: np.concatenate([on_chain(tail.reshape(-1, 3), rig, f"ribbon_{number}")
                                                 for number, tail in enumerate(grids.ribbons)])
        piece = outfit.pieces[name]
        if name in MATCHED:
            return lambda under: under.matched(piece.points, piece.corners, piece.starts)[0]
        return lambda under: under.at(piece.points)[0]

    pieces = {name: outfit.pieces[name] for name in garments.LAYERS}
    made_up, under = layered(skin, [(name, piece.points, fit.triangulate(piece.corners, piece.starts[:-1]), weigh(name))
                                    for name, piece in pieces.items()], count, hanging=("tails",))
    for side, _ in skeleton.SIDES:
        sleeve = outfit.pieces[f"sleeve_{side}"]
        made_up[f"sleeve_{side}"] = Influences.strongest(sleeve_weights(grids.sleeves[side], sleeve.corners, sleeve.starts, side, rig,
                                                                        under, skin))
        made_up[f"shoe_{side}"] = Influences.strongest(skin.at(outfit.pieces[f"shoe_{side}"].points)[0])
    require(sorted(made_up) == sorted(garments.PIECES), f"The garments weighted are {sorted(made_up)}, not {sorted(garments.PIECES)}")
    return {name: made_up[name] for name in garments.PIECES}


# ----------------------------------------------------------------------------------------------------------- the whole

def checks(parts, sizes, count):
    """What is wrong with the influences ``parts`` (``{part: Influences}``) of the parts whose vertices ``sizes``
    (``{part: count}``) counts, bound to a skeleton of ``count`` bones, each named; none if each part has a row of
    INFLUENCES bones and their weights for each of its vertices, every weight finite and none below zero, the largest
    first, each row's summing to one within SUM, every bone one of the skeleton's and none twice in a row where it
    weighs, and a slot that weighs nothing on bone 0."""
    if sorted(parts) != sorted(sizes):
        return [f"The parts weighted are {sorted(parts)}, not {sorted(sizes)}"]
    refusals = []
    for name, made in parts.items():
        bones, weights = np.asarray(made.bones), np.asarray(made.weights)
        shaped = (bones.shape == (sizes[name], INFLUENCES) and weights.shape == bones.shape and bones.dtype.kind in "iu"
                  and weights.dtype.kind == "f")
        if not shaped:
            refusals.append(f"The {name} holds {bones.dtype} bones {bones.shape} and {weights.dtype} weights {weights.shape}, "
                            f"not whole numbers and numbers ({sizes[name]}, {INFLUENCES})")
            continue
        if not bool(np.isfinite(weights).all()):
            refusals.append(f"The {name} has {int((~np.isfinite(weights)).any(axis=1).sum())} vertices with weights not finite")
            continue
        faults = {"a weight below zero": (weights < 0.0).any(axis=1),
                  "weights not largest first": (np.diff(weights, axis=1) > 0.0).any(axis=1),
                  f"weights summing to one only further than {SUM}": np.abs(weights.sum(axis=1) - 1.0) > SUM,
                  f"a bone not one of the skeleton's {count}": ((bones < 0) | (bones >= count)).any(axis=1),
                  "a slot that weighs nothing on a bone other than 0": ((weights == 0.0) & (bones != 0)).any(axis=1)}
        weighed = np.sort(np.where(weights > 0.0, bones, -1 - np.arange(INFLUENCES)), axis=1)
        faults["a bone twice"] = (np.diff(weighed, axis=1) == 0).any(axis=1)
        refusals += [f"The {name} has {int(rows.sum())} vertices with {fault}, the first {int(np.flatnonzero(rows)[0])}"
                     for fault, rows in faults.items() if bool(rows.any())]
    return refusals


def arrays(rig, parts):
    """The arrays ``skin.npz`` holds: ``bones``, the names of ``rig`` (``skeleton.Skeleton``), and for each of PARTS its
    influences ``parts[part]`` (``Influences``), as ``<part>_bones`` and ``<part>_weights``."""
    require(sorted(parts) == sorted(PARTS), f"The parts weighted are {sorted(parts)}, not {sorted(PARTS)}")
    made = {"bones": np.array(rig.names)}
    for name in PARTS:
        made[f"{name}_bones"], made[f"{name}_weights"] = parts[name].bones, parts[name].weights
    return made


def read(arrays):
    """The skeleton's bone names and the influences of each of PARTS (``{part: Influences}``) that ``arrays`` holds, as
    ``arrays`` makes them."""
    expected = {"bones"} | {f"{name}_{what}" for name in PARTS for what in ("bones", "weights")}
    require(set(arrays) == expected, f"The skin holds {sorted(set(arrays) - expected)} besides, and lacks {sorted(expected - set(arrays))}")
    return (tuple(str(name) for name in arrays["bones"]),
            {name: Influences(bones=np.asarray(arrays[f"{name}_bones"]), weights=np.asarray(arrays[f"{name}_weights"])) for name in PARTS})
