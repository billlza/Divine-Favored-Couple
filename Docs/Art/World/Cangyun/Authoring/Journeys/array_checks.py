"""Independently measure the high shelf, cast and closing formation."""

from math import pi

import numpy as np
from book import BASIS
from prop_contact import moving_meshes, seat


def check_grass(parts, ticks):
    stalks = [p for k, p in parts.items() if k.startswith("Rush | stems")]
    knees = parts["Rush | stubble"]
    if len(stalks) != 12 or knees.motion is not None:
        raise ValueError("Expected fixed roots and twelve rows of tall grass")
    floor = 18.67
    if abs(knees.bound[1][2] - floor - 0.051) > 0.002:
        raise ValueError("Grass was cut at the wrong height")
    starts = []
    for s in stalks:
        if s.motion is None or not 0.987 < s.bound[1][2] - floor < 1.081:
            raise ValueError(f"Missing tall grass on {s.name}")
        upper = []
        for i in range(221):
            s.step(i)
            if s.bound[0][2] < floor:
                raise ValueError(f"Stems went under the rock at {i}/48")
            upper.append(s.bound[1][2])
        starts.append(next(i for i, z in enumerate(upper) if z < floor + 0.73))
        s.step(ticks - 1)
        if upper[-1] > floor + 0.104 or s.bound[1][2] > floor + 0.104:
            raise ValueError(f"Standing reed after the cut: {s.name}")
    if min(starts) < 95 or max(starts) > 201 or max(starts) - min(starts) < 25:
        raise ValueError(f"Cut was not a travelling wave {starts}")
    print(f"Grass: 12 rows settle over their roots, cut ticks {min(starts)}..{max(starts)}/48", flush=True)


def perimeter(parts, ticks):
    top = parts["High path | five lookouts"]
    bearings = []
    for name in ("Lin Hao", *(f"Approach {i}" for i in range(4))):
        s = parts[f"{name} | boot 1"]
        opposite = parts[f"{name} | boot -1"]
        if s.motion is None:
            raise ValueError(f"Untracked approach: {s.name}")
        s.step(ticks - 1)
        opposite.step(ticks - 1)
        foot = (seat(s.points, top, s.name) + seat(opposite.points, top, opposite.name)) * 0.5
        dx, dy = foot[:2] - [5.116, -3.351]
        bearings.append(np.arctan2(dy, dx))
        if name == "Lin Hao":
            continue
        stop = s.points.mean(0)
        opposite.step(12 * 48)
        seat(opposite.points, top, opposite.name)
        s.step(12 * 48)
        start = s.points.mean(0)
        seat(s.points, top, s.name)
        s.step(14 * 48)
        if np.linalg.norm(s.points.mean(0) - start) > 0.001 or np.linalg.norm(start - stop) < 1.47:
            raise ValueError(f"{s.name}: moved before the signal or did not advance")
    ordered = np.sort(bearings)
    sectors = np.diff(np.r_[ordered, ordered[0] + 2 * pi])
    if min(sectors) < 0.851 or max(sectors) > 1.881:
        raise ValueError(f"Repeated or missing approach: {sectors}")
    print(f"Five approaches: adjacent bearings {np.degrees(sectors).round(1)} degrees", flush=True)


def hilt(parts, native, ticks, marks):
    """Cancel the sheath's measured translation. Find the closest skin to
    the actual lacquer and binding. This includes the finger and nail mesh.
    """
    weapon = parts["Qingran | bound silk and silver guard"]
    geom = weapon.geometry
    original = weapon.points[0].copy()
    hand = native.surface("Forearms")
    sleeve = native.surface("sleeve_R")
    fit = hand.bones[np.arange(len(hand.bones)), np.argmax(hand.weighted[:, :, 3], axis=1)]
    digits = []
    for name in ("thumb", "index"):
        groups = [native.index[f"{name}_{i}_R"] for i in range(3)]
        digits.append(np.isin(fit, groups))
    clear = []
    rub = []
    index = native.index["hand_R"]
    for i, f in enumerate(native.skin):
        weapon.step(i)
        delta = weapon.points[0] - original
        origin = marks[i] @ BASIS - delta
        skin = hand.skin(f) @ native.axes + origin
        cloth = sleeve.skin(f) @ native.axes + origin
        if geom.overlap(hand.geometry(skin)) or geom.overlap(sleeve.geometry(cloth)):
            raise ValueError(f"Grip or guard cut through flesh or silk at {i}/48")
        if i <= 253 or i % 6 == 0:
            clear.append([min(geom.find_nearest(p)[3] for p in skin[mask]) for mask in digits])
        rub.append(native.world[i, index, :3, 3] @ native.axes + origin)
    if np.min(clear) < 0.0001 or np.max(clear) > 0.0012:
        raise ValueError(f"Detached sword: {np.min(clear)}..{np.max(clear)}")
    rub = np.asarray(rub)
    slow = rub[44:199, 1]
    turns = np.where(np.diff(np.sign(np.diff(slow))) != 0)[0]
    if len(turns) < 4 or not 0.013 < np.ptp(slow) < 0.018 or np.ptp(rub[270:, 1]) > 0.00011:
        raise ValueError("Fingers must brush the handle before they settle into the walk")
    print(
        f"Sheath: {ticks} poses, {len(turns)} changes in direction, "
        f"thumb/index clearance {np.min(clear) * 1000:.3f}..{np.max(clear) * 1000:.3f} mm",
        flush=True,
    )


def pass_clearance(parts):
    # The complete passage, not just the two frame endpoints, must have
    # room for the trailing sheath and the two walkers abreast.
    rock = parts["Pass | trail under the overhang"]
    faces = rock.faces
    lower = np.asarray([rock.points[f].min(0) for f in faces])
    upper = np.asarray([rock.points[f].max(0) for f in faces])
    for x, d in ((3.871, -8.47), (6.574, -9.21)):
        lo = np.array([x - 0.787, d, 18.67])
        hi = np.array([x + 0.787, -4.721, 20.614])
        hit = np.all((upper > lo) & (lower < hi), axis=1)
        if hit.any():
            raise ValueError(f"Blocked passage for x={x}: {lower[hit][0]}..{upper[hit][0]}")


def ground_contact(native, parts, marks):
    deck = parts["Shelf | fitted platform"]
    offset = native.level_footing()
    shoes = [native.surface("shoe_" + side) for side in ("L", "R")]
    companions = [parts[f"{name} | leg {side} | shoe"] for name in ("Chen", "Lin") for side in (-1, 1)]
    for i, f in enumerate(native.skin):
        # Sole clearance in game, including fitToStreet on this level shelf.
        soles = np.vstack([shoe.skin(f) for shoe in shoes]) @ native.axes + marks[i] @ BASIS
        soles[:, 2] += offset[i]
        seat(soles, deck, "Qingran")
        for j in (0, 2):
            for foot in companions[j : j + 2]:
                foot.step(i)
            seat(np.vstack([q.points for q in companions[j : j + 2]]), deck, companions[j].name)
    chest = parts["Lin | chest"]
    glove = parts["Lin | arm -1 | fingers"]
    for i in range(201, 231):
        chest.step(i)
        glove.step(i)
        if glove.crosses(chest) or min(chest.geometry.find_nearest(q)[3] for q in glove.points) > 0.026:
            raise ValueError(f"Lin's hand missed her own collar at {i}/48")


def check_edge(scene, native, take):
    parts, n = moving_meshes(
        scene,
        lambda key: key.startswith(
            (
                "Chen |",
                "Lin |",
                "Lin Hao |",
                "Approach ",
                "Rush |",
                "Qingran | bound",
                "Shelf | fitted",
                "High path | five",
                "Pass |",
            )
        ),
    )
    if n != 961 or len(native.skin) != n or len(take["marks"]) != 481:
        raise ValueError("All performers must share the twenty-second encounter")
    marks = np.empty((n, 3))
    marks[::2] = take["marks"]
    marks[1::2] = 0.5 * (marks[:-1:2] + marks[2::2])
    check_grass(parts, n)
    perimeter(parts, n)
    pass_clearance(parts)
    ground_contact(native, parts, marks)
    hilt(parts, native, n, marks)
