"""Filtering for the H skin bake, in linear space. Image rows run from the top down."""

import numpy as np


def _repeat_axis(values, resolution, repeats, phase):
    """Integrate the source texels covered by each destination sample across tile boundaries."""
    n = len(values)
    width = n * repeats / resolution
    left = (np.arange(resolution) + phase) * width
    first = np.floor(left).astype(np.int64)
    output = np.zeros((resolution, *values.shape[1:]), dtype=np.float32)
    for tap in range(int(np.ceil(width)) + 1):
        i = first + tap
        area = np.maximum(0., np.minimum(i + 1, left + width) - np.maximum(i, left))
        output += values[i % n] * (area / width).astype(np.float32)[:, None, None]
    return output


def pore_normals(base, micro, repeats):
    """Whiteout blend in tangent space after footprint filtering the much denser pores."""
    if (base.ndim != 3 or micro.ndim != 3 or base.shape[2] != 3 or micro.shape[2] != 3
            or not np.isfinite(repeats) or not 0 < repeats <= 128):
        raise ValueError("Bad dimensions or pitch for the skin tile")
    height, width = base.shape[:2]
    # The fractional repeat is anchored at UV (0, 0), the lower left.
    detail = _repeat_axis(micro * 2 - 1, height, repeats, -height)
    detail = _repeat_axis(detail.transpose(1, 0, 2), width, repeats, 0).transpose(1, 0, 2)
    result = 2 * base - 1
    result[:, :, :2] += detail[:, :, :2]
    result[:, :, 2] *= detail[:, :, 2]
    norm = np.linalg.norm(result, axis=2, keepdims=True)
    if not np.isfinite(norm).all() or norm.min() < 1.e-6:
        raise ValueError("Degenerate skin normal")
    return result / norm


def half_resolution_mask(mask, first, stop):
    """Sample a half-size mask at the pixel centres of a full-resolution colour strip."""
    height, width = mask.shape
    if not 0 <= first < stop <= 2 * height:
        raise ValueError("Colour strip is outside the skin mask")

    def pair(index, extent):
        uv = (index.astype(np.float32) - .5) * .5
        low = np.floor(uv).astype(np.int32)
        fraction = (uv - low).astype(np.float32)
        return low.clip(0, extent - 1), (low + 1).clip(0, extent - 1), fraction

    a, b, v = pair(np.arange(first, stop), height)
    c, d, u = pair(np.arange(2 * width), width)
    rows = mask[a] + (mask[b] - mask[a]) * v[:, None]
    return rows[:, c] + (rows[:, d] - rows[:, c]) * u
