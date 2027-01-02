"""Wind-scoured outcrops between the barge and the outer watersheds."""

from math import cos, sin, tau

import numpy as np
from mountains import value_noise


def summit(m, centre, axes, rng, *, resolution):
    """Loft the fluted wall into a rounded, asymmetrical summit.

    The last quarter of the rings covers the shoulder and crown. Draw
    the erosion field in Cartesian coordinates to close the 360° seam.
    All ledges continue around the cliff even where a gully cuts them.
    """
    x, y, z = centre
    rx, ry, drop = axes
    phase = rng.uniform(0, tau)
    lean = rng.uniform(-0.43, 0.43)
    bed = rng.uniform(0.97, 1.63)
    lattice = np.random.default_rng(rng.getrandbits(32)).uniform(-1., 1., (64, 64))
    angle = np.arange(resolution) * (tau / resolution)
    c, s = np.cos(angle), np.sin(angle)
    # Above the cloud line, spend the extra samples along the skyline.
    wall = np.linspace(0., 1., max(11, resolution // 2), endpoint=False)
    cap = np.linspace(0., np.pi / 2, max(6, resolution // 4), endpoint=False)
    shoulder = min(0.31, rx * 1.17 / drop)
    height = np.concatenate(((1 - shoulder) * (1 - (1 - wall)**1.37), 1 - shoulder * (1 - np.sin(cap))))
    width = np.concatenate((1.39 - 0.47 * wall, 0.92 * np.cos(cap)))
    h, w = height[:, None], width[:, None]

    def field(scale, shift):
        return value_noise(c * scale + h * shift + phase, s * scale - h * shift, lattice)

    fractures = abs(field(2.31, 0.73) + 0.31 * field(5.17, 0.93))
    fluting = 0.211 * field(1.43, 0.29) + 0.217 * fractures
    gullies = 0.179 * np.exp(-13.1 * fractures)
    beds = np.tanh(4.7 * np.sin(drop * bed * h + 0.87 * field(2.1, 0.13)))
    profile = 0.797 + fluting - gullies + 0.049 * beds + 0.034 * field(6.17, 8.11)
    span = w * np.maximum(profile, 0.413)
    u = x + rx * (span * c + (1 - h) * lean)
    v = y + ry * (span * s + (1 - h) * 0.13 * cos(phase))
    # Fold the upper beds as one continuous surface. The vertical offset
    # tends to zero at the centre, so no planar fan caps a distant peak.
    crown = 0.127 * np.cos(3 * angle + phase) + 0.093 * np.sin(5 * angle + 1.7 * phase)
    relief = rx * span * (crown + 0.207 * field(3.01, 0.31) + 0.053 * field(8.3, 0.77))
    altitude = z - drop * (1 - h) + relief

    start = len(m.faces)
    base = m.point((x + rx * lean, y + ry * 0.13 * cos(phase), z - drop - rx * 0.71))
    prev = None
    for row in np.stack((u, v, altitude), axis=2):
        ring = [m.point(p) for p in row]
        if prev is None:
            for j in range(resolution):
                m.face("ridge", base, ring[j], ring[j - 1])
        else:
            m.join("ridge", prev, ring)
        prev = ring
    top = m.point(centre)
    for j in range(resolution):
        m.face("ridge", top, prev[j - 1], prev[j])
    m.smooth.extend(range(start, len(m.faces)))


def spurs(m, x, y, z, width, rng):
    """Attached buttresses step down into the cloud in a broken arc."""
    phase = rng.uniform(0, tau)
    summit(m, (x, y, z), (width, 0.83 * width, 48), rng, resolution=44)
    for i in range(3):
        a = i * 2.41 + phase
        centre = (x + width * 0.793 * cos(a), y + width * 0.719 * sin(a), z - rng.uniform(2.77, 14.13))
        summit(m, centre, (width * 0.571, width * 0.477, 39), rng, resolution=24)
