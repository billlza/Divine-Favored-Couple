"""Check handoff and suspension against the reopened meshes and the
half-frame interpolation used by the player. Distances in metres.
"""

from itertools import combinations

import numpy as np

from book import BASIS
from prop_contact import moving_meshes


def mark(model, local, tick):
    r, t = model.motion
    return ((np.asarray(local) @ BASIS.T) @ r[tick].T + t[tick]) @ BASIS


def support(hand, axis, tick):
    # Restrict the measurement to the 102 mm straight gripping region.
    delta = hand.points - axis
    sample = delta[abs(delta[:, 2]) < 0.051]
    gap = np.linalg.norm(sample[:, :2], axis=1) - 0.01437
    near = sample[gap < 0.00197]
    if gap.min(initial=1) < 0.00013 or len(near) < 65 or np.ptp(near[:, 2]) < 0.069:
        raise ValueError(f"{hand.name} loses the binding at {tick}/48")
    return gap.min()


def check_exchange(scene, clip):
    from jade_search import (
        CONTACT,
        GRIP,
        LACE,
        LOOP,
        MIRROR,
        PIN,
        RECEIVE,
        THREAD,
        UNHOOK,
    )

    def selected(k):
        return k.startswith(("Search | carved", "Search | mirror", "Baiyu | arm", "Chen | sleeve")) or k in (
            "Chen | chest",
            "Baiyu",
        )

    parts, n = moving_meshes(scene, selected, motion=clip)
    jade = parts["Search | carved pendant"]
    glass = parts["Search | mirror and hook"]
    giver = parts["Baiyu | arm -1 | palm"]
    taker = parts["Chen | sleeve +1 | palm"]
    other = parts["Chen | sleeve -1 | palm"]
    hands = [m for m in parts.values() if m.name.endswith("palm")]
    pairs = [
        (a, b)
        for a, b in combinations(parts.values(), 2)
        if a in (jade, glass) or b in (jade, glass) or (a in hands and b in hands)
    ]
    if len(pairs) != 43 or len(hands) != 4:
        raise ValueError("Missing arm or chest surfaces")
    gaps = []
    count = 0
    for i in range(n):
        for part in parts.values():
            part.step(i)
        for a, b in pairs:
            if a.crosses(b):
                raise ValueError(f"{a.name} intersects {b.name} at {i}/48")
        t = i / 48
        origin = mark(jade, LOOP, i)
        centre = mark(glass, MIRROR, i)
        gaps.append(support(other, centre - [0, 0, 0.213], i))
        if t <= CONTACT or t >= RECEIVE:
            gaps.append(support(giver, origin - [0, 0, LACE], i))
        if CONTACT <= t <= THREAD or UNHOOK <= t <= RECEIVE:
            gaps.append(support(taker, origin - [0, 0, GRIP], i))
        if THREAD <= t <= UNHOOK:
            # The top of the pin seats under the inner rim of the jade loop.
            d = mark(glass, PIN, i) - origin
            gap = 0.011 - 0.00151 - 0.00291 - d[2]
            if np.linalg.norm(d[:2]) > 0.00009 or not 0.00007 < gap < 0.00036:
                raise ValueError(f"Unseated loop at {i}/48")
            count += 1
    if count != 175:
        raise ValueError("The mirror did not get its full reading")
    print(
        f"Search: {len(pairs)} pairs at {n} poses, loop held for {count} poses, hand clearance {min(gaps) * 1000:.3f}–{max(gaps) * 1000:.3f} mm"
    )
