"""The turned end of the silk belt, outside the pleats beside the silver drop."""

import numpy as np

from .loom import smooth

PANELS = 60
HEM_CLEARANCE = .00052


def mounting(ring, across):
    """Find the lower edge beside the pendant on the wearer's left."""
    if ring.ndim != 2 or ring.shape[1] != 3 or not np.isfinite(ring).all() or not 3 <= across < len(ring):
        raise ValueError("Invalid waist ring")
    x, y, _ = ring.T
    centre = np.argmin(abs(np.arctan2(x, -.03 - y) - .682))
    index = (centre + np.arange(across) - across // 2) % len(ring)
    strip = ring[index]
    if not (np.all(strip[:, 0] > .055) and np.all(strip[:, 1] < -.076) and np.all(np.diff(strip[:, 0]) > 0)):
        raise ValueError("Silk end misses the free part of the belt")
    return index


def drape(seam, skirt, rows):
    """Pin the selvedge under the belt and turn the face of the satin out.

    Measure the support of each pleat ring along the current bearing of
    the hanging end. The ribbon clears the outermost flute as the bearing
    changes. There is no dependence on which way the camera faces.
    """
    if (seam.ndim != 2 or seam.shape[1] != 3 or len(seam) < 3 or rows < 12 or skirt.ndim != 3
            or len(skirt) < 2 or skirt.shape[1] < 3 or skirt.shape[2] != 3 or not np.isfinite(seam).all() or not np.isfinite(skirt).all()):
        raise ValueError("Invalid ribbon or skirt")
    centre = np.array([0., -.03])
    across = np.linspace(-1., 1., len(seam))
    progress = np.linspace(0., 1., rows)
    drop = .656 * progress
    start = seam.mean(0)
    height = start[2] - drop
    levels = skirt[:, :, 2].mean(axis=1)
    if not (np.all(np.diff(levels) < 0.) and levels[0] > height[0] and levels[-1] < height[-1]):
        raise ValueError("The skirt does not support this belt end")
    anchor = np.arctan2(start[0], centre[1] - start[1])
    angle = anchor + .452 * smooth(.0, .125, drop) - .123 * smooth(.17, .598, drop)
    angle += .038 * np.sin(9.7 * progress) * progress
    out = np.column_stack((np.sin(angle), -np.cos(angle)))
    tangent = np.column_stack((np.cos(angle), np.sin(angle)))
    support = ((skirt[:, :, :2] - centre) @ out.T).max(axis=1)
    radius = np.array([np.interp(h, levels[::-1], bounds[::-1])
                       for h, bounds in zip(height, support.T, strict=True)])
    radius += .011 + .009 * np.exp(-((drop - .046) / .087) ** 2)
    radius += .005 * progress * np.cos(8.33 * progress)
    # The ribbon turns over the hip and opens again below the hand.
    fold = .43 * np.exp(-((drop - .074) / .036) ** 2)
    roll = .304 + fold + .466 * smooth(.158, .635, drop) + .057 * np.sin(18.7 * progress)
    axis = np.cos(roll)[:, None] * tangent + np.sin(roll)[:, None] * out
    pos = centre + radius[:, None] * out
    u = across[None, :, None]
    field = pos[:, None] + .012 * u * axis[:, None]
    field += .0027 * (1 - u**2) * out[:, None]
    release = smooth(.0, .061, drop)[:, None, None]
    edge = seam[None, :, :2] + (HEM_CLEARANCE + .64 * drop)[:, None, None] * out[0]
    points = np.empty((rows, len(seam), 3))
    points[:, :, :2] = edge + (field - edge) * release
    points[:, :, 2] = height[:, None] + (seam[:, 2] - start[2]) * (1 - release[:, :, 0])
    points[:, :, 2] -= .007 * across * smooth(.52, .656, drop[:, None])
    return points


def retain_rows(count, runs, extra):
    """Use the denser samples around the bow for the folded portion of each tail."""
    if count < 4 or runs < 1 or extra < runs or extra % runs or count - extra // runs < count // 2:
        raise ValueError("Cannot share ribbon samples")
    # Free lengths have much less curvature. Remove rows there, retaining
    # both endpoints and the whole of the first turn beneath the loops.
    first = count // 4
    lower = np.linspace(first, count - 1, count - first - extra // runs)
    return np.concatenate((np.arange(first), np.rint(lower).astype(int)))


def in_wind(strip, amount, flare):
    """Bend consecutive sections around the draw of the wind, without stretching the cut."""
    if (strip.ndim != 3 or strip.shape[2] != 3 or min(strip.shape[:2]) < 3 or not np.isfinite(strip).all()
            or not np.isfinite((amount, flare)).all()):
        raise ValueError("Invalid silk strip")
    centre = strip.mean(axis=1)
    steps = np.diff(centre, axis=0)
    lengths = np.linalg.norm(steps, axis=1)
    if lengths.min() < 1.e-7:
        raise ValueError("Collapsed silk course")
    distance = np.r_[0., np.cumsum(lengths)]
    t = distance / distance[-1]
    leave = smooth(.138, .334, distance)
    angle = leave * amount * (.91 + .31 * np.sin(14.3 * t + 1.636 * amount))
    tilt = leave * flare * (.96 + .53 * np.sin(9.73 * t))

    def turn(points, sweep, pitch):
        x, y, z = np.moveaxis(points, -1, 0)
        u = x * np.cos(sweep) + z * np.sin(sweep)
        h = z * np.cos(sweep) - x * np.sin(sweep)
        w = y * np.cos(pitch) + h * np.sin(pitch)
        v = h * np.cos(pitch) - y * np.sin(pitch)
        return np.stack((u, w, v), axis=-1)

    path = turn(steps, angle[1:], tilt[1:])
    guide = centre + np.vstack((np.zeros(3), np.cumsum(path - steps, axis=0)))
    edge = turn(strip - centre[:, None], angle[:, None], tilt[:, None])
    return guide[:, None] + edge, leave
