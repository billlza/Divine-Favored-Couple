"""Layout and continuity checks independent of Blender and the renderer."""

from base64 import b64decode
from hashlib import sha256
from json import loads

import numpy as np

DEPARTURE = "Crystal | departure"
ARRIVAL = "Crystal | return"
PANELS = {
    "Tailored skirt_0",
    "Tailored sheer_0",
    "Rolled edge sheer_0",
    "Tailored tails_0",
    "Pendant_0",
    "Pendant_1",
    "Pendant_Tassel silk_0",
    *(
        f"{piece} sleeve_{side}_{i}"
        for side in "LR"
        for piece, i in (("Tailored", 0), ("Tailored", 1), ("Turned seam", 0), ("Rolled edge", 0))
    ),
}


def validate_silk(directory, entry):
    package = loads((directory / "liqingran.native.json").read_bytes())
    for key, attribute in (("vertices", "vertexSHA256"), ("indices", "indexSHA256")):
        item = package[key]
        data = (directory / item["path"]).read_bytes()
        if item["sha256"] != entry[attribute] or sha256(data).hexdigest() != item["sha256"]:
            raise ValueError(f"Wrong native {key} for the seated garment")
        if key == "vertices":
            source = np.frombuffer(data, dtype="<f4").reshape(-1, 24)
        else:
            indices = np.frombuffer(data, dtype="<u4")
    raw = b64decode(entry["correctives"], validate=True)
    if (
        not raw
        or len(raw) > 40 * len(source)
        or len(raw) % 40
        or sha256(raw).hexdigest() != entry["sha256"]
        or package["vertexStride"] != 96
    ):
        raise ValueError("Corrupt seated garment data")
    rows = np.frombuffer(raw, dtype="<f4").reshape(-1, 10)
    ids = rows[:, 0].view("<u4")
    if ids[-1] >= len(source) or np.any(ids[1:] <= ids[:-1]):
        raise ValueError("Unordered or repeated garment correction")
    membership = np.zeros(len(source), dtype=bool)
    membership[ids] = True
    seen, target, start = set(), np.zeros_like(membership), 0
    for part in package["parts"]:
        label = part["id"]
        end = start + part["indexCount"]
        if part["indexStart"] != start or end <= start or end > len(indices):
            raise ValueError("Discontinuous garment topology")
        corners = indices[start:end]
        if np.any(membership[corners] != (label in PANELS)):
            raise ValueError(f"Correction leaks across {label}")
        if label in PANELS:
            if label in seen:
                raise ValueError("Ambiguous seated garment")
            target[corners] = True
            seen.add(label)
        start = end
    if seen != PANELS or start != len(indices) or not np.array_equal(target, membership):
        raise ValueError("Seated garment missing a panel")
    p, n, t = np.split(rows[:, 1:], 3, axis=1)
    if (
        not np.isfinite(rows[:, 1:]).all()
        or np.max(np.linalg.norm(p, axis=1)) >= 2
        or np.max(np.linalg.norm(p - source[ids, :3], axis=1)) >= 1
        or max(np.max(abs(np.linalg.norm(v, axis=1) - 1)) for v in (n, t)) >= 0.001
        or np.max(abs((n * t).sum(1))) >= 0.001
    ):
        raise ValueError("Invalid position, normal or tangent on seated garment")


def validate_breath(rot, offset):
    repeated = np.arange(481) % 120
    if (
        np.linalg.norm(offset[:, 0] - [0, 0.301, 0], axis=1).max() >= 0.0002
        or np.linalg.norm(offset - offset[repeated], axis=2).max() >= 0.0002
        or np.min(abs((rot * rot[repeated]).sum(2))) <= 0.999999
        or np.max(np.ptp(rot[:120], axis=0)) < 0.01
    ):
        raise ValueError("Lost seated posture, breath or loop")


def validate_size(name, clip):
    scaled = {t["name"]: t for t in clip["tracks"] if "uniformScale" in t}
    if set(scaled) != ({DEPARTURE, ARRIVAL} if name == "crystal_crossing" else set()):
        raise ValueError(f"{name}: wrong scale channels")
    for label, track in scaled.items():
        leaving = label == DEPARTURE
        window = [0, 0, 7.25, 7.375] if leaving else [9.875, 10, 20, 20]
        sizes = np.asarray(track["uniformScale"], dtype=float)
        if (
            track.get("appearance") != window
            or "hemScale" in track
            or clip["still"] != 0
            or len(track["samples"]) != 481
            or sizes.shape != (481,)
            or not np.isfinite(sizes).all()
            or sizes.min() < 0.067
            or sizes.max() > 1.00001
            or abs(np.diff(sizes)).max() > 0.08
        ):
            raise ValueError(f"{name}: misplaced or distorted {label}")
        if leaving:
            held = sizes[:157]
            small = sizes[177:]
            slopes = -np.diff(sizes)
        else:
            held = np.r_[sizes[:178], sizes[261:]]
            small = sizes[204:238]
            slopes = np.r_[-np.diff(sizes[:238]), np.diff(sizes[237:])]
        if abs(held - 1).max() > 1e-5 or abs(small - 0.071).max() > 1e-5 or slopes.min() < -1e-5:
            raise ValueError(f"{name}: mistimed transfer at {label}")


def validate_shells(name, doc, values, indices):
    """Match each drawn shell to one moving contact point. Neither a
    billboard nor an unrelated quartz item may stand in for the other."""
    seen = set()
    for part in doc["parts"]:
        material = doc["materials"][part["material"]]
        if material["journeySurface"] != "quartz":
            continue
        index = part.get("track")
        if (
            name != "crystal_crossing"
            or part.get("anchor") != "sequence"
            or index is None
            or {"texture", "surfaceMap", "cutout", "atlasTile"} & material.keys()
        ):
            raise ValueError(f"{name}: unbound quartz")
        track = doc["motion"]["tracks"][index]
        label = track["name"]
        if label not in (DEPARTURE, ARRIVAL) or label in seen or "uniformScale" not in track:
            raise ValueError("Unexpected shell on " + label)
        seen.add(label)
        start = part["firstIndex"]
        points = values[np.unique(indices[start : start + part["indexCount"]]), :3]
        # The second palm is tilted at the bind pose. Compare the two
        # pole-to-pole silhouettes in their own frames, not world Y.
        points = np.unique(points, axis=0).astype(np.float64)
        centre = points.mean(0)
        axis = centre - np.asarray(track["pivot"])
        if abs(np.linalg.norm(axis) - 0.0587) > 1e-5 or axis[1] < 0.058:
            raise ValueError("Detached crystal pole")
        axis /= np.linalg.norm(axis)
        forward = np.cross([1, 0, 0], axis)
        forward /= np.linalg.norm(forward)
        local = (points - centre) @ np.column_stack((np.cross(axis, forward), axis, forward))
        if label == DEPARTURE and abs(axis[1] - 1) > 1e-7:
            raise ValueError("Tilted screen contact")
        if (
            len(points) != 31 * 64 + 2
            or abs(np.linalg.norm(local, axis=1) - 0.0587).max() > 0.00001
            or np.ptp(local, axis=0).min() < 0.11739
        ):
            raise ValueError("Lost the crystal silhouette")
    if name == "crystal_crossing" and len(seen) != 2:
        raise ValueError("Incomplete crystal transfer")
