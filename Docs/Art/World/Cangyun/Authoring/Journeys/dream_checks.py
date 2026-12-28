"""Check the return to consciousness against the moving facial surface."""

from itertools import product

import numpy as np

from moon_checks import inspect_disc
from procession_checks import grip_index, touch
from prop_contact import moving_meshes, shape_poses
from pull_checks import palm_join
from tomb_checks import arm, expect, sleeve

BENCH = "Little world | inkstone bench"


def inspect_dream(scene, clip, doc):
    still = next(r for r in doc["inspections"] if r["note"] == "moon_rescue.moon")
    frames = doc["replays"][0]["samples"]
    inspect_disc(
        scene,
        doc["lighting"]["sun"],
        [(*still["eye"], *still["target"], still["fieldOfView"]), frames[199], frames[211]],
        (1, 200, 212),
    )

    def used(k):
        return k in (BENCH, "Yue") or k.startswith(
            (
                "Yue | arm ",
                "Yue | visage",
                "Yue | hem and shoes",
                "Yue | paired plaits",
                "Yue | five petals",
                "Yue | Swept locks",
                "Yue | Combed hair",
                "Yue | Upper eyelid",
                "Yue | Lower eyelid",
                "Yue | Hazel eye",
            )
        )

    ms, n = moving_meshes(scene, used, motion=clip)
    left, right = [arm(ms, "Yue | arm " + s) for s in ("-1", "+1")]
    face = ms["Yue | visage"]
    seat = ms[BENCH]
    skirt = ms["Yue | hem and shoes"]
    pad = grip_index(skirt, seat)
    shape_poses(scene, face, n, ("Speak", "Smile"))
    tick = 2 * 288
    palm = right[0]
    palm.step(tick)
    face.step(tick)
    held = grip_index(palm, face)
    checks = list(product(left, right))
    head = [v for k, v in ms.items() if k != "Yue" and " | arm " not in k and v not in (seat, skirt)]
    checks.extend(product((palm, right[1], right[3]), head))
    checks.extend((v, seat) for v in (ms["Yue"], skirt, *left, *right))
    gaps, angles = [], []
    for i in range(n):
        for m in ms.values():
            m.step(i)
        if not 0.00003 < touch(skirt, seat, pad) < 0.0019:
            raise ValueError(f"Lost seat contact at {i}/48")
        for a, b in checks:
            expect(a, b, i)
        for parts in (left, right):
            sleeve(ms, i, parts, "Yue")
            angles.append(palm_join(parts[0], parts[3], i))
        gaps.append(touch(palm, face, held))
    strikes = np.flatnonzero(np.asarray(gaps) < 0.001)
    if (
        list(strikes) != [tick, tick + 1, tick + 2]
        or min(gaps) < 0.00018
        or min(gaps[: tick - 2]) < 0.019
        or min(gaps[tick + 8 :]) < 0.01
    ):
        raise ValueError(f"Contact is no longer a single pat: {strikes}")
    if max(angles) > 47:
        raise ValueError(f"Broken wrist on approach or withdrawal, {max(angles):.2f} degrees")
    print(f"Yue | {n} poses, smallest gap {min(gaps) * 1000:.3f} mm, wrist {max(angles):.2f} degrees")
