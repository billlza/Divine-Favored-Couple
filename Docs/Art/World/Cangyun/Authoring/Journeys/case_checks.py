"""Checks for the fitted right palm. Distances in the model use metres."""

from itertools import product

import numpy as np

from company import fittings
from prop_contact import moving_meshes
from pull_checks import palm_join
from scalp_check import inspect_hair
from shaft_hand import finger_weights
from tomb_checks import arm, expect, sleeve


def pressing(scene, clip):
    case = "Keeper | sword case"

    def include(k):
        return k in (case, "Keeper", "Keeper | hem and shoes", "Keeper | beard") or k.startswith(
            "Keeper | arm "
        )

    ms, n = moving_meshes(scene, include, motion=clip)
    lid = ms[case]
    if n != 961 or lid.motion is not None:
        raise ValueError("The sword case should stand on its own")
    right, left = (arm(ms, "Keeper | arm " + s) for s in ("-1", "+1"))
    hand, _, _, wrist = right
    # Follow each initial point through subsequent movement. Finding
    # the nearest vertex every time would hide sliding along the lid.
    bind = fittings("porter")
    weights = finger_weights(bind["hand"], bind["knuckles"], bind["fingers"])
    stations = bind["hand"][:, 2]
    pads = [np.where((f > 0.95) & (stations > 0.067))[0] for f in weights.T]

    def distance(k):
        return lid.geometry.find_nearest(hand.points[k])[3]

    ids = [min(group, key=distance) for group in pads]
    start = hand.points[ids].copy()
    if len(ids) != 5 or np.ptp(start[:, 0]) < 0.091 or np.ptp(start[:, 1]) < 0.047:
        raise ValueError("A contact is missing or concentrated in the middle of the hand")
    worst, angles, drift = [], [], []
    for i in range(n):
        for piece in ms.values():
            piece.step(i)
            if piece is not lid:
                expect(piece, lid, i)
        for pair in (left, right):
            sleeve(ms, i, pair, "Keeper")
        for a, b in product(right, left):
            expect(a, b, i)
        expect(ms["Keeper | beard"], ms["Keeper"], i)
        angles.append(palm_join(hand, wrist, i))
        drift.append(np.linalg.norm(hand.points[ids] - start, axis=1).max())
        worst.append([distance(k) * 1000 for k in ids])
    gaps = np.asarray(worst)
    if not (0.48 < gaps.min() and gaps.max() < 0.67 and max(drift) < 0.000017 and max(angles) < 47):
        raise ValueError(
            f"Moving palm at the case: {gaps.min()} .. {gaps.max()} mm, slip {max(drift)}, wrist {max(angles)}"
        )
    print(
        f"Case | {n} poses, five pads {gaps.min():.3f}..{gaps.max():.3f} mm, travel {1000 * max(drift):.4f} mm, wrist {max(angles):.2f} degrees"
    )
    for actor in ("Keeper", "Chen"):
        inspect_hair(scene, clip, actor)
