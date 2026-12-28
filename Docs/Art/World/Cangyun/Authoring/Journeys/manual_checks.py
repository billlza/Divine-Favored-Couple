"""Hand-to-hand support and permanent damage, measured on the saved geometry."""

from itertools import combinations

import numpy as np

from paired_slips import LET_GO, SLOTS, STRIKE
from procession_checks import grip_index, touch
from prop_contact import moving_meshes
from tomb_checks import expect


def watch_reply(scene, clip, take):
    """During the reply cast through the moving hand to the two eye meshes."""
    from book import BASIS
    from sightlines import sampled_view

    ms, n = moving_meshes(
        scene,
        lambda name: name.startswith(
            ("Chen | Hazel eye", "Chen | sleeve -1", "Lin | visage", "Lin | Combed hair")
        ),
        motion=clip,
    )
    eyes = [p for p in ms.values() if p.name.startswith("Chen | Hazel eye")]
    blockers = [p for p in ms.values() if p not in eyes]
    view = sampled_view(np.asarray(take["samples"]))
    if len(eyes) != 2 or len(view) != n or "Chen | sleeve -1 | palm" not in ms:
        raise ValueError("Incomplete reply")
    for i in range(602, 729):
        for mesh in ms.values():
            mesh.step(i)
        camera = view[i, :3] @ BASIS
        for eye in eyes:
            ray = eye.points.mean(0) - camera
            for blocker in blockers:
                if blocker.geometry.ray_cast(camera, ray, np.linalg.norm(ray))[0] is not None:
                    raise ValueError(f"{blocker.name} hides {eye.name} at {i}/48")
    print("Manuals | both eyes clear at all 127 samples of the wave")


def transfer(scene, clip):
    def selected(name):
        return name.startswith(("Chen | sleeve", "Lin | sleeve", "Manual |")) or (
            name.startswith(("Chen |", "Lin |")) and name.endswith((" | chest", " | visage"))
        )

    ms, n = moving_meshes(scene, selected, motion=clip)
    rate = clip["fps"] * 2
    start = round(rate * STRIKE)
    end = int(rate * LET_GO)
    if n != 769 or end - start < 24:
        raise ValueError("Incomplete two-hand transfer")
    pairs = []
    for a, b in combinations(ms.values(), 2):
        regions = [piece.name.split(" | ") for piece in (a, b)]
        adjacent = not any(region[-1] == "palm" for region in regions) or regions[0][1] == regions[1][1]
        if regions[0][0] == regions[1][0] and regions[0][0] != "Manual" and adjacent:
            continue
        pairs.append((a, b))
    for s in SLOTS:
        if f"Manual | tablet {s:+}" not in ms:
            raise ValueError("Both jade slips must be present")
    index = {}
    readings = []
    for i in range(n):
        for mesh in ms.values():
            mesh.step(i)
        for a, b in pairs:
            expect(a, b, i)
        row = []
        for s in SLOTS:
            slip = ms[f"Manual | tablet {s:+}"]
            for name, side, carrying in (("Chen", s, i <= end), ("Lin", -s, i >= start)):
                if carrying:
                    hand = ms[f"{name} | sleeve {side:+} | palm"]
                    if hand.name not in index:
                        index[hand.name] = grip_index(hand, slip)
                    row.append(touch(hand, slip, index[hand.name]))
        if len(row) != (4 if start <= i <= end else 2):
            raise ValueError(f"Unattended slip at {i}/48")
        readings.extend(row)
    if min(readings) < 0.00021 or max(readings) > 0.00087:
        raise ValueError("A jade slip left its supporting palm")
    print(
        f"Manuals | {len(readings)} contacts, {end - start + 1} shared poses, maximum gap {1000 * max(readings):.3f} mm"
    )
