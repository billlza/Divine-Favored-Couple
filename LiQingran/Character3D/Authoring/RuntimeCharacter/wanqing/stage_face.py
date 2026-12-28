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


def swing_between(before, after):
    """Shortest rotation of the whole tangent frame, in radians."""
    axis = np.cross(before, after)
    sine = np.linalg.norm(axis, axis=1, keepdims=True)
    cosine = (before * after).sum(axis=1, keepdims=True)
    if not np.isfinite(sine + cosine).all() or cosine.min() <= -0.99999:
        raise ValueError("Unsupported facial rotation")
    return axis * (np.arctan2(sine, cosine) / np.maximum(sine, 1.0e-14))


def local_shadow(base, opened, moved):
    """Modulate only light accessible to the fold. Preserve distant hair shade.

    Treat the short-range obstruction as a fraction of the sky still
    visible under the hair. Where the long and short bakes disagree,
    constrain that fraction by both the light and the shade available.
    """
    values = np.stack((base, opened, moved)).astype(np.float64)
    if not np.isfinite(values).all() or values.min() < 0 or values.max() > 1:
        raise ValueError("Invalid eyelid occlusion")
    base, opened, moved = values
    sky = (1 - base) / np.maximum(1 - opened, 1.0e-9)
    shade = base / np.maximum(opened, 1.0e-9)
    visible = np.minimum(np.where(opened == 1, 1, sky), np.where(opened == 0, 1, shade))
    return (moved - opened) * visible


def lid_frames(meshes, mesh, neutral, triangles):
    """Sample the lid before any UV splits. Both globes block the short rays."""
    from blender_occlusion import occlusion
    from mathutils.bvhtree import BVHTree

    from .occlusion import ATTRIBUTE

    keys = mesh.shape_keys.key_blocks
    travel = coordinates(keys["Blink"].data) - neutral
    lift = coordinates(keys["LidArc"].data) - neutral
    # Ignore submicron capture drift in the jaw and neck. Select the
    # moving orbital patch in Y-up game metres, including the lower shelf.
    use = np.linalg.norm(travel, axis=1) > .00004
    use &= (abs(neutral[:, 1] - 1.558) < .027) & (neutral[:, 2] < -.07)
    if np.count_nonzero(use) < 300:
        raise ValueError("Missing closed-lid geometry")
    coverage = np.empty(len(neutral), dtype=np.float32)
    mesh.attributes[ATTRIBUTE].data.foreach_get("value", coverage)
    points, facets = [], [triangles]
    first = len(neutral)
    for side in "LR":
        (eye,) = [obj.data for obj in meshes if obj.name == "Living Eye_" + side]
        eye.calc_loop_triangles()
        points.append(coordinates(eye.vertices))
        faces = np.empty((len(eye.loop_triangles), 3), dtype=np.int32)
        eye.loop_triangles.foreach_get("vertices", faces.ravel())
        facets.append(faces + first)
        first += len(eye.vertices)
    faces = np.concatenate(facets)

    def shade(p, normals):
        surface = BVHTree.FromPolygons(np.concatenate([p, *points]), faces, all_triangles=True)
        return occlusion(surface, p[use], normals[use], radius=.014, offset=.00025, count=128)

    base = field(neutral, triangles)
    open_light = shade(neutral, base)
    frames = np.zeros((len(neutral), 2, 4), dtype="<i2")
    for i, phase in enumerate((.5, 1.)):
        position = neutral + phase * travel + 4 * phase * (1 - phase) * lift
        normals = field(position, triangles)
        delta = local_shadow(coverage[use], open_light, shade(position, normals))
        swing = swing_between(base[use], normals[use])
        frames[use, i, :3] = np.rint(swing * 1.e4).astype("<i2")
        frames[use, i, 3] = np.rint(delta * 1.e4).astype("<i2")
    return frames


def packet(samples):
    data = samples.tobytes()
    return {"sha256": hashlib.sha256(data).hexdigest(), "data": base64.b64encode(data).decode("ascii")}


def encode(before, after, triangles):
    u, v = field(before, triangles), field(after, triangles)
    swing = swing_between(u, v)
    values = np.zeros((len(u), 2, 4))
    values[:, 0, :3] = (after - before) * 1.0e6
    values[:, 1, :3] = swing * 1.0e4
    if not np.isfinite(values).all() or np.max(abs(values)) >= 32767:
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
        lids = lid_frames(meshes, mesh, neutral, triangles) if name == FACE else None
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
            section = {
                "id": part["id"],
                "firstVertex": int(domain[0]),
                "vertexCount": len(domain),
                **packet(samples[source[first]]),
            }
            if lids is not None and slot in (0, 1):
                section["closure"] = packet(lids[source[first]])
            result.append(section)
    return {"vertexSHA256": manifest["vertices"]["sha256"], "sections": result}


def verify_closure(section, count):
    name = section["id"]
    if name not in {FACE + "_0", FACE + "_1"}:
        if "closure" in section:
            raise ValueError(f"Stray eyelid frames on {name}")
        return
    block = section.get("closure")
    if not isinstance(block, dict) or set(block) != {"sha256", "data"}:
        raise ValueError(f"Missing eyelid frames on {name}")
    data = base64.b64decode(block["data"], validate=True)
    if len(data) != count * 16 or hashlib.sha256(data).hexdigest() != block["sha256"]:
        raise ValueError(f"Damaged eyelid frames on {name}")
    frames = np.frombuffer(data, dtype="<i2").reshape(count, 2, 4).astype(np.float64)
    turn = np.linalg.norm(frames[:, :, :3], axis=2)
    shade = abs(frames[:, :, 3])
    if (turn.max() > 31_417 or shade.max() > 10_000
            or np.min((turn > 100).sum(axis=0)) < 50 or np.min(shade.max(axis=0)) < 100):
        raise ValueError(f"Invalid eyelid response on {name}")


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
        verify_closure(section, len(used))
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
