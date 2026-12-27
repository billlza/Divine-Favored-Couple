"""Validation shared by the asset checker and the half-frame corridor sweep."""

from base64 import b64decode
from dataclasses import dataclass

import numpy as np

# One dense pair per scene. Validate the intended actor as well as
# the displacement limits. Names remain stable across the different visits.
SPEAKERS = {
    "blood_kiln": ("Broadcast | expression", "Smile"),
    "sect_sendoff": ("Su | expression", "Resolve"),
    "sect_standoff": ("Su | expression", "Resolve"),
    "rosy_cliff": ("Su | expression", "Resolve"),
    "sword_tomb": ("Su | expression", "Resolve"),
    "yaochi_cell": ("Danyun | expression", "Resolve"),
}


@dataclass
class ShapePair:
    track: int
    weights: np.ndarray
    gather: np.ndarray
    settle: np.ndarray

    def apply(self, mesh, tick):
        g, s = self.weights[tick]
        return mesh + g * self.gather + s * self.settle


def read_pair(doc, indices):
    """All vertices on the dedicated track, and only those vertices, must
    access this dense table. Validate before the walk can be sampled."""
    expression = "expression" in doc
    if expression == ("cloth" in doc):
        raise ValueError("Expected exactly one pair of shape keys")
    value = doc["expression" if expression else "cloth"]
    motion = doc["motion"]
    track, first, count = (value[k] for k in ("track", "firstVertex", "vertexCount"))
    if not (
        all(type(i) is int for i in (track, first, count))
        and 0 <= track < len(motion["tracks"])
        and 3 <= count <= 32768
        and 0 <= first <= doc["vertexCount"] - count
    ):
        raise ValueError("Morph range is out of bounds")
    bone = motion["tracks"][track]
    if expression and doc.get("route") not in SPEAKERS:
        raise ValueError("Unexpected speaker in this chapter")
    joint = SPEAKERS[doc["route"]][0] if expression else "Tang | stride"
    if bone["name"] != joint or {"hemScale", "appearance"} & bone.keys():
        raise ValueError("Incompatible morph bone")
    seen = np.zeros(count, dtype=bool)
    for part in doc["parts"]:
        a = part["firstIndex"]
        vi = indices[a : a + part["indexCount"]]
        in_span = (vi >= first) & (vi < first + count)
        if part.get("track") == track:
            if not in_span.all():
                raise ValueError("Morph misses part of its rig")
            seen[vi - first] = True
        elif in_span.any():
            raise ValueError("Morph shares vertices with another rig")
    if not seen.all():
        raise ValueError("Unreferenced morph vertex")
    w = np.asarray(value["weights"], dtype=float)
    if not (
        w.shape == (len(bone["samples"]), 2)
        and np.isfinite(w).all()
        and w.min() >= 0
        and w.max() <= 1
        and w.sum(axis=1).max() <= 1.000001
        and np.all(w[motion["still"]] == 0)
        and np.all(w.max(0) > 0.97)
    ):
        raise ValueError("Invalid morph curve")
    raw = b64decode(value["targets"], validate=True)
    if len(raw) != 64 * count:
        raise ValueError("Invalid morph target size")
    targets = np.frombuffer(raw, dtype="<f4").reshape(count, 4, 4)
    deltas = targets[:, ::2, :3]
    normals = targets[:, 1::2, :3]
    distance = np.linalg.norm(deltas, axis=2)
    if not (
        np.isfinite(targets).all()
        and (targets[:, :, 3] == 0).all()
        and distance.max() <= (0.021 if expression else 0.5)
        and np.all(distance.max(axis=0) > (0.003 if expression else 0.01))
        and np.allclose(np.linalg.norm(normals, axis=2), 1, rtol=0, atol=0.001)
    ):
        raise ValueError("Invalid morph target vectors")
    interp = np.empty((2 * len(w) - 1, 2))
    interp[::2] = w
    interp[1::2] = (w[:-1] + w[1:]) * 0.5
    return ShapePair(track, interp, deltas[:, 0].astype(float), deltas[:, 1].astype(float))


def check_poses(doc, indices, vertices):
    """Read back the actual octahedral rest normals. The shape deltas must
    preserve real triangles and the normals must stay in the same hemisphere."""
    pair = read_pair(doc, indices)
    v = doc["expression" if "expression" in doc else "cloth"]
    first = v["firstVertex"]
    rows = vertices[first : first + v["vertexCount"]]
    uv = rows[:, 6:8]
    normals = np.column_stack((uv, 1 - np.abs(uv).sum(axis=1)))
    normals[:, :2] -= np.copysign(1, uv) * np.maximum(0, -normals[:, 2:])
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    targets = np.frombuffer(b64decode(v["targets"], validate=True), dtype="<f4").reshape(-1, 4, 4)
    if np.min(np.einsum("nic,nc->ni", targets[:, 1::2, :3], normals)) <= 0:
        raise ValueError("Morph normal reverses during interpolation")
    faces = indices.reshape(-1, 3)
    faces = faces[(faces[:, 0] >= first) & (faces[:, 0] < first + len(rows))] - first
    for tick in np.unique(pair.weights, axis=0, return_index=True)[1]:
        pts = pair.apply(rows[:, :3], tick)
        a, b, c = (pts[vi] for vi in faces.T)
        if (np.linalg.norm(np.cross(b - a, c - a), axis=1) <= 1e-11).any():
            raise ValueError(f"Collapsed morph at {tick / 48:.4f}s")
    return pair
