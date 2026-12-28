"""Pair the two edges of an authored hair strip before vertex packing.

Keep the authored cross section in the atlas. For the game vertex stream
store the cross-section direction, tangent and signed radius. Positions
stay unchanged, including in the bounds and clearance checks.
"""

import numpy as np

MIN_RADIUS = 0.00001
MAX_RADIUS = 0.004


def strand_scale(linear):
    """The first UV channel holds a signed length, not a texture
    coordinate. Convert this length along with the authored cross section.
    A shear would require a separate scale per cross section.
    """
    linear = np.asarray(linear, dtype=np.float64)
    if linear.shape != (3, 3) or not np.isfinite(linear).all() or np.linalg.det(linear) <= 1e-6:
        raise ValueError("Invalid strand transform")
    metric = linear.T @ linear
    scale = np.sqrt(np.trace(metric) / 3)
    if not np.allclose(metric / (scale * scale), np.eye(3), rtol=0, atol=2e-6):
        raise ValueError("Non-uniform strand transform")
    # A unit joint rotation rounded to Blender floats must not perturb
    # the signed width or the vertex identity shared by adjacent faces.
    return 1.0 if abs(scale - 1) < 1e-6 else scale


def share_normals(corners):
    """A curved strip's last quad can give the same smooth vertex two
    slightly different Blender loop normals. Weld only exactly matching
    positions, UVs and pigment, and reject an actual hard edge."""
    keys = np.column_stack((corners[:, :6], corners[:, 9:]))
    _, first, mapping = np.unique(keys, axis=0, return_inverse=True, return_index=True)
    normals = corners[first[mapping.ravel()], 6:9]
    if not np.allclose(corners[:, 6:9], normals, rtol=0, atol=0.000002):
        raise ValueError("Hair has a sharp edge at the shared corner")
    corners[:, 6:9] = normals


def cross_sections(points, triangles):
    uv = points[:, 4:6]
    u, v = uv.T
    if (
        not np.all(np.isfinite(points))
        or np.min(abs(u)) < MIN_RADIUS
        or np.max(abs(u)) > MAX_RADIUS
        or np.min(v) < 0
        or np.max(v) > 1
    ):
        raise ValueError("Invalid hair dimensions")
    nxt = np.roll(triangles, -1, axis=1)
    same = v[triangles] == v[nxt]
    if not np.all(np.sum(same, axis=1) == 1):
        raise ValueError("Expected one cross section per triangle")
    a, b = triangles[same], nxt[same]
    neg, pos = np.unique(np.stack((np.where(u[a] < 0, a, b), np.where(u[a] < 0, b, a)), axis=1), axis=0).T
    if not (
        np.array_equal(np.sort(np.r_[neg, pos]), np.arange(len(points)))
        and np.all(u[pos] > 0)
        and np.all(u[neg] == -u[pos])
    ):
        raise ValueError("Missing or ambiguous hair partner")
    delta = points[pos, :3] - points[neg, :3]
    length = np.linalg.norm(delta, axis=1)
    if not np.allclose(length, 2 * u[pos], atol=0.000005, rtol=0.007):
        raise ValueError("Radius differs from the authored hair width")
    return neg, pos


def quantize_strips(points, triangles):
    """At 100 m one float32 step is 7.6 micrometres. Independent rounding
    may move opposite edges away from each other by a whole step. Check
    the authored pair *before* any rounding, then choose the closest two
    enclosing-grid corners that also preserve the wire width. No radius,
    topology, UV or tolerance changes. Fail if the grid cannot fit it.
    """
    neg, pos = cross_sections(points, triangles)
    rounded = points.astype("<f4")
    target = rounded[pos, 4] * 2
    widths = np.linalg.norm(rounded[pos, :3] - rounded[neg, :3], axis=1)
    bad = np.flatnonzero(~np.isclose(widths, target, atol=0.000005, rtol=0.007))
    if not len(bad):
        return rounded
    # Each component may take either of the two float32 values bracketing
    # the exact point. Search at most 8 x 8 pairs, only for affected rows.
    masks = (np.arange(8)[:, None] & (1 << np.arange(3))) != 0
    for k in bad:
        pair = [neg[k], pos[k]]
        exact = points[pair, :3]
        near = rounded[pair, :3]
        direction = np.sign(exact - near).astype("<f4")
        toward = np.where(direction == 0, near, np.copysign(np.float32(np.inf), direction))
        other = np.nextafter(near, toward)
        choices = np.where(masks[None], other[:, None], near[:, None])
        width = np.linalg.norm(choices[1][None, :] - choices[0][:, None], axis=2)
        error = np.sum((choices - exact[:, None]) ** 2, axis=2)
        cost = error[0][:, None] + error[1][None, :]
        valid = np.isclose(width, target[k], atol=0.000005, rtol=0.007)
        if not valid.any():
            raise ValueError("World grid cannot represent the authored hair width")
        i, j = np.unravel_index(np.argmin(np.where(valid, cost, np.inf)), cost.shape)
        rounded[pair, :3] = choices[0, i], choices[1, j]
    return rounded


def pack_strips(points, triangles):
    neg, pos = cross_sections(points, triangles)
    delta = points[pos, :3] - points[neg, :3]
    length = np.linalg.norm(delta, axis=1)
    side = delta / length[:, None]
    n = points[neg, 6:9] + points[pos, 6:9]
    along = np.cross(n, side)
    size = np.linalg.norm(along, axis=1)
    if np.min(size) < 0.25:
        raise ValueError("Collapsed or twisted hair frame")
    # N = side x tangent. Encode the signed unit tangent as three
    # nonnegative half-floats. The fourth carries pigment density.
    encoded = np.clip(0.5 + 0.5 * along / size[:, None], 0, 1)
    data = points.copy()
    for end in (neg, pos):
        data[end, 6:9] = side
        data[end, 9:12] = encoded
    return data


def verify_strips(shape, tint, indices):
    rows = shape[indices.reshape(-1, 3)]
    s = rows[:, :, 4]
    t = rows[:, :, 5]
    on_edge = t == np.roll(t, -1, axis=1)
    if not (
        np.all(np.sum(on_edge, axis=1) == 1)
        and np.all((s + np.roll(s, -1, axis=1))[on_edge] == 0)
        and np.all((abs(s) >= MIN_RADIUS) & (abs(s) <= MAX_RADIUS) & (t >= 0) & (t <= 1))
    ):
        raise ValueError("Invalid packed hair profile")
    delta = rows[:, :, :3] - np.roll(rows[:, :, :3], -1, axis=1)
    width = np.linalg.norm(delta[on_edge], axis=1)
    if not np.allclose(width, 2 * abs(s[on_edge]), atol=0.000005, rtol=0.007):
        raise ValueError("Shifted hair edge")
    axes = rows[:, :, 6:8]
    if not np.array_equal(axes[on_edge], np.roll(axes, -1, axis=1)[on_edge]):
        raise ValueError("The two edges use different side vectors")
    # Decode both hemispheres as in walkNormal. Subtracting the signed
    # radius must produce one centre even if the input axis was reversed.
    z = 1 - np.abs(axes).sum(axis=2)
    xy = axes - np.where(axes >= 0, 1, -1) * np.maximum(-z[:, :, None], 0)
    across = np.dstack((xy, z))
    across /= np.linalg.norm(across, axis=2)[:, :, None]
    expected = across[on_edge] * (2 * s[on_edge, None])
    error = np.linalg.norm(delta[on_edge] - expected, axis=1)
    if not np.all(error <= 0.000005 + 0.014 * abs(s[on_edge])):
        raise ValueError("The hair edges project to different centres")
    tangents = tint[indices.reshape(-1, 3)].astype(float)
    along = 2 * tangents[:, :, :3] - 1
    if not np.all(abs((along * across).sum(axis=2)) < 0.002):
        raise ValueError("Hair tangent lies across the ribbon")
    if not (
        np.allclose(np.linalg.norm(along, axis=2), 1, atol=0.0017)
        and np.array_equal(tangents[on_edge], np.roll(tangents, -1, axis=1)[on_edge])
        and np.all((tangents[:, :, 3] > 0.02) & (tangents[:, :, 3] <= 1))
    ):
        raise ValueError("Missing hair tangent or weight")
