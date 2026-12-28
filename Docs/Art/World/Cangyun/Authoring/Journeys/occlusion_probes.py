"""Spatial reuse for multi-metre, static ambient occlusion.

Sample across a flat floor, never through the carpet on it. Distance to
the cell centre along the binned normal is translation-invariant within
a cell. It does not amplify small orientation errors on distant terrain.
"""

import numpy as np

# World-space radius of the step off the surface before tracing a ray.
RAY_OFFSET = 0.007


def cells(probes):
    if probes.ndim != 2 or probes.shape[1] != 6 or not np.isfinite(probes).all():
        raise ValueError("Expected finite xyz and normals")
    density = np.array((16, 22, 16))
    position = np.rint(probes[:, :3] * density).astype("i")
    face = np.rint(probes[:, 3:] * 3).astype("i")
    length = np.linalg.norm(face, axis=1)
    if np.any(length == 0):
        raise ValueError("Missing occlusion normal")
    offset = probes[:, :3] - position / density
    projection = np.einsum("ij,ij->i", offset, face) / length
    # At most half the ray offset can separate two parallel surfaces
    # handed the same result, even if a bevel rounds into the same bin.
    layer = np.rint(projection / (0.5 * RAY_OFFSET)).astype("i")
    return np.column_stack((position, face, layer))


def verify_rug(vertices):
    """Use the exposed area between the embroidered bands and away
    from both the seat and the tassels. Underlay samples see the back
    of the rug. The pile here has an unobstructed upper hemisphere.
    """
    x, h, y = vertices[:, :3].T
    centre = vertices[
        (x > 3.89) & (x < 6.047) & (h > 16.4729) & (h < 16.4731) & (y < -15.113) & (y > -18.57), 3
    ]
    if len(centre) < 350 or np.max(centre) > 0.35:
        raise ValueError(f"Obscured carpet on {len(centre)} vertices")
