"""Local wind response of the two sections of the raised outer sleeve."""

import math

import numpy as np

from .loom import smooth

# Fraction of a turn in the 24 s cycle. Silk takes a quarter second
# to carry a change of direction from the elbow to the far corner.
LAG = math.tau / 96.


def gust(phase):
    """Bend and twist in radians, continuous in both angle and speed at the loop."""
    # A slow swell changes the force on successive lifts. The cloth
    # unwinds as the pressure falls. All frequencies close on a full turn.
    pressure = .976 + .143 * np.cos(phase - .84) - .071 * np.sin(2 * phase)
    bend = pressure * (.101 * np.sin(6 * phase - 1.51) + .026 * np.sin(11 * phase + .44))
    bend += .039 * np.cos(3 * phase)
    twist = .029 * np.sin(6 * phase + .47) + .012 * np.sin(13 * phase) + .008 * np.cos(phase - .4)
    return bend, twist


def split(freedom, distance):
    """Share the existing wind weight along the diagonal from the elbow, in metres."""
    corner = freedom * smooth(.186, .566, distance)
    return freedom - corner, corner
