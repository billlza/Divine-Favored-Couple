"""Clearance of the nape, the free locks and the temples, in Blender metres."""

import numpy as np

from prop_contact import moving_meshes
from tomb_checks import expect


def inspect_hair(scene, clip, actor):
    # Loose ends lag behind the neck. Ensure the attachment is never
    # exposed and no lock goes through a sleeve or torso.
    base = actor + " | Combed hair"

    def include(k):
        return k in (base, actor, actor + " | hem and shoes", actor + " | silver temples") or k.startswith(
            (actor + " | grey lock ", actor + " | arm ")
        )

    pieces, count = moving_meshes(scene, include, motion=clip)
    cap = pieces.pop(base)
    locks = {k: pieces.pop(k) for k in list(pieces) if "grey lock" in k or "temples" in k}
    if len(locks) != 10:
        raise ValueError(f"Missing a lock on {actor}'s nape")
    smallest = float("inf")
    total = 0
    for i in range(count):
        cap.step(i)
        for part in pieces.values():
            part.step(i)
        for name, lock in locks.items():
            lock.step(i)
            for body in pieces.values():
                expect(lock, body, i)
            # Each strand starts with two co-located ribbon edges. Use
            # the same half-tick as the animated scalp, in world metres.
            sections = 21 if name.endswith("temples") else 31
            roots = lock.points.reshape(-1, 2 * sections, 3)[:, :2].mean(axis=1)
            for p in roots:
                near, nor, _, gap = cap.geometry.find_nearest(p)
                if gap < 0.00033 or np.dot(p - near, nor) >= 0:
                    raise ValueError(f"Exposed hair root on {name} at {i}/48")
                smallest = min(smallest, gap)
            total += len(roots)
    print(
        f"{actor} scalp | {total:,} embedded roots at {count} half ticks, minimum depth {smallest * 1000:.3f} mm"
    )
