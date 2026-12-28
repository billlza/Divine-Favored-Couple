"""Transfer the close-up hands onto the travelling figure's body UVs before skinning.

The story hands have a separate mesh for each nail. Here the measured footprint is
small enough to bake into the skin, keeping the travelling mesh and joint count fixed.
All measurements are in the same neutral wrist frame as the posed plates.
"""

import numpy as np

from .loom import smooth


def isolate_fingertips(weights, names):
    """Keep the wrist blend but isolate the fingertips from forearm twist.

    The body fit can put a trace of forearm directly on the distal pad,
    across both the wrist and the knuckle. When the palm rotates the
    stretched face can fold through its neighbour. Redistribute just
    that share across the remaining influences before the bind solve.
    """
    if (weights.ndim != 2 or weights.shape[1] != len(names)
            or len(set(names)) != len(names) or np.any(weights < 0)
            or not np.isfinite(weights).all() or not np.allclose(weights.sum(1), 1., atol=1.e-7, rtol=0)):
        raise ValueError("Invalid hand influences")
    result = weights.copy()
    for side in ("L", "R"):
        arm = names.index("forearm_" + side)
        tips = [names.index(f"{finger}_2_{side}") for finger in ("thumb", "index", "middle", "ring", "pinky")]
        affected = (weights[:, arm] > 0) & (weights[:, tips] > 0).any(axis=1)
        if np.any(weights[affected, arm] >= .05):
            raise ValueError("A fingertip has a substantial direct forearm influence")
        result[affected, arm] = 0.
        result[affected] /= result[affected].sum(axis=1, keepdims=True)
    return result


def _plates(points, fingers, colour, height, roughness):
    """Lay the bed, cuticle and free edge into the smoother back of each fingertip."""
    from hand_surface import nail_surface
    from hand_topology import nail_coordinates

    for finger, chain in enumerate(fingers):
        local = np.flatnonzero(np.sum((points - chain[-1]) ** 2, axis=1) < 18. ** 2)
        if not len(local):
            continue
        u, t, depth = nail_coordinates(chain, finger, points[local])
        # Exclude the pad underneath the plate. Match the domed centre of
        # the raised chapter nail and gently darken the lateral grooves.
        reach = np.minimum((1. - np.abs(u)) * 4., np.minimum(t, 1. - t) * 11.)
        bed = smooth(-.21, .23, reach) * smooth(-.14, 1.3, depth)
        groove = np.exp(-((reach + .29) / .34) ** 2) * smooth(-.23, 1., depth)
        on_plate = np.clip(t, 0., 1.)
        x = np.clip(u, -1., 1.)
        tint, gloss, ridges = nail_surface("QingranHand", x, on_plate, 12)
        colour[local] += bed[:, None] * (tint - colour[local])
        colour[local] *= 1. - groove[:, None] * (.051, .135, .118)
        tip = smooth(.802, .952, on_plate) * bed
        colour[local] += tip[:, None] * (.021, .059, .043)
        roughness[local] += bed * (gloss - roughness[local])
        dome = np.cos(.5 * np.pi * x) * np.sin(np.pi * on_plate)
        height[local] += (.165 + .23 * dome + ridges) * bed - .052 * groove


def detail(points, fingers, density):
    """Return a linear tint adjustment, roughness offset and relief in texels."""
    from hand_surface import PIGMENT, pigment

    dye = PIGMENT["QingranHand"]
    colour, height, roughness = pigment(points, fingers, dye)
    # A soft flush surrounds the bends, including the crease beneath
    # the first joint. Avoid darkening the broad back of the hand.
    colour = dye + .76 * (colour - dye)
    for chain in fingers:
        for joint in chain[:3]:
            spread = np.exp(-np.sum((points - joint) ** 2, axis=1) / 129.)
            colour += spread[:, None] * (.026, -.029, -.032)
    _plates(points, fingers, colour, height, roughness)
    # Keep the original sleeve shadow in the body bake. Match the redder
    # knuckles and softer palm of the close-up without a seam at the cuff.
    gain = (colour - dye) * (2.68, 2.63, 2.6) + (.042, .043, .155)
    gain *= np.where(gain > 0., (2.19, 1.73, 1.33), 1.)
    result = np.column_stack((gain, .78 * (roughness - .572), density * height))
    result *= smooth(-51., 8., points[:, 1:2])
    if not np.isfinite(result).all() or np.any(abs(result[:, :3]) > 1.):
        raise ValueError("Invalid colour or relief on the travelling hands")
    return result


def _chart(source, side, hand_data, tile):
    """Carry canonical wrist positions to the fitted figure via original body point IDs."""
    ids, (rest, quads, fingers, _) = hand_data
    mesh = source.bake
    body = source.figure.body_vertex
    valid = body >= 0
    if body.shape != (len(mesh.points),) or not valid.any() or ids.max() > body.max():
        raise ValueError("Wrong body point domain")
    hand = np.full(body.max() + 1, -1)
    hand[ids] = np.arange(len(ids))
    local = np.full(len(body), -1)
    local[valid] = hand[body[valid]]
    present = local[local >= 0]
    if not np.array_equal(np.sort(present), np.arange(len(ids))):
        raise ValueError(f"Missing or duplicate {side} hand points")
    # At the wrist one triangle of the next forearm quad can still have
    # three hand vertices. Retain complete source faces before triangulation.
    selected = np.logical_and.reduceat(local[mesh.corners] >= 0, mesh.starts[:-1])
    if (selected.sum() != len(quads) or not np.all(mesh.texture_set[selected] == tile)
            or not np.all(np.diff(mesh.starts)[selected] == 4)):
        raise ValueError(f"Incomplete {side} hand chart")
    owners = np.searchsorted(mesh.starts[1:], mesh.triangles[:, 0], side="right")
    triangles = mesh.triangles[selected[owners]]
    return rest * 1000., fingers * 1000., local[mesh.corners[triangles]], mesh.uv[triangles]


def _island(xyz, fingers, tri, uv, size):
    """Supersample only the small hand chart. Keep partial texels at its outer edge."""
    from uv_fields import raster

    lower = np.floor(size * uv.min(axis=(0, 1))).astype(int)
    high = np.ceil(size * uv.max(axis=(0, 1))).astype(int)
    side = int(max(high - lower))
    sampling = 3
    coords = (size * uv - lower) / side
    field = raster(xyz, tri, coords, side * sampling)
    vertices = xyz[tri]
    area = np.linalg.norm(np.cross(vertices[:, 1] - vertices[:, 0], vertices[:, 2] - vertices[:, 0]), axis=1)
    pixels = np.abs(np.linalg.det((uv[:, 1:] - uv[:, :1]) * size))
    if np.any(area <= 0.) or not np.all(pixels > 0.):
        raise ValueError("Collapsed hand chart")
    density = np.median(np.sqrt(pixels / area))
    y, x = np.nonzero(np.isfinite(field[:, :, 0]))
    flat = y // sampling * side + x // sampling
    ids, index, count = np.unique(flat, return_inverse=True, return_counts=True)
    result = np.zeros((len(ids), 5))
    for start in range(0, len(y), 120_000):
        block = slice(start, start + 120_000)
        values = detail(field[y[block], x[block]], fingers, density)
        np.add.at(result, index[block], values)
    rows = size - 1 - lower[1] - ids // side
    return rows, lower[0] + ids % side, result / count[:, None]


def apply(source, tile, field, covered):
    """Add both hands to the existing skin map. Refuse an overlap with another skin island."""
    from hand_topology import indexed_hand

    size = len(field)
    for side in ("L", "R"):
        xyz, fingers, tri, uv = _chart(source, side, indexed_hand(side), tile)
        wrist = uv[:, 0, 1] > .5
        if not wrist.any() or wrist.all() or np.any((uv[:, :, 1] > .5) != wrist[:, None]):
            raise ValueError("Wrist and hand occupy unexpected tiles")
        for mask in (wrist, ~wrist):
            row, col, values = _island(xyz, fingers, tri[mask], uv[mask], size)
            if not len(row) or covered[row, col].any() or np.any(field[row, col]):
                raise ValueError(f"Missing or overlapping {side} hand UVs")
            field[row, col] = values
            covered[row, col] = True
