"""Helix, antihelix and concha on the fitted head. The local frame is in millimetres."""

import numpy as np

from .loom import smooth
from .planes import falloff

# Local plane through the lobe, facing forward as well as out.
SPLAY = .633
COSINE = np.cos(SPLAY)
SINE = np.sin(SPLAY)


def _features(points):
    """Profile of a single ear, mirrored across the bridge before the expression is posed."""
    if points.ndim != 2 or points.shape[1] != 3 or not np.isfinite(points).all():
        raise ValueError("Invalid ear coordinates")
    # The skin bake includes the whole face and the neck. Evaluate these
    # narrow folds only over the two ears, on either side of their UV cuts.
    x, y, z = points.T
    select = (np.abs(x) > 55.) & (np.abs(x) < 94.) & (y > -32.) & (y < 10.) & (z > -11.) & (z < 36.)
    width, y, z = np.abs(x[select]), y[select], z[select]
    side = (width - 75.) * SINE + (y + 13.) * COSINE
    height = (width - 75.) * COSINE - (y + 13.) * SINE
    region = smooth(55., 64., width) * smooth(94., 88., width) * smooth(-32., -25., y) * smooth(10., 3., y)
    region *= smooth(-11., -2., z) * smooth(36., 29., z)
    # The rolled helix comes forward from behind the narrow groove.
    # The inner ridge forks just above the upper wall of the concha.
    groove = falloff(side - 14.5 + .018 * (z - 17.)**2, 2.45) * falloff(z - 14., 12.7)
    rim = falloff(z - 27. + .043 * (side - 6.3)**2, 2.79) * falloff(side - 5.2, 9.36)
    furrow = np.hypot(groove, rim) * smooth(-4.9, -1.6, height)
    arc = falloff(side - 8.34 + .026 * (z - 12.)**2, 2.83) * falloff(z - 11., 10.9)
    lower = falloff(z - 18.8 + .041 * (side - 2.)**2, 1.84) * falloff(side - 2., 6.85)
    upper = falloff(side - 8.4 + .64 * (z - 18.), 2.14) * falloff(z - 22.3, 5.05)
    ridge = np.sqrt(arc**2 + lower**2 + upper**2) * smooth(-6.1, -.753, height)
    hollow = falloff(side + 3.5, 9.0) * falloff(z - 10.1, 9.64) * smooth(-.83, -5.6, height)
    tragus = falloff(side + 12.5, 2.5) * falloff(z - 8.3, 3.93) * smooth(-3., .65, height)
    return select, region, furrow, ridge, hollow, tragus


def relief(points):
    """Roll both ridges away from the groove without moving the base of the earring."""
    select, region, furrow, ridge, hollow, tragus = _features(points * 1000.)
    amount = (.907 * ridge - .412 * furrow + .95 * tragus - .242 * hollow) * region
    lift = smooth(-.007, .001, points[select, 2]) * amount * .001
    offset = np.zeros_like(points)
    offset[select, 0] = np.sign(points[select, 0]) * COSINE * lift
    offset[select, 1] = -SINE * lift
    return offset


def shade(points, detail):
    """Carry the warmth inside the ear across both of the head's texture charts."""
    select, region, furrow, ridge, hollow, tragus = _features(points)
    blood = region * (.153 + .444 * furrow + .49 * hollow)
    detail[select, :3] -= blood[:, None] * (.791, .978, .971)
    detail[select, :3] += (region * (ridge + tragus))[:, None] * (.139, .096, .093)
    detail[select, 3] += region * (.026 * hollow - .021 * ridge)
