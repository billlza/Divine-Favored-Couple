"""Canonical wrist frame, original quads and UV seams of the licensed human base."""

from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
BASE = ROOT / "LiQingran/Character3D/Authoring/Character/SourceAssets/body/data/3dobjs/base.obj"


def unit(v):
    return v / np.linalg.norm(v)


def hand_source():
    """Neutral surface for the hands modelled directly from the base mesh."""
    _, surface = indexed_hand()
    return surface


def indexed_hand(side="L"):
    """Keep body point IDs with the wrist cut so fitted MPFB hands inherit the same UV seams."""
    if side not in ("L", "R"):
        raise ValueError("Expected a hand side")
    joint = f"joint-{side.lower()}-"
    points, texcoords, faces, charts, joints = [], [], [], [], {}
    group = ""
    for line in BASE.read_text().splitlines():
        if line.startswith("v "):
            points.append(tuple(map(float, line.split()[1:4])))
        elif line.startswith("vt "):
            texcoords.append(tuple(map(float, line.split()[1:3])))
        elif line.startswith("g "):
            group = line.split()[1]
        elif line.startswith("f ") and (group == "body" or group.startswith(joint)):
            ids = [tok.split("/") for tok in line.split()[1:]]
            face = [int(i[0]) - 1 for i in ids]
            if group == "body":
                faces.append(face)
                charts.append([int(i[1]) - 1 for i in ids])
            else:
                joints.setdefault(group[len(joint):], set()).update(face)
    points = np.asarray(points) * 0.1
    # Express both hands in the same wrist frame so creases and nail
    # footprints share one definition. Retain each hand's own body IDs.
    if side == "R":
        points[:, 0] *= -1
        faces = [face[::-1] for face in faces]
        charts = [face[::-1] for face in charts]
    centers = {name: points[list(ids)].mean(0) for name, ids in joints.items()}
    wrist = centers["hand"]
    longitudinal = unit(centers["finger-3-1"] - wrist)
    across = centers["finger-5-1"] - centers["finger-2-1"]
    across = unit(across - longitudinal * np.dot(across, longitudinal))
    axes = np.stack((across, longitudinal, np.cross(across, longitudinal)))
    local = (points - wrist) @ axes.T
    keep = [i for i, f in enumerate(faces) if all(-0.064 < local[j, 1] and np.linalg.norm(local[j]) < 0.218 for j in f)]
    ids = sorted({v for i in keep for v in faces[i]})
    remap = {v: i for i, v in enumerate(ids)}
    quads = [[remap[j] for j in faces[i]] for i in keep]
    texcoords = np.asarray(texcoords)
    uv = np.asarray([texcoords[charts[i]] for i in keep])
    fingers = np.array([[(centers[f"finger-{i}-{j}"] - wrist) @ axes.T for j in range(1, 5)] for i in range(1, 6)])
    return np.asarray(ids, dtype=np.int32), (local[ids], quads, fingers, uv)


# Half-width, proximal boundary, distal boundary, lateral bias at bed and tip in the source's wrist frame (mm).
PATTERNS = (
    (4.97, -13.64, -.31, -.74, .741),
    (4.32, -12.4, -1.35, .31, -.16),
    (4.19, -13.1, -2.44, .45, .47),
    (4.02, -12.0, -.86, .39, .47),
    (3.47, -10.0, -1.04, -.13, .13),
)


def nail_axes(chain, finger):
    """Longitudinal, transverse and outward axes of the distal phalanx."""
    along = unit(chain[-1] - chain[-2])
    dorsal = np.array([-.63, 0., -.78]) if finger == 0 else np.array([0., 0., -1.])
    dorsal = unit(dorsal - np.dot(dorsal, along) * along)
    across = unit(np.cross(along, dorsal))
    return along, across, dorsal


def nail_limits(finger, u):
    """Extent of the rounded nail from the tip joint, in millimetres."""
    _, low, high, _, _ = PATTERNS[finger]
    margin = np.abs(u) ** 2.36
    return low + 2.53 * margin, high - 2.31 * margin


def nail_section(finger, t):
    """Centre and half-width along the curved nail bed, in millimetres."""
    width, _, _, offset, end = PATTERNS[finger]
    return offset * (1 - t) + end * t, width * (1 - .058 * (2 * t - 1) ** 4)


def nail_coordinates(chain, finger, points):
    """Invert the plate chart in millimetres, with the dorsal side facing up."""
    axes = np.array(nail_axes(chain, finger))
    along, across, height = ((points - chain[-1]) @ axes.T).T
    t = np.full_like(along, .5)
    # The side taper and lateral bias depend on length. The rounded ends
    # depend on width. Clamp only the parameter used to sample the outline.
    for _ in range(7):
        centre, radius = nail_section(finger, np.clip(t, 0., 1.))
        u = (across - centre) / radius
        lo, hi = nail_limits(finger, np.clip(u, -1., 1.))
        t = (along - lo) / (hi - lo)
    return u, t, height
