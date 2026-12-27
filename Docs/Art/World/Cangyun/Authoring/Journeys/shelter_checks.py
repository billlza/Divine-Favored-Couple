"""Half-frame contact checks on the armature, the tray and its cradle."""

import numpy as np
from book import BASIS
from movement import FPS
from prop_contact import moving_meshes
from visiting_pair import ARM, CONTACT, PAUSE, PICKUP, TRAY, H


def delivery(scene):
    meshes, count = moving_meshes(
        scene, lambda name: name.startswith(("Chen |", "Serving stand"))
    )
    parcel = meshes[TRAY]
    hand, other = meshes[ARM + " | palm"], meshes["Chen | arm +1 | fingers"]
    cradle = meshes[CONTACT]
    sleeve, opposite = [meshes[f"Chen | arm {s:+} | forearm"] for s in (-1, 1)]
    shoes = [meshes[f"Chen | leg {s} | shoe"] for s in (-1, 1)]
    resting = parcel.points.copy()
    if (
        cradle.motion is not None
        or hand.motion is None
        or parcel.motion is None
        or hand.motion is parcel.motion
    ):
        raise ValueError(
            "Transfer from rack to hand needs two independent trajectories"
        )
    rotations, offsets = hand.motion
    start = round(PICKUP * 2 * FPS)
    pause = round(PAUSE * 2 * FPS)
    if not 0 < pause < start < count:
        raise ValueError("Missing pause or change of support")
    contacts = []
    heights = []
    support = []
    held = None
    prior = [None, None]
    stationary = []
    rub = []
    for tick in range(count):
        for actor in (*shoes, hand, other, sleeve, opposite, parcel):
            actor.step(tick)
        heights.append(parcel.points[:, 2].mean())
        if tick <= start and np.abs(parcel.points - resting).max() > 0.00007:
            raise ValueError(f"The tray moved before Chen touched it at {tick}/48")
        if tick >= start:
            local = (parcel.points @ BASIS.T - offsets[tick]) @ rotations[tick]
            if held is None:
                held = local
                gap = min(parcel.geometry.find_nearest(p)[-1] for p in hand.points)
                if not 0.0001 < gap < 0.00091:
                    raise ValueError(f"Tray is not supported: {gap * 1000:.3f} mm")
            contacts.append(np.max(np.abs(local - held)))
        if tick == 0:
            for k in (0, 1):
                # Each slide is followed by a pair of wooden legs.
                upper = cradle.points[cradle.points[:, 2] > resting[:, 2].min() - 0.003]
                if not len(upper):
                    raise ValueError("Empty rack")
                axis = upper[:, 1].mean()
                rim = (
                    upper[upper[:, 1] < axis] if k == 0 else upper[upper[:, 1] >= axis]
                )
                support.append(min(parcel.geometry.find_nearest(p)[-1] for p in rim))
        for part in (cradle, parcel):
            for limb in (hand, other, sleeve, opposite):
                if limb.crosses(part):
                    raise ValueError(f"{part.name} crosses {limb.name} at {tick}/48")
        if hand.crosses(other) or parcel.crosses(cradle):
            raise ValueError(f"Prop or hands intersect at {tick}/48")
        if 4.31 < tick / (2 * FPS) < 5.63:
            rub.append(min(hand.geometry.find_nearest(p)[-1] for p in other.points))
        planted = []
        for i, shoe in enumerate(shoes):
            clearance = shoe.points[:, 2].min() - H
            if clearance < -0.0001:
                raise ValueError(f"Shoe under floor at {tick}/48")
            foot = shoe.points if clearance < 0.00041 else None
            if (
                foot is not None
                and prior[i] is not None
                and np.max(np.abs(foot - prior[i])) > 0.00014
            ):
                raise ValueError(f"Sliding planted foot at {tick}/48")
            planted.append(foot is not None)
            prior[i] = foot
        if not any(planted):
            raise ValueError(f"No support under Chen at {tick}/48")
        if abs(tick - pause) < 8:
            stationary.append(all(planted))
    if (
        not min(support) > 0.0001
        or max(support) > 0.0016
        or max(contacts) > 0.00013
        or not all(stationary)
    ):
        raise ValueError(
            f"Rack, grip or pause: {support}, {max(contacts)}, {sum(stationary)}"
        )
    if min(rub) > 0.002 or max(heights) - heights[start] < 0.217:
        raise ValueError("Missing hand rub or lifted tray")
    print(
        f"Shelter | {count} poses, {gap * 1000:.3f} mm palm gap, {1000 * max(contacts):.3f} mm drift"
    )
