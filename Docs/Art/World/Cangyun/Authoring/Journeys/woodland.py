"""Convert the panorama's close crown hulls into bent, sun-permeable sprays."""

import numpy as np

from book import WALK

PETIOLE = "pingxi_elm_bough.png"


def branches(kind):
    if not (WALK / PETIOLE).is_file():
        raise ValueError("Missing Pingxi branch scan")
    tint = (2.46, 0.53, 0.235) if kind == "mapleSprig" else (0.541, 1.038, 0.725)
    return dict(
        name=kind,
        color=[*tint, 1.0],
        roughness=0.706,
        journeySurface="foliage",
        texture=PETIOLE,
        cutout=True,
        emission=[0.0, 0.0, 0.0],
    )


def grove(xyz, triangles, variant):
    """Take samples on upper and lower hulls. Each shoot has two bent panels.

    All six vertices of the two panels share a root tangent. Sampling from
    individual hull faces also retains the sparse crowns above drop-offs.
    """
    rng = np.random.default_rng(178 + variant)
    a, b, c = (xyz[idx] for idx in triangles.T)
    cross = np.cross(b - a, c - a)
    areas = np.linalg.norm(cross, axis=1) * 0.5
    count = min(33600, int(areas.sum() * 4.37))
    selection = rng.choice(len(areas), count, p=areas / areas.sum())
    weights = rng.dirichlet((1.0, 1.0, 1.0), size=count)[:, :, None]
    starts = (xyz[triangles[selection]] * weights).sum(axis=1)
    normal = cross[selection] * 0.5 / areas[selection, None]
    vertical = np.array((0.0, 1.0, 0.0))
    angle = rng.uniform(0, np.pi * 2, (count, 1))
    radial = np.column_stack((np.cos(angle), rng.uniform(-0.46, 0.412, count), np.sin(angle)))
    size = np.clip(0.029 * np.linalg.norm(starts - np.array((0.0, 2.0, 0.0)), axis=1), 0.68, 1.78)[:, None]
    scale = size * rng.uniform(0.713, 1.34, (count, 1))
    along = 0.68 * radial + 0.32 * normal + 0.31 * vertical
    along /= np.linalg.norm(along, axis=1)[:, None]
    side = np.cross(along, vertical) + rng.uniform(-0.34, 0.34, (count, 1)) * vertical
    side /= np.linalg.norm(side, axis=1)[:, None]
    seed = starts - scale * (0.46 * along + 0.17 * normal)
    axis = np.cross(side, along)
    # Soften the normals upwards as light is transmitted through the upper canopy.
    n = axis + 0.63 * vertical + 0.19 * radial
    n /= np.linalg.norm(n, axis=1)[:, None]
    vertices = np.zeros((count, 6, 13), dtype="f")
    light = rng.uniform(0.021, 0.117, (count, 1))
    for j in range(6):
        u = float(j % 2)
        t = (j // 2) * 0.5
        vertices[:, j, :3] = seed + scale * (
            t * along + 1.31 * (u - 0.461) * side - 0.136 * (t * 2 - 1) ** 2 * vertical
        )
        vertices[:, j, 3:4] = light * (1.0 - 0.87 * t)
        vertices[:, j, 4:6] = (u, 1.0 - t)
        vertices[:, j, 6:9] = n
    template = np.array(((0, 1, 2), (1, 3, 2), (2, 3, 4), (3, 5, 4)), dtype="<u4")
    faces = template[None, :, :] + np.arange(count, dtype="<u4")[:, None, None] * 6
    return vertices.reshape(-1, 13), faces.reshape(-1, 3)


def split_crown(key, name, xyz, triangles):
    if key != "wanqing" or not name.endswith("_crown"):
        return triangles, None
    centres = xyz[triangles].mean(axis=1)
    close = (abs(centres[:, 0]) < 37.0) & (abs(centres[:, 2] - 8) < 52.0) & (abs(centres[:, 1]) < 33.0)
    if not np.any(close):
        raise ValueError(f"No foliage in the foreground of {name}")
    maple = name.startswith("Maple")
    sprigs = grove(xyz, triangles[close], int(maple))
    return triangles[~close], (branches("mapleSprig" if maple else "willowSprig"), *sprigs)
