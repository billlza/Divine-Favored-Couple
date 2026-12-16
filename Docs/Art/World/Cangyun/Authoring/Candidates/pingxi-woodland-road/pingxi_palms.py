"""One hand atlas shared by the adults at the eaves. The six palms keep their own skin tones."""

import sys
from pathlib import Path

import numpy as np

NAME = "pingxi_palms"
UV = "Palm in metres"
SPAN = (.36, .36, .36)
RELIEF = .00054


def pigment():
    """Use the same neutral hand, creases and seams as the opening, with an outdoor finish."""
    from hand_surface import fields
    from hand_topology import hand_source
    from pingxi_tiles import SIZE

    skin = fields(hand_source(), (.673, .49, .392), SIZE)
    colour = np.clip(skin[:, :, :3], 0., 1.)
    linear = np.where(colour < .04045, colour / 12.92, ((colour + .055) / 1.055) ** 2.4)
    height = .53 + 1.31 * skin[:, :, 3] / (1000 * RELIEF)
    # The walk shader unfolds the baked scalar into the range .47 to .93.
    roughness = (skin[:, :, 4] + .037 - .47) / .46
    return np.dstack((linear, np.clip(roughness, 0., 1.), np.clip(height, 0., 1.)))


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from build_pingxi import configure_paths
    from townsfolk.prepare import WORKSHOP

    configure_paths()
    sys.path.insert(0, str(WORKSHOP))
    from pingxi_tiles import bake

    bake(Path(sys.argv[sys.argv.index("--") + 1]).resolve(), NAME, pigment(), Path(__file__).name)
