"""Hand-spun plain weave for the three patched coats. The scale is in metres."""

import sys
from pathlib import Path

import numpy as np

NAME = "pingxi_flax"
SPAN = (.362, .407, .36)
RELIEF = .00172


def yarns(x, count, rng):
    """A spun yarn narrows at intervals. Keep the same twist and dye through a repeat."""
    if count % 2:
        raise ValueError("A repeating plain weave needs an even number of yarns")
    position = x * count
    index = np.floor(position).astype(int)
    random = rng.uniform(-1., 1., (count, 2)).astype(np.float32)
    thickness, colour = random[index % count].transpose(2, 0, 1)
    centre = position - index - .5
    crown = np.sqrt(np.maximum(0., 1. - (centre / (.446 + .056 * thickness)) ** 2))
    return crown, colour, np.sin(np.pi * position)


def weave():
    from landscape import smooth
    from pingxi_tiles import SIZE, periodic

    rng = np.random.default_rng(1221)
    scale = (np.arange(SIZE, dtype=np.float32) + .5) / SIZE
    u, v = np.meshgrid(scale, scale)

    def mottling(size):
        return periodic(u, v, size, rng)

    # The long warp is pulled straighter than the weft. A raised warp passes over
    # one pick and under the next. Both directions share the same small creases.
    wave = mottling(7)
    ripples = mottling(26)
    wear = mottling(53) + .47 * mottling(174) + .21 * mottling(362)
    fibre = rng.normal(0., 1., u.shape).astype(np.float32)
    warp, dye_u, up = yarns(u + .00185 * wave + .00089 * ripples + .00034 * wear, 216, rng)
    pick, dye_v, over = yarns(v + .00357 * mottling(8) + .0011 * ripples + .0004 * wear, 204, rng)
    high = up * over
    pile = np.maximum(warp + .56 * high, pick - .56 * high)
    yarn_dye = .5 * (dye_u * (1 + high) + dye_v * (1 - high))

    # A fine raised lip borders the shallow crease left by folds during storage.
    a = np.pi * (8 * u - 3 * v + .263 * wave + .061 * ripples)
    roll = np.sin(a)
    ridge = np.exp(-((np.abs(roll) - .198) / .166)**2) - 1.12 * np.exp(-(roll / .112)**2)
    ridge *= smooth(-.52, .59, mottling(6) + .22 * wear)
    rubbed = smooth(.19, .97, .62 * wave + .55 * ripples + .59 * wear + .184 * fibre)
    dust = smooth(.18, 1., mottling(13) - .47 * wave + .31 * wear)
    intensity = (.288 + .087 * (pile - 1) + .044 * yarn_dye + .023 * fibre +
                 .043 * wave + .021 * ripples + .024 * wear + .042 * ridge)
    colour = intensity[..., None] * (1.103, .98, .827)
    colour += rubbed[..., None] * (.147, .153, .148) - dust[..., None] * (.054, .079, .084)
    height = .484 + .233 * (pile - 1) + .047 * fibre + .14 * ridge + .031 * wear - .081 * rubbed
    roughness = .71 - .099 * (pile - 1) + .072 * wear - .179 * rubbed + .158 * dust
    return np.clip(np.dstack((colour, roughness, height)), .006, .99)


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from build_pingxi import configure_paths

    configure_paths()
    from pingxi_tiles import bake

    bake(Path(sys.argv[sys.argv.index("--") + 1]).resolve(), NAME, weave(), Path(__file__).name)
