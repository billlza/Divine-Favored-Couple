"""Swept contact checks for the strike and the responding hand."""

from itertools import combinations

import numpy as np

from prop_contact import moving_meshes, shape_poses


def check_impact(scene, clip):
    from concrete import CONTACT, DEPTH, FLOOR, FRONT, N
    from drape_checks import check_grip

    palm = "Zhao Ying | sleeve +1 | palm"
    parts, n = moving_meshes(
        scene,
        lambda key: key.startswith(("Practice | plug ", "Lin | sleeve ")) or key in (palm, "Practice | slab"),
        motion=clip,
    )
    slab = parts["Practice | slab"]
    arm = [p for k, p in parts.items() if k.startswith("Lin ")]
    stones = [parts[f"Practice | plug {i}"] for i in range(N * N)]
    if len(arm) != 8 or len(parts) != len(arm) + 2 + N * N:
        raise ValueError("Need the full slab, both arms and all nine broken pieces")
    fist = parts["Lin | sleeve +1 | palm"]
    reacting = parts[palm]
    keys = shape_poses(scene, reacting, n, ("Curl", "Clench"))
    check_grip(keys[::2], clip["fps"])
    if keys[: 8 * 48].any():
        raise ValueError("Zhao's hand closes before she has seen the breach")
    instant = round(2 * clip["fps"] * CONTACT)
    lead = []
    resting = []
    for tick in range(n):
        for obj in arm:
            obj.step(tick)
        lead.append(fist.bound[1][0] - FRONT)
        for fragment in stones:
            fragment.step(tick)
            if (
                tick <= instant
                and np.max(np.abs(fragment.points[:, 0] - FRONT - DEPTH / 2)) > DEPTH * 0.5 + 0.00001
            ):
                raise ValueError(f"Premature break at {tick}/48")
            if fragment.bound[0][2] < FLOOR + 0.00011:
                raise ValueError(f"Fragment below floor at {tick}/48")
        for a, b in combinations([slab, *stones], 2):
            if a.crosses(b):
                raise ValueError(f"{a.name} encounters {b.name} at {tick}/48")
        for a in arm:
            for b in [slab, *stones]:
                if a.crosses(b):
                    raise ValueError(f"{a.name} encounters {b.name} at {tick}/48")
        if tick >= instant + 48:
            resting.extend(p.bound[0][2] - FLOOR for p in stones)
    if not (
        -0.00061 < lead[instant] < 0
        and max(lead[:instant]) < -0.011
        and lead[instant + 1] > 0.019
        and max(lead) > DEPTH + 0.017
        and max(lead[instant + 48 :]) < -0.021
    ):
        raise ValueError("Punch misses the face, the opening or the recovery")
    if max(resting) > 0.0006:
        raise ValueError("Suspended fragment")
    print(
        f"Strike: {n} poses, face gap {-lead[instant] * 1000:.3f} mm, through {(max(lead) - DEPTH) * 1000:.2f} mm, {len(stones)} pieces grounded"
    )
