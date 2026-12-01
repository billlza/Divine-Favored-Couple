"""Rock escarpments and four receding ranges beyond the glacial pass."""

from dataclasses import dataclass

import numpy as np

from landscape import LONG_CREST, SADDLE_CREST, Ridge, grid, mountains, noise, smooth
from north_surfaces import SNOW_ATTR, point_weights


SHOULDERS = (
    Ridge((-76, 79), 40, 69, 91, -.26, LONG_CREST),
    Ridge((-73, 119), 45, 79, 75, -.24, SADDLE_CREST),
    Ridge((-114, 183), 61, 93, 76, -.21),
    Ridge((-113, 266), 58, 115, 75, -.24, LONG_CREST),
    Ridge((113, 150), 62, 89, 100, .27, LONG_CREST),
    Ridge((153, 206), 81, 112, 129, .25, SADDLE_CREST),
    Ridge((99, 234), 47, 89, 63, .36),
    Ridge((176, 310), 93, 138, 105, .27, LONG_CREST),
)


@dataclass(frozen=True)
class Range:
    name: str
    distance: float
    fore_slope: float
    base: float
    stations: tuple[tuple[float, float], ...]
    seed: int


RANGES = (
    Range("Near spurs cut by the glacial gorge", 328, 143, -55, (
        (-225, -55), (-178, 28), (-128, 73), (-98, 54), (-74, 55), (-58, 46), (-45, 44),
        (-32, 34), (-19, 27), (-10, 17), (3, 8), (16, 19), (27, 34), (42, 46), (55, 51),
        (74, 61), (89, 67), (113, 74), (144, 85), (182, 57), (229, -55),
    ), 107),
    Range("Mid-distance cirques and hanging valleys", 657, 208, -69, (
        (-411, -69), (-337, 51), (-266, 111), (-223, 146), (-153, 119), (-100, 106),
        (-68, 97), (-45, 88), (-26, 74), (-12, 65), (5, 74), (23, 87), (47, 98),
        (65, 98), (86, 85), (106, 75), (131, 101), (173, 121), (206, 134),
        (255, 145), (305, 131), (410, -69),
    ), 461),
    Range("High snow range beyond the cirques", 1210, 310, -103, (
        (-744, -103), (-617, 104), (-460, 182), (-310, 189), (-239, 163), (-191, 169),
        (-158, 159), (-115, 178), (-87, 158), (-59, 164), (-31, 173), (0, 180),
        (24, 194), (46, 182), (66, 199), (88, 187), (112, 175), (152, 160),
        (194, 171), (249, 182), (339, 206), (501, 189), (749, -103),
    ), 640),
    Range("Remote peaks on the horizon", 2300, 575, -127, (
        (-1400, -127), (-1130, 196), (-720, 375), (-515, 357), (-404, 347), (-287, 388),
        (-212, 359), (-137, 378), (-67, 361), (-6, 394), (36, 383), (65, 424), (110, 390),
        (144, 366), (182, 384), (239, 347), (309, 360), (435, 398), (681, 461),
        (989, 382), (1390, -127),
    ), 922),
)


def rock_shelves(x, y):
    grade = mountains(x, y, SHOULDERS, -31 + .025 * y, 739)
    exposed = smooth(4, 32, grade) * (1 - .50 * smooth(38, 72, grade))
    tilt = x + .41 * y + 2.3 * noise(x, y, 9.2, 601)
    clefts = 1 - smooth(.035, .31, abs(noise(tilt, y * .47, 6.7, 795)))
    fracture = 1 - smooth(.068, .34, abs(noise(x - .14 * y, y, 2.55, 127)))
    strata = grade * .91 + .31 * x - .23 * y + 2.6 * noise(x, y, 4.4, 132)
    steps = 1.68 * np.tanh(2.1 * np.sin(strata)) + .46 * np.sin(3.0 * strata)
    blocks = 1.38 * noise(x + y * .19, y, 2.04, 951)
    return grade + exposed * (steps + blocks - 4.1 * clefts - 1.18 * fracture)


def slope_snow(steep, gullies, height):
    packed = 1 - smooth(.92, 2.25, steep - .52 * gullies)
    return np.clip(.12 + .86 * packed + .23 * gullies + .23 * smooth(19, 145, height), 0, 1)


def range_surface(plan, collection, material):
    stations, heights = np.asarray(plan.stations).T
    x, fall = np.meshgrid(np.linspace(stations[0], stations[-1], 481), np.linspace(-1, 1, 111))
    size = plan.distance
    lean = .041 * fall * np.sin(18.1 * x / size + plan.seed)
    shifted = x + size * (lean + .011 * noise(x, fall * size, size * .115, plan.seed))
    y = size + fall * plan.fore_slope + size * .031 * np.sin(x * 13.4 / size)
    y += size * .024 * noise(x, fall * size, size * .124, plan.seed + 1)
    splay = size * (.009 + .071 * abs(fall))
    crest = .52 * np.interp(shifted, stations, heights)
    crest += .24 * (np.interp(shifted - splay, stations, heights) + np.interp(shifted + splay, stations, heights))
    edge = smooth(0, size * .07, crest - plan.base)
    serration = (1 - abs(noise(shifted, plan.seed, size * .018, plan.seed + 2))) ** 3
    crest += edge * size * (.008 * serration + .006 * noise(shifted, plan.seed, size * .008, plan.seed + 3))
    slope = np.interp(fall, (-1, -.75, -.54, -.33, -.14, 0, .26, .58, 1),
                      (0, .15, .30, .45, .69, 1, .80, .44, 0))
    relief = (crest - plan.base) * slope

    across = shifted + .22 * y + size * .018 * noise(x, y, size * .063, plan.seed + 4)
    folds = noise(across, y * .44, size * .031, plan.seed + 5)
    ravines = 1 - smooth(.037, .30, abs(folds))
    secondary = noise(x - .25 * y, y * .70, size * .015, plan.seed + 6)
    bedding = np.sin((relief + .21 * x) * 236 / size + 3.2 * secondary)
    folded_slope = 1 - .53 * smooth(.60, 1, slope)
    relief *= 1 + folded_slope * (.083 * folds - .083 * ravines + .034 * secondary + .012 * bedding)
    z = plan.base + relief
    dzdx = np.gradient(z, axis=1) / np.gradient(x, axis=1)
    dzdy = np.gradient(z, axis=0) / np.gradient(y, axis=0)
    steep = np.hypot(dzdx, dzdy)
    bowl = .62 * ravines + .48 * secondary - .28 * abs(folds)
    avalanche = 1 - smooth(.68, 2.08, steep - .37 * bowl)
    drift = noise(x + .43 * y, y * .41, size * .042, plan.seed + 11)
    high_snow = smooth(70, 320, z) * (.17 + .38 * smooth(-.42, .45, drift - .38 * folds))
    snow = np.clip(.10 + .72 * avalanche + .29 * bowl + high_snow, 0, 1)
    obj = grid(plan.name, x, y, z, collection, material, "alpine_range")
    point_weights(obj, SNOW_ATTR, snow)


def mountains_beyond_pass(collection, material):
    for plan in RANGES:
        range_surface(plan, collection, material)
