"""Exposed laths. The horizontal course alternates sides at the actual height of each crossing."""

import math

import numpy as np
from wanqing_daub import BREACHES
from wanqing_fibre import strand

PITCH = .22
ORIGIN = -1.98

# The bays outside the two openings are fully buried in the daub.
UPRIGHTS = (5, 6, 7, 8, 9, 15, 16, 17)
SIDES = 10
COURSES = (.153, .36, .891, 1.095, 1.33, 1.51, 1.647)
STAKE = "Wattle upright"
LATH = "Snapped lath"


def frame(z):
    t = (z - .002) / 2.578
    return ORIGIN + .034 * t, 1.611 + .006 * t


def poles():
    z = np.linspace(.002, 2.58, 9)
    left, y = frame(z)
    for i in UPRIGHTS:
        radius = .0131 + .00051 * np.cos(7.9 * z + i)
        yield np.column_stack((left + PITCH * i, y, z)), radius


def strips():
    """Keep the broken ends inside the openings. Bed the opposite ends in solid clay."""
    rng = np.random.default_rng(670)
    # Leave 155 mm of bearing beyond each nominal break, clear of the corner post.
    bearing = .155
    upper, lower = BREACHES
    for row, height in enumerate(COURSES):
        opening = lower if row < 2 else upper
        pivot = opening.centre[0] + rng.uniform(-.082, .085)
        for side in (-1, 1):
            start = opening.centre[0] + side * (opening.radius[0] + bearing)
            end = pivot + side * rng.uniform(.061, .138)
            x = np.linspace(start, end, 1 + math.ceil(abs(start - end) / .021))
            t = np.linspace(0., 1., len(x))
            z = height + rng.uniform(-.063, .007) * t + .006 * np.sin(5.8 * x + row)
            left, axis = frame(z)
            y = axis + .0265 * np.cos(np.pi * ((x - left) / PITCH + row))
            radius = (.0103 - .00047 * np.sin(16.7 * x + row)) * (1 - .119 * t ** 4)
            yield np.column_stack((x, y, z)), radius


def weave(root):
    for i, (axis, widths) in enumerate(poles()):
        strand(root, STAKE, axis, widths, "Rush fibre", i * .379, count=SIDES, guide=(0, 1, 0))
    for i, (axis, widths) in enumerate(strips()):
        strand(root, LATH, axis, widths, "Waterlogged reed", i * .379, count=SIDES, split=True)
