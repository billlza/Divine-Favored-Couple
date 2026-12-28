"""Head-space collision checks shared by the model workshop and packaged-game CI.

Check the actual indexed triangles, including alpha-mapped strands. Camera
coverage is tested separately in Blender. All distances here are in metres.
"""

from dataclasses import dataclass
import json

import numpy as np


@dataclass(frozen=True)
class Head:
    vertices: np.ndarray
    faces: np.ndarray
    lids: np.ndarray
    locks: dict

    @classmethod
    def read(cls, root):
        doc = json.loads((root / "liqingran.native.json").read_bytes())
        if doc["schemaVersion"] != 4 or doc["vertexStride"] != 96:
            raise ValueError("Recheck the lid and head fitting against this native format")
        vertices = np.fromfile(root / doc["vertices"]["path"], "<f4").reshape(-1, 24)
        indices = np.fromfile(root / doc["indices"]["path"], "<u4")
        parts = {
            p["id"]: indices[p["indexStart"] : p["indexStart"] + p["indexCount"]].reshape(-1, 3)
            for p in doc["parts"]
            if p["group"] in ("face", "body", "hair")
        }
        lids = vertices[:, 14:16].copy().view("<i2").astype(float) * 1.0e-6
        if not np.any(lids):
            raise ValueError("Missing blink sculpt")
        locks = {name: parts[name] for name in ("Swept forelocks_0", "Loose bangs_0")}
        return cls(vertices, np.concatenate(list(parts.values())), lids, locks)

    def blinks(self):
        # Only the eyelids move after checking all triangles at rest.
        active = np.any(self.lids != 0, axis=1)
        moving = self.faces[active[self.faces].any(axis=1)]
        for closure in np.linspace(0, 1, 9):
            xyz = self.vertices[:, :3].copy()
            xyz += self.lids[:, :3] * closure
            xyz[:, 2] += self.lids[:, 3] * (4 * closure * (1 - closure))
            yield closure, xyz, self.faces if not closure else moving


def candidate_pairs(fixed, moving, bounds):
    """Recursively cull whole ranges, then test bounded batches of boxes."""
    a, b = fixed.min(axis=1), fixed.max(axis=1)
    c, d = (moving - bounds).min(axis=1), (moving + bounds).max(axis=1)
    a -= 1e-6
    b += 1e-6
    centers = a + b

    def visit(i, j):
        visible = np.all((c[j] <= b[i].max(axis=0)) & (d[j] >= a[i].min(axis=0)), axis=1)
        j = j[visible]
        if not len(j):
            return
        if len(i) * len(j) <= 32768 or len(i) == 1:
            keep = np.all((a[i, None] <= d[j]) & (b[i, None] >= c[j]), axis=2)
            left, right = np.nonzero(keep)
            if len(left):
                yield i[left], j[right]
            return
        axis = np.ptp(centers[i], axis=0).argmax()
        mid = len(i) // 2
        split = i[np.argpartition(centers[i, axis], mid)]
        yield from visit(split[:mid], j)
        yield from visit(split[mid:], j)

    yield from visit(np.arange(len(a)), np.arange(len(c)))


def unresolved(fixed, moving, bounds):
    """Separating axes for pairs of triangles, with optional per-vertex travel.

    Two normals and nine edge crosses suffice off-plane. Include in-plane
    edge normals as well, so disjoint coplanar triangles can separate.
    When the conservative travel envelope still overlaps, fail the check.
    """
    u = fixed - np.roll(fixed, 1, axis=1)
    v = moving - np.roll(moving, 1, axis=1)
    p = np.cross(u[:, 0], u[:, 1])[:, None]
    q = np.cross(v[:, 0], v[:, 1])[:, None]
    sides = np.cross(u[:, :, None], v[:, None, :]).reshape(-1, 9, 3)
    axes = np.concatenate((p, q, sides, np.cross(u, p), np.cross(v, q)), axis=1)
    a = np.einsum("nij,nkj->nik", fixed, axes)
    b = np.einsum("nij,nkj->nik", moving, axes)
    span = np.einsum("nij,nkj->nik", bounds, np.abs(axes))
    # One micrometre of separation for float export and vertex arithmetic.
    margin = 1e-6 * np.linalg.norm(axes, axis=2)
    separate = (a.max(axis=1) + margin < (b - span).min(axis=1)) | (a.min(axis=1) - margin > (b + span).max(axis=1))
    return ~separate.any(axis=1)


def require_clear(fixed, moving, label, bounds=None, *, surface="Silver fitting", obstacle="mask"):
    if not len(fixed) or not len(moving) or not np.isfinite(fixed).all() or not np.isfinite(moving).all():
        raise ValueError(f"Missing or nonfinite fitting geometry: {label}")
    limits = np.zeros_like(moving) if bounds is None else bounds
    if not np.isfinite(limits).all() or (limits < 0).any():
        raise ValueError(f"Invalid travel bounds: {label}")
    for i, j in candidate_pairs(fixed, moving, limits):
        blocked = unresolved(fixed[i], moving[j], limits[j])
        if blocked.any():
            k = np.flatnonzero(blocked)[0]
            raise ValueError(f"{surface}: {label}, {obstacle} triangle {i[k]}, actor triangle {j[k]}")


def lock_layout(vertices, triangles, fine):
    """Connected components and clipped-atlas rule from ForelockWind."""
    parents = {}

    def root(i):
        while parents.get(i, i) != i:
            i = parents[i]
        return i

    for f in triangles:
        a, b, c = [root(int(x)) for x in f]
        parents[b] = parents[c] = a
    groups = {}
    for idx in np.unique(triangles):
        groups.setdefault(root(int(idx)), []).append(idx)
    tips = np.full(len(vertices), np.nan)
    lining = np.zeros(len(vertices), dtype=bool)
    for ids in groups.values():
        if fine or ((vertices[ids, 13] > 0.90) & (vertices[ids, 2] > -0.045)).any():
            tips[ids] = vertices[ids, 1].min()
        elif vertices[ids, 13].max() <= 0.74:
            # The inner veil and short temple returns use cropped lanes.
            # The exposed arches reach the same V at their tips but
            # extend to a full length chart at the root.
            lining[ids] = True
    return tips, lining[triangles].all(axis=1)


def wind_envelope(points, tip, strand, *, silver=True):
    """Enclose forelockBend, cheekCurl and fitUnderSilver for any tip within 8 mm."""
    y = points[:, 1]

    def smooth(lo, hi, value):
        t = np.clip((value - lo) / (hi - lo), 0, 1)
        return t * t * (3 - 2 * t)

    pressure = smooth(1.474, 1.516, y) * (1 - smooth(1.590, 1.617, y))
    free = 1 - 0.90 * pressure if silver else np.ones_like(y)
    loose = (1 - smooth(1.519, 1.534, tip)) * (1 - 0.88 * smooth(-0.024, 0.024, points[:, 0]))
    u = np.clip((y - tip) / np.maximum(0.06, 1.616 - tip), 0, 1)
    curl = free * strand * loose * (0.017 + 0.00175 * np.sin(790 * tip)) * (4 * u * (1 - u)) ** 2
    center = points.copy()
    center[:, 0] += 0.32 * np.sign(points[:, 0]) * curl
    center[:, 2] -= curl

    radial = points.copy()
    radial[:, 1] = 0
    radial[:, 2] = np.minimum(-0.025, radial[:, 2])
    radial /= np.linalg.norm(radial, axis=1)[:, None]
    tangent = radial[:, [2, 1, 0]] * (-1, 0, 1)
    # Bound the projections independently, including the outward-only
    # response, so the interval also covers intermediate gusts and head yaw.
    sweep = 0.008
    lift = (0.31 + 0.14) * sweep
    t = np.clip(1 - (y - tip) / 0.062, 0, 1)
    bend = (free * 0.5 * t * t * (3 - t))[:, None]
    bias = bend * radial * (lift / 2)
    bias[:, 1] = free * (sweep**2 + lift**2) * (0.3 / 0.062) * t**3
    return center + bias, np.abs(bias) + bend * np.abs(tangent) * sweep


def check_fitting(data, root):
    head = Head.read(root)
    mask = np.asarray(data["points"])[np.asarray(data["indices"]).reshape(-1, 3)]
    for closure, xyz, faces in head.blinks():
        require_clear(mask, xyz[faces].astype(float), f"blink {closure}")
    check_wind(mask, head)


def check_wind(mask, head):
    for name, faces in head.locks.items():
        tips, lining = lock_layout(head.vertices, faces, name == "Loose bangs_0")
        mobile = np.isfinite(tips[faces]).all(axis=1)
        if not mobile.any():
            raise ValueError(f"No wind guides for {name}")
        ids, local = np.unique(faces[mobile], return_inverse=True)
        points = head.vertices[ids, :3].astype(float)
        fine = head.vertices[ids, 7] != 0
        centered, bounds = wind_envelope(points, tips[ids], fine)
        local = local.reshape(-1, 3)
        require_clear(mask, centered[local], name, bounds[local])
        if name == "Swept forelocks_0":
            # Also test full travel without the silver headpiece. A static
            # veil may clear the fringe in the rest pose but cut through
            # the moving side locks as the unrestrained tips swing.
            # A short return alone cannot stand in for the whole veil.
            if not lining.any() or head.vertices[faces[lining], 13].max() < 0.70 or fine.any():
                raise ValueError("Incomplete brow lining or unexpected strand geometry")
            veil = head.vertices[faces[lining], :3].astype(float)
            whole, span = wind_envelope(points, tips[ids], fine, silver=False)
            require_clear(
                veil, whole[local], name, span[local], surface="Brow fitting", obstacle="lining"
            )
