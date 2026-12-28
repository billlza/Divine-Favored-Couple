"""The cup, loose sleeves and the passing basket have different parents.
Check them at the interpolation cadence used for the rest of the walk.
"""

import numpy as np

from book import PathProfile
from city_players import CARRIER
from lens_checks import near_field
from procession_checks import grip_index, paving, touch, travel
from prop_contact import moving_meshes
from tomb_checks import expect


def inspect_market(scene, manifest, clip):
    near_field(scene, "Inn | lights and lattices", manifest["replays"][0])
    near_field(scene, "Ward | market stalls", manifest["replays"][1])
    parts, n = moving_meshes(
        scene, lambda key: key.startswith(("Guest", "Sleeper", "Rover", "Seller", "Inn | bowls")), motion=clip
    )
    palm = parts["Guest | arm +1 | palm"]
    cup = parts["Guest | glazed cup"]
    table = parts["Inn | bowls and lacquer"]
    if palm.motion is None or palm.motion is not cup.motion:
        raise ValueError("Detached cup")
    contact = grip_index(palm, cup)
    near = [
        v
        for k, v in parts.items()
        if k.startswith(("Guest", "Sleeper")) and ("arm " in k or k.endswith(" | hem and shoes"))
    ]
    other = [v for k, v in parts.items() if k.startswith("Rover") and "arm " in k]
    hold = []

    def cross_lane(i, actors):
        for group in (near, other):
            for v in group:
                v.step(i)
        cup.step(i)
        hold.append(touch(palm, cup, contact))
        expect(cup, palm, i)
        for v in [*near, cup]:
            expect(v, table, i)
        for arm in other:
            for passing in actors:
                expect(passing, arm, i)

    travel(
        PathProfile(scene["district"]),
        parts,
        n,
        "Seller",
        CARRIER,
        paving(scene, "Ward | paved road"),
        measure=cross_lane,
    )
    if min(hold) < 0.00013 or max(hold) > 0.00071 or np.ptp(hold) > 0.000017:
        raise ValueError(f"Cup slides across the hand: {min(hold)} to {max(hold)}")
    print(f"Street | {len(hold)} poses; cup gap {1000 * min(hold):.3f} to {1000 * max(hold):.3f} mm")
