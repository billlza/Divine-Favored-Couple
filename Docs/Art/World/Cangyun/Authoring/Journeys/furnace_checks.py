"""Clasp, stove feet and the live space above each furnace."""

import numpy as np
from movement import FPS
from procession_checks import grip_index, touch
from prop_contact import moving_meshes


def at_the_stove(scene, clip):
    lesson = scene["district"] == "golden_flame"
    first = "Danyun" if lesson else "Wang Shouyi"
    support = "Apothecary | soapstone and brass"
    vessel = "Danyun | bronze vessel"
    lid = "Danyun | lid"
    column = "Apothecary | rising column"
    props = {support, vessel, lid, column}
    hands, count = moving_meshes(
        scene, lambda name: name in props or name.endswith((" | palm", " | fingers", " | cuff", " | wrist bone")),
        motion=clip,
    )
    still = {key: hands.pop(key) for key in props}
    if count != (1441 if lesson else 961) or any(m.motion is not None for m in still.values()):
        raise ValueError("Wrong furnace interval or moving stone pedestal")
    level = still[support].bound[1][2]
    # The three brass feet and the underside of the set-aside lid rest
    # directly on the slab. A decorative curl cannot sink through it.
    for key in (vessel, lid):
        if abs(still[key].bound[0][2] - level) > 0.00001:
            raise ValueError(f"{key} lost its seat")
    feet = still[vessel].points
    pads = feet[np.abs(feet[:, 2] - level) < 0.00001, :2]
    if len(pads) != 3 * 31 or np.any(np.ptp(pads, axis=0) < 0.271):
        raise ValueError("Incomplete furnace footprint")
    if abs(still[column].bound[0][2] - still[vessel].bound[1][2]) > 0.00001:
        raise ValueError("Fire or smoke detached from the open rim")

    a, b = (hands[f"{first} | arm {s:+} | palm"] for s in (-1, 1))
    limb, hand = ("arm", "palm") if lesson else ("sleeve", "fingers")
    actor = [hands[f"Chen | {limb} {s:+} | {hand}"] for s in (-1, 1)]
    rest = []
    pad = None
    for tick in range(count):
        for name, mesh in hands.items():
            mesh.step(tick)
            for key, obstacle in still.items():
                if mesh.crosses(obstacle):
                    raise ValueError(f"{name} entered {key} at {tick}/48")
        if a.crosses(b) or actor[0].crosses(actor[1]):
            raise ValueError(f"Hands intersect at {tick}/48")
        if lesson and 9.53 <= tick / (2 * FPS) <= 10.81:
            if pad is None:
                pad = grip_index(a, b)
            rest.append(touch(a, b, pad))
    if lesson:
        if len(rest) < 60 or min(rest) < 0.0001 or max(rest) > 0.00081 or np.ptp(rest) > 0.00001:
            raise ValueError("Unsteady contact between the open palm and the fist")
        print(f"  Dan Yun: {min(rest)*1000:.3f}–{max(rest)*1000:.3f} mm hand clearance")
    print(f"  Furnace: {count} poses, three seated feet, clear rim and rising column")
