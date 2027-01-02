"""Contact on both levels of the same shot, after reopening the .blend."""

import numpy as np
from prop_contact import moving_meshes, shape_poses
from roof_wine import DRINKER
from spear_enemy import LABEL
from watchers import FLOOR


def inspect_roof(scene, clip):
    def wanted(k):
        return k.startswith((DRINKER + " | ", "Lin | ", LABEL)) or k == DRINKER or k == "Worksite | scaffold stairs"

    pieces, count = moving_meshes(scene, wanted, motion=clip)
    if count != 961:
        raise ValueError("Incomplete worksite performance")
    opponent = {k: v for k, v in pieces.items() if k.startswith(LABEL)}
    if len(opponent) != 5 or sum(v.motion is not None for v in opponent.values()) != 4:
        raise ValueError("Missing braced shell or moving forelegs")
    guards = [opponent[f"{LABEL} {s:+} 0 | lower | armour"] for s in (-1, 1)]
    near_miss = []
    forefeet = []
    spear = pieces["Lin | two metre spear"]
    grips = [pieces[f"Lin | arm {s:+} | grip"] for s in (-1, 1)]
    shoes = [pieces[f"Lin | leg {s:+} | shoe"] for s in (-1, 1)]
    prop = pieces[DRINKER + " | glazed cup"]
    face = pieces[DRINKER + " | visage"]
    hand = pieces[DRINKER + " | arm +1 | palm"]
    deck = pieces["Worksite | scaffold stairs"]
    if prop.motion is None or prop.motion is not hand.motion or spear.motion is not grips[1].motion:
        raise ValueError("Detached cup or right-hand grip")
    shape_poses(scene, face, count, ("Speak", "Resolve"))
    cup_gap = min(prop.geometry.find_nearest(v)[3] for v in hand.points)
    if not 0.0001 < cup_gap < 0.00091:
        raise ValueError(f"Unseated wine cup {cup_gap}")
    sip = []
    planted = []
    reach = []
    # Use a small patch near each grip at rest, then verify that the
    # actual pads continue to travel with the shaft during the sweep.
    pads = []
    for glove in grips:
        distances = [spear.geometry.find_nearest(v)[3] for v in glove.points]
        contacts = np.flatnonzero(np.asarray(distances) < 0.0011)
        if not len(contacts):
            raise ValueError("No fingers on the pole")
        pads.append(contacts)
    gaps = []
    steps = []
    for tick in range(count):
        for item in pieces.values():
            item.step(tick)
        for name, other in pieces.items():
            if name.startswith("Lin |") and other is not spear and spear.crosses(other):
                raise ValueError(f"Spear crosses {name} at {tick}/48")
            if name.startswith(DRINKER) and other is not prop and prop.crosses(other):
                raise ValueError(f"Cup crosses {name} at {tick}/48")
        if spear.crosses(deck):
            raise ValueError(f"Spear in concrete at {tick}/48")
        for name, part in opponent.items():
            if spear.crosses(part):
                raise ValueError(f"Spear inside {name} at {tick}/48")
        if 16 * 48 <= tick <= 17 * 48:
            near_miss.append(guards[0].geometry.find_nearest(spear.points[-10:].mean(0))[3])
        forefeet.append([leg.points[:, 2].min() for leg in guards])
        if 358 <= tick <= 426:
            gap = min(face.geometry.find_nearest(v)[3] for v in prop.points)
            if not 0.00012 < gap < 0.00087:
                raise ValueError(f"Lost the lower lip at {tick}: {gap}")
            sip.append(gap)
        gaps.append(
            [
                min(spear.geometry.find_nearest(v)[3] for v in glove.points[idx])
                for glove, idx in zip(grips, pads, strict=True)
            ]
        )
        planted.append([sole.points[:, 2].min() - FLOOR for sole in shoes])
        steps.append([sole.points.mean(0) for sole in shoes])
        reach.append((spear.points[:21].mean(0), spear.points[-10:].mean(0)))
    if not 0.006 < min(near_miss) < 0.06:
        raise ValueError(f"Missed the sweep or penetrated the foreleg: {min(near_miss)}")
    if np.min(forefeet) <= FLOOR or np.ptp(forefeet, axis=0).min() < 0.23:
        raise ValueError("Frozen or buried foreleg")
    print(f"  sweep: {min(near_miss) * 1000:.1f} mm to the recoiling foreleg")
    tips = np.asarray(reach)
    if (
        np.max(np.abs(np.linalg.norm(tips[:, 0] - tips[:, 1], axis=1) - 2.0)) > 0.00017
        or np.ptp(tips[:, 1, 2]) < 1.0
    ):
        raise ValueError("Changed spear or lost the rising arc")
    gaps = np.asarray(gaps)
    if gaps.min() < 0.0001 or gaps.max() > 0.00083:
        raise ValueError(f"Hands slip on the shaft: {gaps.min()}, {gaps.max()}")
    contact = np.asarray(planted)
    fixed = contact < 0.00051
    path = np.linalg.norm(np.diff(steps, axis=0), axis=-1)
    if (
        contact.min() < 0.0002
        or np.max(contact.min(1)) > 0.00051
        or np.min(contact.max(0)) < 0.077
        or np.max(path[fixed[1:] & fixed[:-1]]) > 0.0001
    ):
        raise ValueError("Slipping shoe or unsupported change of direction")
    print(
        f"  roof: {count} poses, lip gap {min(sip) * 1e3:.3f}–{max(sip) * 1e3:.3f} mm, "
        f"pole gap {gaps.min() * 1e3:.3f}–{gaps.max() * 1e3:.3f} mm; "
        f"supported step {contact.min() * 1e3:.3f}–{np.max(contact.min(1)) * 1e3:.3f} mm"
    )
