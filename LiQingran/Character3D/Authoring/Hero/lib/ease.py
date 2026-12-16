"""The easing curve the hero scripts blend regions, weights and strand shapes with."""
import numpy as np


def smoothstep(values, low, high):
    """0 at ``low`` and 1 at ``high`` with no slope at either end; clamped outside. ``low`` may exceed ``high``."""
    t = np.clip((values - low) / (high - low), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)
