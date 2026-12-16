"""Paint the mountain wolves on the three-dimensional rest mesh, in millimetres."""

import numpy as np
from uv_fields import bleed, raster

SIZE = 2048
PALETTE = (.92, .958, 1.)


def smooth(a, b, x):
    s = np.clip((x - a) / (b - a), 0., 1.)
    return s * s * (3 - 2 * s)


def unit(rows):
    lengths = np.linalg.norm(rows, axis=1, keepdims=True)
    if np.any(lengths < 1.e-8) or not np.isfinite(lengths).all():
        raise ValueError("No direction for the guard hairs")
    return rows / lengths


def growth(points, normals):
    """Fur parts over the cheeks, then follows the neck and shoulders down onto the legs."""
    x, y, z = points.T
    mask = smooth(-461, -622, y) * smooth(509, 699, z)
    forehead = smooth(799, 957, z)
    ear = smooth(900, 986, z) * smooth(40, 103, abs(x))
    side = np.tanh(x / 28)
    along = side * (.19 + .13 * np.cos(y / 53))
    back = 1.17 - .92 * smooth(464, 112, z)
    comb = -.38 - .51 * smooth(697, 392, z)
    along += mask * (side * (1.17 - .38 * forehead) - along)
    back += mask * (.38 + .28 * forehead - back)
    comb += mask * (-.62 + 1.41 * forehead - comb)
    base = np.stack((along - .61 * side * ear, back, comb + ear * .97), axis=1)
    direction = base - normals * np.sum(base * normals, axis=1, keepdims=True)
    return unit(direction)


def value(grid, p):
    """Trilinear interpolation of the same scalar lattice on both sides of every UV seam."""
    k = np.floor(p).astype(np.int32)
    x, y, z = k.T
    a, b, c = (p - k).astype(np.float32).T
    size = len(grid)
    x0, y0, z0 = x % size, y % size, z % size
    x1, y1, z1 = (x + 1) % size, (y + 1) % size, (z + 1) % size

    def plane(i):
        first = (1 - a) * grid[x0, y0, i] + a * grid[x1, y0, i]
        last = (1 - a) * grid[x0, y1, i] + a * grid[x1, y1, i]
        return first * (1 - b) + last * b

    return (1 - c) * plane(z0) + c * plane(z1)


def strands(grid, points, tangent, pitch):
    """Integrate along the comb to pick out long tufts, keeping fine variation across the tuft."""
    centre = points / pitch
    field = value(grid, centre)
    for i in (1, 2, 3, 4):
        step = tangent * (.85 * i)
        field += (1 - i / 5) * (value(grid, centre - step) + value(grid, centre + step))
    return field


def coat(grid, points, normals):
    x, y, z = points.T
    side = abs(x)
    tangent = growth(points, normals)
    clump = value(grid, points * .024)
    grain = value(grid, points * .946)
    silk = strands(grid, points, tangent, 1.38)
    tufts = strands(grid, points, tangent, 3.76)
    fine = .15 * clump + .50 * silk + .35 * tufts
    # The black saddle, smoke-grey bib, eyebrows and the soft curve of the muzzle.
    light = .242 - .09 * smooth(575, 931, z) + .026 * clump
    light += .064 * smooth(178, 337, z) * smooth(725, 469, z)
    light -= .066 * smooth(173, 32, z)
    head = smooth(-452, -618, y) * smooth(549, 726, z)
    arch = z - 858 - .29 * (side - 53)
    socket = np.exp(-((side - 60) / 41)**2 - (arch / 17)**2) * head
    brow = np.exp(-((side - 64) / 36)**2 - ((arch - 27) / 14)**2) * head
    beard = smooth(-464, -573, y) * smooth(486, 665, z) * smooth(911, 796, z)
    blaze = np.exp(-((side - 97) / 69)**2 - ((z - 813) / 52)**2) * head
    muzzle = smooth(-651, -719, y) * smooth(865, 799, z) * smooth(672, 727, z)
    ear = smooth(922, 1000, z) * smooth(44, 108, side) * smooth(-461, -555, y)
    light += .048 * head + .066 * beard + .059 * blaze + .042 * muzzle + .11 * brow
    light *= (1 - .76 * socket) * (1 - .46 * ear)
    light += .038 * fine + .024 * np.maximum(0., silk - .31)
    light = np.clip(light, .038, .52)
    # A moist, pebbled nose has a lower roughness than the surrounding wet strands.
    nose = smooth(-735, -762, y) * smooth(41, 26, side) * smooth(723, 755, z)
    light += nose * (.073 + .022 * grain - light)
    pigment = light[:, None] * np.array(PALETTE, dtype=np.float32)
    pigment[:, 0] += .021 * beard
    roughness = .567 - .066 * fine - .041 * normals[:, 2]
    roughness += nose * (.245 + .071 * grain - roughness)
    relief = .143 * fine + .018 * grain
    relief += nose * (.095 * grain - relief)
    return np.column_stack((pigment, np.clip(roughness, .186, .81), relief))


def paint(surface):
    if surface.ndim != 3 or surface.shape[2] != 6:
        raise ValueError("Each sample must have position and normal")
    covered = np.isfinite(surface[:, :, 0])
    if not .53 < covered.mean() < .56:
        raise ValueError("Unexpected pelage atlas coverage")
    rows, cols = np.nonzero(covered)
    grid = np.random.default_rng(914).uniform(-1., 1., (101, 101, 101)).astype(np.float32)
    field = np.full((*covered.shape, 5), (.192, .209, .234, .582, 0), np.float32)
    for first in range(0, len(rows), 91000):
        block = slice(first, first + 91000)
        index = rows[block], cols[block]
        values = surface[index]
        field[index] = coat(grid, values[:, :3], unit(values[:, 3:]))
    bleed(field, covered, 11)
    return field[:, :, :3], field[:, :, 3], field[:, :, 4]


def bake(points, faces, normals, uv):
    values = np.column_stack((points * 1000, normals))
    return paint(raster(values, faces, uv, SIZE))


def garnet(size=512):
    """Radial maroon fibres around a dark round pupil. U goes from inner to outer canthus."""
    u = (np.arange(size)[None, :] + .5) * (2 / size) - 1
    v = (np.arange(size // 2)[:, None] + .5) * (4 / size) - 1
    x = 1.94 * (u + .067)
    z = v * (.012 + 1 - u * u) ** .67 - .031
    a = np.arctan2(z, x)
    r = np.hypot(x, z)
    reeds = .61 * np.sin(61 * a + 3 * np.sin(7 * a + 6 * r)) + .39 * np.cos(109 * a - 5 * r)
    iris = smooth(.306, .456, r) * smooth(.984, .728, r) * (.78 + .17 * reeds)
    iris *= .68 + .32 * smooth(1, -.58, z)
    edge = smooth(.99, .32, abs(v))
    field = (.008 + .089 * edge * smooth(.22, 1.34, r))[:, :, None] * np.array((.86, .16, .094))
    field += iris[:, :, None] * np.array((.858, .068, .043))
    band = smooth(.341, .426, r) * smooth(.61, .436, r) * edge
    return field + band[:, :, None] * (.098, .06, .019)
