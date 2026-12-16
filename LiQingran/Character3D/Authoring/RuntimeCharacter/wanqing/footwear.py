"""Close the gap between the standing H shoe and the moving calf with a continuous stocking."""

import numpy as np
from lib import garments, skinning
from lib.paths import require

from . import folds
from .geometry import unit
from .loom import smooth
from .mending import Needlework

STITCHES = 64
WELT = garments.DRAWN.shoe[1] - garments.SOLE_ROWS - 1


def panels(points, binding, previous):
    """Use the same smooth field for both pleated layers, their piping and the dangling sash."""
    names = binding.names
    x, y, height = (points + binding.origin).T
    dy = y * y
    share = dy / (dy + .35 * x * x)
    free = smooth(.903, .681, height)
    weights = previous.dense(len(names))
    # Keep the original fit above the hip. The walk's thighs and panels rotate
    # far enough that even the small inherited weights on the waistband would pull.
    for name in ("thigh_L", "thigh_R", "skirt_0", "skirt_1", "skirt_2", "skirt_3", "sash_0", "sash_1"):
        slot = names.index(name)
        weights[:, names.index("root")] += weights[:, slot]
        weights[:, slot] = 0
    weights *= 1 - free[:, None]
    for index, mask in enumerate((x >= 0, x < 0, y <= 0, y > 0)):
        weights[mask, names.index(f"skirt_{index}")] = free[mask] * (1 - share[mask] if index < 2 else share[mask])
    return skinning.Influences.strongest(weights)


def stocking(opening, ankle, floor):
    """Rows run from the instep to the upper thigh. Keep the last cuff row coincident with the shoe."""
    theta = np.arctan2(opening[:, 0] - ankle[0], ankle[1] - opening[:, 1])
    rows, bands = [], []
    # Height above ground, half-width, depth and front-to-back centre in metres.
    levels = (
        (.093, .026, .036, -.003), (.101, .027, .036, -.002), (.104, .029, .038, -.001),
        (.108, .029, .038, 0), (.113, .028, .038, .001), (.119, .030, .039, .001),
        (.126, .029, .037, .002), (.143, .029, .036, .002), (.166, .031, .038, .003),
        (.177, .033, .040, .003), (.181, .035, .041, .003), (.184, .036, .041, .003),
        (.193, .036, .042, .003), (.197, .034, .040, .002), (.209, .036, .042, .003),
        (.240, .041, .046, .003), (.300, .046, .052, .002), (.355, .048, .054, .001),
        (.418, .045, .050, -.008), (.463, .043, .046, -.013), (.489, .043, .047, -.018),
        (.510, .044, .048, -.018), (.535, .046, .050, -.015), (.561, .049, .054, -.012),
        (.598, .053, .059, -.010), (.646, .057, .064, -.007), (.719, .062, .069, -.006),
    )
    for i, (h, width, depth, centre) in enumerate(levels):
        pleat = (.0011 + .0012 * smooth(.195, .245, h)) * np.sin(9 * theta + 12 * h)
        x = ankle[0] + (width + pleat) * np.sin(theta)
        y = centre - (depth + pleat) * np.cos(theta)
        z = h + floor + .0012 * np.cos(4 * theta + 21 * h)
        rows.append(np.stack((x, y, z), axis=1))
        cloth = "ShirtBand" if i in (0, 2, 4, 10, 12) else ("Skirt" if i > 12 else "Shirt")
        bands.append(garments.MATERIALS.index(cloth))
    return np.array(rows)[::-1], np.array(bands)[::-1]


def resample(source):
    """Split the 48 bearings between instep and sole. Equal angles alone leave a
    42 mm edge across the toes, while equal distances bunch up on the ankle.
    """
    columns = source.shape[1]
    steps = np.linalg.norm(np.roll(source[WELT], -1, axis=0) - source[WELT], axis=1)
    run = .42 / columns + .58 * steps / steps.sum()
    edge = np.r_[0., np.cumsum(run)]
    along = np.interp(np.arange(columns // 2) * 2 / columns, edge, np.arange(columns + 1))
    i = along.astype(int)
    return source[:, i] + (source[:, (i + 1) % columns] - source[:, i]) * (along - i)[None, :, None]


def vamp(shoe, centre):
    """Round the silk over the toes and turn the two sides into a central seam.

    Fit in the shoe's own frame before the ankle is moved onto the game
    skeleton. The sole, the instep opening and the last four rows of
    the sewn welt remain on the measured foot.
    """
    top = shoe[:WELT - 4]
    toe = np.argmin(shoe[WELT, :, 1])
    column = np.arange(shoe.shape[1])
    step = np.minimum(abs(column - toe), len(column) - abs(column - toe))
    # Concentrate a pair of samples on either side of the seam. Move whole
    # courses toward the centre so the row never changes winding.
    height = top[:, :, 2] - centre[2]
    along = centre[1] - top[:, :, 1]
    free = smooth(.061, .122, along) * smooth(.0169, .026, height)
    gather = .762 * np.exp(-((step - 1.) / 1.26)**2) * free
    top += gather[:, :, None] * (top[:, toe:toe + 1] - top)
    # Tension from the welt holds a slight dome across the toe box.
    breadth = (top[:, :, 0] - top[:, toe:toe + 1, 0]) / .037
    rise = .00467 * np.exp(-breadth**2) - .00091 * (step == 0)
    top[:, :, 2] += free * rise
    top[:, :, 1] += .0053 * smooth(.088, .169, along) * smooth(.016, .029, height)
    folds.check_panels(shoe[:WELT + 1], "shoe upper")


def upper_uv(piece, uv):
    """Lay the warp across the toe. Extend outwards down the sides so the vertical
    wall of the shoe does not sample a single row or shear with the ankle seam.
    """
    corners = np.repeat(piece.material == garments.MATERIALS.index("Shoe"), np.diff(piece.starts))
    p = piece.points[piece.corners[corners]] - piece.points[-1]
    down = garments.SHOE_TOP[1] - p[:, 2]
    uv[corners] = (p[:, :2] + .78 * down[:, None] * unit(p[:, :2])) / .136


def backstitch(piece, collection, binding, material):
    """The stitched binding sits above the sole. Use the same needle as the coat repairs."""
    columns = garments.DRAWN.shoe[0] // 2
    count = garments.DRAWN.shoe[1] + garments.SOLE_RINGS - 1
    rings = piece.points[:-1].reshape(-1, columns, 3)[-count:, ::-1]
    needle = Needlework(rings)
    # Space the stitches by length, so that the toes and heel have the same stitch pitch.
    path = rings[WELT - 3]
    steps = np.linalg.norm(np.roll(path, -1, axis=0) - path, axis=1)
    way = np.r_[0., np.cumsum(steps)]
    rows = WELT - np.array([2.39, 2.95, 3.47])
    for index in range(STITCHES):
        at = (index + np.array([.12, .46, .79])) * (way[-1] / STITCHES)
        cols = np.interp(at, way, np.arange(columns + 1))
        needle.stitch(rows, cols, np.array([-.00092, .00046, -.00092]), .00047, slot=0)
    seam, _ = needle.piece("Tailored " + piece.name + " backstitch", collection, [material])
    binding.attach(seam, "innerRobe", "foot_" + piece.name[-1])


def cut(piece, binding):
    """Resample round the shoe, preserving each longitudinal section from the toe to the sole."""
    side = piece.name[-1]
    count, height = garments.DRAWN.shoe
    require(side in ("L", "R") and count == 96, f"Unknown walking shoe {piece.name}")
    shoe = resample(piece.points[:-1].reshape(-1, count, 3))
    panels = piece.material[:-count].reshape(-1, count)
    require(np.all(panels == panels[:, :1]), f"Unexpected shoe panels on {piece.name}")
    materials = panels[:, ::2].copy()
    # White upper, pale folded binding, fine cord and a laminated cloth sole.
    materials[0] = garments.MATERIALS.index("Shirt")
    materials[WELT - 5:WELT - 1] = garments.MATERIALS.index("ShirtBand")
    materials[WELT - 1] = garments.MATERIALS.index("ShoeSole")
    materials[WELT] = garments.MATERIALS.index("Skirt")
    materials[WELT + 1] = garments.MATERIALS.index("Shirt")
    floor = piece.points[-1, 2]
    foot = "foot_" + side
    joint = np.asarray(binding.rig.data.bones[foot].head_local)
    centre = piece.points[-1].copy()
    vamp(shoe, centre)
    # The original portrait stands wider than the metre rig. Move the entire shoe,
    # including the cap, so the opening lies over the ankle in the game skeleton.
    shift = joint[0] - centre[0]
    shoe[:, :, 0] += shift
    centre[0] += shift
    legs, bands = stocking(shoe[0], centre, floor)
    rings = np.concatenate((legs, shoe))
    columns = rings.shape[1]
    panels = np.concatenate((np.broadcast_to(bands[:, None], (len(bands), columns)), materials))
    require(len(shoe) == height + garments.SOLE_RINGS - 1, "Missing sole rows")
    base = garments.grid(piece.name, rings, panels)
    first = (len(rings) - 1) * columns
    result = garments.capped(base, first + np.arange(columns), centre, base.uv[base.corners == first][0],
                             garments.MATERIALS.index("ShoeSole"))
    z = result.points[:, 2] - floor
    thigh = smooth(.437, .572, z)
    anchor = 1 - smooth(.089, .162, z)
    weights = np.zeros((len(z), len(binding.names)))
    weights[:, binding.names.index(foot)] = anchor
    weights[:, binding.names.index("calf_" + side)] = 1 - anchor - thigh
    weights[:, binding.names.index("thigh_" + side)] = thigh
    return result, skinning.Influences.strongest(weights)
