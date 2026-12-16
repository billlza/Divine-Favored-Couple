"""Linear-algebra pieces of the identity solve. Pure numpy."""
import numpy as np

from .paths import require

# Largest size of any identity coefficient. Every solve keeps to it.
BOUND = 2.0
FLIP = np.array([-1.0, 1.0, 1.0])
# Rows of a mirror search compared at once: memory grows with this times the size of the mirrored part.
SEARCH_ROWS = 512


def similarity(source, target, weights=None):
    """Least-squares scale, rotation and translation taking ``source`` onto ``target`` (Umeyama)."""
    source = np.asarray(source, dtype=np.float64)
    target = np.asarray(target, dtype=np.float64)
    require(source.shape == target.shape and source.ndim == 2 and source.shape[1] == 3, "Point sets must be (N, 3) pairs")
    weights = np.ones(len(source)) if weights is None else np.asarray(weights, dtype=np.float64)
    total = weights.sum()
    require(total > 0, "Similarity needs positive weights")
    source_mean = (weights[:, None] * source).sum(axis=0) / total
    target_mean = (weights[:, None] * target).sum(axis=0) / total
    a, b = source - source_mean, target - target_mean
    covariance = (weights[:, None] * b).T @ a / total
    u, singular, vt = np.linalg.svd(covariance)
    sign = np.eye(3)
    if np.linalg.det(u) * np.linalg.det(vt) < 0:
        sign[2, 2] = -1.0
    rotation = u @ sign @ vt
    variance = (weights * (a * a).sum(axis=1)).sum() / total
    require(variance > 0, "Similarity source points are degenerate")
    scale = float((singular * np.diag(sign)).sum() / variance)
    translation = target_mean - scale * rotation @ source_mean
    return scale, rotation, translation


def apply_similarity(transform, points):
    scale, rotation, translation = transform
    return scale * np.asarray(points) @ rotation.T + translation


def _nearest(points, rows, candidates):
    """For each of ``rows``, the closest of ``candidates`` to its mirror image and how far that is."""
    found = np.empty(len(rows), dtype=np.int64)
    distance = np.empty(len(rows))
    others = points[candidates]
    for first in range(0, len(rows), SEARCH_ROWS):
        chunk = rows[first:first + SEARCH_ROWS]
        gaps = np.linalg.norm((points[chunk] * FLIP)[:, None, :] - others[None, :, :], axis=2)
        closest = gaps.argmin(axis=1)
        found[first:first + len(chunk)] = candidates[closest]
        distance[first:first + len(chunk)] = gaps[np.arange(len(chunk)), closest]
    return found, distance


def mirror_pairs(points, parts, skin_stop):
    """Index of each vertex's mirror partner across x = 0, looked for only in the part that mirrors its own.

    ``parts`` lists ``((start, stop), (mirror_start, mirror_stop))`` vertex ranges that together cover every
    vertex once; a part on the midline mirrors onto itself. Keeping the search inside the mirrored part stops a
    vertex of one mesh from pairing with a nearby vertex of another, such as a lid with the shadow mesh over it.
    Skin vertices (indices below ``skin_stop``) must pair within 0.2 mm. The inner-mouth and eye-dressing meshes
    contain a few coincident or slightly offset vertices, so the whole mesh is held to 0.5 mm, and the pairing is
    checked as an involution in position rather than in index.
    """
    points = np.asarray(points, dtype=np.float64)
    pairs = np.full(len(points), -1, dtype=np.int64)
    distances = np.full(len(points), np.inf)
    for (start, stop), (mirror_start, mirror_stop) in parts:
        require(stop - start == mirror_stop - mirror_start,
                f"Vertices {start} to {stop} cannot mirror onto {mirror_start} to {mirror_stop}")
        require(bool((pairs[start:stop] == -1).all()), f"Vertices {start} to {stop} belong to more than one part")
        rows = np.arange(start, stop)
        pairs[rows], distances[rows] = _nearest(points, rows, np.arange(mirror_start, mirror_stop))
    require(bool((pairs >= 0).all()), f"{int((pairs < 0).sum())} vertices belong to no part")
    skin = float(distances[:skin_stop].max(initial=0.0))
    require(skin < 2e-4, f"The skin is not mirror-symmetric (worst pair {skin * 1000:.3f} mm)")
    require(distances.max() < 5e-4, f"The head base is not mirror-symmetric (worst pair {distances.max() * 1000:.3f} mm)")
    round_trip = np.linalg.norm(points[pairs[pairs]] - points, axis=1).max()
    require(round_trip < 5e-4, f"Mirror pairing does not round-trip ({round_trip * 1000:.3f} mm)")
    return pairs


def symmetric_basis(modes, pairs, keep=0.05):
    """Mirror-symmetric part of each mode; purely asymmetric modes are dropped.

    Returns the basis (K', V, 3) and the indices of the source modes it came from.
    """
    mirrored = modes[:, pairs, :] * FLIP
    symmetric = 0.5 * (modes + mirrored)
    norms = np.linalg.norm(modes.reshape(len(modes), -1), axis=1)
    kept = np.linalg.norm(symmetric.reshape(len(modes), -1), axis=1) > keep * norms
    return symmetric[kept], np.nonzero(kept)[0]


def bounded_minimum(hessian, gradient, start, bound):
    """The point within ``-bound`` to ``bound`` that minimises ``gradient . (y - start) + (y - start) . hessian (y - start) / 2``.

    ``start`` must lie within the bounds and ``hessian`` must be positive definite. An active-set method: coordinates
    are held on a bound while the slope there points out of the box, the rest take the exact minimum with those held,
    a step that would leave the box stops at the first bound it meets, and a held coordinate whose slope turns
    inwards is let go. Coordinates that end on a bound are exactly on it.
    """
    start = np.asarray(start, dtype=np.float64)
    gradient = np.asarray(gradient, dtype=np.float64)
    require(bool((np.abs(start) <= bound).all()), "The bounded minimum must start within the bounds")
    point, slope = start.copy(), gradient.copy()
    held = ((point >= bound) & (slope < 0.0)) | ((point <= -bound) & (slope > 0.0))
    for _ in range(4 * len(point) + 10):
        free = ~held
        aim = point.copy()
        aim[free] = point[free] + np.linalg.solve(hessian[np.ix_(free, free)], -slope[free])
        step = aim - point
        if not (free & ((aim > bound) | (aim < -bound))).any():
            point = aim
            slope = gradient + hessian @ (point - start)
            leaving = held & (((point >= bound) & (slope > 0.0)) | ((point <= -bound) & (slope < 0.0)))
            if not leaving.any():
                return point
            held[np.argmax(np.where(leaving, np.abs(slope), -1.0))] = False
            continue
        moving = free & (step != 0.0)
        room = np.full(len(point), np.inf)
        room[moving] = (np.where(step[moving] > 0.0, bound, -bound) - point[moving]) / step[moving]
        point = point + room.min() * step
        # The first bound met, and any other met in the same step, which rounding may have carried a hair past it.
        reached = free & (((point >= bound) & (step > 0.0)) | ((point <= -bound) & (step < 0.0)))
        reached[int(np.argmin(room))] = True
        point[reached] = np.where(step[reached] > 0.0, bound, -bound)
        held |= reached
        slope = gradient + hessian @ (point - start)
    raise RuntimeError(f"The bounded minimum over {len(point)} coefficients did not settle")


def solve_coefficients(basis, residual, weights, prior, bounds=BOUND):
    """Ridge solve of ``basis @ w ~ residual`` with weighted points, over coefficients within ``bounds``.

    ``basis`` is (K, N, 3) and ``residual`` (N, 3), both already in the frame of
    the unknown shape. ``prior`` is the ridge weight in squared millimetres per
    unit coefficient, with the data term measured as mean squared millimetres.
    The minimum is taken over the bounded box, not clipped into it.
    """
    count, points = basis.shape[0], basis.shape[1]
    matrix = (basis * 1000.0).reshape(count, points * 3)
    target = (residual * 1000.0).reshape(points * 3)
    repeated = np.repeat(weights / weights.sum(), 3)
    normal = (matrix * repeated) @ matrix.T
    right = (matrix * repeated) @ target
    return bounded_minimum(normal + prior * np.eye(count), -right, np.zeros(count), bounds)


def barycentric(point, a, b, c):
    """Barycentric coordinates of points lying on triangles (vectorised over rows)."""
    v0, v1, v2 = b - a, c - a, point - a
    d00 = (v0 * v0).sum(axis=-1)
    d01 = (v0 * v1).sum(axis=-1)
    d11 = (v1 * v1).sum(axis=-1)
    d20 = (v2 * v0).sum(axis=-1)
    d21 = (v2 * v1).sum(axis=-1)
    denominator = d00 * d11 - d01 * d01
    require(bool((np.abs(denominator) > 1e-18).all()), "Degenerate triangle: one without area has no barycentric coordinates")
    v = (d11 * d20 - d01 * d21) / denominator
    w = (d00 * d21 - d01 * d20) / denominator
    return np.stack([1.0 - v - w, v, w], axis=-1)


def vertex_normals(points, triangles):
    """Area-weighted vertex normals of a triangle mesh."""
    a, b, c = points[triangles[:, 0]], points[triangles[:, 1]], points[triangles[:, 2]]
    face = np.cross(b - a, c - a)
    normals = np.zeros_like(points)
    for corner in range(3):
        np.add.at(normals, triangles[:, corner], face)
    length = np.linalg.norm(normals, axis=1, keepdims=True)
    return normals / np.where(length > 0, length, 1.0)


def following(starts):
    """For each corner of the faces that begin at ``starts`` (F + 1,), each running from its start to the next face's,
    the place of the corner after it round its face, the first after the last. Refused unless the faces begin at 0 and
    each has a corner."""
    starts = np.asarray(starts, dtype=np.int64)
    require(starts.ndim == 1 and len(starts) >= 1 and int(starts[0]) == 0 and bool(np.all(np.diff(starts) >= 1)),
            "Faces begin at 0, each with a corner, each after the one before")
    made = np.arange(int(starts[-1])) + 1
    made[starts[1:] - 1] = starts[:-1]
    return made


def triangulate(loop_vertices, loop_starts):
    """Fan-triangulate polygons given as flat loops and start offsets."""
    stops = np.append(loop_starts[1:], len(loop_vertices))
    triangles = []
    for start, stop in zip(loop_starts, stops):
        for offset in range(start + 1, stop - 1):
            triangles.append((loop_vertices[start], loop_vertices[offset], loop_vertices[offset + 1]))
    return np.array(triangles, dtype=np.int64)
