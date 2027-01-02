"""Check both shoes through the crossings, the pivots and the wait."""

import numpy as np
from prop_contact import bind_exported_pair, moving_meshes
from scent_cast import WANG
from watch_steps import STEPS
from week_room import FLOOR


def pacing(scene, clip, manifest):
    tiles = "Zero | ceramic module, service chase and panel seams"
    door = "Zero | inner door and reading lamps"
    parts, count = moving_meshes(
        scene, lambda n: n in (door, tiles) or n.startswith(WANG + " | "), motion=clip
    )
    if count != 961 or len(clip["soles"]) != 2:
        raise ValueError("The walk needs two soles for the entire dialogue")
    room = parts[tiles].geometry
    panel = parts[door]
    boots = [parts[f"{WANG} | boot {s}"] for s in (-1, 1)]
    hem = parts[WANG + " | hem and shoes"]
    palm = parts[WANG + " | arm -1 | palm"]
    bind_exported_pair(scene, hem, manifest["cloth"], count, ("Gather", "Settle"))
    last = {}
    centres, lifted = [], []
    slip = 0.
    for i in range(count):
        row, height = [], []
        hem.step(i)
        palm.step(i)
        if palm.crosses(panel) or hem.crosses(panel):
            raise ValueError(f"Uninvited contact with the door or herbs at {i}/48")
        for shoe in boots:
            shoe.step(i)
            if shoe.crosses(panel):
                raise ValueError(f"{shoe.name}: touched the tray at {i}/48")
            h = shoe.bound[0][2] - (FLOOR - 0.0005)
            height.append(h)
            row.append(shoe.points[:, 0].mean())
            if h < 0.00023:
                raise ValueError(f"{shoe.name} sinks at {i}/48")
            if h < 0.00071:
                # Inspect the entire shoe to catch a heel spinning around
                # a stationary centre, and test the ceramic under its sole.
                low = shoe.points[shoe.points[:, 2] < shoe.bound[0][2] + 0.00017]
                if len(low) != 32:
                    raise ValueError(f"{shoe.name} does not land flat at {i}/48")
                if shoe.name in last:
                    drift = np.linalg.norm(shoe.points - last[shoe.name], axis=1).max()
                    slip = max(slip, drift)
                else:
                    hits = [room.ray_cast(p + [0, 0, 0.007], (0, 0, -1), 0.008)[0] for p in low]
                    if sum(q is not None and abs(q.z - (FLOOR - 0.0005)) < 0.00013 for q in hits) < 24:
                        raise ValueError(f"{shoe.name}: missing tile on landing at {i}/48")
                last[shoe.name] = shoe.points
            else:
                last.pop(shoe.name, None)
        if boots[0].crosses(boots[1]) or min(height) > 0.00071:
            raise ValueError(f"Crossed boots or unsupported transfer at {i}/48")
        centres.append(np.mean(row))
        lifted.append(height)
    rises = np.asarray(lifted) > 0.021
    starts = np.count_nonzero(rises[1:] & ~rises[:-1], axis=0)
    expected = [sum(step.side == s for step in STEPS) for s in (-1, 1)]
    stops = np.asarray(centres)[[0, 278, 542, -1]]
    if not (abs(stops[0] + 1.053) < 0.06 and stops[1] > 1.0 and stops[2] < -1 and abs(stops[-1]) < 0.03):
        raise ValueError(f"Missing a turn or the final pause: {stops}")
    if slip > 0.00017 or list(starts) != expected or sum(expected) != 37:
        raise ValueError(f"Altered transfer count or heel drift: {starts}, {slip}")
    print(f"  Pacing: {count} poses, {sum(starts)} transfers, planted drift {slip*1000:.3f} mm")
