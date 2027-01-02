"""Check the sight lines of optional chapter studies in the shipped geometry.

These cameras do not participate in the orbit collision solver. A valid
distance to the note alone lets an insert start inside a rock. Test the
central field against two-sided stationary geometry, even when no vertex
of a large triangle lies inside the frame. Animated targets are checked
separately in the actual presentation at the corresponding story time.
"""

from math import radians, tan
import numpy as np


def study_rays(eye, target, fov):
    origin = np.asarray(eye, dtype=float)
    axis = np.asarray(target, dtype=float) - origin
    distance = np.linalg.norm(axis)
    front = axis / distance
    right = np.cross(front, [0, 1, 0])
    right /= np.linalg.norm(right)
    up = np.cross(right, front)
    a = tan(radians(fov) * 0.5)
    # Five columns and three rows around the aim, at 16:10.
    rays = np.asarray(
        [
            front + right * (a * x * 1.6) + up * (a * y)
            for x in (-0.62, -0.31, 0, 0.31, 0.62)
            for y in (-0.42, 0, 0.42)
        ]
    )
    return origin, rays, distance


def visible_sample_count(eye, target, fov, xyz, triangles):
    origin, rays, distance = study_rays(eye, target, fov)
    return len(rays) - int(intersections(origin, rays, distance * 0.32, xyz, triangles).sum())


def intersections(origin, rays, reach, xyz, triangles):
    end = origin + rays * reach
    lo = np.minimum(origin, end.min(0))
    hi = np.maximum(origin, end.max(0))
    low = xyz < lo
    high = xyz > hi
    keep = np.ones(len(triangles), dtype=bool)
    for i in range(3):
        keep &= ~(low[:, i][triangles].all(1) | high[:, i][triangles].all(1))
    p, q, r = (xyz[v].astype(float) for v in triangles[keep].T)
    edge, other = q - p, r - p
    delta = origin - p
    cross = np.cross(delta, edge)
    depth = np.einsum("ij,ij->i", other, cross)
    blocked = np.zeros(len(rays), dtype=bool)
    if not len(edge):
        return blocked
    for i, direction in enumerate(rays):
        normal = np.cross(direction, other)
        det = np.einsum("ij,ij->i", edge, normal)
        hit = np.abs(det) > 1e-10
        inv = np.divide(1.0, det, where=hit, out=np.zeros_like(det))
        u = np.einsum("ij,ij->i", delta, normal) * inv
        v = np.einsum("ij,j->i", cross, direction) * inv
        t = depth * inv
        if np.any(hit & (u >= -1e-8) & (v >= -1e-8) & (u + v <= 1.00000001) & (t > 0.018) & (t < reach)):
            blocked[i] = True
    return blocked


def stationary_faces(manifest, indices):
    """Opaque level geometry shared by the still and moving sight-line checks."""
    stationary = []
    for part in manifest["parts"]:
        if part.get("anchor"):
            continue
        # The fragment stage cuts holes in effects and foliage cards.
        surface = manifest["materials"][part["material"]]
        if surface["journeySurface"] in {"flakes", "petals", "sparks", "mist", "stars", "spindrift"} or surface.get(
            "cutout"
        ):
            continue
        first = part["firstIndex"]
        stationary.append(indices[first : first + part["indexCount"]])
    return np.concatenate(stationary).reshape(-1, 3)


def check_studies(manifest, positions, indices):
    if not manifest.get("inspections"):
        return
    faces = stationary_faces(manifest, indices)
    for shot in manifest["inspections"]:
        clear = visible_sample_count(shot["eye"], shot["target"], shot["fieldOfView"], positions[:, :3], faces)
        if clear < 11:
            raise ValueError(f"{shot['note']}: foreground obstructs {15 - clear}/15 study rays")


def sampled_view(fields):
    """Half-frame camera interpolation matches ChapterReplay.Take."""
    data = np.empty((2 * len(fields) - 1, 7), dtype=float)
    data[::2] = fields
    data[1::2] = 0.5 * (fields[:-1] + fields[1:])
    return data


def moving_foreground(manifest, positions, indices, supporting):
    """Intersect central sight lines with rigid, moving actors.

    Each lens has its own interval; the two cameras at a shared pause
    must not interpolate across each other. Transform the rays into each
    limb's bind frame. Most of the boxes reject all fifteen rays without
    touching their triangles.
    """
    from clearance import frames

    groups = {}
    tracks = manifest["motion"]["tracks"]
    for part in manifest["parts"]:
        k = part.get("track")
        if k is None or tracks[k]["name"].partition(" | ")[0] not in supporting:
            continue
        first = part["firstIndex"]
        groups.setdefault(k, []).append(indices[first : first + part["indexCount"]])
    found = {tracks[k]["name"].partition(" | ")[0] for k in groups}
    if found != set(supporting):
        raise ValueError(f"Missing members of the procession: {set(supporting) - found}")
    geometry = []
    for k, blocks in groups.items():
        track = tracks[k]
        if "hemScale" in track or "appearance" in track or manifest.get("cloth", {}).get("track") == k:
            raise ValueError("The supporting actor needs a rigid track for sightline checks")
        unique, remap = np.unique(np.concatenate(blocks), return_inverse=True)
        vertices = positions[unique, :3]
        geometry.append((*frames(track), vertices, remap.reshape(-1, 3), vertices.min(0), vertices.max(0)))

    start = 0
    for camera in manifest["replays"]:
        rows = np.array(camera["samples"], dtype=float)
        for i, row in enumerate(sampled_view(rows)):
            eye, directions, length = study_rays(row[:3], row[3:6], row[6])
            # Focus belongs to a leading actor. Check the space between
            # the observer and the first 70 percent of the focus distance.
            reach = length * 0.7
            rays = directions * reach
            mask = np.zeros(len(rays), dtype=bool)
            for rotations, shift, vertices, faces, lo, hi in geometry:
                r = rotations[start + i]
                origin = (eye - shift[start + i]) @ r
                end = origin + rays @ r
                candidate = (np.maximum(end, origin) >= lo) & (np.minimum(end, origin) <= hi)
                if not np.any(candidate.all(1)):
                    continue
                mask |= intersections(origin, directions @ r, reach, vertices, faces)
            yield camera["note"], i, mask
        start += 2 * (len(rows) - 1)


def check_procession_views(manifest, positions, indices):
    extras = ("Magnolia", "Wisteria", "Sandalwood")
    for name, tick, mask in moving_foreground(manifest, positions, indices, extras):
        if mask[len(mask) // 2] or mask.sum() > 4:
            raise ValueError(f"{name}: a guide blocks the actor at {tick}/48s ({mask.sum()}/15)")
