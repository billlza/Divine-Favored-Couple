"""Pack the visible layer of steamed rice on the bowl, in millimetres in plan view."""

from typing import NamedTuple

import numpy as np

COUNT = 1178
RADIUS = 73.6
CLEARANCE = .045
TOLERANCE = .019
# Position of the underside of the first mouthful, in the bowl's local frame.
PICKUP = (-38.25, 26.71)


class Kernels(NamedTuple):
    centre: np.ndarray
    axis: np.ndarray
    half: np.ndarray
    radius: np.ndarray


def dot(a, b):
    return np.sum(a * b, axis=-1)


def separation(delta, a, b):
    """Separation of line segments with half vectors a and b; round ends are added separately.

    The Minkowski difference is a parallelogram. Its closest boundary is on
    one of the two edge directions or at one of the four endpoint differences.
    """
    across = np.stack((a, b), axis=1)[:, :, ::-1] * (1, -1)
    ends = np.stack([delta + i * a + j * b for i in (-1, 1) for j in (-1, 1)], axis=1)
    axes = np.concatenate((across, ends), axis=1)
    length = np.linalg.norm(axes, axis=2)
    axes /= np.where(length > 1.e-9, length, 1)[..., None]
    offset = dot(delta[:, None], axes)
    gaps = np.abs(offset) - np.abs(dot(a[:, None], axes)) - np.abs(dot(b[:, None], axes))
    gaps[length <= 1.e-9] = -np.inf
    best = np.arange(len(a)), gaps.argmax(axis=1)
    direction = axes[best] * np.where(offset[best] < 0, -1., 1.)[:, None]
    return gaps[best], direction


def settle(kernels):
    """Separate overlapping projected capsules, keeping one kernel under the chopsticks."""
    centre, axis, half, radius = kernels
    rod = (half - radius)[:, None] * axis
    pairs = np.triu_indices(len(centre), k=1)
    bound = half[pairs[0]] + half[pairs[1]] + CLEARANCE
    first, second = pairs
    # The neighbour list stays conservative while both endpoints move less than the reserve.
    reserve = 1.25
    reference = None
    for _ in range(360):
        if reference is None or np.max(np.linalg.norm(centre - reference, axis=1)) > reserve:
            reference = centre.copy()
            candidate = np.linalg.norm(centre[first] - centre[second], axis=1) < bound + 2 * reserve
            left, right = first[candidate], second[candidate]
        delta = centre[right] - centre[left]
        close = np.linalg.norm(delta, axis=1) < half[left] + half[right] + CLEARANCE
        i, j = left[close], right[close]
        gap, normal = separation(delta[close], rod[i], rod[j])
        overlap = np.maximum(0., radius[i] + radius[j] + CLEARANCE - gap)
        ends = centre + rod * np.where(dot(centre, rod) >= 0., 1., -1.)[:, None]
        radial = np.linalg.norm(ends, axis=1)
        outside = np.maximum(0., radial + radius - RADIUS)
        if max(outside.max(), overlap.max(initial=0.)) < TOLERANCE:
            return
        push = normal * overlap[:, None] * .41
        shift = -.78 * ends * (outside / radial)[:, None]
        np.add.at(shift, i, -push)
        np.add.at(shift, j, push)
        centre[1:] += shift[1:]

        # End contacts turn a grain about its centre, while forces against
        # the long flank should have very little leverage. Move both ends
        # through the same angle and rebuild the capsule without stretching it.
        turn = np.zeros(len(centre))
        slope = axis[:, ::-1] * (1., -1.)
        for side in (i, j):
            lever = np.clip(dot(axis[side], normal) * 11., -1., 1.)
            np.add.at(turn, side, lever * dot(slope[side], normal) * overlap)
        axis -= np.clip(.18 * turn, -.14, .14)[:, None] * slope
        axis /= np.linalg.norm(axis, axis=1)[:, None]
        rod = (half - radius)[:, None] * axis
    raise ValueError(f"Rice could not settle: {overlap.max():.3f} mm overlap at the last pass")


def layout():
    rng = np.random.default_rng(4421)
    index = np.arange(COUNT)
    angle = index * np.pi * (3 - np.sqrt(5))
    distance = (RADIUS - 1.) * np.sqrt((index + .5) / COUNT)
    centres = distance[:, None] * np.column_stack((np.cos(angle), np.sin(angle)))
    centres += rng.uniform(-.58, .58, centres.shape)
    nearest = np.argmin(np.linalg.norm(centres - PICKUP, axis=1))
    centres[0], centres[nearest] = PICKUP, centres[0].copy()
    x, y = centres.T
    direction = (.89 * np.sin(.114 * x - .072 * y) + .85 * np.cos(.173 * y + .105 * x)
                 + rng.normal(0., .64, COUNT))
    axis = np.column_stack((np.cos(direction), np.sin(direction)))
    grains = Kernels(centres, axis, rng.uniform(2.34, 3.04, COUNT), rng.uniform(.96, 1.13, COUNT))
    settle(grains)
    return grains
