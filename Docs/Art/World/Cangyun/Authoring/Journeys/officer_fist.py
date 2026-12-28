"""Closed hand from the same porter fitting used by the other officers.
The palm is in the measured X/Y/Z metacarpal frame. Each flexion maps
one link into the new frame of the preceding link. Only skin near a
knuckle receives a blend of the two rotations."""

import numpy as np
from mathutils import Vector
from townsfolk.fitting_math import phalanges, smooth, unit

from company import fittings
from geometry import Model


def knuckle_frame(normal, thumb):
    lateral = np.array([1.0, 0.0, 0.0]) if not thumb else np.array([0.0, 0.0, 1.0])
    across = unit(lateral - (lateral @ normal) * normal)
    return np.array([across, np.cross(normal, across), normal])


def folded(points, joints, angles, splay):
    new = np.zeros_like(points)
    nearest, shares = phalanges(points, joints)
    for i, chain in enumerate(joints):
        axis = unit(chain[-1] - chain[0])
        source = chain[0]
        advance = (points - source) @ axis
        target = source.copy()
        mapped = points.copy()
        for k in range(3):
            a, b = chain[k : k + 2]
            base = unit(b - a)
            alpha = angles[i][k]
            ray = unit(np.array([splay[i][k], np.sin(alpha), np.cos(alpha)]))
            neutral = knuckle_frame(base, i == 0)
            final = knuckle_frame(ray, i == 0)
            goal = (points - a) @ neutral.T @ final + target
            blend = smooth(-0.017, 0.019, advance - (a - source) @ axis)
            mapped += blend[:, None] * (goal - mapped)
            target = target + ray * np.linalg.norm(b - a)
        new += mapped * shares[:, i, None]
    return new, nearest


def fist_fit(*, release=0.0):
    spec = fittings("porter")
    angles = (
        (0.583, 1.163, 1.17),
        (1.247, 2.613, 3.53),
        (1.33, 2.64, 3.57),
        (1.307, 2.631, 3.481),
        (1.29, 2.57, 3.49),
    )
    spreads = (
        (1.21, -0.119, -4.37),
        (0.017, 0.031, 0.011),
        (-0.021, -0.063, -0.031),
        (-0.117, -0.061, -0.031),
        (-0.149, -0.071, -0.057),
    )
    if not 0 <= release <= 1:
        raise ValueError("Release must be a fraction of the closing stroke")
    if release:
        # Recover a relaxed fist by unrolling each joint in its own frame.
        # The last joint has accumulated the turn of both preceding links.
        slack = np.array((0.213, 0.491, 0.717))
        angles = np.asarray(angles) - release * np.vstack((slack * 0.37, np.tile(slack, (4, 1))))
    shape, nearest = folded(spec["hand"], spec["knuckles"], angles, spreads)
    f = spec["fingers"]
    start = f.ravel()
    end = np.roll(f, -1, axis=1).ravel()
    neighbourhood = np.concatenate((start, end))
    linked = np.concatenate((end, start))
    valence = np.bincount(neighbourhood)
    weight = smooth(0.039, 0.093, spec["hand"][:, 2]) * 0.63
    for _ in range(5):
        centre = np.stack([np.bincount(neighbourhood, shape[linked, k]) / valence for k in range(3)], axis=1)
        shape += weight[:, None] * (centre - shape)
    return shape, nearest


def fist(name, side, *, release=0.0):
    shape, _ = fist_fit(release=release)
    m = Model(name + " | palm")
    for x, y, z in shape:
        m.point(Vector((y, 0.022 - z, -side * x)))
    for face in fittings("porter")["fingers"]:
        m.smooth.append(len(m.faces))
        m.face("tanned", *(face if side > 0 else face[::-1]))
    return m
