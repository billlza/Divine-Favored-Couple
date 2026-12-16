"""Project rest-pose samples onto the actual UV islands, with the first row at v=0."""

import numpy as np


def _edge(a, b, x, y):
    """Signed double area. Reversing a shared edge negates every coefficient."""
    constant = a[0] * b[1] - b[0] * a[1]
    return (a[1] - b[1]) * x + (b[0] - a[0]) * y + constant


def raster(values, faces, uv, size):
    """Interpolate per-vertex data over triangle or quad charts, keeping uncovered texels marked."""
    domain = np.asarray(faces)
    if (values.ndim != 2 or not np.isfinite(values).all() or domain.ndim != 2 or not len(domain)
            or domain.shape[1] not in (3, 4) or domain.dtype.kind not in "ui"
            or domain.min() < 0 or domain.max() >= len(values)):
        raise ValueError("Invalid mesh or vertex field")
    if uv.shape != (*domain.shape, 2) or not np.isfinite(uv).all() or uv.min() < 0 or uv.max() > 1 or size <= 0:
        raise ValueError("Invalid chart coordinates")
    samples = values[domain]
    result = np.full((size, size, values.shape[1]), np.nan, dtype=np.float32)
    for index in range(2, domain.shape[1]):
        tri = [0, index - 1, index]
        pixel = uv[:, tri].astype(np.float64) * size - .5
        for corners, points in zip(pixel, samples[:, tri], strict=True):
            a, b, c = corners
            area = _edge(a, b, c[0], c[1])
            if abs(area) < 1.e-7:
                raise ValueError("Collapsed UV triangle")
            x0, y0 = np.ceil(corners.min(axis=0)).astype(int)
            x1, y1 = np.floor(corners.max(axis=0)).astype(int)
            y, x = np.mgrid[y0:y1 + 1, x0:x1 + 1]
            # Evaluate each edge directly. Solving two independent matrix
            # inverses can put a sample outside both adjacent triangles.
            x, y = x.ravel(), y.ravel()
            w = _edge(b, c, x, y) / area
            u = _edge(c, a, x, y) / area
            v = _edge(a, b, x, y) / area
            use = (w >= 0) & (u >= 0) & (v >= 0)
            start, left, right = points
            result[y[use], x[use]] = start + u[use, None] * (left - start) + v[use, None] * (right - start)
    return result


def bleed(field, covered, margin):
    """Grow into the chart gutter one pixel at a time. Never wrap to the opposite side of the atlas."""
    if covered.dtype != np.bool_ or covered.ndim != 2 or covered.shape != field.shape[:2] or margin < 0:
        raise ValueError("Invalid atlas margin or coverage")
    for _ in range(margin):
        grown = covered.copy()
        for axis in (0, 1):
            for step in (1, -1):
                border = np.roll(covered, step, axis=axis) & ~grown
                border.swapaxes(0, axis)[0 if step > 0 else -1] = False
                row, col = np.nonzero(border)
                field[row, col] = field[row - (axis == 0) * step, col - (axis == 1) * step]
                grown[border] = True
        covered = grown
