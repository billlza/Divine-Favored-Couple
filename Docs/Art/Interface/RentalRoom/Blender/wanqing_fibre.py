"""Texture a longitudinal reed, tie or lath, keeping the grain aligned over a curved path."""

import math
from itertools import pairwise

import numpy as np

GRAIN_METRES = .226


def strand(root, name, axis, widths, material, phase, *, count=8, guide=(0, 0, 1), split=False, flatten=1.):
    """Sweep a fibre with one grain seam and an optional pale broken tip."""
    from workshop import GRAIN_UV, MAT, mesh, tube_geometry

    verts, faces = tube_geometry(axis, widths.tolist(), count, guide=guide)
    theta = np.arange(count) * math.tau / count
    if flatten != 1.:
        # The broad side follows the first direction of the tube's orthogonal frame.
        tangent = np.gradient(axis, axis=0)
        lateral = np.cross(tangent, guide)
        lateral /= np.linalg.norm(lateral, axis=1, keepdims=True)
        spread = (flatten - 1.) * widths[:, None] * np.cos(theta)
        verts = list(np.asarray(verts) + (spread[:, :, None] * lateral[:, None]).reshape(-1, 3))
    if split:
        forward = axis[-1] - axis[-2]
        tip = .006 * np.sin(3 * theta + phase) + .0032 * np.cos(5 * theta)
        verts[-count:] = np.asarray(verts[-count:]) + tip[:, None] * (forward / np.linalg.norm(forward))
    # The same winding as the cylindrical wall, with a fan over the irregular cut.
    arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(axis, axis=0), axis=1))] / GRAIN_METRES + phase
    uv = []
    for a, b in pairwise(arc):
        for i in range(count):
            v, w = i / count, (i + 1) / count
            uv.extend(((a, v), (a, w), (b, w), (b, v)))
    last = faces.pop()
    uv.extend((.5 + .33 * math.cos(theta[i]), .5 + .33 * math.sin(theta[i])) for i in faces[-1])
    centre = len(verts)
    verts.append(axis[-1])
    for i in range(count):
        j = (i + 1) % count
        faces.append((last[i], last[j], centre))
        uv.extend((.5 + .35 * math.cos(theta[k]), .5 + .35 * math.sin(theta[k])) for k in (i, j))
        uv.append((.5, .5))
    obj = mesh(name, verts, faces, material, root, smooth=True)
    data = obj.data
    if split:
        data.materials.append(MAT["Rush fibre"])
        for face in data.polygons[-count:]:
            face.material_index = 1
    for face in data.polygons[-count - 1:]:
        face.use_smooth = False
    layer = data.uv_layers.new(name=GRAIN_UV)
    layer.uv.foreach_set("vector", np.asarray(uv, np.float32).ravel())
    data.update()
    if data.validate():
        raise ValueError(f"Invalid woven support {obj.name}")
