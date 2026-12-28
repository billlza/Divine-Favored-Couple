"""Check the actual blade and hollow shell during the full draw."""

from itertools import product

import numpy as np

from moon_checks import inspect_disc
from procession_checks import touch
from prop_contact import moving_meshes
from pull_checks import grip_pins, palm_join
from shenjiang import SCABBARD, STEEL
from tomb_checks import arm, expect, sleeve


def sword(scene, clip, manifest):
    def include(name):
        return name in (
            "Chen",
            "Chen | hem and shoes",
            STEEL,
            SCABBARD,
            "Chen | silver temples",
        ) or name.startswith(("Chen | arm ", "Chen | grey lock "))

    ms, n = moving_meshes(scene, include, motion=clip)
    steel, case = ms[STEEL], ms[SCABBARD]
    torso, skirt = ms["Chen"], ms["Chen | hem and shoes"]
    arms = [arm(ms, f"Chen | arm {s:+}") for s in (-1, 1)]
    props = steel, case
    if n != 961 or any(pair[0].motion is not held.motion for pair, held in zip(arms, props, strict=True)):
        raise ValueError("Both grips must be attached throughout the draw")
    pins = [grip_pins(part[0], item) for part, item in zip(arms, props, strict=True)]
    locks = [v for k, v in ms.items() if "grey lock" in k or "temples" in k]
    if len(locks) != 10:
        raise ValueError("Missing the hair beneath the knot")
    # Both tips and the throat can be located directly on the meshes.
    # At the first frame the handle, throat and blade have a common axis.
    tip = steel.points[:, 0].argmax()
    pommel = steel.points[:, 0].argmin()
    lip = case.points[:, 0].argmin()
    home = steel.points[tip].copy()
    depth = case.points[lip, 0] - home[0]
    if depth > -0.69 or not 0.977 < np.ptp(steel.points[:, 0]) < 1.05:
        raise ValueError("Shenjiang does not begin inside the sheath")
    slip = []
    angles = []
    travel = []
    for i in range(n):
        for piece in ms.values():
            piece.step(i)
        # The final fixed pose is checked numerically on both rigid
        # transforms and the cloth. The geometry need only be tested
        # once after the hands stop moving.
        if i >= 250:
            travel.append((steel.points[tip].copy(), steel.points[pommel].copy()))
            if i > 250:
                continue
        for lock in locks:
            for part in (torso, skirt, *props):
                expect(lock, part, i)
        for parts in arms:
            sleeve(ms, i, parts, "Chen")
        for a, b in product(*arms):
            expect(a, b, i)
        expect(steel, case, i)
        for a, b in product(props, [*arms[0], *arms[1], torso, skirt]):
            expect(a, b, i)
        slip.append(
            [
                [1000 * touch(parts[0], prop, j) for j in pads]
                for parts, prop, pads in zip(arms, props, pins, strict=True)
            ]
        )
        angles.append([palm_join(parts[0], parts[-1], i) for parts in arms])
        if i == 140 and case.points[lip, 0] - steel.points[tip, 0] < 0.055:
            raise ValueError("The sheath turns before the point clears its lip")
    steady = np.asarray(travel)
    if (
        np.max(np.ptp(steady, axis=0)) > 0.00001
        or np.max(abs(steady[:, 0, 2] - steady[:, 1, 2])) > 0.017
        or np.min(steady[:, 0, 0] - steady[:, 1, 0]) < 1.025
    ):
        raise ValueError("The drawn sword drops or moves")
    ranges = np.asarray(slip)
    if (
        not 0.41 < ranges.min() <= ranges.max() < 0.87
        or np.max(np.ptp(ranges, axis=0)) > 0.019
        or np.max(angles) >= 47
    ):
        raise ValueError(f"Lost hold of blade or sheath {ranges.min()} {ranges.max()} {np.max(angles)}")
    print(
        f"Shenjiang | 10 pads {ranges.min():.3f}..{ranges.max():.3f} mm, max join {np.max(angles):.2f} degrees, {len(steady)} fixed poses"
    )
    samples = manifest["replays"][0]["samples"]
    still = next(x for x in manifest["inspections"] if x["note"] == "river_pass.pass")
    frames = [269, 271, 282, 408, 416, 441, 477]
    views = [(*still["eye"], *still["target"], still["fieldOfView"]), *(samples[i] for i in frames)]
    inspect_disc(
        scene,
        manifest["lighting"]["sun"],
        views,
        [scene["chapter_still"], *(1 + i for i in frames)],
        subject="Setting sun",
        radius=0.047,
    )
