"""Local wind response of the two sections of the raised outer sleeve."""

import math

import numpy as np

from .loom import smooth

# Fraction of a turn in the 24 s cycle. Silk takes a quarter second
# to carry a change of direction from the elbow to the far corner.
LAG = math.tau / 96.


def gust(phase):
    """Bend and twist in radians, continuous in both angle and speed at the loop."""
    bend = .099 * np.sin(6 * phase - 1.51) + .038 * np.sin(11 * phase + .44) + .035 * np.cos(3 * phase)
    twist = .024 * np.sin(6 * phase + .47) + .013 * np.sin(13 * phase)
    return bend, twist


def split(freedom, distance):
    """Share the existing wind weight along the diagonal from the elbow, in metres."""
    corner = freedom * smooth(.186, .566, distance)
    return freedom - corner, corner
