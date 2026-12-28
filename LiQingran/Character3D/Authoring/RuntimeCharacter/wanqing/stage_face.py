"""Three fitted facial keys for the walking character, on the final UV splits.

Positions are signed micrometres. Area-weighted normals define a change
of frame, stored as an axis-angle vector in ten-thousandths of a radian.
Rotate the authored normal and its tangent together, preserving pore and
lip detail at seams. The same geometry can still take the eyelid arc.
"""

import base64
import hashlib

import numpy as np

from .expression import BROWS, FACE

SHAPES = ("Pain", "Speak", "Composed")
STRIDE = 2 * len(SHAPES)
COORDINATES = np.array(((-1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 1.0, 0.0)))
PARTS = (FACE, *BROWS, "Teeth", "GumsTongue")


def field(xyz, triangles):
    a, b, c = xyz[triangles].transpose(1, 0, 2)
    normal = np.cross(b - a, c - a)
    total = np.zeros_like(xyz)
    for k in range(3):
        np.add.at(total, triangles[:, k], normal)
    lengths = np.linalg.norm(total, axis=1)
    if not np.isfinite(lengths).all() or np.min(lengths) <= 1.0e-16:
        raise ValueError("Degenerate facial normal")
    return total / lengths[:, None]


def encode(before, after, triangles):
    u, v = field(before, triangles), field(after, triangles)
    axis = np.cross(u, v)
    sine = np.linalg.norm(axis, axis=1, keepdims=True)
    cosine = (u * v).sum(axis=1, keepdims=True)
    swing = axis * (np.arctan2(sine, cosine) / np.maximum(sine, 1.0e-14))
    values = np.zeros((len(u), 2, 4))
    values[:, 0, :3] = (after - before) * 1.0e6
    values[:, 1, :3] = swing * 1.0e4
    if not np.isfinite(values).all() or np.max(abs(values)) >= 32767 or cosine.min() <= -0.99999:
        raise ValueError("Unsupported facial shape range")
    return np.rint(values).astype("<i2")


def coordinates(domain):
    data = np.empty((len(domain), 3), dtype=np.float32)
    domain.foreach_get("co", data.ravel())
    return data @ COORDINATES.T


def pack(meshes, folder, manifest):
    """Match evaluated triangle corners to the packed, contiguous draws.
    This can run during export or independently on a reopened source.
    """
    raw = folder / manifest["vertices"]["path"]
    points = np.fromfile(raw, dtype="<f4").reshape(-1, 24)[:, :3]
    indices = np.fromfile(folder / manifest["indices"]["path"], dtype="<u4")
    result = []
    for name in PARTS:
        (obj,) = [obj for obj in meshes if obj.name == name]
        mesh = obj.data
        mesh.calc_loop_triangles()
        triangles = np.empty((len(mesh.loop_triangles), 3), dtype=np.int32)
        slots = np.empty(len(triangles), dtype=np.int32)
        mesh.loop_triangles.foreach_get("vertices", triangles.ravel())
        mesh.loop_triangles.foreach_get("material_index", slots)
        keys = mesh.shape_keys.key_blocks
        neutral = coordinates(mesh.vertices)
        samples = np.zeros((len(neutral), STRIDE, 4), dtype="<i2")
        for i, key in enumerate(SHAPES):
            if name == FACE or key == ("Pain" if name in BROWS else "Speak"):
                moved = coordinates(keys[key].data)
                samples[:, 2 * i : 2 * i + 2] = encode(neutral, moved, triangles)
        for slot in np.unique(slots):
            (part,) = [p for p in manifest["parts"] if p["id"] == f"{name}_{slot}"]
            lo = part["indexStart"]
            game = indices[lo : lo + part["indexCount"]]
            source = triangles[slots == slot].ravel()
            domain, first, lookup = np.unique(game, return_index=True, return_inverse=True)
            if (
                len(game) != len(source)
                or not np.all(np.diff(domain) == 1)
                or not np.array_equal(source[first][lookup.ravel()], source)
                or np.max(abs(points[game] - neutral[source])) > 0.000001
            ):
                raise ValueError(f"Expression lost the vertex layout for {part['id']}")
            payload = samples[source[first]].tobytes()
            result.append(
                {
                    "id": part["id"],
                    "firstVertex": int(domain[0]),
                    "vertexCount": len(domain),
                    "sha256": hashlib.sha256(payload).hexdigest(),
                    "data": base64.b64encode(payload).decode("ascii"),
                }
            )
    return {"vertexSHA256": manifest["vertices"]["sha256"], "sections": result}


def verify(manifest, indices):
    acting = manifest["stageFace"]
    sections = acting["sections"]
    required = {name + "_0" for name in PARTS} | {FACE + "_1", FACE + "_2"}
    if (
        acting["vertexSHA256"] != manifest["vertices"]["sha256"]
        or len(sections) != len(required)
        or {item["id"] for item in sections} != required
    ):
        raise ValueError("Mismatched stage face")
    for section in sections:
        name = section["id"]
        (part,) = [p for p in manifest["parts"] if p["id"] == name]
        start = part["indexStart"]
        used = np.unique(indices[start : start + part["indexCount"]])
        data = base64.b64decode(section["data"], validate=True)
        if (
            len(used) != section["vertexCount"]
            or len(data) != len(used) * STRIDE * 8
            or not np.all(np.diff(used) == 1)
            or used[0] != section["firstVertex"]
            or hashlib.sha256(data).hexdigest() != section["sha256"]
        ):
            raise ValueError(f"Wrong acting range for {name}")
        shape = np.frombuffer(data, dtype="<i2").reshape(-1, STRIDE, 4)
        extent = np.max(np.linalg.norm(shape, axis=2), axis=0)
        if (
            shape[:, :, 3].any()
            or (extent > [6100, 3200, 17_000, 15_000, 5000, 8300]).any()
            or not np.array_equal(
                extent[[0, 2, 4]] > 0,
                [
                    name.startswith(BROWS) or name in {FACE + "_0", FACE + "_1"},
                    not name.startswith(BROWS),
                    name.startswith(FACE),
                ],
            )
        ):
            raise ValueError(f"Unexpected expression for {name}")
        if name == FACE + "_0" and (extent[0] < 2600 or extent[2] < 8100 or extent[4] < 3900):
            raise ValueError("Empty or incomplete facial keys")
