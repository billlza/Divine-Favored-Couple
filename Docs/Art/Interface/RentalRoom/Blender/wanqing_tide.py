"""Sample the sculpted stream. The mesh columns are uneven to keep detail at the ford."""

import numpy as np
from wanqing_lacquer import centre_grid, field, smooth


class Grid:
    """Rows of measured cross sections, densely spaced near the camera."""
    def __init__(self, points, origin, across):
        self.origin = np.asarray(origin)
        self.axes = np.array([across, (-across[1], across[0])])
        if not np.allclose(self.axes @ self.axes.T, np.eye(2)) or not np.isfinite(points).all():
            raise ValueError("Invalid stream frame")
        uv = (points[:, :2] - self.origin) @ self.axes.T
        new_row = np.flatnonzero(np.diff(uv[:, 0]) < 0) + 1
        if not len(new_row) or np.any(np.diff(np.r_[0, new_row, len(points)]) != new_row[0]):
            raise ValueError("Missing a row of the channel")
        self.grid = points.reshape(-1, new_row[0], 3)
        coordinates = uv.reshape(-1, new_row[0], 2)
        self.u = coordinates[:, :, 0].mean(axis=0)
        if (not np.all(np.diff(self.u) > .001) or not np.all(np.diff(coordinates[:, :, 1], axis=0) > .001)
                or not np.allclose(coordinates[:, :, 0], self.u[None], atol=1e-5)):
            raise ValueError("The bank no longer follows straight cross sections")
        self.v = coordinates[:, :, 1]

    def texture_coordinates(self):
        rows, columns = self.grid.shape[:2]
        u, v = np.meshgrid(np.linspace(0, 1, columns), np.linspace(0, 1, rows))
        return np.stack((u, v), axis=-1).reshape(-1, 2)

    def sample(self, width, height):
        """Positions at the texel centres, including modelled wakes or relief."""
        if width < 2 or height < 2:
            raise ValueError("Empty surface chart")
        u, v = centre_grid(width, height)
        u, v = u * (len(self.u) - 1), v * (len(self.grid) - 1)
        i, j = u.astype(int), v.astype(int)
        a = self.grid[:, i[0]] + (u - i)[:, :, None] * (self.grid[:, i[0] + 1] - self.grid[:, i[0]])
        return a[j[:, 0]] + (v - j)[:, :, None] * (a[j[:, 0] + 1] - a[j[:, 0]])


class Current(Grid):
    def __init__(self, points, origin, across):
        super().__init__(points, origin, across)
        self.near, self.far = self.v[[0, -1]]
        if not np.allclose(self.v, np.linspace(self.near, self.far, len(self.grid)), atol=1e-5):
            raise ValueError("Expected uniformly spaced samples across the channel")

    def height_above(self, points):
        """Interpolate the measured waterline. Outside the channel the bank also dries with setback."""
        u, v = ((points[:, :2] - self.origin) @ self.axes.T).T
        if not np.all(np.isfinite(points)) or np.any(u < self.u[0] - 1e-5) or np.any(u > self.u[-1] + 1e-5):
            raise ValueError("Sample outside the length of the stream")
        bottom = np.interp(u, self.u, self.near)
        top = np.interp(u, self.u, self.far)
        along = np.interp(u, self.u, np.arange(len(self.u)))
        across = np.clip((v - bottom) / (top - bottom), 0., 1.) * (len(self.grid) - 1)
        i = np.minimum(along.astype(int), len(self.u) - 2)
        j = np.minimum(across.astype(int), len(self.grid) - 2)
        z = self.grid[:, :, 2]
        a = z[j, i] + (along - i) * (z[j, i + 1] - z[j, i])
        b = z[j + 1, i] + (along - i) * (z[j + 1, i + 1] - z[j + 1, i])
        altitude = points[:, 2] - (a + (across - j) * (b - a))
        outside = np.maximum(bottom - v, v - top)
        return np.where(outside > 0., np.maximum(altitude, outside), altitude)


def shallows(xy, bed, stone):
    """Broken foam on the contact line. The shallow, gravel-coloured return fades with depth.

    All distances are in metres. Use the same curved coordinate system for both the surface
    colour and fine relief, leaving room for the moving highlights added by the renderer.
    """
    if xy.shape != (*bed.shape, 2) or stone.shape != bed.shape or bed.ndim != 2:
        raise ValueError("Shoreline fields do not cover the same chart")
    if not all(np.isfinite(x).all() for x in (xy, bed, stone)) or np.min(stone) < 0:
        raise ValueError("Invalid depth or stone distance")
    rng = np.random.default_rng(1924)
    u, v = xy[:, :, 0] / 24., xy[:, :, 1] / 8.
    pool = field(rng, u, v, 14, 8)
    bend = v + .0093 * field(rng, u, v, 28, 14) + .0035 * field(rng, u, v, 61, 31)
    current = field(rng, u, bend, 36, 67)
    thread = field(rng, u, bend + .0022 * current, 94, 177)
    scatter = field(rng, u, v, 285, 163)
    grain = rng.uniform(-1., 1., bed.shape)
    close = 1 - smooth(stone / .215)
    shallow = 1 - smooth(np.minimum(bed, stone) / .236)
    depth = np.clip(.8 * shallow + .16 * pool + .072 * current, 0., 1.)
    colour = (.022, .120, .121) + depth[:, :, None] * (.139, .172, .102)
    colour *= (1.0 + .136 * current + .084 * thread + .107 * pool)[:, :, None]
    # Silt darkens near the bank. White, discontinuous rings occur around the exposed rocks.
    colour *= (1 - .38 * (1 - smooth(bed / .072)) - .26 * close)[:, :, None]
    rim = stone - .015 * current + .008 * scatter + .0042 * grain
    lace = np.exp(-np.square((rim - .019) / .019)) + .42 * np.exp(-np.square((rim - .063) / .011))
    crests = smooth((thread + .53 * scatter + .27 * current + .22 * grain - .22) * 2.72)
    foam = np.minimum(1., lace * (.22 + .71 * crests) + .49 * close * crests)
    colour += foam[:, :, None] * ((.729, .842, .775) - colour)
    rough = .136 + .038 * thread + .024 * current + .042 * shallow + .427 * foam
    relief = .168 * current + .137 * thread + .023 * scatter + foam * (.206 + .173 * grain)
    relief += .192 * close * np.sin(rim * 126.)
    return colour, np.clip(rough, .083, .82), relief


def sod(xy, elevation, canopy):
    """Pale alluvium darkens at the waterline. Moss, leaf litter and grasses occupy higher ground."""
    if xy.shape != (*elevation.shape, 2) or canopy.shape != elevation.shape or elevation.ndim != 2:
        raise ValueError("Mismatched soil fields")
    rng = np.random.default_rng(9187)
    u, v = xy[:, :, 0] / 24., xy[:, :, 1] / 24.
    mottling = field(rng, u, v, 13, 9)
    patch = field(rng, u, v, 32, 38)
    tufts = field(rng, u, v, 102, 83)
    litter = field(rng, u, v + .0022 * tufts, 177, 392)
    granules = field(rng, u, v, 634, 611)
    silt = rng.uniform(-1., 1., elevation.shape)
    grain = .41 * silt + .48 * granules + .19 * litter
    wet = smooth((.138 - elevation + .044 * patch + .021 * grain) / .133)
    gravel = smooth((grain - .34 + .11 * tufts) / .322)
    stone = 1.0 + .207 * mottling + .156 * tufts + .341 * grain + .54 * gravel
    loam = (.174, .129, .090) * stone[:, :, None]
    green = smooth((elevation - .109 + .157 * patch + .095 * tufts + .062 * grain) * 3.07)
    green *= smooth((np.linalg.norm(xy, axis=2) - .41) * 3.21)
    gold = smooth(.33 + .74 * mottling + .55 * patch + .119 * litter)
    mat = (.049, .102, .050) + gold[:, :, None] * (.168, .142, .031)
    straw = smooth(3.1 * (litter + .62 * tufts + .31 * granules - .64))
    mat *= (1. + .264 * tufts + .41 * grain + .284 * patch)[:, :, None]
    mat += straw[:, :, None] * (.098, .060, .023)
    albedo = loam + green[:, :, None] * (mat - loam)
    albedo *= ((1. - .746 * wet) * (1. - canopy))[:, :, None]
    rough = .853 - .488 * wet + .084 * grain - .121 * gravel
    relief = .434 * tufts + .31 * patch + .41 * grain + .365 * gravel + .249 * green * (litter + straw)
    return np.clip(albedo, .004, .69), np.clip(rough, .141, .968), relief


def slate(size, elevation, seed):
    """Dark film, pale mineral seams and lichen use the same height relative to the water."""
    if elevation.shape != (size, size) or not np.isfinite(elevation).all():
        raise ValueError("Invalid tide chart")
    rng = np.random.default_rng(seed)
    u, v = centre_grid(size, size)
    pocket = field(rng, u, v, 7, 6)
    stratum = field(rng, u, v, 13, 22)
    fault = field(rng, u, v, 21, 27)
    grain = field(rng, u, v, size // 3, size // 2)
    grains = rng.normal(0, .52, elevation.shape)
    clast = .53 * pocket + .324 * stratum + .236 * fault
    quartz = .47 * u + v + .082 * clast + .006 * grain
    seam = np.exp(-np.square(26 * np.sin(7.2 * quartz + 3 * pocket[0, 0])))
    cracks = np.exp(-np.square(39 * (stratum + .36 * fault + .026 * grain)))
    grit = .54 * grain + .46 * grains
    tone = 1.02 + .464 * clast + .183 * grit - .324 * cracks + .224 * seam
    rgb = rng.uniform(.57, 1.087) * np.array((.17, .163, .147))
    rgb += rng.uniform(-1., 1.) * np.array((.036, .009, -.021))
    base = tone[:, :, None] * rgb + seam[:, :, None] * (.164, .156, .114)
    high = smooth((elevation - .074) / .177)
    moss = high * smooth((pocket + .34 * stratum + .26 * grit - .285) / .309)
    damp = smooth((.086 - elevation + .023 * clast + .008 * grain) / .08)
    rim = np.exp(-np.square((elevation - .061 + .012 * clast + .004 * grit) * 99))
    base += moss[:, :, None] * ((.052, .109, .041) - base)
    base *= 1 - damp[:, :, None] * (.756, .697, .643)
    base += rim[:, :, None] * (.033, .021, .008)
    rough = .693 - .513 * damp + .051 * grit + .076 * clast + .117 * moss - .073 * seam
    relief = (.944 * stratum + .479 * pocket + .394 * grit + .205 * moss - .308 * cracks + .153 * seam)
    return np.clip(base, .003, .68), np.clip(rough, .105, .94), relief * (1 - .42 * damp)
