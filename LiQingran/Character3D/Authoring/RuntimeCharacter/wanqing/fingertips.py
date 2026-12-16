"""Fit the soft pads to the six holes of the tapered flute in the held pose."""

import numpy as np

from .loom import smooth


def support(matrix, stops):
    """Return a pose-space corrective. The pipe's local +X faces the six stopping fingers."""
    stops = np.asarray(stops)
    if stops.shape != (6,) or not (np.diff(stops) > .016).all():
        raise ValueError("Expected six separate contact areas")
    basis = matrix[:3, :3]
    if not np.allclose(basis.T @ basis, np.eye(3), atol=1e-6):
        raise ValueError("Expected an unscaled bamboo tube")
    origin = matrix[:3, 3]

    def press(world):
        points = (world - origin) @ basis
        up, front, along = points.T
        radius = np.linalg.norm(points[:, :2], axis=1)
        if not np.all(radius > .007):
            raise ValueError("A finger enters the bore before fitting")
        # Seat the soft pad rather than the nail edge. Roll the end of the last
        # phalanx by six degrees, with a little lateral spread at the contact.
        offset = np.abs(along[:, None] - stops).min(axis=1)
        tip = smooth(.0005, .006, up)
        near = along < .5 * (stops[2] + stops[3])
        roll = np.where(near, -1., 1.) * np.deg2rad(6) * smooth(.012, .007, offset) * smooth(.026, .013, radius)
        roll += .13 * np.arctan2(front, up) * smooth(.011, .005, offset) * smooth(.019, .013, radius)
        angle = np.arctan2(front, up) + roll * tip
        area = smooth(.008, .004, offset) * smooth(.004, .007, radius * np.cos(angle))
        # Leave a small air gap for subdivision chords and the animated skin.
        bamboo = np.interp(along, [.065, .34], [.0091, .00865])
        change = .94 * (radius - bamboo - .000108) * smooth(.0175, .0121, radius) * area
        # The near thumb sits closer to the mouth, on the thicker end of the taper.
        underside = smooth(-.005, -.008, up) * smooth(.016, .010, radius)
        change += np.where(near, .00024, .00035) * underside
        contact = (radius - change)[:, None] * np.column_stack((np.cos(angle), np.sin(angle)))
        return world + (contact - points[:, :2]) @ basis[:, :2].T

    return press
