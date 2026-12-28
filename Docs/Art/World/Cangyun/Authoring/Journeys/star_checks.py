"""Verify the actual contacts rather than just the names of the carriers."""

from itertools import product

import numpy as np
from floating_relief import GALAXY, LAND, ON
from movement import FPS
from orrery import SKY, SOLE
from prop_contact import moving_meshes, seat
from star_cast import CONTACT
from star_marks import CLOCK
from tomb_checks import expect, gap


def audience(ms):
    support = ms["Observatory | radial terrace"]
    floor = ms["Observatory | dais"]
    for i in range(4):
        body = ms[f"Observatory | audience {i:02}"]
        seat(body.points, support, body.name)
        for obj in (support, floor):
            expect(body, obj, 0)


def check_chart(scene, clip):
    keys = ("Orrery |", "Chen | tray", "Chen | leg", "Wang | arm", "Wang | boot", "Observatory | audience")
    floor = "Observatory | dais"
    names = {
        floor,
        "Wang",
        "Wang | hem and shoes",
        "Chen | chest",
        "Observatory | radial terrace",
        LAND,
        GALAXY,
        "Wang | Upper eyelid",
        "Wang | Lower eyelid",
    }
    ms, n = moving_meshes(scene, lambda k: k in names or k.startswith(keys), motion=clip)
    if n != 2 * len(CLOCK) - 1:
        raise ValueError("Incomplete survey")
    audience(ms)
    markers = [k for k in clip["tracks"] if k["name"].startswith("Hologram |")]
    if (
        len(markers) != 2
        or any(tuple(k["appearance"]) != ON for k in markers)
        or any(m.motion is None for m in (ms[LAND], ms[GALAXY], ms[SOLE], ms[SKY]))
    ):
        raise ValueError("Incorrect projection timing or missing mount")
    frame = ms[SOLE]
    if frame.motion is ms[SKY].motion or np.max(abs(frame.motion[0] - ms[SKY].motion[0])) < 1.91:
        raise ValueError("Missing rotation of the enamel sky")
    for item in (ms[LAND], ms[GALAXY]):
        if np.ptp(item.points[:, 2]) < 0.91 or item.bound[0][2] < 26.23:
            raise ValueError(f"Projection intersects the cast or has no depth: {item.name}")
    free = [(frame, ms["Chen | chest"])]
    attached = []
    boots = []
    knuckles = []
    hands = []
    for s in (-1, 1):
        boots.extend([ms[f"Wang | boot {s}"], ms[f"Chen | leg {s} | shoe"]])
        arm = f"Chen | tray {s:+} | "
        hand, skin, fore, upper = (ms[arm + k] for k in ("palm", "forearm | wrist skin", "forearm", "upper"))
        hands.append(hand)
        free.extend(((frame, hand), (frame, fore), (frame, skin), (hand, fore), (fore, ms["Chen | chest"])))
        attached.extend(((hand, skin), (fore, upper), (upper, ms["Chen | chest"])))
        key = f"Wang | arm {s:+} | "
        palm, wrist, cuff, shoulder = (ms[key + k] for k in ("palm", "wrist bone", "cuff", "shoulder"))
        knuckles.append((palm, wrist, cuff))
        free.extend([(palm, cuff), (palm, ms["Wang"]), (cuff, ms["Wang"]), (cuff, ms["Wang | hem and shoes"])])
        attached.extend(((palm, wrist), (cuff, shoulder), (shoulder, ms["Wang"])))
    free.extend(product(*knuckles))
    fist = knuckles[0][0]
    palm = knuckles[1][0]
    nodes = {m for pair in free + attached for m in pair}
    heights = []
    contact = []
    strike = []
    narrowing = []
    for i in range(n):
        t = i / (2 * FPS)
        for obj in (*nodes, *boots):
            obj.step(i)
        for boot in boots:
            seat(boot.points, ms[floor], boot.name)
        for a, b in free:
            expect(a, b, i)
        for a, b in attached:
            expect(a, b, i, True)
        underside = frame.points[frame.points[:, 2] < frame.bound[0][2] + 0.00001]
        if len(underside) != 141:
            raise ValueError(f"Tilted or broken base at {t:.3f}")
        axis = underside.mean(axis=0)
        heights.append(axis[2])
        for hand in hands:
            d = axis[2] - hand.points[:, 2]
            pads = hand.points[(d < 0.0035) & (np.linalg.norm(hand.points[:, :2] - axis[:2], axis=1) < 0.246)]
            if len(pads) < 23 or np.ptp(pads[:, 1]) < 0.065 or not 0.00003 < d.min() < 0.0012:
                raise ValueError(f"{hand.name} lacks support under the disc at {t:.4f}")
            contact.append(d.min())
        if 13.0 <= t <= 18.0:
            strike.append(gap(fist, palm))
            a = ms["Wang | Upper eyelid"]
            b = ms["Wang | Lower eyelid"]
            a.step(i)
            b.step(i)
            narrowing.append(np.linalg.norm(a.points[22] - b.points[22]))

    def offset(t):
        return round((t - 13) * 2 * FPS)

    palm_hold = strike[offset(CONTACT) : offset(CONTACT + 0.25) + 1]
    if not (
        0.00003 < min(palm_hold) <= max(palm_hold) < 0.0012
        and strike[offset(CONTACT - 0.31)] > 0.11
        and strike[offset(17.5)] > 0.031
        and narrowing[offset(14.83)] + 0.002 < narrowing[0]
    ):
        raise ValueError("The narrowing of the eyes must precede the single palm strike")
    if max(heights) - min(heights) < 0.221 or abs(heights[0] - heights[-1]) > 0.00001:
        raise ValueError("Missing lift or return")
    print(
        f"Star chart: {n} poses, supports {min(contact) * 1000:.3f} to {max(contact) * 1000:.3f} mm, "
        f"strike gap {max(palm_hold) * 1000:.3f} mm",
        flush=True,
    )
