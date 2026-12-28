"""Contact tests in local Blender metres, using the exported half-frame poses."""

from math import ceil, floor

import numpy as np

from movement import FPS
from procession_checks import grip_index, touch
from prop_contact import moving_meshes, shape_poses
from tomb_checks import expect
from yaochi_seeds import GROUP
from zhenwu_fight import HIT, TOWER

RATE = 2 * FPS
STRIKE = "Defence | mistaken strike"


def interception(ms, appearance):
    fabric = ms["Ziping"]
    sword = ms[STRIKE]
    # The forged point has four corners. A check at an arbitrary one
    # misses contact on the bevel beside a fold in the coat.
    contact = round(HIT * RATE)
    gaps = []
    for tick in range(floor(appearance[0] * RATE), ceil(appearance[3] * RATE) + 1):
        sword.step(tick)
        fabric.step(tick)
        expect(fabric, sword, tick)
        if abs(tick - contact) <= 4:
            rim = np.flatnonzero(sword.points[:, 1] > sword.points[:, 1].max() - 0.014)
            if len(rim) != 4:
                raise ValueError("The four corners of the sword tip are missing")
            gaps.append(min(touch(sword, fabric, i) for i in rim))
    if np.argmin(gaps) != 4 or not 0.00015 < gaps[4] < 0.0015 or min(gaps[3], gaps[5]) < 0.021:
        raise ValueError(f"The leading bevel misses the chest or stops twice: {gaps}")
    print(f"Returning elder | point {gaps[4] * 1000:.3f} mm from chest")


def swallow(scene, ms, count, guest):
    name = guest.name
    face = ms[name + " | visage"]
    if guest.order == 0:
        shape_poses(scene, face, count, ("Speak", "Resolve"))
    arm = name + " | arm -1 | "
    palm = ms[arm + "palm"]
    cuff = ms[arm + "cuff"]
    upper = ms[arm + "shoulder"]
    skirt = ms[name + " | hem and shoes"]
    coat = ms[name]
    seed = ms[name + " | green seed"]
    grasp = grip_index(palm, seed)
    held = []
    approach = []
    # The exact fitted finger must stay with the seed. A new nearest
    # finger on each frame would conceal sliding through the palm.
    for tick in range(count):
        t = tick / RATE
        palm.step(tick)
        seed.step(tick)
        if t < guest.taste - 0.131:
            held.append(touch(palm, seed, grasp))
        for item in (face, coat, skirt, cuff, upper):
            item.step(tick)
        if abs(t - guest.taste) < 0.09:
            approach.append(face.geometry.find_nearest(seed.points.mean(0))[3])
        for a, b in (
            (palm, face),
            (palm, skirt),
            (palm, coat),
            (palm, cuff),
            (cuff, face),
            (cuff, skirt),
            (cuff, coat),
            (upper, face),
        ):
            expect(a, b, tick)
    if min(held) < 0.00006 or max(held) > 0.00061 or min(approach) > 0.0075:
        raise ValueError(f"{name}: loss of grip or missed mouth")
    print(
        f"{name} | {count} poses, finger gap {max(held) * 1000:.3f} mm, seed centre {min(approach) * 1000:.3f} mm",
        flush=True,
    )


def court(scene, clip):
    names = {STRIKE, "Ziping"}
    for guest in GROUP:
        names.update(
            guest.name + suffix
            for suffix in (
                "",
                " | visage",
                " | hem and shoes",
                " | green seed",
                " | arm -1 | palm",
                " | arm -1 | cuff",
                " | arm -1 | shoulder",
            )
        )
    ms, count = moving_meshes(scene, names.__contains__, motion=clip)
    if set(ms) != names or len(GROUP) != 7:
        raise ValueError(f"Missing participants at Zhenwu: {names - set(ms)}")
    volley = next(track for track in clip["tracks"] if track["name"] == TOWER)
    interception(ms, volley["appearance"])
    for guest in GROUP:
        swallow(scene, ms, count, guest)
