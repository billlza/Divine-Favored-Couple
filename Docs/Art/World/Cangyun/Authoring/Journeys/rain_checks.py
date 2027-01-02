"""Measure each shoe, the separate landings and the fall into the shells."""

from itertools import product

import numpy as np
from kunlun_steps import IMPACT, LEAD, MARKS
from prop_contact import bind_exported_pair, moving_meshes
from rain_apron import WRECK
from returning_pair import GROUND


def _members(name, groups):
    return [p for k, p in groups.items() if k == name or k.startswith(name + " | ")]


def _bounds(parts):
    ranges = np.array([p.bound for p in parts])
    return ranges[:, 0].min(0), ranges[:, 1].max(0)


def _landing(body, slab, tick, landing_tick, planted):
    low = body.points[body.points[:, 2].argmin()]
    height = low[2] - GROUND
    if height < 0.00017:
        raise ValueError(f"{body.name} through the street at {tick}/48")
    if not planted:
        if height < 0.001:
            raise ValueError(f"{body.name} early or duplicate contact at {tick}/48")
        return
    if height > 0.00073 or body.crosses(slab):
        raise ValueError(f"{body.name} fails to seat on the concrete at {tick}/48")
    if tick == landing_tick:
        rim = body.points[body.points[:, 2] < low[2] + 0.00011]
        if len(rim) != 32 or any(
            slab.geometry.ray_cast(p + [0, 0, 0.007], (0, 0, -1), 0.008)[0] is None for p in rim
        ):
            raise ValueError(f"{body.name} misses a lip on the slab")


def landings(scene, clip, manifest):
    slab = "Agency | traced shell and open seam"
    names = [mark[0] for mark in MARKS]
    actors, count = moving_meshes(
        scene, lambda k: k in (slab, WRECK) or k.split(" | ")[0] in names, motion=clip
    )
    if count != 1681 or len(clip["soles"]) != 10:
        raise ValueError("The sequence needs a continuous 35 seconds and five pairs of shoes")
    ground = actors.pop(slab)
    shells = actors.pop(WRECK)
    hem = actors[LEAD + " | hem and shoes"]
    face = actors[LEAD + " | visage"]
    bind_exported_pair(scene, hem, manifest["cloth"], count, ("Gather", "Settle"))
    bind_exported_pair(scene, face, manifest["expression"], count, ("Speak", "Resolve"))
    visitors = [_members(name, actors) for name in names]
    boots = {
        (j, s): actors[f"{name} | boot {s}"]
        for j, name in enumerate(names) for s in (-1, 1)
    }
    fixed = {}
    supported = []
    # The robes cover the shins. Always sample the actual cloth as
    # well as the shoes through the transfer, launch and recoil.
    lower = [actors[name + " | hem and shoes"] for name in names]
    for tick in range(count):
        for (j, s), shoe in boots.items():
            first = 2 * (MARKS[j][3] + (4 if s == (-1 if j % 2 else 1) else 0))
            held = tick >= first and (j != 0 or tick <= IMPACT * 2)
            shoe.step(tick)
            _landing(shoe, ground, tick, first, held)
            if held:
                reference = fixed.setdefault(shoe.name, shoe.points)
                if np.abs(reference - shoe.points).max() > 0.00017:
                    raise ValueError(f"{shoe.name} slides while planted at {tick}/48")
        for cloth in lower:
            cloth.step(tick)
            if cloth.bound[0][2] < GROUND + 0.00017 or cloth.crosses(ground):
                raise ValueError(f"{cloth.name} through the ground at {tick}/48")
        if tick < IMPACT * 2:
            continue
        # The lower shell is stationary. Use an AABB broad phase between
        # actors before asking the BVH about the individual triangles.
        for group in visitors:
            for part in group:
                if part in lower or part in boots.values():
                    continue
                part.step(tick)
        for piece in visitors[0]:
            if piece.bound[0][2] < GROUND or piece.crosses(shells):
                raise ValueError(f"{piece.name} through the fallen shells at {tick}/48")
        a, b = _bounds(visitors[0])
        for group in visitors[1:]:
            c, d = _bounds(group)
            if np.any(a > d) or np.any(c > b):
                continue
            for first, second in product(visitors[0], group):
                if first.crosses(second):
                    raise ValueError(f"{first.name} crosses {second.name} at {tick}/48")
        if tick in (1316, 1330, 1427, count - 1):
            supported.append(hem.bound[0][2] - GROUND)
            if tick >= 1330:
                back = actors[LEAD]
                gap = min(shells.geometry.find_nearest(p)[3] for p in back.points)
                if gap > 0.008:
                    raise ValueError(f"The coat is suspended above the shell by {gap} m")
    if len(fixed) != 8 or max(supported) > 0.0013:
        raise ValueError(f"Missing arrival or airborne hem after the fall: {supported}")
    print(f"  Kunlun: {count} poses, four paired arrivals, final cloth gap {supported[-1]*1000:.3f} mm")
