"""Use the exported half-frame transforms, including the hand-to-face contact."""

from math import pi

import numpy as np
from auction_host import path_end
from fist_checks import check_fist
from jacket_checks import JacketCheck
from movement import FPS
from palm_fit import glove
from prop_contact import moving_meshes, seat
from sight_listener import TOUCH
from sight_marks import BENEFICIARIES, CLOCK, QINGRAN
from tomb_checks import expect, gap


def check_sight(scene, hero, clip):
    floor = "Overlook | witness stand"
    ms, n = moving_meshes(scene, lambda k: k.startswith(("Chen |", "Receiving |")) or k == floor, motion=clip)
    if n != len(CLOCK) * 2 - 1 or n != len(hero.skin):
        raise ValueError("Incomplete exchange at the pillar")
    if np.linalg.norm(hero.origin - np.asarray(QINGRAN)) > 0.00003 or abs(hero.facing - pi) > 0.00002:
        raise ValueError("Qingran moved off her mark")
    ground = ms[floor]
    hit = ground.geometry.ray_cast(np.asarray(QINGRAN) + [0.0, 0.0, 0.13], (0.0, 0.0, -1.0), 0.19)[0]
    if hit is None or abs(hit.z - QINGRAN.z) > 0.00003 or np.ptp(hero.level_footing()) > 0.0001:
        raise ValueError("Unsteady footing on the platform")
    for j, (x, y) in enumerate(BENEFICIARIES):
        key = f"Receiving | {j}"
        body = ms[key]
        seat(body.points, ground, key)
        expect(body, ground, 0)
        glow = ms[key + " | talent"]
        if (
            len(glow.points) != 23 * 49 * 5
            or np.linalg.norm(glow.points[:, :2].mean(axis=0) - [x, y]) > 0.177
            or ms[key + " | visage"].motion is None
        ):
            raise ValueError(f"Missing or misplaced beneficiary {key}")
    listener = JacketCheck(ms, "Chen", (("left", "wait"), ("right", "nose")))
    index = ms["Chen | nose | palm"]
    skin = ms["Chen | visage"]
    tip, _ = path_end(glove("Probe", 1, role="porter", gesture="reflect"))
    gaps = []
    for i in range(n):
        listener.check(i, ground)
        if TOUCH[0] <= i / (2 * FPS) <= TOUCH[1]:
            clearance = gap(index, skin)
            tip_gap = min(skin.geometry.find_nearest(v)[3] for v in index.points[tip])
            if abs(clearance - tip_gap) > 0.00011:
                raise ValueError(f"Finger stopped short at {i}/{2 * FPS}")
            gaps.append(clearance)
    if len(gaps) < 70 or not 0.00031 < min(gaps) <= max(gaps) < 0.00131:
        raise ValueError("Missed the nose")
    print(
        f"Warning: {n} poses, three beneficiaries, {len(gaps)} contacts, "
        f"{min(gaps) * 1000:.3f}–{max(gaps) * 1000:.3f} mm",
        flush=True,
    )
    check_fist(hero)
