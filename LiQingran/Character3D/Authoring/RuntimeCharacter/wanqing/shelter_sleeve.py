"""Loft each worn sleeve from the master armhole through a folded elbow to a turned cuff.

The wrist fixes the grain at the opening. Transport that coordinate around the
elbow hinge so the same seam follows both bones, including the arm under the cheek.
"""

from itertools import pairwise

import numpy as np
from lib.paths import require

from . import rain_folds
from .geometry import unit
from .loom import smooth

CAP_ROWS = 3
COLUMNS = 64
ROWS = 51
UP = np.array([0., 0., 1.])
# Rows following the visible hem. Interpolate towards the inside edge of the
# second sleeve, rolling just past the lip before tucking the cloth under.
RETURN = ((.06, .0012), (.22, 0.), (.46, -.001), (.79, -.002), (1., 0.))


def armhole(cap, outward, crest):
    """Match winding first. A cyclic offset alone can still twist the shoulder inside out."""
    require(cap.shape == (CAP_ROWS, COLUMNS, 3), "Missing set-in sleeve rings")
    if outward[0] < 0:
        cap = cap[:, ::-1]
    cost = [np.sum((np.roll(cap[-1], i, axis=0) - crest) ** 2) for i in range(COLUMNS)]
    return np.roll(cap, int(np.argmin(cost)), axis=1)


def loft(cap, crest, upper, bend, forearm, flare, outward, lip, ease):
    """Interpolate and relax only the intervals between the anchor rows and the binding."""
    guides = ((CAP_ROWS, cap[-1] + ease * outward), (9, crest), (16, upper), (26, bend), (37, forearm),
              (45, flare[0]), (ROWS - 2, flare[1]), (ROWS - 1, lip))
    rings = np.empty((ROWS, COLUMNS, 3))
    rings[:CAP_ROWS] = cap
    for (i, a), (j, b) in pairwise(guides):
        rings[i:j + 1] = np.linspace(a, b, j - i + 1)
    for _ in range(18):
        rings[CAP_ROWS + 1:-2] = .5 * rings[CAP_ROWS + 1:-2] + .25 * (rings[CAP_ROWS:-3] + rings[CAP_ROWS + 2:-1])
    return rings


def turnback(rings, opening, wrist, lower, theta):
    """Preserve the angular correspondence of the hanging bag inside the fitted cuff."""
    edge = rings[-1] - opening
    radial = unit(edge - (edge @ lower)[:, None] * lower)
    lining = []
    for t in np.linspace(-.053, -.006, 13):
        radius = .029 + .008 * smooth(-.045, -.006, t) + .0008 * np.cos(169 * t) + .0008 * np.cos(7 * theta)
        lining.append(wrist + t * lower + radius[:, None] * radial)
    fold = [(1 - t) * rings[-1] + t * lining[0] + lower * offset for t, offset in RETURN]
    return np.concatenate((rings, fold)), np.asarray(lining)


def cut(label, side, wrist, elbow, cap):
    """Shape the free cloth, before pressing it against planks or the serving table."""
    require(label in ("Storm", "Bed", "Await", "Taking", "Rinse") and side in ("L", "R"), "Unknown seated sleeve")
    sign = 1 if side == "L" else -1
    outward = np.array([sign, 0., 0.])
    theta = np.arange(COLUMNS) * (2 * np.pi / COLUMNS)
    sine = np.sin(theta)
    # This point is at the outside of the sleeve cap. The joint lies inside it.
    shoulder = np.array([.218 * sign, -.023, 1.294])
    upper, lower = unit(elbow - shoulder), unit(wrist - elbow)
    hinge = unit(np.cross(upper, lower))
    across = unit(np.cross(lower, UP))
    down = np.cross(lower, across)
    radial = np.cos(theta)[:, None] * across + sine[:, None] * down
    u, v = radial @ hinge, radial @ np.cross(hinge, lower)
    folded = label != "Taking"
    # A snag has pushed the right cuff back on the raised wrist.
    if label == "Storm" and side == "R":
        wrist = wrist - lower * .020
    opening = wrist - lower * (.019 if folded else .014)

    def wrinkles(t):
        return .003 * np.sin(6 * theta + 4 * t) + .0008 * np.cos(9 * theta - 3 * t)

    def shaft(t, direction, radius, depth=1.):
        axis = np.cross(hinge, direction)
        return (radius + wrinkles(t))[:, None] * (u[:, None] * hinge + (v * depth)[:, None] * axis)

    def drape(t, radius, fall):
        offset = (.004 * np.sin(theta * 4 + t) + .0012 * np.sin(6 * theta)) * t ** 4
        if folded:
            offset += t ** 8 * (.003 * np.sin(5 * theta) + .0005 * np.sin(10 * theta))
        return (radius + wrinkles(t))[:, None] * radial + (fall * (1 + sine))[:, None] * down + offset[:, None] * lower

    common = unit(np.cross(outward, upper))
    axis = np.cross(common, upper)
    panel = shaft(.32, upper, .057)
    midway = unit(outward + upper)
    crest = shoulder + (panel @ common)[:, None] * common + (panel @ axis)[:, None] * np.cross(common, midway)
    if label == "Rinse":
        # Both wrists are raised to the basin. Ease the upper seam away
        # from the shoulder before it turns down the outside of the arm.
        crest += .016 * outward
        exposed = smooth(.224, .249, sign * crest[:, 0])
        crest -= exposed[:, None] * (.010 * outward + .010 * UP)
    seam = armhole(cap, outward, crest)
    bend = unit(upper + lower)
    hanging = {"Await": .045, "Taking": .061, "Bed": .008, "Storm": .008, "Rinse": .021}[label]
    if label == "Bed" and side == "R":
        # Pressed between the cheek, the drawn-up knee and the floor.
        bicep = shoulder + .41 * (elbow - shoulder) + shaft(.32, upper, .042, .72)
        elbow_ring = elbow + shaft(.53, bend, .041, 1.32)
        forearm = .52 * elbow + .48 * opening + shaft(.74, lower, .039, .72)
    else:
        bicep = shoulder + .45 * (elbow - shoulder) + .804 * panel
        elbow_ring = elbow + shaft(.53, bend, .045, 1.17) - UP * hanging * .65
        forearm = .53 * elbow + .47 * opening + drape(.74, .038 if label in ("Storm", "Bed") else .047, hanging)
    radius = .045 if folded else .051
    flare = (.21 * elbow + .79 * opening + drape(.90, radius + .007, hanging * .94),
             .034 * elbow + .966 * opening + drape(.98, radius + .0016, hanging * .64))
    lip = opening + drape(1., radius, hanging * .62)
    rings = loft(seam, crest, bicep, elbow_ring, forearm, flare, outward, lip, .013 if label == "Rinse" else .005)
    outer, lining = turnback(rings, opening, wrist, lower, theta)
    return outer, lining, rain_folds.elbow(ROWS, v, theta)
