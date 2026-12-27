"""Continuous walking corridor tested against rigid Blender movement.

The released triangles are in Metal metres. Reject each moving group's local
box against every station span, then clip just the candidates to the six
planes of the corridor. Also sample halfway between film ticks (short-arc
quaternion interpolation at t = 1/2 is the normalized sum).
"""

import numpy as np


def frames(track):
    rows = np.asarray(track["samples"], dtype=float)
    half = (rows[:-1] + rows[1:]) * 0.5
    forward = (rows[:-1, 3:] * rows[1:, 3:]).sum(axis=1) >= 0
    half[~forward, 3:] -= rows[1:][~forward, 3:]
    full = np.empty((2 * len(rows) - 1, 7))
    full[::2], full[1::2] = rows, half
    quat = full[:, 3:]
    quat /= np.linalg.norm(quat, axis=1)[:, None]
    x, y, z, w = quat.T
    rotation = np.stack(
        (
            1 - 2 * (y * y + z * z),
            2 * (x * y - z * w),
            2 * (x * z + y * w),
            2 * (x * y + z * w),
            1 - 2 * (x * x + z * z),
            2 * (y * z - x * w),
            2 * (x * z - y * w),
            2 * (y * z + x * w),
            1 - 2 * (x * x + y * y),
        ),
        axis=1,
    ).reshape((-1, 3, 3))
    if "hemScale" in track:
        values = np.asarray(track["hemScale"], dtype=float)
        heights = np.empty(len(rotation))
        heights[::2] = values
        heights[1::2] = (values[:-1] + values[1:]) * 0.5
        rotation[:, :, 1] *= heights[:, None]
    pivot = np.asarray(track["pivot"])
    return rotation, full[:, :3] + pivot - rotation @ pivot


def spans(p):
    # A walker's lateral clearance includes the slope of the side wall.
    # Use the wall itself as a conservative outer bound on each side.
    for i in range(len(p.d) - 1):
        a, b = p.d[i : i + 2]
        lo, hi = p.left[i : i + 2], p.right[i : i + 2]
        z = p.z[i : i + 2]
        u = max(a, p.d[0] + 0.09)
        v = min(b, p.d[-1] - 0.09)
        if u >= v:
            continue

        def strip(values, axis, sign, shift):
            slope = (values[1] - values[0]) / (b - a)
            width = 0.25 * abs(slope)
            row = [0.0, 0.0, sign * slope, width - sign * (values[0] - slope * a + shift)]
            row[axis] = sign
            return row

        yield np.array(
            (
                (0, 0, -1, -u),
                (0, 0, 1, v),
                strip(lo, 0, 1, 0),
                strip(hi, 0, -1, 0),
                strip(z, 1, 1, 0.19),
                strip(z, 1, -1, 1.87),
            )
        )


def inside(vertices, planes):
    """Return whether a triangle has positive area inside the convex volume."""
    for x, y, z, d in planes:
        if not vertices:
            return False
        n = np.array((x, y, z))
        previous = vertices[-1]
        first = n @ previous + d
        clipped = []
        for point in vertices:
            last = n @ point + d
            if (first > 0) != (last > 0):
                clipped.append(previous + (point - previous) * (first / (first - last)))
            if last > 0:
                clipped.append(point)
            previous, first = point, last
        vertices = clipped
    return len(vertices) >= 3


def sweep(p, doc, positions, indices):
    planes = np.stack(list(spans(p)))
    normals = planes[:, :, :3]
    signs = np.abs(normals)
    checked = 0
    for i, track in enumerate(doc["motion"]["tracks"]):
        pieces = [
            indices[part["firstIndex"] : part["firstIndex"] + part["indexCount"]]
            for part in doc["parts"]
            if part.get("track") == i
        ]
        used, remap = np.unique(np.concatenate(pieces), return_inverse=True)
        mesh = positions[used, :3].astype(float)
        triangles = remap.reshape(-1, 3)
        r, t = frames(track)
        low, high = mesh.min(0), mesh.max(0)
        centres = r @ ((low + high) * 0.5) + t
        extents = np.abs(r) @ ((high - low) * 0.5)
        checked += len(r)
        # Any separating half-space is sufficient to reject the entire box.
        upper = (
            np.einsum("abc,nc->nab", normals, centres) + planes[:, :, 3] + np.einsum("abc,nc->nab", signs, extents)
        )
        for tick, span in np.argwhere(np.all(upper > 0, axis=2)):
            points = mesh @ r[tick].T + t[tick]
            cuts = points @ normals[span].T + planes[span, :, 3]
            candidates = np.ones(len(triangles), dtype=bool)
            for line in cuts.T:
                candidates &= np.any(line[triangles] > 0, axis=1)
                if not candidates.any():
                    break
            for triangle in triangles[candidates]:
                if inside(list(points[triangle]), planes[span]):
                    raise ValueError(
                        f"{p.name}: {track['name']} crosses walk volume at {tick / 48:.4f}s "
                        f"station {span} near {points[triangle].mean(axis=0).round(3)}"
                    )
    return checked
