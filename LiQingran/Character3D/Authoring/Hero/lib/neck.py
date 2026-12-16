"""Where the head is joined to the body.

The head base's skin (ICT-FaceKit) is open along one edge only, a loop of LOOP_SIZE vertices round the bottom of its
neck. The body comes from the generator (MPFB 2.0.17, ``lib/mpfb.py``), which has a head and a neck of its own. The two
are joined in three steps, each found here:

- ``skin_loop`` and ``rings_above`` find the head's open edge and the rings of its skin above it, on the base at rest,
  so that they are the same for every identity.
- ``fit`` sets the head on the generator's neck. It moves the head forwards or back and up or down, and only that:
  both are symmetric about the same midline, so it is not moved sideways, and the head is held level
  (``lib/posture.py``) on a body that stands straight, so it is not turned. The bottom of the head's neck, the loop and
  the rings above it, goes where the sum of its squared distances to the generator's neck is least.
- ``cut`` takes the generator's head and neck away, from the ring of its quads through the generator's vertex
  ``seed`` up, and leaves the body open along the ring below, to which the head's edge is bridged.

The counts the cut checks were measured on the generator (journal, 2026-11-22, section 83), so that a body of another
topology is refused rather than cut in some other place. The join is built for one side of the midline and mirrored,
so each loop is put in one order, from its vertex on the front of the midline towards the subject's left, and must
cross the midline once in front and once behind, with as many vertices on either side.

Pure numpy, so that the tests can check it without Blender.
"""
from dataclasses import dataclass

import numpy as np

from . import ict
from .paths import require
from .posture import SKIN_STOP

LOOP_SIZE = 54          # vertices of the open edge of the head base's skin, round the bottom of its neck
FIT_RINGS = 4           # the loop and the three rings above it are fitted to the generator's neck
MIDLINE = 1e-5          # how far from x = 0 a vertex may lie and still be on the midline, in metres
# The fitted vertices are set on the generator's triangles from this far below the lowest point of the ring the cut
# takes away to this far above its highest, in metres: its neck, and none of its shoulders or jaw.
BAND_BELOW = 0.03
BAND_ABOVE = 0.09
SETTLED = 1e-7          # the fit has settled once a step moves the head by less than this, in metres,
STEPS = 100             # and is refused if it has not after this many steps
FIT_RMS = 0.004         # a fit is refused whose distances' root mean square exceeds this,
FIT_WORST = 0.010       # or any of whose distances exceeds this, in metres
# The fit starts from where the centroids of the head's loop and of the ring meet, and again from this far above and
# below it, in metres; the three must end within START_AGREEMENT of one another, or it is the start and not the neck
# that sets where the head sits.
START_OFFSET = 0.010
START_AGREEMENT = 0.0005
# Twice the area below which a triangle is taken to have none, in square metres: one whose corners lie in a line has
# no nearest point that is well defined. The generator's smallest triangles are about a million times larger.
NO_AREA = 1e-12
CHUNK = 64              # queries of ``nearest`` measured against every triangle at once
SEEDS = 8               # triangles measured exactly for each query to bound how far its nearest point can be
# Measuring in floating point, the lower bound on a triangle's distance may come out this much above the distance
# itself, in metres; a triangle within it of the bound is measured as well.
ROUNDING = 1e-9


@dataclass(frozen=True)
class Topology:
    """Where the generator's body is cut, and what the cut leaves: counts measured on the generator."""
    seed: int           # the vertex on the front of the midline of the ring of quads that is taken away
    ring: int           # vertices of that ring, and of the ring below it along which the body is left open
    removed: int        # vertices taken away: the ring and all above it
    kept: int           # quads left


GENERATOR = Topology(seed=1526, ring=42, removed=4452, kept=8906)


@dataclass(frozen=True)
class Cut:
    """The generator's body with its head and neck taken away."""
    ring: np.ndarray      # (ring,) the ring through the seed, from the front of the midline towards the subject's left
    edge: np.ndarray      # (ring,) the ring below it, along which the body is left open, in the same order
    removed: np.ndarray   # every vertex taken away, sorted: the ring and all above it
    quads: np.ndarray     # (kept, 4) the quads left


@dataclass(frozen=True)
class Placement:
    """Where the head sits on the generator's neck."""
    shift: np.ndarray     # (3,) what moves the head from its own frame onto the body, in metres; its x is 0
    rms: float            # root mean square of the fitted vertices' distances to the generator's neck, in metres
    worst: float          # the largest of those distances
    steps: int            # how many steps the fit took to settle


def boundary_loops(faces):
    """The open edges of the surface made of ``faces``, an ``(F, k)`` array of vertex indices in order round each face:
    each a closed loop of vertices in the order its edges run, the loops in the order of their lowest vertex.

    An edge shared by more than two faces, or a vertex where open edges meet otherwise than in pairs, is refused: such a
    surface has no open edge that is a loop.
    """
    faces = np.asarray(faces)
    require(faces.ndim == 2 and faces.shape[1] >= 3 and len(faces) > 0, "A surface is an (F, k) array of faces of at least three corners")
    edges = np.sort(np.stack([faces, np.roll(faces, -1, axis=1)], axis=2).reshape(-1, 2), axis=1)
    pairs, counts = np.unique(edges, axis=0, return_counts=True)
    require(int(counts.max()) <= 2, f"{int((counts > 2).sum())} edges of the surface are shared by more than two faces")
    following = {}
    for a, b in pairs[counts == 1].tolist():
        following.setdefault(a, []).append(b)
        following.setdefault(b, []).append(a)
    forked = sorted(vertex for vertex, ends in following.items() if len(ends) != 2)
    require(not forked, f"Open edges of the surface meet otherwise than in pairs at vertices {forked[:8]}")
    loops, seen = [], set()
    for start in sorted(following):
        if start in seen:
            continue
        loop, previous, current = [start], start, min(following[start])
        while current != start:
            loop.append(current)
            previous, current = current, next(vertex for vertex in following[current] if vertex != previous)
        seen.update(loop)
        loops.append(np.array(loop, dtype=np.int64))
    return loops


def from_front(loop, points, what):
    """``loop``, the vertices of a closed loop, from its vertex on the front of the midline towards the subject's left:
    counter-clockwise seen from above, the face looking down -y and the subject's left at +x.

    A loop that does not cross the midline at exactly one vertex in front and one behind, with as many vertices on
    either side of it, is refused: the join is built for one side and mirrored.
    """
    loop = np.asarray(loop, dtype=np.int64)
    xy = np.asarray(points, dtype=np.float64)[loop, :2]
    area = 0.5 * float(np.sum(xy[:, 0] * np.roll(xy[:, 1], -1) - np.roll(xy[:, 0], -1) * xy[:, 1]))
    require(area != 0.0, f"{what} encloses no area seen from above, so it runs neither way round")
    if area < 0.0:
        loop, xy = loop[::-1], xy[::-1]
    on = np.flatnonzero(np.abs(xy[:, 0]) <= MIDLINE)
    require(len(on) == 2, f"{what} crosses the midline at {len(on)} vertices, not at one in front and one behind")
    front, back = sorted(on.tolist(), key=lambda index: xy[index, 1])
    behind = (back - front) % len(loop)
    require(2 * behind == len(loop), f"{what} has {behind - 1} vertices on the subject's left of the midline and "
                                     f"{len(loop) - behind - 1} on the right; the join needs as many on either side")
    return np.roll(loop, -front)


def skin_loop(model):
    """The open edge of the head base's skin, ``from_front``, found on the base at rest."""
    loops = boundary_loops(ict.skin_triangles(model))
    require([len(loop) for loop in loops] == [LOOP_SIZE],
            f"The head base's skin should be open along one edge of {LOOP_SIZE} vertices, round its neck; it is open along "
            f"{len(loops)}, of {[len(loop) for loop in loops]} vertices")
    return from_front(loops[0], model.neutral, "The open edge of the head's skin")


def rings_above(model, loop, count=FIT_RINGS):
    """The loop and the ``count - 1`` rings of the skin above it, each one edge of the base's polygons further from the
    loop than the last: a list of sorted vertex arrays, the loop's first."""
    neighbours = {}
    for a, b in ict.edges(model).tolist():
        neighbours.setdefault(a, set()).add(b)
        neighbours.setdefault(b, set()).add(a)
    reached = set(int(vertex) for vertex in loop)
    rings = [np.array(sorted(reached), dtype=np.int64)]
    while len(rings) < count:
        ring = sorted({other for vertex in rings[-1].tolist() for other in neighbours[vertex]} - reached)
        require(len(ring) > 0, f"The skin ends {len(rings)} rings above its open edge")
        reached.update(ring)
        rings.append(np.array(ring, dtype=np.int64))
    return rings


def triangles(quads):
    """Each quad as two triangles, split along the diagonal from its first corner."""
    quads = np.asarray(quads, dtype=np.int64)
    return np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])


def adjacency(quads):
    """Vertex -> the vertices it shares an edge of a quad with, and vertex -> the quads it is a corner of."""
    neighbours, corners = {}, {}
    for index, quad in enumerate(np.asarray(quads).tolist()):
        for corner, vertex in enumerate(quad):
            other = quad[(corner + 1) % 4]
            neighbours.setdefault(vertex, set()).add(other)
            neighbours.setdefault(other, set()).add(vertex)
            corners.setdefault(vertex, []).append(index)
    return neighbours, corners


def straight_on(quads, neighbours, corners, previous, current, what):
    """The vertex one edge on from ``current``, straight on from the edge that comes to it from ``previous``: the one
    neighbour of ``current`` that shares no quad with that edge, which a vertex of four edges has. ``neighbours`` and
    ``corners`` are the ``adjacency`` of ``quads``; ``what`` names the line of edges, for a refusal."""
    require(len(neighbours[current]) == 4, f"{what} meets vertex {current}, which has {len(neighbours[current])} edges; "
                                           "it runs straight on only through vertices of 4")
    beside = set()
    for index in corners[current]:
        if previous in quads[index]:
            beside.update(quads[index].tolist())
    ahead = sorted(neighbours[current] - beside)
    require(len(ahead) == 1, f"{what} has no one way straight on at vertex {current}")
    return ahead[0]


def _edge_loop(quads, neighbours, corners, points, seed, size):
    """The loop of quad edges through ``seed`` that runs across the midline, ``from_front``.

    It leaves ``seed`` for its one neighbour on the subject's left of the midline and goes ``straight_on`` at every vertex.
    """
    require(len(neighbours.get(seed, ())) == 4, f"Vertex {seed}, where the cut is made, has {len(neighbours.get(seed, ()))} edges, not 4")
    left = [vertex for vertex in neighbours[seed] if points[vertex, 0] > MIDLINE]
    require(len(left) == 1, f"Vertex {seed}, where the cut is made, has {len(left)} neighbours on the subject's left, not 1")
    loop = [seed, left[0]]
    while True:
        ahead = straight_on(quads, neighbours, corners, loop[-2], loop[-1], f"The ring through vertex {seed}")
        if ahead == seed:
            break
        require(ahead not in loop and len(loop) < size,
                f"The ring through vertex {seed} does not close after {size} vertices")
        loop.append(ahead)
    require(len(loop) == size, f"The ring through vertex {seed} has {len(loop)} vertices, not {size}")
    return from_front(loop, points, f"The ring through vertex {seed}")


def _cycle(vertices, neighbours, what):
    """The vertices of a ring, in order round it. Each must share an edge with exactly two of the others, so they make
    rings; that a walk along those edges reaches every one makes them one."""
    members = set(vertices)
    for vertex in vertices:
        require(len(neighbours[vertex] & members) == 2,
                f"{what}: vertex {vertex} shares an edge with {len(neighbours[vertex] & members)} of its vertices, not 2")
    order = [min(vertices)]
    while len(order) < len(vertices):
        ahead = sorted((neighbours[order[-1]] & members) - set(order))
        require(len(ahead) > 0, f"{what} is not one ring")
        order.append(ahead[0])
    return order


def cut(quads, points, topology=GENERATOR):
    """The generator's body with the ring of quads through ``topology.seed`` and all above it taken away.

    ``quads`` are the body's quads and ``points`` its vertices, upright. What is above the ring is what can be reached
    from the body's highest vertex without crossing it. The cut must take away and leave what ``topology`` says, and
    leave the body open along the ring below and nowhere else.
    """
    quads = np.asarray(quads, dtype=np.int64)
    points = np.asarray(points, dtype=np.float64)
    require(quads.ndim == 2 and quads.shape[1] == 4, "The body is made of quads")
    neighbours, corners = adjacency(quads)
    ring = _edge_loop(quads, neighbours, corners, points, topology.seed, topology.ring)
    on_ring = set(ring.tolist())
    top = int(np.argmax(points[:, 2]))
    require(top not in on_ring, "The body's highest vertex lies on the ring where it is cut")
    above, waiting = set(), [top]
    while waiting:
        vertex = waiting.pop()
        if vertex not in above:
            above.add(vertex)
            waiting.extend(neighbours[vertex] - above - on_ring)
    below = sorted({other for vertex in on_ring for other in neighbours[vertex]} - on_ring - above)
    require(len(below) == topology.ring,
            f"The ring below the cut has {len(below)} vertices; the ring through vertex {topology.seed} has {topology.ring}")
    edge = from_front(_cycle(below, neighbours, "The ring below the cut"), points, "The ring below the cut")
    removed = np.array(sorted(above | on_ring), dtype=np.int64)
    require(len(removed) == topology.removed, f"The cut takes away {len(removed)} vertices, not {topology.removed}")
    gone = np.zeros(len(points), dtype=bool)
    gone[removed] = True
    kept = quads[~gone[quads].any(axis=1)]
    require(len(kept) == topology.kept, f"The cut leaves {len(kept)} quads, not {topology.kept}")
    loops = boundary_loops(kept)
    require(len(loops) == 1 and sorted(loops[0].tolist()) == sorted(edge.tolist()),
            f"The body is left open along {len(loops)} edges; it should be open along the ring below the cut only")
    return Cut(ring=ring, edge=edge, removed=removed, quads=kept)


def _nearest_on(p, a, b, c):
    """The point of each triangle ``(a, b, c)`` nearest to the point of ``p`` paired with it, all ``(n, 3)``.

    By the regions of the triangle's plane that each corner, each edge and the inside are nearest to (Ericson, Real-Time
    Collision Detection, 5.1.5). Every division is by a squared length of an edge or by the squared doubled area,
    which ``nearest`` has checked are not zero.
    """
    ab, ac = b - a, c - a
    ap, bp, cp = p - a, p - b, p - c
    d1, d2 = np.einsum("ij,ij->i", ab, ap), np.einsum("ij,ij->i", ac, ap)
    d3, d4 = np.einsum("ij,ij->i", ab, bp), np.einsum("ij,ij->i", ac, bp)
    d5, d6 = np.einsum("ij,ij->i", ab, cp), np.einsum("ij,ij->i", ac, cp)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
    found = np.empty_like(p)
    left = np.ones(len(p), dtype=bool)

    def settle(where, value):
        nonlocal left
        where = where & left
        found[where] = value(where)
        left = left & ~where

    settle((d1 <= 0.0) & (d2 <= 0.0), lambda m: a[m])
    settle((d3 >= 0.0) & (d4 <= d3), lambda m: b[m])
    settle((vc <= 0.0) & (d1 >= 0.0) & (d3 <= 0.0), lambda m: a[m] + (d1[m] / (d1[m] - d3[m]))[:, None] * ab[m])
    settle((d6 >= 0.0) & (d5 <= d6), lambda m: c[m])
    settle((vb <= 0.0) & (d2 >= 0.0) & (d6 <= 0.0), lambda m: a[m] + (d2[m] / (d2[m] - d6[m]))[:, None] * ac[m])
    settle((va <= 0.0) & (d4 - d3 >= 0.0) & (d5 - d6 >= 0.0),
           lambda m: b[m] + ((d4[m] - d3[m]) / ((d4[m] - d3[m]) + (d5[m] - d6[m])))[:, None] * (c[m] - b[m]))
    total = va + vb + vc
    settle(left.copy(), lambda m: a[m] + (vb[m] / total[m])[:, None] * ab[m] + (vc[m] / total[m])[:, None] * ac[m])
    return found


def nearest(queries, points, faces):
    """The point of the surface made of the triangles ``faces`` over ``points`` nearest to each of ``queries``: the
    points, the triangle each lies on and how far each is. Of two triangles as near, the one listed first.

    Exact, not approximate: a triangle is measured unless every point of it is further than the nearest found so far,
    which is known from the sphere about its centroid that holds its corners.
    """
    queries = np.asarray(queries, dtype=np.float64)
    points = np.asarray(points, dtype=np.float64)
    faces = np.asarray(faces, dtype=np.int64)
    require(queries.ndim == 2 and queries.shape[1] == 3 and bool(np.isfinite(queries).all()), "Queries are finite (n, 3) points")
    require(faces.ndim == 2 and faces.shape[1] == 3 and len(faces) > 0, "A surface is an (F, 3) array of triangles, at least one")
    a, b, c = points[faces[:, 0]], points[faces[:, 1]], points[faces[:, 2]]
    flat = np.flatnonzero(np.linalg.norm(np.cross(b - a, c - a), axis=1) <= NO_AREA)
    require(len(flat) == 0, f"{len(flat)} triangles of the surface have no area, the first {faces[flat[:1]].tolist()}")
    centre = (a + b + c) / 3.0
    reach = np.max([np.linalg.norm(corner - centre, axis=1) for corner in (a, b, c)], axis=0)
    found = np.empty_like(queries)
    which = np.empty(len(queries), dtype=np.int64)
    for first in range(0, len(queries), CHUNK):
        chunk = queries[first:first + CHUNK]
        apart = np.linalg.norm(chunk[:, None, :] - centre[None, :, :], axis=2)
        seeds = min(SEEDS, len(faces))
        rows = np.repeat(np.arange(len(chunk)), seeds)
        picked = np.argpartition(apart, seeds - 1, axis=1)[:, :seeds].ravel()
        bound = np.full(len(chunk), np.inf)
        np.minimum.at(bound, rows, np.linalg.norm(_nearest_on(chunk[rows], a[picked], b[picked], c[picked]) - chunk[rows], axis=1))
        rows, picked = np.nonzero(apart - reach[None, :] <= bound[:, None] + ROUNDING)
        spot = _nearest_on(chunk[rows], a[picked], b[picked], c[picked])
        distance = np.linalg.norm(spot - chunk[rows], axis=1)
        order = np.lexsort((picked, distance, rows))
        best = order[np.flatnonzero(np.r_[True, rows[order][1:] != rows[order][:-1]])]
        require(np.array_equal(rows[best], np.arange(len(chunk))), "A query was left without a nearest point")
        found[first:first + len(chunk)] = spot[best]
        which[first:first + len(chunk)] = picked[best]
    return found, which, np.linalg.norm(found - queries, axis=1)


def band(cut, quads, points):
    """The generator's triangles the head's neck is fitted to: those of ``quads`` whose corners all lie from
    BAND_BELOW below the lowest point of ``cut.ring`` to BAND_ABOVE above its highest."""
    heights = np.asarray(points, dtype=np.float64)[:, 2]
    low, high = heights[cut.ring].min() - BAND_BELOW, heights[cut.ring].max() + BAND_ABOVE
    split = triangles(quads)
    inside = (heights >= low) & (heights <= high)
    return split[inside[split].all(axis=1)]


def place(fitted, points, faces, start):
    """Moves the head's vertices ``fitted`` (in the head's frame) by ``start``, then up or down and forwards or back
    until the sum of their squared distances to the triangles ``faces`` over ``points`` is least.

    Each step is a Gauss-Newton step: the distances along the normals of the triangles the nearest points lie on, made
    least. It settles where the nearest points lie, on average, neither above nor below, nor in front of nor behind,
    the vertices themselves.
    """
    fitted = np.asarray(fitted, dtype=np.float64)
    points = np.asarray(points, dtype=np.float64)
    a, b, c = points[faces[:, 0]], points[faces[:, 1]], points[faces[:, 2]]
    normals = np.cross(b - a, c - a)
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    shift = np.array(start, dtype=np.float64)
    require(shift.shape == (3,) and shift[0] == 0.0, "The head is moved from the midline neither sideways nor off it")
    for step in range(1, STEPS + 1):
        moved = fitted + shift
        found, which, _ = nearest(moved, points, faces)
        across = normals[which][:, 1:]
        held = across.T @ across
        require(bool(np.linalg.eigvalsh(held)[0] > 0.0),
                "The generator's neck does not hold the head both up and down and forwards and back, so the fit cannot set it")
        move = np.linalg.solve(held, (found - moved)[:, 1:].sum(axis=0))
        shift[1:] += move
        if float(np.abs(move).max()) < SETTLED:
            _, _, distance = nearest(fitted + shift, points, faces)
            return Placement(shift=shift, rms=float(np.sqrt(np.mean(distance ** 2))), worst=float(distance.max()), steps=step)
    raise RuntimeError(f"The head's neck had not settled on the generator's neck after {STEPS} steps")


def fit(head, loop, fitted, points, faces, ring):
    """Where the head sits on the generator's neck, from three starts.

    ``head`` is the head in its own frame and ``loop`` its open edge; ``fitted`` are the vertices set on the neck.
    ``points`` is the generator's body, ``faces`` its triangles about the neck (``band``) and ``ring`` the ring where
    it is cut. The fit starts where the centroids of the loop and the ring meet, and from START_OFFSET above and below.
    """
    head = np.asarray(head, dtype=np.float64)
    points = np.asarray(points, dtype=np.float64)
    centred = np.zeros(3)
    centred[1:] = points[ring, 1:].mean(axis=0) - head[loop, 1:].mean(axis=0)
    starts = [centred + np.array([0.0, 0.0, offset]) for offset in (0.0, START_OFFSET, -START_OFFSET)]
    placements = [place(head[fitted], points, faces, start) for start in starts]
    first = placements[0]
    spread = max(float(np.abs(placement.shift - first.shift).max()) for placement in placements[1:])
    require(spread <= START_AGREEMENT,
            f"The head settles {1000 * spread:.2f} mm apart from starts {1000 * START_OFFSET:.0f} mm apart: the start, "
            "not the generator's neck, sets where it sits")
    require(first.rms <= FIT_RMS,
            f"The head's neck lies {1000 * first.rms:.2f} mm (root mean square) from the generator's, more than {1000 * FIT_RMS:.0f}")
    require(first.worst <= FIT_WORST,
            f"A vertex of the head's neck lies {1000 * first.worst:.2f} mm from the generator's, more than {1000 * FIT_WORST:.0f}")
    return first


def stature(head, placement, body):
    """How tall the figure stands, in metres: from the top of the head's skin, set on the body, to the body's soles."""
    return float(np.asarray(head)[:SKIN_STOP, 2].max() + placement.shift[2] - np.asarray(body)[:, 2].min())
