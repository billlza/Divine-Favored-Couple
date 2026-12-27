"""Shared metric frame and digit flexion without a Blender scene dependency."""

import numpy as np


def unit(vectors):
    scale = np.linalg.norm(vectors, axis=-1, keepdims=True)
    if not np.isfinite(scale).all() or scale.min() < 1.0e-9:
        raise ValueError("Collapsed direction in a garment fitting")
    return vectors / scale


def smooth(low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def phalanges(points, joints):
    """Soft selection by distance to the three segments of each finger, never across a posed grip."""
    bones = np.diff(joints, axis=1)
    relative = points[:, None, None] - joints[None, :, :-1]
    fraction = np.sum(relative * bones, axis=3) / np.sum(bones * bones, axis=2)
    closest = relative - bones * np.clip(fraction[..., None], 0.0, 1.0)
    squared = np.sum(closest**2, axis=3).min(axis=2)
    nearest = squared.argmin(axis=1)
    weight = np.exp(-(squared - squared.min(axis=1, keepdims=True)) / 0.0047**2)
    return nearest, weight / weight.sum(axis=1, keepdims=True)


def bend(points, joints, angles, gather):
    """Flex about the basal joints. Roll the thumb around its oblique axis separately."""
    nearest, influence = phalanges(points, joints)
    result = points.copy()
    for i, chain in enumerate(joints):
        base = chain[0]
        along = unit(chain[-1] - base)
        offset = points - base
        weight = influence[:, i] * smooth(0.002, 0.034, offset @ along)
        x, y, z = offset.T
        # The neutral fingers fan out. Ease their lateral spread when holding a load.
        tilt = -np.arctan2(along[0], along[2]) * gather * (0.43 if i == 0 else 1.0)
        u = x * np.cos(tilt) + z * np.sin(tilt)
        v = z * np.cos(tilt) - x * np.sin(tilt)
        roll = angles[i]
        new = np.column_stack((u, y * np.cos(roll) + v * np.sin(roll), v * np.cos(roll) - y * np.sin(roll)))
        result += weight[:, None] * (new - offset)
    return result, nearest
