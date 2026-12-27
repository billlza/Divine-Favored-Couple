"""Share an identical swatch across articulated meshes without merging any poses."""

import json

import numpy as np

SLOTS = 256
PLACEMENTS = 12000


DRIFTING = frozenset(("sparks", "flakes", "petals"))


def verify_fitted_cloth(name, finish):
    """Curtain UVs encode wind attachment. Garment UVs repeat across
    fabric seams and must never be interpreted as displacement weights."""
    if finish in {"silk", "flags"}:
        raise ValueError(f"{name}: ambient wind on a fitted costume")


def verify_drift(name, uv):
    """JourneyLighting moves each weather triangle by a speed and a phase.
    Projected surface coordinates would tear it apart across the frame.
    """
    if uv.ndim != 3 or uv.shape[1:] != (3, 2) or not len(uv):
        raise ValueError(f"{name}: expected weather triangles with two coordinates")
    if not (np.isfinite(uv).all() and uv.min() >= 0 and uv.max() <= 1):
        raise ValueError(f"{name}: weather seeds must lie in [0,1]")
    broken = np.flatnonzero(np.any(uv[:, 1:] != uv[:, :1], axis=(1, 2)))
    if broken.size:
        raise ValueError(f"{name}: different drift on the corners of weather triangle {broken[0]}")


def signature(swatch):
    # Include every sampling parameter, texture, shader, emissive colour
    # and pigment coefficient. A name alone is not material identity.
    return json.dumps(swatch, sort_keys=True, allow_nan=False, separators=(",", ":"))


def palette(materials):
    table = []
    lookup = {}
    slots = []
    for swatch in materials:
        token = signature(swatch)
        if token not in lookup:
            if len(table) == SLOTS:
                raise ValueError("Too many distinct materials")
            lookup[token] = len(table)
            table.append(swatch)
        slots.append(lookup[token])
    if not slots or len(slots) > PLACEMENTS:
        raise ValueError("Invalid number of material assignments")
    return table, slots


def draw_ranges(sections, slots, buffers):
    """Batch fixed surfaces shared by the atlas and the near landscape.

    Only rearrange slices of the index stream. Shape keys and joint-local
    normals continue to address the original contiguous vertex ranges.
    Preserve first use of each swatch and the order of its triangles.
    """
    groups = {}
    for section, slot, indices in zip(sections, slots, buffers, strict=True):
        if indices.ndim != 1 or not indices.size or indices.size % 3:
            raise ValueError("Expected complete indexed triangles")
        key = section.anchor, section.track, slot
        if key in groups and (section.anchor is not None or section.track is not None):
            raise ValueError(f"Duplicate actor draw {key}")
        groups.setdefault(key, []).append(indices)

    parts, ordered = [], []
    first = 0
    for (anchor, track, slot), slices in groups.items():
        count = sum(map(len, slices))
        part = {"firstIndex": first, "indexCount": count, "material": slot}
        if anchor is not None:
            part["anchor"] = anchor
        if track is not None:
            part["track"] = track
        parts.append(part)
        ordered.extend(slices)
        first += count
    return parts, ordered
