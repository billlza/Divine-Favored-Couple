"""Turn the loose extension of the crossover into the facing on the white costume.

The collar, throat and shoulder seams still belong to the original H pattern.
Each new column takes its position and skin weights from the same triangle of the
shirt. Lengths are in metres, heights are taken from the wearing pose.
"""
from dataclasses import replace

import numpy as np

from .loom import FABRICS, smooth

COLUMNS = 31
# Section of the folded facing, in millimetres. The returned edges enter the
# shirt. The two lips and the shallow valley between remain above its surface.
SECTION = ((.0, -.23), (.43, .68), (.17, 1.11), (-.48, 1.26), (-1.24, 1.06),
           (-2.91, .82), (-3.80, 1.11), (-4.41, .81), (-4.58, -.19))


def facing_line(x):
    return 1.3316 - .0025 * (x / .057) ** 2


def check_facing(face_count, intersections):
    """Only the first and last courses of the folded strip may intersect the shirt."""
    width = COLUMNS - 1
    start = face_count - (len(SECTION) - 1) * width
    if start <= 0 or any(not (0 <= a < start <= b < face_count) for a, b in intersections):
        raise ValueError("The shirt or its facing folds into itself")
    returns = set(range(start, start + width)) | set(range(face_count - width, face_count))
    if {b for _, b in intersections} != returns:
        raise ValueError("Open or sunken course on the chest facing")


def grain(points, corners, fabric="Mist"):
    """Keep the warp vertical below the lapels. Close exactly four repeats at the back.

    Measuring each column starting on the V of the neckline stretches the
    woven design into a chevron. Measure around the body at common heights.
    """
    x, y, z = points.T
    # Wind around the base of the neck. Using the centre of the lower
    # torso here inverts the short panels at the top of the outer lapel.
    around = np.arctan2(x, -y) / (2 * np.pi)
    turn = around[corners].reshape(-1, 4)
    seam = np.ptp(turn, axis=1) > .5
    turn[seam] %= 1.
    if np.any(np.ptp(turn, axis=1) > .5):
        raise ValueError("Shirt crosses its winding axis")
    return np.column_stack((4 * turn.ravel() + .09, -z[corners] / FABRICS[fabric].scale))


def section(points, triangles, weights, origin):
    """Sample the front from outside. A missing hit would leave a hanging hem."""
    from lib import fit
    from mathutils.bvhtree import BVHTree

    edge = BVHTree.FromPolygons(points.tolist(), triangles.tolist(), all_triangles=True)
    x = np.linspace(-.057, .057, COLUMNS)
    z = facing_line(x) - origin
    height, lift = np.asarray(SECTION).T * .001
    grid = np.empty((len(SECTION), COLUMNS, 3))
    source = np.empty((len(SECTION), COLUMNS), dtype=np.int64)
    for i, offset in enumerate(height):
        for j, column in enumerate(x):
            point, normal, index, _ = edge.ray_cast((column, -.32, z[j] + offset), (0., 1., 0.), .30)
            if point is None or normal.y > -.42:
                raise ValueError(f"No supporting cloth at facing {i}, column {j}")
            grid[i, j] = point
            source[i, j] = index
    corners = triangles[source.ravel()]
    a, b, c = points[corners].transpose(1, 0, 2)
    share = fit.barycentric(grid.reshape(-1, 3), a, b, c)
    if not np.isfinite(share).all() or np.min(share) < -1.e-4:
        raise ValueError("Facing left the supporting triangle")
    share = np.maximum(share, 0.)
    share /= share.sum(axis=1, keepdims=True)
    blend = np.einsum("nk,nkb->nb", share, weights[corners])
    # The two ends slip under the outer lapels and turn back toward the lining.
    grid[:, :, 1] -= lift[:, None] * (.54 + .46 * smooth(.057, .038, np.abs(x)))
    return grid, blend


def finish(piece, weights, binding):
    """Keep the sewn body and its original correspondence. Only the loose flap changes."""
    from lib import garments, skinning

    collar = garments.SHIRT_COLLAR
    rows = garments.CROSS_ROWS
    count = (rows + 1) * (collar.rows + 1)
    stop = len(piece.points) - count
    face = piece.faces - rows * collar.rows
    cut = piece.starts[face]
    band = garments.MATERIALS.index("ShirtBand")
    if (piece.name != "shirt" or stop <= 0 or face <= 0 or piece.corners[:cut].max() >= stop
            or piece.corners[cut:].min() != stop or not np.all(piece.material[face:] == band)):
        raise ValueError("Unrecognised extension on the shirt")
    base = garments.Piece(piece.name, piece.points[:stop], piece.corners[:cut], piece.starts[:face + 1],
                          piece.uv[:cut], piece.material[:face])
    palette = weights.dense(len(binding.names))
    grid, blend = section(base.points, base.triangles(), palette[:stop], binding.origin[2])
    turned = garments.grid(piece.name, grid, band, closed_columns=False)
    # Use the narrow selvage at the end of the Reed repeat. Keep its warp
    # running around the fold, following the actual length of each section.
    turned = replace(turned, uv=turned.uv + (0., .891 * FABRICS["Reed"].scale))
    new = garments.joined(piece.name, (base, turned))
    skin = skinning.Influences.strongest(blend)
    fitted = skinning.Influences(np.vstack((weights.bones[:stop], skin.bones)), np.vstack((weights.weights[:stop], skin.weights)))
    return new, fitted
