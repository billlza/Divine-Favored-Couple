"""The openings and mounting seams stay fixed as the damp fabric gathers at the joints."""
import numpy as np

from . import folds
from .loom import smooth

SKIRT_COLUMNS = 156


def gather(grid, tension):
    """Move a damp panel along its normals, allowing less loft at compressed edges."""
    from .geometry import unit

    if grid.shape != (*tension.shape, 3) or tension.ndim != 2 or not np.isfinite(tension).all():
        raise ValueError("Invalid pressure across wet cloth")
    lateral = np.roll(grid, -1, axis=1) - np.roll(grid, 1, axis=1)
    along = np.gradient(grid, axis=0)
    face = unit(np.cross(lateral, along))
    allowance = .91 * np.linalg.norm(along, axis=2)
    height = allowance * np.tanh(tension / allowance)
    offset = face * height[..., None]
    folds.ease(grid, offset, tension != 0.)
    folds.check_facing(grid, grid + offset)
    grid += offset


def elbow(rows, inner, phase):
    """Tension along the set-in sleeve, from the fixed cap to the turned edge."""
    row = np.linspace(0., 50., rows)[:, None]
    theta = phase[None, :]
    side = np.sin(theta)
    bend = .5 + .5 * inner[None, :]
    crest = .0041 * np.sin(6. * theta + .8 * side + .091 * row)
    crest += .0014 * np.cos(10. * theta - .16 * row)
    crest *= smooth(6., 12., row) * smooth(23., 15., row)
    # A diagonal furrow fans out from the inner arm.
    pull = row + 3.6 * np.cos(theta + .21) - 3.4 * side
    high = .012 * folds.pin((pull - 17.8) / 1.48) * (.59 + .41 * bend)
    high += .0088 * folds.pin((pull - 21.4 - 1.55 * np.cos(2. * theta)) / 1.63)
    # Compression turns across the underside of the elbow.
    ring = row - 2.5 * np.sin(theta - .46) - 1.65 * np.cos(2. * theta + .76)
    joint = folds.pin((ring - 25.2) / 1.38)
    joint += .76 * folds.pin((ring - 29.9 + 1.12 * side) / 1.51)
    joint *= .009 + .012 * bend
    # The wrist turns towards the hip, biasing these creases the other way.
    lower = .0045 * np.sin(5. * theta + 1.31 * side - .26 * row) * smooth(25., 37., row)
    lower += .0132 * folds.pin((row - 36.5 - 3.3 * np.cos(theta - .83)) / 1.50)
    release = smooth(7., 11., row) * smooth(45., 38., row)
    return crest + (high + joint + lower) * release


def knees(rows, theta):
    """Leave the part between the palms relaxed so both hands touch the same cloth."""
    row = np.linspace(0., 61., rows)[:, None]
    angle = theta[None, :]
    side, front = np.sin(angle), np.cos(angle)
    # Bias lines leave the high point of each knee and fall towards the hands.
    spread = 1. - front
    bias = np.cos(3 * angle - .06 * row)
    cuff = folds.pin((row - 11.4 - 3.5 * bias - 4.7 * spread - 2.6 * side) / 1.85)
    cuff += .64 * folds.pin((row - 15.7 + 1.65 * bias - 5.8 * spread) / 1.72)
    knee = .008 * cuff + .0027 * np.sin(12. * angle + .21 * row + .91 * side)
    knee *= smooth(3., 11., row) * smooth(23., 16., row)
    # Long folds hang below the palms before the hem settles on the mat.
    slack = np.sin(10. * angle + .23 * row + 1.31 * np.sin(3. * angle))
    slack += .38 * np.sin(20. * angle - .18 * row + .72 * bias)
    settle = .0108 * folds.pin((row - 43. - 6.1 * side + 2.32 * bias) / 1.78)
    settle += .0063 * slack
    settle *= smooth(31., 40., row) * smooth(58., 51., row)
    return (knee + settle) * smooth(.23, .91, front)


def hem(rows, theta):
    """Press the uneven return a few courses up from the edge, leaving the edge itself still."""
    row = np.arange(rows)[:, None] - (rows - 1)
    bias = .39 * np.sin(11. * theta) + .46 * np.cos(5. * theta + .47)
    seam = folds.pin((row + 3. + bias) / 1.28)
    return .00269 * seam * smooth(-7., -4., row) * smooth(0., -1., row)
