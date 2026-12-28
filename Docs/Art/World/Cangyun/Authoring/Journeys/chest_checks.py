"""Physical checks on the three contact pairs in the medicine room."""

from math import ceil, floor

import numpy as np

from book import BASIS
from evidence_checks import frame_distance
from medicine_chests import DATES
from procession_checks import grip_index, touch
from prop_contact import moving_meshes
from sightlines import sampled_view
from tomb_checks import expect


def fittings(scene, clip, take):
    ms, n = moving_meshes(
        scene,
        lambda name: name.startswith(
            (
                "Liu | arm",
                "Su | arm",
                "Dan Bai | arm",
                "Liu | hem",
                "Su | hem",
                "Dan Bai | hem",
                "Dan Bai | sample",
                "Medicine chest | ",
            )
        ),
        motion=clip,
    )
    bench = ms["Medicine chest | bench"]
    sample = ms["Dan Bai | sample"]
    bearer = ms["Dan Bai | arm +1 | palm"]
    contact = grip_index(bearer, sample)
    sides = {s: (ms[f"Liu | arm {s:+} | palm"], ms[f"Medicine chest | lid {s:+}"]) for s in DATES}
    moving = [piece for piece in ms.values() if piece.motion is not None]
    pins = {}
    support = []
    dish = []
    pressures = {s: [] for s in sides}
    rate = 2 * clip["fps"]
    for i in range(n):
        for piece in moving:
            piece.step(i)
        for piece in moving:
            if piece is not bench and not piece.name.startswith("Medicine chest | "):
                expect(piece, bench, i)
                for _, lid in sides.values():
                    expect(piece, lid, i)
        expect(sample, bearer, i)
        support.append(touch(bearer, sample, contact))
        dish.append(sample.points.mean(axis=0))
        for s, (hand, lid) in sides.items():
            a, b = DATES[s]
            if a * rate <= i <= b * rate:
                if s not in pins:
                    pins[s] = grip_index(hand, lid)
                pressures[s].append(touch(hand, lid, pins[s]))
    # The dish moves with the wrist. Follow its evaluated centre from
    # the first clear insert to the moment she lowers her hands.
    centres = np.asarray(dish) @ BASIS.T
    view = sampled_view(np.asarray(take["samples"]))
    keep = slice(13 * rate, round(15.31 * rate))
    reach = frame_distance(view[keep], centres[keep])
    if np.max(reach) > 0.57:
        raise ValueError(f"Dish cropped during the inspection at {np.max(reach)}")
    if min(support) < 0.00011 or max(support) > 0.00057:
        raise ValueError("Dan Bai's sample must remain on the same finger")
    print(f"Dan Bai | maximum saucer gap {max(support) * 1000:.3f} mm, {n} poses")
    for s, data in pressures.items():
        start, end = DATES[s]
        if (
            len(data) != floor(end * rate) - ceil(start * rate) + 1
            or min(data) < 0.00023
            or max(data) > 0.00073
        ):
            raise ValueError(f"Liu lost lid {s} on the runner")
        print(f"Liu | {len(data)} sliding contacts, maximum gap {max(data) * 1000:.3f} mm")
