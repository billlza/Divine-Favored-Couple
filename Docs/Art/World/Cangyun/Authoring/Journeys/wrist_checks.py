"""Validate the exported knuckle line against the forearm between film ticks."""

import numpy as np
from clearance import frames
from company import fittings
from movement import FPS


def check_wrists(clip, palm, who, *, forearm):
    """Read the hand direction at the knuckles in the actual rest mesh.
    A fingertip can follow a strip while the wrist folds back on itself.
    """
    prefix = palm.name.removesuffix(" | palm")
    tracks = {b["name"]: b for b in clip["tracks"]}

    def path(endpoint):
        track = tracks[prefix + " | " + endpoint]
        rotate, move = frames(track)
        return rotate @ np.array(track["pivot"]) + move

    hinge = path("wrist")
    fore = hinge - path(forearm)
    source = fittings("porter")["hand"]
    if len(palm.rest) != len(source) or palm.motion is None:
        raise ValueError(f"{who}: missing fitted hand")
    row = (source[:, 2] >= 0.079) & (source[:, 2] < 0.095) & (np.abs(source[:, 0]) < 0.031)
    rotate, move = palm.motion
    forward = rotate @ palm.rest[row].mean(0) + move - hinge
    span = np.linalg.norm(fore, axis=1) * np.linalg.norm(forward, axis=1)
    if not np.all(span > 0.009):
        raise ValueError(f"{who}: collapsed forearm or palm")
    cosine = np.sum(fore * forward, axis=1) / span
    if cosine.min() < 0.5:
        raise ValueError(f"{who}: overextended wrist at {cosine.argmin()}/{2 * FPS}")
    return np.degrees(np.arccos(np.clip(cosine.min(), -1, 1)))
