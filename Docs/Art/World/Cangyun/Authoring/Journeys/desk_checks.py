"""The touch is measured on the finished hand, not just its wrist."""

import numpy as np

from lens_checks import near_field
from night_desk import START, TAP
from procession_checks import grip_index, touch
from prop_contact import moving_meshes
from tomb_checks import expect


def inspect_exit(scene, doc, clip):
    for obstacle in ("Study | gallery", "Study | desk", "Study | reading alcove"):
        near_field(scene, obstacle, doc["replays"][0])
    ms, n = moving_meshes(
        scene,
        lambda k: k.startswith(
            ("Chen | sleeve", "Chen | chest", "Chen | shoes", "Study | desk", "Study | touch", "Study | frame")
        ),
        motion=clip,
    )
    obstacles = [ms["Study | " + label] for label in ("desk", "touchscreen", "frame and rear cameras")]
    hands = [piece for key, piece in ms.items() if key.startswith("Chen | ")]
    palm = ms["Chen | sleeve +1 | palm"]
    glass = obstacles[1]
    hit = round(START * clip["fps"] * 2)
    palm.step(hit)
    pin = grip_index(palm, glass)
    gaps = []
    presses = []
    for i in range(n):
        for m in hands:
            m.step(i)
            for fixed in obstacles:
                expect(m, fixed, i)
        gaps.append(touch(palm, glass, pin))
        if gaps[-1] < 0.00071:
            if np.linalg.norm(palm.points[pin] - TAP) > 0.00059:
                raise ValueError(f"Touch missed the exit button at {i}/48")
            presses.append(i)
    if presses != list(range(hit, hit + 7)) or min(gaps) < 0.00013:
        raise ValueError(f"Expected one exit press, got {presses}")
    print(f"Study | {n} poses, one press, closest point {1000 * min(gaps):.4f} mm")
