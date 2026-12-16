"""Standing measurements shared by the Blender studio and native bind-pose checks."""

import numpy as np

# H's s13 scalp-to-sole extent is 1.665126. The final fitted sole on both
# sides measures 1.665131 after packing. The pin and hair sit above the scalp.
HEIGHT_METRES = 1.69  # Chapter one
METRES_PER_UNIT = HEIGHT_METRES / 1.66513


def verify(heights, indices, parts):
    """Read Y-up rest positions. A shifted sole on just one foot must fail too."""
    def samples(prefix):
        chunks = [indices[part["indexStart"]:part["indexStart"] + part["indexCount"]]
                  for part in parts if part["id"].startswith(prefix)]
        if not chunks:
            raise ValueError(f"Missing stature landmark {prefix}")
        return heights[np.concatenate(chunks)]

    scalp = float(samples("Qingran complexion_").max())
    for side in "LR":
        floor = float(samples(f"Tailored shoe_{side}_").min())
        height = (scalp - floor) * METRES_PER_UNIT
        if not abs(height - HEIGHT_METRES) <= .00001:
            raise ValueError(f"Standing height from {side} sole is {height:.6f} m")
