"""Fit the guest's dish to the palm throughout the entire exchange."""

import numpy as np
from prop_contact import moving_meshes
from qingfeng_table import PLATE


def offering(scene, clip):
    table_name = "Agency | gifts from Qingfeng"
    group = ("Chen | ", "Qingfeng guest | ", "Qingfeng companion | ", "Qingfeng attendant | ")
    bodies, count = moving_meshes(
        scene, lambda key: key == table_name or key.startswith(group), motion=clip
    )
    desk = bodies.pop(table_name)
    dish = bodies.pop(PLATE)
    palm = bodies["Qingfeng guest | arm +1 | palm"]
    if count != 961 or dish.motion is None or palm.motion is not dish.motion:
        raise ValueError("The dish must follow the same wrist through all 481 frames")
    gap = min(dish.geometry.find_nearest(p)[3] for p in palm.points)
    if not 0.0001 < gap < 0.0009:
        raise ValueError(f"Unseated medicine dish: {gap}")

    # Use the actual outer band as a datum. A smiling or bowing guest
    # must compensate at the wrist, or the pill would roll off the dish.
    radius = np.linalg.norm(dish.points[:, :2] - dish.points[:, :2].mean(0), axis=1)
    rim = radius > 0.074
    if rim.sum() < 100 or np.ptp(dish.points[rim, 2]) > 0.008:
        raise ValueError("Missing or inclined rim")
    reference = dish.points[:, 2].copy()
    centres = []
    for tick in range(count):
        dish.step(tick)
        if np.ptp(dish.points[:, 2] - reference) > 0.00015 or dish.crosses(desk):
            raise ValueError(f"Dish tips or crosses the table at {tick}/48")
        for name, mesh in bodies.items():
            mesh.step(tick)
            if desk.crosses(mesh) or dish.crosses(mesh):
                raise ValueError(f"{name} crosses the table or medicine at {tick}/48")
        centres.append(dish.points.mean(0))
    motion = np.asarray(centres) - centres[0]
    raised, offered = motion[12 * 48, 2], -motion[14 * 48, 1]
    if raised < 0.2 or offered < 0.16 or np.linalg.norm(motion[-1]) > 0.018:
        raise ValueError("The guest did not lift, offer and withdraw the pill")
    print(f"  Qingfeng: {count} poses, grip {gap * 1000:.3f} mm, lift {raised:.3f} m, reach {offered:.3f} m")
