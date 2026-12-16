"""Extract the three adults' face and wrist fittings from the project's MPFB sample.

Only the two exposed parts enter this set. The garments are made to measure in
Blender. Run with NumPy and an explicit, new destination. Building the town from
the checked-in fittings does not need an MPFB installation or a Hero build.
"""
import argparse
import hashlib
import sys
from pathlib import Path

import numpy as np

SAMPLES = {"mender": "female_asian_older", "porter": "male_asian", "dyer": "female_asian"}
WORKSHOP = Path(__file__).resolve().parents[6] / "Interface/RentalRoom/Blender"


def normal(direction):
    length = np.linalg.norm(direction)
    if not np.isfinite(length) or length < 1e-7:
        raise ValueError("Invalid hand frame")
    return direction / length


def section(coordinates, quads, within):
    selected = quads[within[quads].all(axis=1)]
    if len(selected) < 1000:
        raise ValueError("Truncated MPFB fitting")
    ids, indices = np.unique(selected, return_inverse=True)
    return ids, coordinates[ids].astype("<f4"), indices.reshape(-1, 4).astype("<u2")


def nail_mask(topology, ids, hand, ends):
    """Paint the MPFB base.obj nail beds in rest space, before the fingers bend.

    Zero-based quads in the source mesh. Each nail has a 16-quad plate. The
    longer fingers have two additional four-quad strips along the bed and tip.
    Check both the cut topology and the correspondence to the distal joint.
    """
    pigment = np.zeros((len(hand), 2), dtype=np.float32)
    for digit, start in enumerate((9024, 8350, 8536, 8722, 8908)):
        faces = list(range(start, start + 16))
        if digit:
            for first in (9082, 9234):
                strip = first + (digit - 1) * 38
                faces.extend(range(strip, strip + 4))
        vertices, count = np.unique(topology[faces], return_counts=True)
        local = np.searchsorted(ids, vertices)
        if (len(vertices) != (32 if digit else 22) or np.any(local >= len(ids)) or not np.array_equal(ids[local], vertices)
                or np.any(pigment[local, 0]) or count.min() != 2 or count.max() != 4):
            raise ValueError(f"Incompatible nail topology on digit {digit}")
        distance = np.linalg.norm(hand[local] - ends[digit], axis=1)
        if distance.max() > .019 or np.ptp(distance) < .005:
            raise ValueError(f"Unexpected fingertip on digit {digit}")
        pigment[local, 0] = count / 4
        pigment[local, 1] = (distance.max() - distance) / np.ptp(distance)
    return pigment


def extract(source):
    from hand_surface import layout
    from hand_topology import indexed_hand

    hand_ids, (_, quads, _, uv) = indexed_hand()
    chart = layout(uv).astype("<f4")
    with np.load(source, allow_pickle=False) as data:
        body = data["group_body"]
        if not np.array_equal(body, np.arange(13380)) or not np.all(np.diff(data["poly_starts"]) == 4):
            raise ValueError("The MPFB sample has different topology")
        topology = data["poly_verts"].reshape(-1, 4)
        faces = topology[(topology < len(body)).all(axis=1)]
        # The arm cut is made once on the neutral hand. A size-dependent cut
        # changes the UV seams and can drop a row of the porter's wrist.
        selected = topology[np.isin(topology, hand_ids).all(axis=1)]
        if not np.array_equal(selected, hand_ids[quads]):
            raise ValueError("The fitted hand does not use the UV template topology")
        parts = {"palm_uv": chart, "palm_quads": np.asarray(quads, dtype="<u2")}
        for role, model in SAMPLES.items():
            points = data["points_" + model].astype(np.float64)

            def joint(name, points=points):
                return points[data["group_joint-" + name]].mean(axis=0)

            eyes = np.array([joint(side + "-eye") for side in ("l", "r")])
            mid = eyes.mean(axis=0)
            local = points[body] - mid
            keep = (points[body, 2] > joint("neck")[2] - .027) & (np.abs(local[:, 0]) < .10)
            ids, head, polygons = section(local, faces, keep)
            parts[role + "_head"] = head
            parts[role + "_quads"] = polygons
            parts[role + "_lips"] = np.isin(ids, data["group_lips"])
            parts[role + "_eyes"] = eyes - mid
            parts[role + "_ears"] = np.isin(ids, data["group_ears"])

            # +X towards the thumb, +Y into the palm, +Z down the fingers.
            wrist = joint("l-hand")
            along = normal(joint("l-finger-3-1") - wrist)
            span = joint("l-finger-2-1") - joint("l-finger-5-1")
            across = normal(span - (span @ along) * along)
            inside = np.cross(along, across)
            if (joint("l-finger-1-1") - wrist) @ inside < 0:
                inside = -inside
            axes = np.stack((across, inside, along), axis=1)
            local = (points[body] - wrist) @ axes
            if np.linalg.det(axes) <= 0:
                raise ValueError("Unexpected handedness of MPFB fitting")
            hand = local[hand_ids].astype("<f4")
            parts[role + "_hand"] = hand
            joints = np.array([[(joint(f"l-finger-{digit}-{link}") - wrist) @ axes
                                for link in range(1, 5)] for digit in range(1, 6)])
            parts[role + "_knuckles"] = joints
            parts[role + "_nails"] = nail_mask(topology, hand_ids, hand, joints[:, -1])
        return parts


if __name__ == "__main__":
    sys.path.insert(0, str(WORKSHOP))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sample", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    tables = extract(args.sample)
    with args.output.open("xb") as file:
        np.savez_compressed(file, **tables)
    print(f"Input sample SHA-256 {hashlib.sha256(args.sample.read_bytes()).hexdigest()}")
