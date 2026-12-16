"""The sleeping mat. Compressed rushes cross over and under the long cords."""

import math

import numpy as np
from wanqing_fibre import strand
from wanqing_seepage import FLOOR, depth

ROWS = 96
CORDS = (-.172, -.141, .115, .429, .768, 1.091, 1.389, 1.412)
PITCH = .0103
LIFT = .00426
THICKNESS = .00248
CORD_RADIUS = .00152
LOOSE = 39


def rushes(centre, level):
    """An individual station at every crossover keeps the deflection independent of a reed's torn ends."""
    rng = np.random.default_rng(743)
    high = np.array([(-1) ** i for i in range(len(CORDS))])
    rest = level - THICKNESS - LIFT
    for i in range(ROWS):
        start = centre[0] - .92 + rng.uniform(-.036, .045)
        end = centre[0] + .95 + rng.uniform(-.051, .036)
        # Bend around each cord. The free span in between can relax near the neutral plane.
        x = np.r_[start, (np.array(CORDS)[:, None] + (-.008, 0., .008)).ravel(), end]
        offset = (high[:, None] * (.873, 1., .873)).ravel() * (-1) ** i
        z = rest + LIFT * np.r_[rng.uniform(-.68, .51), offset, rng.uniform(-.76, .51)]
        y = centre[1] - .51 + i * PITCH + .00028 * np.sin(8 * x + i) + .00153 * np.sin(6 * x)
        widths = np.full(len(x), THICKNESS)
        widths[[0, -1]] *= rng.uniform(.38, .96, 2)
        material = "Waterlogged reed" if rng.random() < .47 else "Rush fibre"
        yield np.column_stack((x, y, z)), widths, material, rng.uniform(1.66, 1.83)


def scraps():
    """Broken straws settle flat around the weave. Leave the reed tips and the roof pool clear."""
    rng = np.random.default_rng(1901)
    picked = []
    straws = []
    for i in range(LOOSE):
        for _ in range(75):
            x = rng.uniform(-1.292, 1.532)
            y = rng.uniform(-.157, .393)
            length = rng.uniform(.029, .175)
            angle = rng.uniform(-1.39, 1.39)
            dx, dy = length * math.cos(angle), length * math.sin(angle)
            scale = length / 2 + .006
            if y + abs(dy / 2) > .438 or any(math.hypot(x - a, y - b) < r + scale for a, b, r in picked):
                continue
            t = np.linspace(-.5, .5, 17)
            if np.any(depth(x + t * dx, y + t * dy) > 0):
                continue
            picked.append((x, y, scale))
            straws.append((x, y, length / 2, angle))
            break
        else:
            raise ValueError(f"No room for straw {i}")
    return straws


def weave(root, centre, level):
    from workshop import box

    rest = level - THICKNESS - LIFT
    top = rest - LIFT - THICKNESS - .000086
    base = FLOOR + .000054
    span = (ROWS - 1) * PITCH
    edge = centre[1] - .51
    box("Rush core", (centre[0], edge + span / 2, (top + base) / 2), (1.79, span + .021, top - base), "Waterlogged reed", .007, root)
    for i, (axis, widths, shade, ratio) in enumerate(rushes(centre, level)):
        strand(root, "Reed", axis, widths, shade, .437 * i, flatten=ratio)
    for i, x in enumerate(CORDS):
        y = np.linspace(edge - .008, edge + span + .008, 4)
        axis = np.column_stack((np.full(4, x), y, np.full(4, rest)))
        strand(root, "Mat binding", axis, np.full(4, CORD_RADIUS), "Rush fibre", .279 * i)
    for i, (x, y, length, heading) in enumerate(scraps()):
        t = np.linspace(-1., 1., 3)
        z = np.array((.002, .00143, .0025)) + FLOOR
        axis = np.column_stack((x + t * length * math.cos(heading), y + t * length * math.sin(heading), z))
        strand(root, "Shed straw", axis, np.array((.001, .00134, .00067)), "Waterlogged reed", .31 * i)
