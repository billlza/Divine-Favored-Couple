"""Transfer a common shading normal across two moving skin surfaces."""

import numpy as np


def join_normals(points, normals, centre):
    """Round only the exposed carpal ring. Inputs are in local metres.

    The same radial field on either rigid bone transforms to the same
    normal in world space. Keep the underside and the fingers untouched.
    The central 4 mm band meets the wrist below the thenar pad.
    """
    if (
        points.shape != normals.shape
        or points.ndim != 2
        or points.shape[1] != 3
        or np.shape(centre) != (3,)
        or not np.isfinite(points + normals + centre).all()
    ):
        raise ValueError("Malformed carpal normal transfer")
    radial = points - centre
    radii = np.linalg.norm(radial, axis=1)
    result = normals.copy()
    use = (radii > 0.014) & (radii < 0.041)
    if not use.any():
        raise ValueError("Missing carpal surface")
    axis = radial[use] / radii[use, None]
    original = normals[use]

    def fade(t):
        u = np.clip(t, 0.0, 1.0)
        return u * u * (3.0 - 2.0 * u)

    dot = np.einsum("ij,ij->i", axis, original)
    r = radii[use]
    w = fade((r - 0.014) / 0.006) * fade((0.041 - r) / 0.012) * fade((dot - 0.23) / 0.44)
    if not np.any(w > 0.99):
        raise ValueError("Wrist normals do not face outwards")
    n = original + w[:, None] * (axis - original)
    lengths = np.linalg.norm(n, axis=1)
    if np.min(lengths) < 0.000001:
        raise ValueError("Collapsed carpal normal")
    result[use] = n / lengths[:, None]
    return result


def fit_join(mesh, centre):
    """Store the split normals in the Blender source and the static view."""
    data = mesh.data
    points = np.asarray([v.co[:] for v in data.vertices])
    indices = np.asarray([loop.vertex_index for loop in data.loops])
    normals = np.asarray([n.vector[:] for n in data.corner_normals])
    interpolated = join_normals(points[indices], normals, np.asarray(centre))
    data.normals_split_custom_set(interpolated.tolist())
    data.update()
    mesh["carpal_centre"] = tuple(centre)
