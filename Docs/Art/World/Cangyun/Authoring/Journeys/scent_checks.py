"""Inspect the two breaths against the actual jade and closing hand."""

import numpy as np
from prop_contact import bind_exported_pair, moving_meshes
from scent_cast import WANG, XIANG, ZHAO


def discovery(scene, clip, manifest):
    owners = (WANG, XIANG, ZHAO, "Chen")
    actors, count = moving_meshes(scene, lambda key: key.split(" | ")[0] in owners, motion=clip)
    if count != 961:
        raise ValueError("Missing half-frame poses in the practice gallery")
    slips = [actors.pop(name + " | jade slip") for name in (ZHAO, XIANG)]
    for who, slip in zip((ZHAO, XIANG), slips, strict=True):
        palm = actors[who + " | sleeve +1 | palm"]
        if slip.motion is None or palm.motion is not slip.motion:
            raise ValueError(f"{who}: detached jade slip")
        gap = min(slip.geometry.find_nearest(p)[3] for p in palm.points)
        if not 0.0001 < gap < 0.00091:
            raise ValueError(f"{who}: slip does not rest on the palm: {gap}")

    face = actors[WANG + " | visage"]
    hand = actors["Chen | sleeve +1 | palm"]
    skirt = actors[WANG + " | hem and shoes"]
    boots = [actors[WANG + " | boot " + s] for s in ("-1", "1")]
    for mesh, field, keys in (
        (face, "expression", ("Speak", "Smile")),
        (hand, "grip", ("Curl", "Clench")),
        (skirt, "cloth", ("Gather", "Settle")),
    ):
        bind_exported_pair(scene, mesh, manifest[field], count, keys)

    # The forward vertex of the unturned face follows the nose tip.
    tip = face.points[:, 1].argmax()
    target, other = slips
    near = []
    feet = []
    for tick in range(count):
        for mesh in slips:
            mesh.step(tick)
        for name, body in actors.items():
            body.step(tick)
            if target.crosses(body) or other.crosses(body):
                raise ValueError(f"{name} intersects a jade slip at {tick}/48")
        if face.crosses(actors[ZHAO + " | sleeve +1 | palm"]):
            raise ValueError(f"Face touches the reader at {tick}/48")
        feet.append([boot.points[:, 1].mean() for boot in boots])
        nose = face.points[tip]
        nearest = target.geometry.find_nearest(nose)
        near.append(nearest[3])
    travel = np.asarray(feet)
    if np.min(travel[-1] - travel[0]) < 3.5 or np.ptp(travel[7 * 48:], axis=0).max() > 0.0005:
        raise ValueError("Wang did not stop at Zhao's hand")
    # Two minima separated by a short retreat, followed by Chen's reaction.
    distance = np.asarray(near)
    first, second = distance[444:478].min(), distance[482:522].min()
    if (min(first, second) < 0.015 or max(first, second) > 0.046
            or distance[480] < max(first, second) + 0.008
            or distance[441] < first + 0.01 or distance[527] < second + 0.01
            or distance[-1] < 0.33):
        raise ValueError(f"Missing double breath above Zhao's hand: {first}, {second}")
    grip = np.asarray(manifest["grip"]["weights"])
    if grip[:251].any() or not np.allclose(grip[288:349], (0, 1), atol=1e-6, rtol=0):
        raise ValueError("Chen must clench only after the second breath")
    print(f"  Unfamiliar jade: {count} poses, nose clearance {first * 1000:.2f}, {second * 1000:.2f} mm")
