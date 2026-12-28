"""Zhang leans on an actual point on the stone, not a hand animated in isolation."""

from itertools import product

import numpy as np

from procession_checks import touch
from prop_contact import moving_meshes, seat
from pull_checks import grip_pins, palm_join
from tomb_checks import arm, expect, sleeve

ACTORS = ("Yuyao", "Danyun", "Zhang")
STONE = "Spring | the stone support"
SWORD = "Zhang | resting blade"


def inspect_support(scene, clip):
    def include(k):
        return (
            k in {STONE, SWORD}
            or k.split(" | ", 1)[0] in ACTORS
            and (k in ACTORS or " | arm " in k or k.endswith(" | hem and shoes"))
        )

    ms, count = moving_meshes(scene, include, motion=clip)
    blade = ms[SWORD]
    stone = ms[STONE]
    arms = {name: [arm(ms, name + " | arm " + key) for key in ("-1", "+1")] for name in ACTORS}
    left, right = arms["Zhang"]
    palm, _, _, wrist = right
    pins = grip_pins(palm, blade)
    origin = seat(blade.points, stone, SWORD).copy()
    fixed = [(a, blade) for a in (ms["Zhang"], ms["Zhang | hem and shoes"], *left, *right)]
    for pair in arms.values():
        fixed.extend(product(*pair))
    distances, angles = [], []
    for tick in range(count):
        for m in ms.values():
            m.step(tick)
        for pair in fixed:
            expect(*pair, tick)
        for role, hands in arms.items():
            for hand in hands:
                sleeve(ms, tick, hand, role)
        tip = seat(blade.points, stone, SWORD)
        if np.linalg.norm(tip - origin) > 0.000018:
            raise ValueError(f"Sliding sword point at {tick}/48")
        angles.append(palm_join(palm, wrist, tick))
        distances.append([touch(palm, blade, k) for k in pins])
    gaps = np.array(distances) * 1000
    if not (0.4 < gaps.min() <= gaps.max() < 0.91 and np.ptp(gaps, axis=0).max() < 0.015):
        raise ValueError("The same five finger pads must stay on the grip throughout")
    if max(angles) > 47:
        raise ValueError(f"Broken wrist {max(angles):.2f} degrees at {np.argmax(angles)}/48")
    print(
        f"Planted sword | {count} poses, pads {gaps.min():.3f}..{gaps.max():.3f} mm, wrist {max(angles):.2f} degrees"
    )
