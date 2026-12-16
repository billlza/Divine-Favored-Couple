"""Author the vein, wax and pigment channels together on one folded-leaf UV layout."""

import sys
from pathlib import Path

import numpy as np

NAME = "pingxi_verge"
UV = "Leaf veins"
PIN = "Attachment to stem"
SPAN = (.295, .722, .4)
GUTTER = .072
# Two rows of narrow grasses, a row of low herbs and the shed leaves on the road.
PALETTE = np.array([
    (.059, .111, .025), (.090, .129, .039), (.123, .153, .042), (.102, .155, .055),
    (.083, .11, .043), (.164, .147, .044), (.188, .173, .061), (.235, .18, .068),
    (.059, .112, .037), (.104, .152, .042), (.073, .122, .032), (.152, .157, .043),
    (.202, .096, .021), (.149, .071, .018), (.129, .112, .029), (.191, .128, .035),
])


def tile(index):
    from landscape import noise, smooth
    from pingxi_tiles import SIZE

    seed = 795 + 17 * index
    grid = (np.arange(SIZE // 4) + .5) / (SIZE // 4)
    local = np.clip((grid - GUTTER) / (1 - 2 * GUTTER), 0, 1)
    x, y = np.meshgrid(2 * local - 1, local)
    x += .024 * np.sin(13 * y + index) + .007 * np.cos(19 * y)
    granular = noise(x, y, .013, seed)
    cloud = noise(x, y, .179, seed + 1) + .48 * noise(x, y, .041, seed + 2)
    midrib = np.exp(-(x / (.040 + .02 * (1 - y)))**2)
    edge = smooth(.86, .993, np.abs(x) + .026 * granular)
    if index < 8:
        # Parallel ridges thin out toward the edges of the grass.
        lines = np.sin(48 * x + 2 * y + .53 * cloud) + .4 * np.sin(105 * x - y)
        branch = .48 * lines + .46 * np.exp(-np.square(lines * 2.9))
        vein = .69 * midrib + .312 * branch
    else:
        # Branching veins leave the raised ridge and curve toward the tip.
        run = y - .219 * np.abs(x) + .063 * x**2 + .009 * cloud - .024 * np.tanh(13 * x)
        crossing = 2 * np.pi * (6.4 + .21 * index) * (run + .17 * y**2)
        ribs = np.exp(-np.square(5.24 * np.sin(.5 * crossing)))
        veins = np.exp(-np.square(2.49 * np.sin(61 * x + 12 * run + 3 * cloud)))
        vein = .93 * midrib + (.48 * ribs + .141 * veins) * (1 - .62 * x**2)
    curl = .6 + .29 * np.cos(4.7 * x + 1.2 * cloud)
    scorch = smooth(.38, .91, cloud + .166 * granular) * (.97 if index >= 12 else .61)
    dry = smooth(.71, .98, y + .27 * cloud) * .63 + .34 * edge + scorch
    stain = smooth(.49, .91, granular) * smooth(.18, .78, cloud)
    shade = (.42 + .66 * smooth(.013, .51, y)) * (.81 + .31 * curl + .22 * cloud + .115 * granular)
    rgb = PALETTE[index] * (shade * (1 - .48 * stain))[:, :, None]
    rgb += dry[:, :, None] * (.073, .022, .006) + vein[:, :, None] * (.087, .070, .019)
    wax = .346 + .24 * dry + .063 * granular + .07 * cloud - .105 * vein
    relief = .31 + .33 * vein + .26 * curl + .03 * granular - .12 * stain - .05 * edge
    return np.dstack((np.clip(rgb, .002, .85), np.clip(wax, .12, .92), np.clip(relief, .01, .99)))


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from build_pingxi import configure_paths

    configure_paths()
    from pingxi_tiles import bake

    atlas = np.vstack([np.hstack([tile(row * 4 + col) for col in range(4)]) for row in range(4)])
    bake(Path(sys.argv[sys.argv.index("--") + 1]).resolve(), NAME, atlas, Path(__file__).name)
