"""Continuous walking corridor tested against animated Blender meshes.

The released triangles are in Metal metres. Reject each moving group's local
box against every station span, then clip just the candidates to the six
planes of the corridor. Also sample halfway between film ticks (short-arc
quaternion interpolation at t = 1/2 is the normalized sum).
"""

import numpy as np

from drape_checks import check_poses


# These materials have no rigid volume at shoe or shoulder height.
SOFT = {
    "squall",
    "bulwark",
    "sprayFoam",
    "foliage",
    "flakes",
    "petals",
    "sparks",
    "mist",
    "stars",
    "burst",
    "ribbons",
    "ring",
    "lightning",
    "rune",
    "flags",
    "shard",
}


WALL_REACH = 0.24
WALL_HEIGHTS = (0.535, 1.185, 1.604)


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
    for channel, columns in (("hemScale", slice(1, 2)), ("uniformScale", slice(None))):
        if channel in track:
            values = np.asarray(track[channel], dtype=float)
            size = np.empty(len(rotation))
            size[::2] = values
            size[1::2] = (values[:-1] + values[1:]) * 0.5
            rotation[:, :, columns] *= size[:, None, None]
    pivot = np.asarray(track["pivot"])
    return rotation, full[:, :3] + pivot - rotation @ pivot


def around_island(planes, item, clearance):
    """Partition one six-plane span without dropping either side or end.

    Camera-independent motion tests retain a rim around the reachable
    centre line. Distances grow along Blender Y, corresponding to Metal -Z.
    """
    near, far = item.near - clearance, item.far + clearance
    before, sides, after = (planes.copy() for _ in range(3))
    before[1, 3] = near
    after[0, 3] = -far
    sides[0, 3], sides[1, 3] = -near, far
    left, right = sides.copy(), sides.copy()
    left[3] = (-1, 0, 0, item.left - clearance)
    right[2] = (1, 0, 0, -item.right - clearance)
    yield from (before, left, right, after)


def spans(p, *, footing=False):
    """Moving bodies get a generous clearance including the wall itself.
    For terrain use the actual locus of foot centres in CangyunWalkRoute.
    The 1 cm allowance there covers uneven joints between paving stones.
    """
    radius, inset = 0.09, 0.0
    if footing:
        radius = 0.34
        steepest = max(abs(np.diff(side) / np.diff(p.d)).max() for side in (p.left, p.right))
        inset = radius * np.hypot(1.0, steepest)
    for i in range(len(p.d) - 1):
        a, b = p.d[i : i + 2]
        lo, hi = p.left[i : i + 2], p.right[i : i + 2]
        z = p.z[i : i + 2]
        u = max(a, p.d[0] + radius)
        v = min(b, p.d[-1] - radius)
        if u >= v:
            continue

        def strip(values, axis, sign, shift):
            slope = (values[1] - values[0]) / (b - a)
            width = 0.0 if footing else 0.25 * abs(slope)
            row = [0.0, 0.0, sign * slope, width - sign * (values[0] - slope * a + shift)]
            row[axis] = sign
            return row

        planes = np.array(
            (
                (0, 0, -1, -u),
                (0, 0, 1, v),
                strip(lo, 0, 1, inset),
                strip(hi, 0, -1, -inset),
                strip(z, 1, 1, 0.01 if footing else 0.19),
                strip(z, 1, -1, 1.87),
            )
        )
        island = getattr(p, "islands", {}).get(i)
        if island is None:
            yield planes
        else:
            yield from around_island(planes, island, radius if footing else -.09)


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


def check_blade_support(profile, manifest, positions, indices):
    """Intersect the steel plate, not an actor riding the same transform.
    Positions are packed in Metal coordinates (X, elevation, -distance).
    The shared flight also has a shallow silver channel down its centre.
    """
    if not profile.flight:
        return
    along = {
        "jiange": (-0.93, 1.524, 0.12),
        "pingxi_flight": (0, 1.08, 0),
    }
    if profile.name not in along:
        raise ValueError(f"Unknown flight deck for {profile.name}")
    plate = [
        indices[part["firstIndex"] : part["firstIndex"] + part["indexCount"]]
        for part in manifest["parts"]
        if part.get("anchor") == "flyingSword"
        and manifest["materials"][part["material"]]["name"] in {"Detail_blade", "Detail_silver"}
    ]
    if not plate:
        raise ValueError(f"{profile.name}: missing blade surface")
    faces = np.concatenate(plate).reshape(-1, 3)
    a, b, c = positions[faces, :3].astype(float).transpose(1, 0, 2)

    # Compute barycentric coordinates in the horizontal plane. Skip edge-on
    # faces, for which a downward ray cannot establish support.
    def area(u, v):
        return u[:, 0] * v[:, 2] - u[:, 2] * v[:, 0]

    u, v = b - a, c - a
    determinant = area(u, v)
    solid = abs(determinant) > 1e-12
    a, u, v, determinant = [x[solid] for x in (a, u, v, determinant)]
    for x, d, h in ((0, 0, 0), along[profile.name]):
        for dx in (-0.107, 0, 0.107):
            for step in (-0.156, 0, 0.156):
                origin = (x + dx, h + 0.10, -d - step)
                w = origin - a
                s, t = area(w, v) / determinant, area(u, w) / determinant
                z = a[:, 1] + s * u[:, 1] + t * v[:, 1]
                inside = (s >= -1e-7) & (t >= -1e-7) & (s + t <= 1.0000001)
                hits = z[inside & (z <= origin[1]) & (z >= origin[1] - 0.19)]
                if not len(hits) or abs(hits.max() - h) > 0.009:
                    raise ValueError(f"{profile.name}: no blade support at {origin}")


def check_terrain(p, doc, positions, indices):
    """A steep embankment can cover the road without removing its support.
    Check full mountain facets, including the ones spanning the entire ramp.
    Dynamic scenery uses its own motion-space sweep.
    """
    stone = [
        indices[part["firstIndex"] : part["firstIndex"] + part["indexCount"]]
        for part in doc["parts"]
        if not part.get("anchor") and doc["materials"][part["material"]]["journeySurface"] == "mountain"
    ]
    if not stone:
        return
    triangles = np.concatenate(stone).reshape(-1, 3)
    bound = positions[triangles, :3]
    near = (bound.max(axis=1) > [min(p.left), min(p.z), -max(p.d)]).all(axis=1)
    near &= (bound.min(axis=1) < [max(p.right), max(p.z) + 1.87, -min(p.d)]).all(axis=1)
    if not near.any():
        return
    ids, remap = np.unique(triangles[near], return_inverse=True)
    triangles = remap.reshape(-1, 3)
    vertices = positions[ids, :3].astype(float)
    for i, planes in enumerate(spans(p, footing=True)):
        for face in intrusions(vertices, triangles, planes):
            raise ValueError(f"{p.name}: terrain covers walk surface on span {i}: {face.round(3)}")


def standing_volumes(profile):
    """Sweep the clearances of inspect_route between its foot probes.

    The centre can step across a threshold. Hip, chest and shoulder need
    the horizontal clearance as well, including at turns and on grades.
    Expanding the six support planes of each convex span is conservative
    near the end caps. Extend the grade vertically as well as sideways.
    """
    for span, foot in enumerate(spans(profile, footing=True)):
        for label, reach, low, high in (
            ("centre", 0.0, 0.19, 1.87),
            ("torso", WALL_REACH, WALL_HEIGHTS[0], WALL_HEIGHTS[-1]),
        ):
            planes = foot.copy()
            # First four planes limit distance and side. The last two
            # bound height relative to the motor's interpolated floor.
            planes[:4, 3] += reach * np.linalg.norm(planes[:4, :3], axis=1)
            planes[4, 3] -= low - 0.01
            planes[5, 3] += high - 1.87
            planes[4:, 3] += reach * np.abs(planes[4:, 2])
            yield span, label, planes


def check_static(profile, doc, positions, indices):
    """Check fixed scenery in the actual packed draw ranges, even between ray samples."""
    volumes = tuple(standing_volumes(profile))
    low = np.array([min(profile.left) - WALL_REACH, min(profile.z) + 0.19, -max(profile.d) - WALL_REACH])
    high = np.array([max(profile.right) + WALL_REACH, max(profile.z) + 1.87, -min(profile.d) + WALL_REACH])
    xyz = positions[:, :3]
    for part in doc["parts"]:
        material = doc["materials"][part["material"]]
        if part.get("anchor") or material["journeySurface"] in SOFT:
            continue
        first, end = part["firstIndex"], part["firstIndex"] + part["indexCount"]
        for offset in range(first, end, 300_000):
            faces = indices[offset:min(offset + 300_000, end)].reshape(-1, 3)
            # A rail can span the whole walkway without a single vertex
            # falling inside the broad phase. Test full triangle bounds.
            a, b, c = (xyz[ids] for ids in faces.T)
            lower = np.minimum(np.minimum(a, b), c)
            upper = np.maximum(np.maximum(a, b), c)
            possible = (upper > low).all(axis=1) & (lower < high).all(axis=1)
            if not possible.any():
                continue
            for span, label, planes in volumes:
                overlap = possible & (upper[:, 2] > -planes[1, 3]) & (lower[:, 2] < planes[0, 3])
                if not overlap.any():
                    continue
                ids, remap = np.unique(faces[overlap], return_inverse=True)
                for face in intrusions(xyz[ids].astype(float), remap.reshape(-1, 3), planes):
                    raise ValueError(
                        f"{profile.name}: {material['name']} blocks {label} on span {span} "
                        f"near {face.mean(axis=0).round(3)}"
                    )


def intrusions(points, triangles, planes):
    """Reject on separating planes first. Clip only straddling triangles."""
    cuts = points @ planes[:, :3].T + planes[:, 3]
    candidates = np.ones(len(triangles), dtype=bool)
    for line in cuts.T:
        candidates &= np.any(line[triangles] > 0, axis=1)
        if not candidates.any():
            return
    for triangle in triangles[candidates]:
        if inside(list(points[triangle]), planes):
            yield points[triangle]


def translated_candidates(mesh, triangles, translations, volumes):
    """Cull a translating mesh against every potentially occupied span.

    With a common rotation, each half-space distance is the sum of a
    vertex term and a translation term. Bound the latter across all
    frames (and half frames). A face entirely outside just one plane
    cannot touch that span. Keep straddlers for the exact clip below.
    """
    keep = np.zeros(len(triangles), dtype=bool)
    for planes in volumes:
        possible = np.ones(len(triangles), dtype=bool)
        for plane in planes:
            n = plane[:3]
            limit = plane[3] + np.max(translations @ n)
            # Round out rather than cull a grazing contact. All measurements
            # are Float64 metre offsets of Float32 world positions.
            support = mesh @ n + limit
            possible &= np.max(support[triangles], axis=1) >= -1e-8
            if not possible.any():
                break
        keep |= possible
        if keep.all():
            return mesh, triangles
    used, remap = np.unique(triangles[keep], return_inverse=True)
    return mesh[used], remap.reshape(-1, 3)


def sweep(p, doc, positions, indices):
    planes = np.stack(list(spans(p)))
    normals = planes[:, :, :3]
    signs = np.abs(normals)
    checked = 0
    shapes = check_poses(doc, indices, positions)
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
        drape = shapes.get(i)
        # Every pose is a convex combination. The three endpoint boxes
        # bound the moving cloth, including half frames, before rotation.
        bounds = np.vstack((mesh, mesh + drape.gather, mesh + drape.settle)) if drape else mesh
        low, high = bounds.min(0), bounds.max(0)
        centres = r @ ((low + high) * 0.5) + t
        extents = np.abs(r) @ ((high - low) * 0.5)
        checked += len(r)
        # Any separating half-space is sufficient to reject the entire box.
        upper = (
            np.einsum("abc,nc->nab", normals, centres) + planes[:, :, 3] + np.einsum("abc,nc->nab", signs, extents)
        )
        overlaps = np.all(upper > 0, axis=2)
        if not overlaps.any():
            continue
        fixed_rotation = drape is None and np.all(r == r[0])
        if fixed_rotation:
            mesh, triangles = translated_candidates(
                mesh @ r[0].T, triangles, t, planes[overlaps.any(axis=0)]
            )
            if not len(triangles):
                continue
        for tick, span in np.argwhere(overlaps):
            local = drape.apply(mesh, tick) if drape else mesh
            points = (local if fixed_rotation else local @ r[tick].T) + t[tick]
            for face in intrusions(points, triangles, planes[span]):
                raise ValueError(
                    f"{p.name}: {track['name']} crosses walk volume at {tick / 48:.4f}s "
                    f"station {span} near {face.mean(axis=0).round(3)}"
                )
    return checked
