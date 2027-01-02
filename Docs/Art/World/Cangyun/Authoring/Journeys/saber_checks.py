"""Validate the draw against the reopened prop, coat and shell.
Penetration is intentional only while the blade remains in the spider.
"""

import numpy as np
from night_saber import WEAPON
from prop_contact import moving_meshes
from roof_wine import DRINKER
from worksite_cast import FLOOR


def inspect_draw(scene, clip):
    shell_name = "Worksite | fallen spider"
    hand_name = DRINKER + " | arm +1 | palm"
    def used(name):
        return name in {WEAPON, shell_name, hand_name} or name.startswith(DRINKER + " | ")

    objects, count = moving_meshes(scene, used, motion=clip)
    blade = objects.pop(WEAPON)
    spider = objects.pop(shell_name)
    hand = objects[hand_name]
    if count != 961 or blade.motion is None or blade.motion is not hand.motion:
        raise ValueError("Incomplete draw or unbound saber")
    # A shared rigid transform keeps the same contact distance for every
    # interpolated pose. Other links still have to clear both the edge
    # and the fixed legs throughout the full swing.
    grip = min(blade.geometry.find_nearest(p)[3] for p in hand.points)
    if not 0.0001 < grip < 0.00093:
        raise ValueError(f"Loose or buried hand on the saber: {grip}")
    contact = []
    tips = []
    tip = blade.points[:, 2].argmin()
    for tick in range(count):
        blade.step(tick)
        contact.append(blade.crosses(spider))
        tips.append(blade.points[tip])
        if blade.bound[0][2] < FLOOR + 0.14:
            raise ValueError(f"Blade strikes the ground at {tick}/48")
        for name, part in objects.items():
            part.step(tick)
            if blade.crosses(part):
                raise ValueError(f"Black blade crosses {name} at {tick}/48")
            if spider.crosses(part):
                raise ValueError(f"Spider leg inside {name} at {tick}/48")
    tips = np.asarray(tips)
    events = np.flatnonzero(np.diff(contact)) + 1
    if not contact[0] or len(events) != 1 or not 300 <= events[0] < 432:
        raise ValueError(f"Blade must emerge just once, found transitions {events}")
    out = events[0]
    if (
        np.max(np.ptp(tips[:out, :2], axis=0)) > 0.0001
        or np.min(np.diff(tips[:out, 2])) < -0.00001
        or not 0.09 < tips[out, 2] - tips[0, 2] < 0.27
        or np.ptp(tips[out:, 0]) < 0.53
    ):
        raise ValueError("The point must draw in a straight line before turning out")
    print(f"  saber: {count} poses; grip {grip * 1000:.3f} mm, free at {out}/48 s")
