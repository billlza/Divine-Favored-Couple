"""Physical tests on the reopened briefing, in game metres."""

from itertools import pairwise

import numpy as np
from prop_contact import moving_meshes


def hanging_map(scene):
    def wanted(n):
        return n.startswith(
            ("Meeting | hanging map", "Meeting | enamel", "Meeting | pointer", "Lin |", "Chen | delegate | visage")
        )

    parts, count = moving_meshes(scene, wanted)
    steel = parts["Meeting | enamel and runners"]
    chart = parts["Meeting | hanging map"]
    rod = parts["Meeting | pointer"]
    left = parts["Lin | hanger | grip"]
    right = parts["Lin | pointer | grip"]
    delegate = parts["Chen | delegate | visage"]
    crown = [m for n, m in parts.items() if n.startswith(("Lin | Combed", "Lin | visage", "Lin | tied hair"))]
    if not crown or not right.motion or rod.motion is not right.motion or left.motion is right.motion:
        raise ValueError("Unfitted speaker or detached pointer")
    # The enamel panel is the first box. Exclude the rollers below it,
    # the posts, chair heights, podium and the handle of the pointer.
    height = np.ptp(steel.points[:8, 2])
    shoes = [m for n, m in parts.items() if n.startswith("Lin | leg") and n.endswith(" | shoe")]
    if len(shoes) != 2 or abs(shoes[0].points[:, 2].min() - shoes[1].points[:, 2].min()) > 0.0007:
        raise ValueError("Speaker requires two feet on the platform")
    feet = shoes[0].points[:, 2].min()
    others = [
        o
        for o in scene.objects
        if o.type == "MESH"
        and o.name.startswith("Meeting | listener ")
        and o.name.split(" | ")[-1].startswith("listener ")
    ]
    if len(others) != 31 or not scene.objects.get("Chen | delegate"):
        raise ValueError("Missing audience or delegate")
    sleeves = [m for n, m in parts.items() if n.startswith(("Lin | pointer", "Lin | hanger"))]
    traces = [*sleeves, chart, rod, *crown, delegate]
    held = []
    tip = []
    standing = []
    altitude = []
    sight = []
    for tick in range(count):
        for m in traces:
            m.step(tick)
        for item in (*sleeves, *crown):
            if item.crosses(chart) or item.crosses(rod) or item.crosses(steel):
                raise ValueError(f"{item.name} crosses a teaching prop at {tick}/48")
        if rod.crosses(steel) or rod.crosses(chart) or (tick <= 184 and chart.crosses(steel)):
            raise ValueError(f"Chart through hanger or pointer at {tick}/48")
        if tick in (0, 67, 161, 182, 278, 349, 566, 717):
            gap = min(rod.geometry.find_nearest(p)[3] for p in right.points)
            grip = min(chart.geometry.find_nearest(p)[3] for p in left.points)
            if gap > 0.0007 or (tick <= 182 and grip > 0.0007) or (tick > 220 and grip < 0.11):
                raise ValueError(f"Incorrect pointer or hanger contact at {tick}/48: {gap}, {grip}")
            held.append(gap)
        tip.append(rod.points[-11:].mean(axis=0))
        altitude.append(chart.points[:, 2].min())
        standing.append(max(m.points[:, 2].max() for m in crown) - feet)
        if tick in (115, 342, 438):
            sight.append(delegate.points.copy())
    if max(standing) >= 0.5 * height:
        raise ValueError("Lin must be less than half the whiteboard height")
    if (
        altitude[152] < altitude[0] + 0.327
        or altitude[152] < altitude[-1] + 0.031
        or np.ptp(altitude[182:]) > 0.00004
    ):
        raise ValueError("No lift, lowering or fixed map")
    # The painted pin is the centre of the small red disc, not the
    # centre of the board. Compare it in world metres with the pointer.
    local = scene.objects[chart.name].data
    red = {i for f in local.polygons if local.materials[f.material_index].name == "warmred" for i in f.vertices}
    if not red:
        raise ValueError("Missing mark")
    pin = chart.points[sorted(red)].mean(axis=0)
    distance = np.linalg.norm(np.asarray(tip) - pin, axis=1)
    if (
        max(distance[326:352]) > 0.014
        or max(distance[533:551]) > 0.014
        or min(distance[432:452]) < 0.211
        or distance[0] < 0.31
    ):
        raise ValueError("Pointer misses the mountain or never leaves it")
    if any(np.max(np.linalg.norm(a - b, axis=1)) < 0.0011 for a, b in pairwise(sight)):
        raise ValueError("The delegate does not follow the pointer")
    print(f"Briefing: {count} poses, relative height {max(standing) / height:.3f}, grip {max(held) * 1000:.3f} mm")
