"""Pigment, grain and roughness of sun-dried reeds and split willow, with V along the stem."""

import sys
from pathlib import Path

import numpy as np

NAME = "pingxi_wicker"
UV = "Length of the culm"
TINT = "Seasoning"
SPAN = (.065, .817, .065)
RELIEF = .00076


def stripped(u, v):
    """Repeat both the individual fibres around U and the irregular wear along V."""
    from landscape import smooth
    from pingxi_tiles import periodic

    rng = np.random.default_rng(1727)
    # Wrap before warping. Adding a subtexel drift to 1 instead of 0 loses
    # significant bits, which the thinnest ridges amplify at the seam.
    u, v = np.broadcast_arrays(np.asarray(u, np.float32) % 1., np.asarray(v, np.float32) % 1.)

    def flecks(size, length):
        return periodic(u, (v * length) % 1., size, rng)

    def streaks(x, size):
        # A longitudinal fibre keeps its shade as it curves round a knot.
        dye = rng.uniform(-1, 1, size).astype(np.float32)
        lane = (x % 1.) * size
        index = np.floor(lane).astype(np.int32)
        t = lane - index
        return dye[index % size] + (dye[(index + 1) % size] - dye[index % size]) * (t * t * (3 - 2 * t))

    weather = flecks(6, 3)
    mottling = flecks(19, 5)
    dust = flecks(62, 9)
    across = u + .0067 * weather + .0011 * flecks(13, 2) + .00027 * dust
    ribs = streaks(across, 56)
    strands = streaks(across, 177)
    hairlines = streaks(across + .00043 * mottling, 389)
    split = smooth(.36, .93, .82 * strands - .35 * ribs - .22 * mottling + .14 * dust)
    polish = smooth(.16, .81, .64 * ribs + .44 * weather - .17 * dust)
    stain = smooth(.21, .89, .76 * weather + .48 * mottling + .22 * dust)
    light = .295 + .054 * ribs + .042 * strands + .024 * hairlines + .043 * mottling + .023 * dust
    light += .091 * polish - .135 * split - .089 * stain
    colour = light[..., None] * (1.03, .692, .331)
    colour += polish[..., None] * (.024, .041, .038) - stain[..., None] * (0., .021, .019)
    relief = .516 + .134 * ribs + .093 * strands + .049 * hairlines - .226 * split + .037 * dust
    # The intact raised ribs polish lengthwise. Exposed threads and the
    # inside of a split scatter the highlight, even in a dry patch.
    rough = (.566 + .067 * dust + .057 * mottling + .161 * split - .212 * polish + .087 * stain
             - .073 * ribs + .079 * strands + .054 * hairlines)
    return np.clip(np.stack((*np.moveaxis(colour, -1, 0), rough, relief), axis=-1), .003, .997)


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from build_pingxi import configure_paths

    configure_paths()
    from pingxi_tiles import SIZE, bake

    scale = (np.arange(SIZE, dtype=np.float32) + .5) / SIZE
    bake(Path(sys.argv[sys.argv.index("--") + 1]).resolve(), NAME, stripped(*np.meshgrid(scale, scale)), Path(__file__).name)
