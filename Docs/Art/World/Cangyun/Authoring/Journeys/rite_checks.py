"""Load, shoe, blade and sleeve contacts on the exported chapter clock."""

from itertools import pairwise

import numpy as np
from drape_checks import check_bows
from movement import FPS
from prop_contact import cloth_poses, moving_meshes, seat
from rite_marks import BASE, CLOCK, FOLD, PAUSE, RAISE, SEAL, Z
from rite_recoil import GUARDS
from tomb_checks import arm, expect, gap, sleeve

RATE = 2 * FPS
DECK = "Service | flags"


def retreat(ms, n):
    board = ms[DECK]
    for j, ((x, y), start, length, _) in enumerate(GUARDS):
        index = f"Guard {j}"
        outward = np.array([x - BASE.x, y - BASE.y])
        outward /= np.linalg.norm(outward)
        runs = []
        feet = []
        for side in (-1, 1):
            shoe = ms[f"{index} | leg {side} | shoe"]
            sole = shoe.points[:, 2].argmin()
            path = []
            for tick in range(n):
                shoe.step(tick)
                path.append(shoe.points[sole])
            path = np.asarray(path)
            distance = (path[:, :2] - path[0, :2]) @ outward
            h = path[:, 2] - Z
            if (
                min(h) < 0.0001
                or max(h) > 0.071
                or min(np.diff(distance)) < -0.00001
                or abs(distance[-1] - length) > 0.00003
                or np.max(np.abs(distance[round(PAUSE * RATE) :] - length)) > 0.00003
            ):
                raise ValueError(f"Wrong retreat on {shoe.name}")
            swing = np.flatnonzero(h > 0.007)
            if not len(swing):
                raise ValueError(f"No transfer on {shoe.name}")
            for block in np.split(swing, np.flatnonzero(np.diff(swing) > 1) + 1):
                if len(block) < 6 or max(h[block]) < 0.059:
                    raise ValueError(f"Incomplete step on {shoe.name}")
                runs.append((block[0], block[-1], side))
            # The travelling sole stays outside the rising plates.
            for tick in range(0, n, 2):
                shoe.step(tick)
                r = np.linalg.norm(shoe.points[:, :2] - np.asarray(BASE.xy), axis=1)
                if min(r) < 1.99:
                    raise ValueError(f"Foot inside the rupture at {tick}/{RATE}")
            for tick in (0, round(PAUSE * RATE), n - 1):
                shoe.step(tick)
                seat(shoe.points, board, shoe.name)
            feet.append(h)
        sequence = sorted(runs)
        if (
            len(sequence) != 6
            or sequence[0][0] < RATE * (start - 0.043)
            or sequence[-1][1] >= RATE * PAUSE
            or any(a[1] >= b[0] or a[2] == b[2] for a, b in pairwise(sequence))
            or np.max(np.min(feet, axis=0)) > 0.002
        ):
            raise ValueError(f"Sliding or simultaneous retreat on {index}")


def check_rite(scene, clip):
    def matches(k):
        return (
            (k.startswith("Daliang") and k in {"Daliang", "Daliang | visage", "Daliang | hem and shoes"})
            or k.startswith(("Daliang | arm", "Daliang | boot"))
            or (k.startswith("Guard ") and k.endswith(" | shoe"))
            or k in {"Rite | blade", "Rite | rests", DECK}
        )

    ms, n = moving_meshes(scene, matches, motion=clip)
    if n != len(CLOCK) * 2 - 1:
        raise ValueError("The rite must include the recovery to the knees")
    retreat(ms, n)
    cloth = ms["Daliang | hem and shoes"]
    weights = cloth_poses(scene, cloth, n)
    check_bows(weights[::2], FPS, offering=True)
    head, torso = ms["Daliang | visage"], ms["Daliang"]
    sword, rack = ms["Rite | blade"], ms["Rite | rests"]
    groups = [arm(ms, f"Daliang | arm {s}") for s in (-1, 1)]
    boots = [ms[f"Daliang | boot {s}"] for s in (-1, 1)]
    actors = [head, torso, sword, cloth, *boots, *groups[0], *groups[1]]
    left, right = (g[0] for g in groups)
    # Precompute the nearest patches at first support. Measure each
    # patch on all later frames including quaternion midpoints.
    pads = []
    clearances = []
    contacts = []
    seal_gap = []
    for i in range(n):
        t = i / RATE
        for obj in actors:
            obj.step(i)
        if min(a.bound[0][2] for a in actors) < Z - 0.0001 or min(b.bound[0][2] for b in boots) > Z + 0.0041:
            raise ValueError(f"Broken stance at {i}/{RATE}")
        expect(torso, cloth, i, True)
        expect(head, torso, i, True)
        expect(head, cloth, i)
        expect(head, rack, i)
        expect(left, right, i)
        for boot in boots:
            expect(boot, cloth, i)
        for item in (head, cloth, rack, torso):
            expect(item, sword, i)
        if i == 0 and not 0.00013 < min(gap(rack, sword), gap(sword, rack)) < 0.00131:
            raise ValueError("The sword is not seated on the stand")
        for group in groups:
            sleeve(ms, i, group, "Daliang")
            for item in group:
                expect(item, rack, i)
                expect(item, head, i)
                expect(item, sword, i)
            _, cuff, upper, wrist = group
            expect(wrist, torso, i)
            expect(wrist, cuff, i, True)
            expect(upper, cloth, i)
            expect(wrist, cloth, i)
        if SEAL[0] <= t <= SEAL[1]:
            seal_gap.append(gap(left, right))
        if t >= RAISE - 0.133:
            if not pads:
                for palm in (left, right):
                    for a, b in ((palm, sword), (sword, palm)):
                        ds = np.array([b.geometry.find_nearest(v)[3] for v in a.points])
                        pads.append((a, b, np.flatnonzero(ds < 0.0027)))
            d = [
                min((b.geometry.find_nearest(v)[3] for v in a.points[mask]), default=np.inf) for a, b, mask in pads
            ]
            clearances.append([min(d[:2]), min(d[2:])])
        if weights[i, 1] > 0.997:
            contacts.append(head.bound[0][2] - Z)
            if not FOLD[1] - 0.091 < t < FOLD[2] + 0.091 or cloth.bound[0][2] > Z + 0.009:
                raise ValueError(f"Misplaced bow at {i}/{RATE}")
    if (
        len(clearances) < 448
        or np.min(clearances) < 0.00011
        or np.max(clearances) > 0.0013
        or len(contacts) < 48
        or np.max(contacts) > 0.011
        or len(seal_gap) < 58
        or np.max(seal_gap) > 0.00157
    ):
        raise ValueError("Lost seal, two-hand support or forehead contact")
    print(
        f"Offering: {n} poses, {len(contacts)} bowed, {len(clearances)} paired supports, "
        f"separation {np.min(clearances) * 1000:.3f}–{np.max(clearances) * 1000:.3f} mm, 18 steps",
        flush=True,
    )
