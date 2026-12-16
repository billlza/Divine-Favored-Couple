"""Bundles of hollow, sun-cured reeds leaning against the front of each near house."""

import math

import numpy as np
from pingxi_stems import Stems, rings, wrap_cords
from townsfolk.forms import Cords, unit

LAYERS = (1, 6, 11, 16, 20)
BINDINGS = (.452, .958)
RADII = np.array([.154, .112])
# In metres per metre of rise. Keep the bundle's centre above the cut ends.
LEAN = np.array([-.109, .069])
TAPER = .148
GAUGE = .0095


def joints(low, high, rng):
    """Ring collars are thicker than the stem. Leave smooth lengths under the lashings."""
    level = low + rng.uniform(.102, .318)
    heights, widths, tones = [low], [1.], [.36]
    while level < high - .077:
        if all(abs(level - band) > .054 for band in BINDINGS):
            heights.extend(level + np.array([-.011, -.0034, 0., .0043, .011]))
            widths.extend((1., 1.087, 1.12, .993, 1.))
            tones.extend((.69, 1.16, 1.49, .44, 1.))
        level += rng.uniform(.238, .346)
    # The final two sections turn over the sawn edge and back into the stem.
    heights.extend((high - .024, high, high, high - .018))
    widths.extend((1., 1., .761, .761))
    tones.extend((1., 1.47, 1.61, .062))
    return np.array(heights), np.array(widths), np.array(tones)


def reed(stems, root, base_at, eaves, offset, outer, rng):
    drift = LEAN - TAPER * offset
    start = root[:2] + offset
    low = 0.
    for _ in range(3):
        low = base_at(*(start + drift * low)) - root[2] - .019
    # The foundation follows the road, but the verge rises up to the hill.
    # Measure usable height from this stem's own foot in the house frame.
    room = min(1.94, eaves - .14 - root[2] - low)
    high = low + rng.uniform(.717, 1.) * room
    if high <= BINDINGS[-1] + .083:
        raise ValueError("Insufficient height to lash the thatching below the eaves")
    z, collar, stain = joints(low, high, rng)
    radius = GAUGE * (1 - TAPER * z) * collar
    if not outer:
        radius *= rng.uniform(.74, .98)
    angle = rng.uniform(0., math.tau)
    across = np.array([math.cos(angle), math.sin(angle)])
    path = np.column_stack((start + drift * z[:, None], root[2] + z))
    sections = rings(path, radius[:, None] * np.r_[across, 0.], radius[:, None] * np.r_[-across[1], across[0], 0.])
    # Cut the rim on a slant, outside and inside on the same plane.
    sections[-3:-1, :, 2] += (sections[-3:-1, :, :2] - path[-3, :2]) @ rng.uniform(-.47, .47, 2)
    hue = np.array([.352, .213, .091]) * rng.uniform(.24, 1.29)
    stems.add(sections, stain[:, None, None] * hue, cut=True)


def binding(target, material, root, height, phase):
    """Two turns of three-ply cord, fitted to the outer layer at its actual height."""
    theta = (math.tau / 160) * np.arange(160)
    circle = np.column_stack((np.cos(theta), np.sin(theta)))
    outline = circle * RADII
    drift = LEAN - TAPER * outline
    # Lay the cord in the tangent plane of the inclined, tapering bundle.
    outward = unit(circle / RADII)
    normal = unit(np.column_stack((outward, -np.sum(outward * drift, axis=1))))
    tangent = np.column_stack((-outward[:, 1], outward[:, 0], np.zeros_like(theta)))
    up = np.cross(normal, tangent)
    cord = Cords(5)
    for turn in (-1, 1):
        z = height + .0077 * turn + .009 * np.sin(theta + phase) + .004 * np.cos(theta * 2 - phase)
        skin = outline + drift * z[:, None] + outward * (GAUGE * (1 - TAPER * z))[:, None]
        core = root + np.column_stack((skin, z)) + .00609 * normal
        for ply in range(3):
            twist = (17 * theta + phase + turn * .41 + ply * math.tau / 3)[:, None]
            line = core + .0035 * (normal * np.sin(twist) + up * np.cos(twist))
            cord.length(line, .00243, closed=True)
    wrap_cords(target, material, cord, "Twisted hemp around reeds", "sheaf_cord")


def reed_stack(target, m, x, base_at, eaves, seed):
    rng = np.random.default_rng(seed)
    # Set the foot 5 cm in from the drip line. The entire cut face of
    # every stem must stay sheltered, including the outside of the bundle.
    y = -.49
    root = np.array((x, y, base_at(x, y)))
    stems = Stems(seed)
    for layer, count in enumerate(LAYERS):
        fraction = layer / (len(LAYERS) - 1)
        for i in range(count):
            angle = math.tau * (i + .36 * layer + rng.uniform(-.064, .064)) / count
            offset = fraction * RADII * (math.cos(angle), math.sin(angle))
            reed(stems, root, base_at, eaves, offset, fraction == 1., rng)
    stems.emit("Reeds tied for thatching", target, m["wicker"], "sheaf")
    for height in BINDINGS:
        binding(target, m["wicker"], root, height, rng.uniform(0., math.tau))
