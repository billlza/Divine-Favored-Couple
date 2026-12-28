"""Independent observations in the game coordinate system."""

import numpy as np

from clearance import frames
from vision_checks import frame_distance, named, origins


def eye_travel(clip):
    tracks = named(clip, "Yue | swing ", ("Upper eyelid", "Lower eyelid"))
    neck = next(t for t in clip["tracks"] if t["name"] == "Yue | neck")
    face, _ = frames(neck)
    upper, _ = frames(tracks["Upper eyelid"])
    # Both sets rotate with the head. The initial pose is asleep.
    relative = np.einsum("nji,njk->nik", face[::2], upper[::2])
    return np.arccos(np.clip((np.trace(relative, axis1=1, axis2=2) - 1) / 2, -1.0, 1.0))


def dream(doc):
    clip = doc["motion"]
    lids = eye_travel(clip)
    if not (max(lids[:55]) < 0.001 and min(lids[65:72]) > 0.51 and min(lids[288:291]) < 0.091):
        raise ValueError("Yue must wake before recognising the figure and blink at contact")
    tracks = {t["name"]: t for t in clip["tracks"]}
    hand = origins(tracks["Yue | arm +1 | wrist"])
    face = origins(tracks["Yue | neck"])
    distance = np.linalg.norm(hand - face, axis=1)
    if min(distance[:219]) < 0.32 or min(distance[286:290]) > 0.21 or min(distance[399:]) < 0.31:
        raise ValueError("The hand must come away from the face")
    weights = np.asarray(doc["expression"]["weights"])
    if weights[:323].any() or weights[323:, 1].max() < 0.99:
        raise ValueError("Yue only laughs after withdrawing her hand")
    roots = named(clip, "Chen | nape ", map(str, range(9)))
    if any(np.max(np.ptp(v["samples"], axis=0)) < 0.03 for v in roots.values()):
        raise ValueError("Motion stopped at a grey lock")
    lens = np.asarray(doc["replays"][0]["samples"])
    if frame_distance(lens, hand)[286:291].max() > 0.87:
        raise ValueError("The palm leaves the frame during contact")
