"""Guard hairs attached to the posed surface. Canonical coordinates for the texture and direction."""

import numpy as np
from wanqing_pelage import growth, smooth, unit

COUNTS = (8192, 5136, 5136, 2272, 2272)
TAPER = np.array(((0, 2, 1), (1, 2, 3), (2, 4, 3)))


def clumps(rest, posed, triangles, charts, count, seed):
    """Build a two-segment taper over a random point on a triangle. Dimensions below in mm."""
    if (rest.ndim != 2 or rest.shape != posed.shape or rest.shape[1] != 3 or triangles.ndim != 2
            or triangles.shape[1] != 3 or charts.shape != (*triangles.shape, 2) or count < 1):
        raise ValueError("Mismatched coat and posed mesh")
    rng = np.random.default_rng(seed)
    base = rest[triangles] * 1000
    shape = posed[triangles] * 1000
    centre = base.mean(axis=1)
    x, y, z = centre.T
    cheek = smooth(-433, -558, y) * smooth(525, 661, z) * smooth(54, 143, abs(x))
    ruff = smooth(520, 697, z) * smooth(-115, -416, y)
    ears = smooth(921, 1039, z) * smooth(-460, -566, y)
    brow = np.exp(-((abs(x) - 56) / 47)**2 - ((z - 864) / 24)**2) * smooth(-581, -665, y)
    exposed = smooth(-697, -639, y) * smooth(194, 422, z) * (1 - smooth(.04, .32, brow))
    vector = np.cross(base[:, 1] - base[:, 0], base[:, 2] - base[:, 0])
    area = np.linalg.norm(vector, axis=1)
    weight = area * (.21 + 1.49 * cheek + .48 * ruff + ears) * exposed
    if not np.isfinite(weight).all() or weight.sum() <= 0:
        raise ValueError("No surface for the winter coat")
    pick = rng.choice(len(base), count, p=weight / weight.sum())
    rest, pose = base[pick], shape[pick]
    # Keep a small margin to both the skin edge and the texture gutter.
    bary = .056 + .832 * rng.dirichlet(np.ones(3), count)
    point = np.einsum("ij,ijk->ik", bary, rest)
    start = np.einsum("ij,ijk->ik", bary, pose)
    # Express the rest direction in each triangle's frame to keep it on the turning head.
    n0 = unit(vector[pick])
    x0 = unit(rest[:, 1] - rest[:, 0])
    flow = growth(point, n0)
    u = np.sum(flow * x0, axis=1, keepdims=True)
    v = np.sum(flow * np.cross(n0, x0), axis=1, keepdims=True)
    x1 = unit(pose[:, 1] - pose[:, 0])
    n = unit(np.cross(x1, pose[:, 2] - pose[:, 0]))
    along = u * x1 + v * np.cross(n, x1)
    along = unit(along + rng.normal(0, .149, (count, 1)) * np.cross(n, along))
    # A tilted tuft can break the silhouette even from a grazing direction.
    across = unit(np.cross(n, along) + rng.uniform(-.84, .84, (count, 1)) * n)
    brow = smooth(880, 986, z[pick]) * smooth(-478, -592, y[pick])
    length = (12 + 12 * cheek[pick] + 6 * ruff[pick] - 9 * ears[pick]) * rng.uniform(.54, 1.18, count)
    length *= 1 - .56 * brow
    length = np.maximum(length, 5.5)[:, None]
    half = rng.uniform(.021, .053, (count, 1)) * length
    curl = rng.uniform(.192, .49, (count, 1)) * length
    foot = start - .74 * n
    middle = start + .43 * length * along + .71 * curl * n
    tip = start + length * along + curl * n
    tip[:, 2] -= .0047 * length[:, 0]**2
    hair = np.stack((foot - half * across, foot + half * across, middle - half * .61 * across,
                     middle + half * .61 * across, tip), axis=1) * .001
    # Taper to one point without a degenerate final quad. Use the same small patch of
    # the coat's UV triangle at the base and the tip to avoid sampling over a seam.
    lane = np.array([[.92, .04, .04], [.04, .92, .04], [.53, .07, .40], [.07, .53, .40], [.04, .04, .92]])
    values = .64 * bary[:, None] + .36 * lane[None]
    pigment = np.einsum("ijk,ikl->ijl", values, charts[pick])
    return hair, pigment


def tufts(hair, pigment):
    """Convert accepted candidates to the same triangular domain as the underlying skin."""
    count = len(hair)
    faces = (np.arange(count)[:, None, None] * 5 + TAPER).reshape(-1, 3)
    return hair.reshape(-1, 3), faces, pigment[:, TAPER].reshape(-1, 3, 2)
