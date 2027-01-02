"""Recover the knuckles of the fitted travelling hand from its skin.

The relaxed bind surface no longer goes through the guide joints used
for the original locomotion. A finger that rotates needs a
joint at each actual skin fold. Preserve the skeleton shared by all
other chapters and the inverse bind used by the walking player.
"""

import json
from pathlib import Path

import numpy as np

DIGITS = ("thumb", "index", "middle", "ring", "pinky")
NAMES = tuple(f"{name}_{joint}_R" for name in DIGITS for joint in range(3))
FILE = "liqingran.grip.json"


def measure(folder, *, left=False):
    rig = json.loads((folder / "liqingran.rig.json").read_bytes())["bones"]
    doc = json.loads((folder / "liqingran.native.json").read_bytes())
    raw = (folder / doc["vertices"]["path"]).read_bytes()
    if doc["vertexStride"] != 96 or len(raw) % 96:
        raise ValueError("Unexpected native hand vertex layout")
    xyz = np.frombuffer(raw, dtype="<f").reshape(-1, 24)[:, :3]
    weights = np.frombuffer(raw, dtype="<f").reshape(-1, 24)[:, 20:24]
    indices = np.frombuffer(raw, dtype="<u4").reshape(-1, 24)[:, 16:20]
    # Sample only the anatomical mesh. Ignore UV splits at identical positions.
    (forearms,) = [p for p in doc["parts"] if p["id"] == "Forearms_0"]
    lo = forearms["indexStart"]
    faces = np.fromfile(folder / doc["indices"]["path"], dtype="<u4")
    selected = np.unique(faces[lo : lo + forearms["indexCount"]])
    _, pick = np.unique(xyz[selected], axis=0, return_index=True)
    selected = selected[pick]
    points = xyz[selected].astype(np.float64)
    joints = indices[selected]
    share = weights[selected].astype(np.float64)
    by_name = {b["name"]: i for i, b in enumerate(rig)}

    def influence(idx):
        return ((joints == idx) * share).sum(axis=1)

    measured = {}
    side = "L" if left else "R"
    names = [name[:-1] + side for name in NAMES]
    for label in names:
        i = by_name[label]
        parent = rig[i]["parent"]
        if rig[parent]["name"] != ("hand_" + side if "_0_" in label else names[names.index(label) - 1]):
            raise ValueError(f"New finger hierarchy at {label}")
        blend = influence(parent) * influence(i)
        # Emphasise the area where the two skinning weights are nearly equal.
        if np.count_nonzero(blend > 0.061) < 7:
            raise ValueError(f"No joint crease at {label}")
        v = np.average(points, axis=0, weights=blend**3)
        # The neutral hand already has a bent second joint. Put the
        # hinge a little towards the folded skin so the two sides of
        # that existing crease can meet without turning inside out.
        if not label.startswith("thumb_"):
            pad = ((-2.91, 0.31), (-5.517, 0.27), (-2.611, 0.139))[int(label.split("_")[1])]
            v[:2] += np.asarray(pad) * 0.001 * [-1 if left else 1, 1]
        measured[label] = v.round(7).tolist()
    return measured


def fitted(directory):
    expected = measure(directory / "LiQingran3D")
    table = json.loads((directory / "CangyunWalk" / FILE).read_bytes())
    if set(table) != set(NAMES) or any(
        np.shape(table[k]) != (3,) or not np.allclose(table[k], expected[k], atol=2.0e-6, rtol=0) for k in NAMES
    ):
        raise ValueError("Finger pivots do not match the shipped forearm geometry")
    return table


def rotated(q, v):
    """Apply the runtime XYZW unit quaternion directly to a bind-space arm."""
    vec = q[..., :3]
    pair = np.cross(vec, v) * 2.0
    return v + q[..., 3:4] * pair + np.cross(vec, pair)


def pivot_locations(folder, bones, rotations, *, sewing=False):
    """A local rotation may change the old guide's origin, but may not
    translate the true crease relative to its parent. Check every joint.
    """
    measured = fitted(folder)
    if sewing:
        # Validate symmetry on the native mesh first. Keep one source of
        # fitted coordinates for runtime, mirrored about the sagittal plane.
        left = measure(folder / "LiQingran3D", left=True)
        reflected = {k[:-1] + "L": [-x, y, z] for k, (x, y, z) in measured.items()}
        if any(np.linalg.norm(np.subtract(p, left[k])) > 2e-6 for k, p in reflected.items()):
            raise ValueError("Left creases no longer match the reflection of the fitted right hand")
        measured.update(reflected)
    rest = np.asarray([row["rest"]["translation"] for row in bones])
    expected = np.broadcast_to(rest, rotations.shape[:2] + (3,)).copy()
    for j, row in enumerate(bones):
        if row["name"] not in measured:
            continue
        inv = np.array(row["inverseBind"]).reshape(4, 4).T
        arm = (inv @ np.r_[measured.pop(row["name"]), 1.0])[:3]
        idle = np.array(row["rest"]["rotation"])
        q = rotations[:, j]
        expected[:, j] += rotated(idle, arm) - rotated(q, arm)
        span = abs(q @ idle)
        if sewing:
            # Needle and silk stay held. Every crease remains flexed and
            # the two wrists articulate without letting the pinch open.
            if span.max() > .99999 or span.min() < .89 or np.min(abs(q @ q[0])) < .999999:
                raise ValueError("Lost stitching pinch at " + row["name"])
        elif min(span[0], span[-1]) < 0.999999 or max(span[71:124]) > 0.991:
            raise ValueError("Incomplete grip at " + row["name"])
    if measured:
        raise ValueError("Missing grip joints in the native armature")
    return expected


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Fit hand pivots after rebinding the travelling model.")
    parser.add_argument("resources", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if args.write:
        data = measure(args.resources / "LiQingran3D")
        (args.resources / "CangyunWalk" / FILE).write_text(json.dumps(data, indent=2) + "\n")
    print(f"Verified {len(fitted(args.resources))} knuckles")
