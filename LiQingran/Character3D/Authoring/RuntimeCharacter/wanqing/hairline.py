"""The temple of the H head in profile, from the forehead past the ear.

The guides and the two skin islands use the same head-space axes. Profile
knots below are in millimetres. Positive Y runs towards the nape. The roots
of the loose fibres lie slightly below the edge of the darker scalp.
"""
import numpy as np

from .comb import CrownEnvelope
from .loom import periodic, smooth

# Millimetres along the head, with a tighter spacing at the point of the sideburn.
STATIONS = (-69, -64, -58, -51, -46, -41, -37, -33, -28, -23, -17, -9, 0, 9, 21)
SWEEP_ROWS = 16


def root_targets(roots):
    """Locate the short arcs below the high crown guides, before projection onto the actual head."""
    if (roots.ndim != 2 or roots.shape[1] != 3 or not len(roots)
            or not np.isfinite(roots).all() or not np.all(np.abs(roots[:, 0]) > .047)):
        raise ValueError("Invalid temple roots")
    x, y, z = roots.T * 1000.
    height = np.interp(y, [-69, -60, -56, -51, -46, -40, -32, -25, -19, -11, -2, 7, 21],
                       [69, 52, 40, 27, 23, 24, 31, 36, 36, 36, 35, 34, 46])
    # Aim at the skull underneath the helix. Starting from the original
    # width down here can project a guide onto the outside of the pinna.
    half_width = np.interp(y, [-67, -59, -49, -38, -33, -23, -13, -5, 6, 21],
                           [62, 66, 67, 68, 70, 73, 74, 73, 72, 71])
    drop = .001 * np.maximum(0., z - height) * smooth(-61., -48., y)
    targets = roots.copy()
    targets[:, 2] -= drop
    targets[:, 0] = np.where(drop > 0., np.sign(x) * .001 * half_width, roots[:, 0])
    return targets, drop


def comb_sweep(panels):
    """Taper each fan, then separate its overlapping locks in head space.

    Rows run from the hairline to the knot with the guide in the middle.
    Keep both ends of each guide and the entire buried root fixed.
    """
    count = len(STATIONS)
    if panels.shape != (2 * count, SWEEP_ROWS, 3, 3) or not np.isfinite(panels).all():
        raise ValueError("Invalid temple sweep")
    grid = panels.copy()
    t = np.linspace(0., 1., SWEEP_ROWS)
    station = np.tile(np.arange(count), 2)
    # Carry the last locks over the curtain of long hair before they open.
    rear = smooth(9.09, 10.94, station)[:, None]
    outer = smooth(10.63, 13.7, station)[:, None]
    rise = smooth(.012, .189, t) * smooth(.542, .235, t)
    reach = (.0037 * rear + .00225 * outer) * rise
    grid[..., 0] += np.sign(grid[..., 0]) * reach[:, :, None]
    # Smooth the centreline without flattening the individual sections.
    move = rear * smooth(0., .126, t) * smooth(.59, .33, t)
    for _ in range(2):
        centre = grid[:, :, 1]
        step = centre[:, :-2] + centre[:, 2:] - 2. * centre[:, 1:-1]
        grid[:, 1:-1] += .205 * move[:, 1:-1, None, None] * step[:, :, None]
    # Leave a fine tip showing as each lock emerges. Stagger the points
    # where the locks spread out, to follow the arc above the ear.
    point = smooth(4.85, 2.13, station)[:, None]
    width = 1. - .944 * point * smooth(.016, .114, t) * smooth(.475, .218, t)
    release = .203 + .036 * outer + .026 * np.cos(2.37 * station[:, None])
    width *= 1. - .972 * rear * smooth(.012, .091, t) * smooth(.427, release, t)
    # Draw the outer sweep into narrower, staggered points before it
    # slips under the cap.
    finish = .829 + .058 * np.cos(2.37 * station)
    width *= 1. - .714 * smooth(.491, finish[:, None], t)
    grid += (width[:, :, None, None] - 1.) * (grid - grid[:, :, 1:2])

    # Fit the same continuous surface under each neighbouring lock. Cycle
    # through five depths so the next lock opens behind the previous one.
    radius = .5 * np.linalg.norm(grid[:, :, 2] - grid[:, :, 0], axis=-1)
    field = CrownEnvelope(zip(grid[:, :, 1], radius, strict=True))
    layer = (-station) % 5 - 2
    height = .0154 * layer[:, None]
    reach = .72 * smooth(.03, .067, t) * smooth(.93, .748, t)
    points = grid.reshape(len(grid), -1, 3)
    return field.dress(points, height, np.repeat(reach, 3)).reshape(grid.shape)


def shade_roots(samples, detail):
    """Break up the flat undercoat using the same strokes on the cheek and nape charts.

    Work on the linear pigment gain and relief in place. A change to the
    specular response here would break the common roughness at the ear.
    """
    x, y, z = samples[:, :3].T
    area = smooth(55., 65., np.abs(x)) * smooth(82., 74., np.abs(x))
    area *= smooth(-67., -55., y) * smooth(21., 10., y) * smooth(77., 54., z)
    band = np.flatnonzero((area > 0.) & (z > 15.))
    if not len(band):
        return
    x, y, z = samples[band, :3].T
    edge = np.interp(y, [-66, -57, -51, -48, -43, -37, -34, -27, -21, -11, -3, 10, 20],
                     [66, 51, 38, 28, 26, 28, 31, 38, 40, 38, 36, 32, 22])
    high = z - edge
    # A bundle follows the rising comb. Shorter hairs cross the edge at
    # different lengths. Restart the field at the same phase in each tile.
    rng = np.random.default_rng(2319)
    curve = z - 1.23 * y - .00376 * y * y + .061 * x
    sweep = curve + .77 * np.sin(.081 * z + .13 * y) + .227 * np.sin(.354 * y + .389 * z)
    lay = sweep / 146.
    cluster = periodic(rng, lay, 31)
    stray = periodic(rng, (sweep + .109 * high * cluster) / 146., 118)
    light = periodic(rng, lay, 163)
    roots = .41 * cluster + .34 * stray + .25 * light
    reach = smooth(-5.1, 2.6, high + .94 * cluster + 2.8 * stray)
    weight = area[band] * reach
    pigment = .624 * roots - .23 - .307 * smooth(4., -1., high)
    detail[band, :3] *= (1. + weight * pigment)[:, None]
    detail[band, 4] += .438 * weight * roots
