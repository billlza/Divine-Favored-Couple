"""Independent measurements on the exported half-frame clock."""

from itertools import pairwise

import numpy as np
from book import PathProfile
from drape_checks import check_rise
from movement import FPS
from phoenix import BEARING
from phoenix_exit import ROUTE
from procession_checks import grip_index, paving, touch, travel
from prop_contact import cloth_poses, moving_meshes
from silk_screen import BEGIN, FOLDS, LET_GO
from tomb_checks import expect


def verify_exit(scene):
    ms, n = moving_meshes(
        scene,
        lambda k: k.startswith(
            ("Yuyao", "Silk |", "Looped silk", "Phoenix | high seat")
        ),
    )
    hem = ms["Yuyao | hem and shoes"]
    motion = cloth_poses(scene, hem, n)
    check_rise(motion[::2], scene.render.fps)
    screens = [ms[f"Silk | panel {j:02d}"] for j in range(FOLDS)]
    outer = [ms[f"Looped silk | {j}"] for j in range(10)]
    seat = ms["Phoenix | high seat"]
    catch = ms["Yuyao | arm +1 | palm"]
    point = ms["Yuyao | arm -1 | palm"]
    # First and last material columns share all 61 longitudinal samples
    # on each hinge, including those on the free-moving hem.
    rows = np.arange(0, 61 * 9, 9)
    start = round(BEGIN * FPS * 2)
    end = round(LET_GO * FPS * 2)
    seated_pad = None
    finger = None
    load = []
    pressure = []
    indicated = []
    gap = 0.0
    by_the_rail = [
        p
        for name, p in ms.items()
        if name.startswith("Yuyao | ")
        and name.endswith((" | visage", "comb and temples", "lotus coronet"))
    ]
    if len(by_the_rail) != 3:
        raise ValueError("Missing head or headdress during exit")

    def measure(i, actors):
        nonlocal gap, seated_pad, finger
        for part in by_the_rail:
            part.step(i)
        for panel in screens:
            panel.step(i)
        for panel, other in pairwise(screens):
            seam = np.linalg.norm(panel.points[rows + 8] - other.points[rows], axis=1)
            gap = max(gap, seam.max())
        for part in [*actors, *by_the_rail]:
            expect(part, seat, i)
            for leaf in [*screens, *outer]:
                if part.crosses(leaf):
                    raise ValueError(f"{part.name} enters {leaf.name} at {i}/48")
        if i == 0:
            seated_pad = grip_index(hem, seat)
        if i <= 8 * 48:
            load.append(touch(hem, seat, seated_pad))
        if i == start:
            finger = grip_index(catch, screens[0])
        if start <= i <= end:
            pressure.append(touch(catch, screens[0], finger))
        if i == end + 24 and touch(catch, screens[0], finger) < 0.1:
            raise ValueError("Wrist has not released the curtain")
        indicated.append(point.points[:, 2].max())

    path = PathProfile(scene["district"])
    travel(
        path,
        ms,
        n,
        "Yuyao",
        ROUTE,
        paving(scene, "Phoenix | outer deck"),
        measure=measure,
        bearing=BEARING,
    )
    if len(pressure) != 41 or min(pressure) < 0.00019 or max(pressure) > 0.001:
        raise ValueError(
            f"Hand lost the leading braid: {min(pressure)}, {max(pressure)}"
        )
    if gap > 0.00014:
        raise ValueError(f"The silk separated at the hinge: {gap}")
    if max(load[:337]) > 0.001 or load[-1] < 0.052:
        raise ValueError(f"Weight transfer out of seat: {max(load[:337])}, {load[-1]}")
    if max(indicated[14 * 48 :]) < max(indicated[12 * 48 : 13 * 48]) + 0.14:
        raise ValueError("The rebuke must follow the exit")
    print(
        f"Yuyao | seat {load[0] * 1000:.3f} mm, peak seam opening {gap * 1000:.3f} mm, "
        f"41 grip poses, gap {min(pressure) * 1000:.3f}–{max(pressure) * 1000:.3f} mm"
    )
