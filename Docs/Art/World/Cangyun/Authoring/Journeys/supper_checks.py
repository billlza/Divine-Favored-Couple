"""An actual pickup and two bites, including the interpolated mouth poses."""

import numpy as np
from movement import FPS
from procession_checks import grip_index, touch
from prop_contact import bind_exported_pair, moving_meshes
from street_bites import BITES, SHOUYI, TAKE
from supper_tray import TABLE
from wrist_checks import check_wrists

RATE = FPS * 2


def meal(scene, clip, manifest):
    actors, count = moving_meshes(
        scene, lambda k: k == TABLE or k.split(" | ")[0] in BITES, motion=clip
    )
    if count != 961:
        raise ValueError("Incomplete street conversation")
    table = actors.pop(TABLE)
    portions = {}
    for who, time in BITES.items():
        field = "expression" if who == SHOUYI else "companionExpression"
        face = actors[who + " | visage"]
        bind_exported_pair(scene, face, manifest[field], count, ("Speak", "Resolve"))
        palm = actors[who + (" | arm +1 | palm" if who == SHOUYI else " | sleeve -1 | palm")]
        angle = check_wrists(clip, palm, who, forearm="lower" if who == SHOUYI else "forearm | axis")
        print(f"  {who} peak forearm to knuckle bend: {angle:.1f} degrees")
        food = actors.pop(who + " | supper")
        bite = next(b for b in clip["tracks"] if b["name"] == who + " | bite")
        if not np.allclose(bite["appearance"], (0, 0, time + 0.207, time + 0.277), atol=1.e-6, rtol=0):
            raise ValueError(f"{who}: lost the release of the fries")
        portions[who] = (palm, food, face, bite["appearance"][-1])

    tray = portions["Chen"][1]
    first = tray.points.copy()
    rest = min(table.geometry.find_nearest(v)[3] for v in first)
    if not 0.0001 < rest < 0.001:
        raise ValueError(f"Strip not on the paper lip: {rest}")
    bundle = portions[SHOUYI][1]
    if len(bundle.points) != 4 * len(first):
        raise ValueError("Wang takes a handful, Chen only one")
    grasps = {}
    holds = {who: [] for who in portions}
    tastes = {who: [] for who in portions}
    for tick in range(count):
        t = tick / RATE
        for name, mesh in actors.items():
            mesh.step(tick)
            if table.crosses(mesh):
                raise ValueError(f"{name} crossed the counter or carton at {tick}/{RATE}")
        for who, (palm, food, face, finish) in portions.items():
            if palm.crosses(face):
                raise ValueError(f"{who}: fingers crossed the lips at {tick}/{RATE}")
            if t >= finish:
                continue
            food.step(tick)
            if table.crosses(food) or palm.crosses(food) or face.crosses(food):
                raise ValueError(f"{who}: strip entered solid geometry at {tick}/{RATE}")
            if who == "Chen" and t < TAKE:
                if np.linalg.norm(food.points - first, axis=1).max() > 0.00011:
                    raise ValueError(f"Strip moves before pickup at {tick}/{RATE}")
                continue
            if t <= BITES[who] - 0.031:
                if who not in grasps:
                    grasps[who] = grip_index(palm, food)
                holds[who].append(touch(palm, food, grasps[who]))
            if 0 <= t - BITES[who] <= 0.193:
                tastes[who].append(min(face.geometry.find_nearest(v)[3] for v in food.points))
    for who in BITES:
        low, high, lip = min(holds[who]), max(holds[who]), min(tastes[who])
        if not (0.0001 < low <= high < 0.00091 and high - low < 0.00001 and lip < 0.0041):
            raise ValueError(f"{who}: missed hand or open mouth: {low}, {high}, {lip}")
        print(f"  {who}: {count} poses, grip {low*1000:.3f}–{high*1000:.3f} mm, lip {lip*1000:.3f} mm")
