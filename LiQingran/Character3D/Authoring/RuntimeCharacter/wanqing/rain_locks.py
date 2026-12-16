"""The strongest clumps in the wet fringe, when she is still crouching on the mat."""

import numpy as np

from . import comb
from .hair_frames import direction
from .loom import smooth

NAME = "Storm Rain locks"
COLUMNS = 3
# Half width in millimetres. Each bank has two groups of four bundles.
WIDTHS = ((4.4, 6.2, 5.9, 4.9, 5.3, 3.7, 3.9, 4.2),
          (4.6, 6.4, 6.2, 3.3, 5.7, 4.6, 3.1, 4.6))
LOCKS = sum(map(len, WIDTHS))


def fallen(guides):
    """Thicken part of the wet comb. Each group retains its original root, bends and ragged ends."""
    if (guides.ndim != 6 or guides.shape[0] != 2 or guides.shape[1] < 2 or guides.shape[2:4] != (4, 4)
            or guides.shape[4] < 9 or guides.shape[-1] != 3 or not np.isfinite(guides).all()):
        raise ValueError("Invalid wet fringe layout")
    rows = guides.shape[-2]
    # Axes are side, length group, bundle, fibre, station and XYZ.
    # The two inner groups frame the eyes. Leave the other fibres free.
    selected = guides[:, :2].reshape(LOCKS, 4, rows, 3)
    line = selected.mean(axis=1)
    t = np.linspace(0., 1., rows)
    line += (selected[:, 1] - line) * smooth(.14, 0., t)[None, :, None]
    side = np.sign(line[:, 0, 0])[:, None]
    z = line[:, :, 2]
    phase = np.arange(len(line))[:, None] * 2.39
    drift = smooth(1.618, 1.553, z) * smooth(1.423, 1.493, z)
    central = np.tile([1., 1., .43, .2, 0., 0., 0., 0.], 2)[:, None]
    turn = np.sin(phase + 35. * (z - 1.548))
    wave = .0034 * np.sin(phase + 51. * (z - 1.55)) + .0012 * np.sin(.75 * phase + 103. * (z - 1.52))
    bend = .0018 * turn - side * central * .0067
    line[:, :, 0] += (wave + bend) * drift
    line[:, :, 1] -= drift * (.0033 + .0027 * central)
    # Tuck the emerging shaft below the top of the comb.
    line[:, :, 1] += .004 * smooth(1.647, 1.616, z) * smooth(1.561, 1.595, z)
    tangent = direction(np.gradient(line, axis=1))
    across = direction(np.cross(tangent, (0., 1., 0.)))
    depth = np.cross(tangent, across)
    width = np.asarray(WIDTHS).reshape(-1, 1)
    fullness = smooth(1.627, 1.561, z) * smooth(1.012, .591, t)
    spread = .000051 + width * .001 * fullness * (.87 + .133 * turn)
    lane = np.linspace(-1., 1., COLUMNS)
    outward = lane[:, None] * across[:, :, None] + .18 * (1. - lane[:, None] ** 2) * depth[:, :, None]
    points = line[:, :, None] + spread[:, :, None, None] * outward
    uv = np.stack([comb.lock_uv((i * 3 + 1) % comb.LANES, t, lane) for i in range(len(line))])
    return points, uv
