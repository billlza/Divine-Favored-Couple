"""Fit metre-scale warp and weft to the pattern before the cloth is put on."""

import numpy as np
from pingxi_materials import SURFACE_UV


def settle(points, chart):
    """Ease local strain against measured edges and both bias directions of every quad."""
    flat = chart.reshape(-1, 2).copy()
    grid = np.arange(len(flat)).reshape(points.shape[:2])
    links = [(grid[:, :-1], grid[:, 1:]), (grid[:-1], grid[1:]),
             (grid[:-1, :-1], grid[1:, 1:]), (grid[:-1, 1:], grid[1:, :-1])]
    i, j = [np.concatenate([edge.ravel() for edge in column]) for column in zip(*links, strict=True)]
    xyz = points.reshape(-1, 3)
    length = np.linalg.norm(xyz[i] - xyz[j], axis=1)
    if length.min() < 1e-7:
        raise ValueError("Collapsed edge in a coat pattern")
    # Short edges on the inside of an elbow should influence the fit as much as
    # the long outside edges. Bound their leverage at 15% of the median.
    weights = np.maximum(.15 * np.median(length), length) ** -1.65

    def scatter(ids, values):
        return np.bincount(ids, values, minlength=len(flat))

    total = scatter(i, weights) + scatter(j, weights)
    momentum = np.zeros_like(flat)
    for _ in range(96):
        previous = flat.copy()
        flat += .83 * momentum
        diff = flat[j] - flat[i]
        span = np.linalg.norm(diff, axis=1)
        if span.min() <= 1e-8:
            raise ValueError("Collapsed thread while easing a garment")
        strain = 1 - length / span
        for d, error in enumerate((diff * (strain * weights)[:, None]).T):
            flat[:, d] += .78 * (scatter(i, error) - scatter(j, error)) / total
        momentum = flat - previous
    return flat.reshape(chart.shape)


def flat_pattern(points):
    """Measure each course on the cloth. Keep the warp straight through short gathers."""
    steps = np.linalg.norm(np.diff(points, axis=1), axis=2)
    width = np.pad(steps.cumsum(axis=1), ((0, 0), (1, 0)))
    width -= .5 * width[:, -1:]
    # Let the long taper affect the cut. Keep fine crumples from making the thread
    # meander sideways across the sleeve at each bend of the elbow.
    for _ in range(5):
        padded = np.pad(width, ((1, 1), (0, 0)), mode="edge")
        width = .25 * (padded[:-2] + 2 * width + padded[2:])
    lengths = np.linalg.norm(np.diff(points, axis=0), axis=2)
    warp = np.r_[0., np.median(lengths, axis=1).cumsum()]
    return np.stack(np.broadcast_arrays(width, warp[:, None]), axis=2)


def lay_out(obj, points, seams=0, *, ease=False):
    """Cut open a tube opposite the front, or at both side seams for a robe."""
    rows, columns = points.shape[:2]
    if seams not in (0, 1, 2) or (seams and columns % (2 * seams)):
        raise ValueError(f"Unexpected seam arrangement on {obj.name}")
    span = columns // seams if seams else columns - 1
    result = np.empty((rows - 1, columns if seams else columns - 1, 4, 2), np.float32)
    for i in range(max(1, seams)):
        start = span // 2 + i * span if seams else 0
        cut = (start + np.arange(span + 1)) % columns
        chart = flat_pattern(points[:, cut])
        # Ease the main pieces over bent joints and pleats. Narrow bindings
        # and bias-cut strips keep straight courses through their return folds.
        if ease:
            chart = settle(points[:, cut], chart)
        chart[:, :, 0] += .167 * i
        result[:, cut[:-1]] = np.stack((chart[:-1, :-1], chart[:-1, 1:], chart[1:, 1:], chart[1:, :-1]), axis=2)
    if result.size != len(obj.data.loops) * 2 or not np.isfinite(result).all():
        raise ValueError(f"Invalid pattern on {obj.name}")
    layer = obj.data.uv_layers.new(name=SURFACE_UV)
    layer.uv.foreach_set("vector", result.ravel())
    obj["pattern_seams"] = seams
