"""Bake the H brow hairs left between the independent three-dimensional strands."""

from dataclasses import dataclass

import numpy as np

from .loom import smooth

ATLAS = "BrowArc"
MATERIAL = "Brushed sable"
STRIDE = 5
LANE = 128
HEIGHT = 1024
MARGIN = 6.
COLUMNS = 48
ROWS = 7
SAMPLES = 7
SIZE = (2 * LANE, HEIGHT)


@dataclass(frozen=True)
class Arch:
    """A strip measured from the inner end of the brow towards the temple."""
    side: int
    across: np.ndarray
    centre: np.ndarray
    width: np.ndarray

    @property
    def x(self):
        return np.repeat(self.across * self.side, ROWS)

    @property
    def z(self):
        return (self.centre[:, None] + self.width[:, None] * np.linspace(-1., 1., ROWS)).ravel()

    def coordinates(self, x, z):
        # V follows the grain. Each transverse section uses the same
        # fitted centre and varying width as the actual seven-vertex row.
        distance = x * self.side
        centre = np.interp(distance, self.across, self.centre)
        width = np.interp(distance, self.across, self.width)
        t = (distance - self.across[0]) / np.ptp(self.across)
        offset = (z - centre) / width
        u = LANE * (1. + .5 * self.side) + (.5 * LANE - MARGIN) * offset
        v = MARGIN + (HEIGHT - 2. * MARGIN) * t
        return np.stack((u / (2 * LANE), 1. - v / HEIGHT), axis=-1)


def _arch(hairs, side):
    roots = hairs[:, 0]
    row = roots[roots[:, 0] * side > 0]
    if len(row) < COLUMNS:
        raise ValueError("Incomplete brow")
    across = np.linspace(*np.quantile(np.abs(row[:, 0]), [.012, .99]), COLUMNS)
    if not .03 < np.ptp(across) < .05:
        raise ValueError("Missing arch")
    kernel = np.exp(-.5 * ((np.abs(row[:, 0]) - across[:, None]) / .0025) ** 2)
    centre = (kernel @ row[:, 2]) / kernel.sum(axis=1)
    t = np.linspace(0, 1, COLUMNS)
    width = .0029 * np.sin(.09 + 3.01 * t) ** .49 * (1.28 - .55 * t)
    return Arch(side, across, centre, width)


def _deposit(arch, curves, radius):
    """Integrate the area swept by tapered segments onto the fitted brow.

    Subdivide before mapping the curved hairs. Each sample contributes the
    area of its strip in square texels, divided between its four neighbours.
    """
    size = HEIGHT - 2 * MARGIN
    scale = size / np.ptp(arch.across)
    # Sixty-four subsegments resolve the fine ends of each of the six spans.
    t = np.linspace(0., 1., 65)
    start = curves[:, :-1, None, :]
    samples = start + np.diff(curves, axis=1)[:, :, None, :] * t[:, None]
    mid = .5 * (samples[:, :, 1:] + samples[:, :, :-1])
    length = np.linalg.norm(np.diff(samples[..., [0, 2]], axis=2), axis=-1)
    diameter = 2. * radius[:, :-1, None] + np.diff(radius, axis=1)[:, :, None] * (t[1:] + t[:-1])
    width = np.interp(arch.side * mid[..., 0], arch.across, arch.width)
    area = diameter * length * scale * (.5 * LANE - MARGIN) / width
    uv = arch.coordinates(mid[..., 0], mid[..., 2])
    x = uv[..., 0] * (2 * LANE) - .5 - (LANE if arch.side > 0 else 0)
    y = (1. - uv[..., 1]) * HEIGHT - .5
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - i, y - j
    layer = np.zeros(HEIGHT * LANE)
    for col, u in ((i, 1. - fx), (i + 1, fx)):
        for row, v in ((j, 1. - fy), (j + 1, fy)):
            inside = (col >= 0) & (col < LANE) & (row >= 0) & (row < HEIGHT)
            pixel = (row * LANE + col)[inside]
            layer += np.bincount(pixel, weights=(area * u * v)[inside], minlength=len(layer))
    return layer.reshape(HEIGHT, LANE)


def _blur(depth):
    """Smooth one lane without drawing a stray fibre across the root or tail."""
    pad = np.pad(depth, 1)
    return .5 * depth + .125 * (pad[:-2, 1:-1] + pad[2:, 1:-1] + pad[1:-1, :-2] + pad[1:-1, 2:])


def _finish(depth):
    """Subpixel fibres lie over a soft down, with a lighter, broken inner end."""
    t = (np.arange(HEIGHT)[:, None] + .5 - MARGIN) / (HEIGHT - 2. * MARGIN)
    x = (np.arange(LANE) + .5 - .5 * LANE) / (.5 * LANE - MARGIN)
    end = smooth(.0, .165, t) * smooth(1., .776, t)
    edge = smooth(1., .43, abs(x))
    stroke = _blur(depth)
    fine = 1. - np.exp(-.719 * stroke)
    grain = stroke
    for _ in range(4):
        grain = _blur(grain)
    body = 1. - np.exp(-1.18 * grain)
    down = .776 * smooth(.981, .219, abs(x - .008))
    alpha = (.076 + .92 * end) * (.783 * down + (.179 * body + .206 * fine) * edge)
    pigment = 1.38 - .469 * fine - .216 * body + .319 * smooth(.301, 0., t)
    roughness = .813 - .073 * fine
    return np.stack((pigment, alpha, .136 * body * edge * end, roughness), axis=-1)


def _comb(ridges, hairs):
    """Set the brow roots in the stroke, letting each tip return towards the ridge.

    The inner hairs rise across the grain. Over the arch the lead is
    horizontal, and at the temples the tip turns gently downwards.
    """
    t = np.linspace(0., 1., hairs.shape[1])
    groomed = hairs.copy()
    for ridge in ridges:
        rows = hairs[:, 0, 0] * ridge.side > 0
        points = hairs[rows]
        x = points[..., 0] * ridge.side
        centre = np.interp(x, ridge.across, ridge.centre)
        width = np.interp(x, ridge.across, ridge.width)
        along = (x[:, :1] - ridge.across[0]) / np.ptp(ridge.across)
        inner = smooth(.31, .03, along)
        outer = smooth(.63, .91, along)
        height = points[..., 2] - centre
        start = height[:, :1] / width[:, :1]
        root = .762 * np.tanh(1.31 * start) - .134
        lift = (height - height[:, :1]) / width[:, :1]
        rise = (.55 + .143 * inner) * lift
        curl = (.652 + .281 * inner) * np.sin(t * np.pi) + .33 * inner * t
        roll = smooth(.24, 1., t) * (.387 * root + .235 * (1. - inner) + .234 * outer)
        form = root + rise + .327 * curl - roll
        groomed[rows, :, 2] = centre + width * (1.06 * np.tanh(1.1 * form))
    return groomed


def seat(surface, original, combed):
    """Carry the height above the skin from each source sample to its new location.

    The guide moves vertically while being combed. Measuring against the
    surface at the new height with the old depth would bury some roots.
    """
    def depth(paths):
        projected = surface.from_front(paths[..., 0].ravel(), paths[..., 2].ravel())
        return projected[:, 1].reshape(paths.shape[:2])

    if original.shape != combed.shape:
        raise ValueError("Missing brow guide for the new arch")
    lift = depth(original) - original[..., 1]
    result = combed.copy()
    result[..., 1] = depth(combed) - .000646 - .00126 * np.tanh(lift / .00186)
    return result


def taper(radius):
    t = np.linspace(0., 1., radius.shape[1])
    return radius * (.28 + .61 * smooth(.0, .36, t)) * (1. - .93 * smooth(.42, 1., t))


def bake(hairs, radius):
    """Return the two supporting sheets, the visible 3D guides and their shared undercoat."""
    if (hairs.ndim != 3 or hairs.shape[1:] != (SAMPLES, 3) or hairs.shape[:2] != radius.shape
            or not np.isfinite(hairs).all() or not np.all(hairs[:, 0, 0] != 0.) or not np.all(np.isfinite(radius) & (radius > 0))):
        raise ValueError("Invalid brow curves")
    ridges = tuple(_arch(hairs, side) for side in (-1, 1))
    hairs = _comb(ridges, hairs)
    # Every fifth strand is modelled independently. Exclude those guides from the texture.
    raised = hairs[::STRIDE], taper(radius[::STRIDE]) * 1.13
    radius = radius * (.19 + .81 * smooth(0., .32, np.linspace(0., 1., hairs.shape[1])))
    painted = np.arange(len(hairs)) % STRIDE != 0
    lanes = []
    for ridge in ridges:
        group = painted & (hairs[:, 0, 0] * ridge.side > 0)
        if not np.any(group):
            raise ValueError("No projected brow hairs")
        lanes.append(_finish(_deposit(ridge, hairs[group], radius[group])))
    return ridges, raised, np.moveaxis(np.concatenate(lanes, axis=1), -1, 0)
