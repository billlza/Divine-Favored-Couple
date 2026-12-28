"""Measure delivery against the animated sleeves, utensils, beds and lips.
Replay visibility and turn-taking are independent checks on the game export.
"""

from itertools import product

import numpy as np

from bedside import COUNT, VISITS, Z
from garment import sample_curves
from movement import FPS
from procession_checks import grip_index, touch
from prop_contact import moving_meshes
from tomb_checks import arm, expect, gap


def bedside_checks(scene, clip):
    sleeves = ("Dan Bai | arm -1", "Dan Bai | arm +1")

    def selected(name):
        if name.startswith("Bed "):
            return name.endswith((" | cover", " | frame", " | visage"))
        return name == "Dan Bai" or name.startswith(
            (
                "Remedy |",
                "Dan Bai | hem and shoes",
                "Dan Bai | shin ",
                "Dan Bai | thigh ",
                "Dan Bai | boot ",
                "Dan Bai | spoon",
                "Dan Bai | tray",
                *sleeves,
            )
        )

    ms, n = moving_meshes(scene, selected, motion=clip)
    if n != 2 * COUNT - 1 or clip["fps"] != FPS:
        raise ValueError("Wrong delivery clock")

    coat = ms["Dan Bai"]
    hem = ms["Dan Bai | hem and shoes"]
    tray, spoon = ms["Dan Bai | tray"], ms["Dan Bai | spoon"]
    far, near = [arm(ms, prefix) for prefix in sleeves]
    holds = ((far, spoon), (near, tray))
    beds = [v for k, v in ms.items() if k.startswith("Bed ")]
    actor = [v for k, v in ms.items() if k.startswith("Dan Bai")]
    legs = [v for v in actor if v.name.startswith(("Dan Bai | boot", "Dan Bai | thigh", "Dan Bai | shin"))]
    if len(legs) != 6 or len(beds) != 12:
        raise ValueError("Missing shoe, leg, face or bedding")
    shapes = {hem.name: scene.objects[hem.name]}
    for bed in range(4):
        name = f"Bed {bed + 1} | visage"
        shapes[name] = scene.objects[name]
    for name, rows in sample_curves(scene, shapes).items():
        weights = np.empty((n, 2))
        weights[::2] = np.asarray(rows)
        weights[1::2] = (weights[:-1:2] + weights[2::2]) / 2
        keys = ("Gather", "Settle") if name == hem.name else ("Speak", "Resolve")
        ms[name].bind_pair(shapes[name], weights, keys)

    edges = list(product((*far, spoon), (*near, tray)))
    for hand, tool in holds:
        palm, cuff, _, wrist = hand
        edges.extend((tool, v) for v in (palm, cuff, wrist, hem, coat))
        edges.extend((v, b) for v in (palm, cuff) for b in (hem, coat))
        edges.append((palm, cuff))
    edges.extend((v, hem) for v in legs)
    marks = {}
    carry = []
    tray_gap = []
    spoon_gap = []
    arrivals = []
    floor = []
    doses = {v: ms[f"Remedy | {'second' if v.secondary else 'first'} {v.bed + 1} | bead"] for v in VISITS}
    for tick in range(n):
        for piece in actor:
            piece.step(tick)
        for item in beds:
            item.step(tick)
            for piece in (*legs, hem, spoon, tray, far[0], near[0], far[1], near[1]):
                expect(item, piece, tick)
        for a, b in edges:
            expect(a, b, tick)
        for hand, tool in holds:
            palm = hand[0]
            if not tick:
                marks[tool] = grip_index(palm, tool)
            carry.append(touch(palm, tool, marks[tool]))
        floor.append(hem.bound[0][2] - Z)
        for v, bead in doses.items():
            relative = tick - 2 * v.tick
            if relative >= 4:
                continue
            bead.step(tick)
            expect(bead, spoon, tick)
            expect(bead, tray, tick)
            if relative <= -40:
                if not tick:
                    marks[bead] = grip_index(bead, tray)
                tray_gap.append(touch(bead, tray, marks[bead]))
            elif -32 <= relative <= -12:
                spoon_gap.append(gap(bead, spoon))
            elif -10 <= relative < 4:
                visage = ms[f"Bed {v.bed + 1} | visage"]
                expect(bead, visage, tick)
                if not relative:
                    arrivals.append(gap(bead, visage))

    def limits(label, values, count, low, high):
        if len(values) != count or not low < min(values) <= max(values) < high:
            raise ValueError(f"{label}: incomplete support, collision or misregistration")
        print(f"{label} | {count} measurements {1000 * min(values):.3f}...{1000 * max(values):.3f} mm")

    limits("Utensil support", carry, 2 * n, 0.00011, 0.00089)
    limits("Grooves", tray_gap, sum(2 * v.tick - 39 for v in VISITS), 0.00011, 0.00051)
    limits("Spoon", spoon_gap, len(VISITS) * 21, 0.00011, 0.00059)
    limits("Inner lip opening", arrivals, len(VISITS), 0.0011, 0.003)
    limits("Hem", floor, n, 0.019, 0.131)
