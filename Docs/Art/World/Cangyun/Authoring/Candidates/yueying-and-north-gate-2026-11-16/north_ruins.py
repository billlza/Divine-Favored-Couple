"""The two standing ends of the gate, their buttresses and broken retaining work."""

import math
import random

import numpy as np

from architecture import box, flagstone, profile_prism
from glacial_surfaces import snow_patch
from north_masonry import carved_panel, hewn_stone, masonry_course

STAIR_START, TREAD, RISE, STAIRS = 8.77, .64, .168, 14
STAIR_BASE = 4.23
COURT = STAIR_BASE + RISE * STAIRS
STAIR_END = STAIR_START + STAIRS * TREAD
GATE_Y = 21.0
LEFT = (-8.57, 7.26, 16.93)
RIGHT = (9.37, 6.45, 9.84)


def steps(collection, m, rng):
    box("Foundation beneath the threshold", (0, (STAIR_END + 30.2) * .5, COURT - 1.38),
        (34, 30.2 - STAIR_END, 2.72), collection, m["stone"], .058)
    for row, y in enumerate(np.arange(STAIR_END + .41, 30.15, .82)):
        for x in np.arange(-16.25, 16.3, 1.54) + .49 * (row % 2):
            flagstone("Threshold paving", (x, y, COURT - .039), (1.508, .81, .102),
                      collection, rng.choice(m["faces"]), rng)
    for i in range(STAIRS):
        y = STAIR_START + (i + .5) * TREAD
        z = STAIR_BASE + (i + 1) * RISE
        width = 15.9 - .065 * i
        box("Threshold stair foundation", (0, y, (z + STAIR_BASE - .32) / 2),
            (width, TREAD + .026, z - STAIR_BASE + .32), collection, m["stone"], .011)
        borders = np.linspace(-width / 2, width / 2, 12)
        borders[1:-1] += [rng.uniform(-.34, .34) for _ in borders[1:-1]]
        for a, b in zip(borders, borders[1:]):
            x = (a + b) * .5
            material = rng.choice(m["faces"])
            flagstone("Threshold stair slab", (x, y, z - .053), (b - a - .018, .626, .127), collection, material, rng)
            hewn_stone("Dressed riser below the worn tread", (x, y - .306, z - .093),
                       (b - a - .024, .154, .175), collection, material, rng, wear=.22)
            if rng.random() < (.48 if abs(x) > 3.0 else .26):
                snow_patch("Thin snow on hewn treads", (x + .11, y - .053, z + .012),
                           (min(b - a, rng.uniform(.24, 1.16)), rng.uniform(.19, .58), .045),
                           collection, m["snow"], rng)
    for side, outer in ((-1, 25.3), (1, 22.4)):
        ys = (15.1, 16.7, 18.8) if side < 0 else (15.7, 17.25, 19.0)
        for index, yy in enumerate(ys):
            inner = 7.32 + index * .58
            a, b = sorted((side * inner, side * (outer - index * .65)))
            for k in range(3):
                z = COURT - 1.93 + k * .66 + index * .18
                masonry_course("Stepped retaining wall face", a, b - .23 * k, yy, z, 2.02, .72, 8,
                               collection, m["faces"], rng)
            for i in range(7):
                x = rng.uniform(a + .1, b - .18)
                snow_patch("Snow caught on the retaining ledge", (x, yy - .72, COURT - .27 + .18 * index),
                           (rng.uniform(.32, 2.14), rng.uniform(.28, .76), .077), collection, m["snow"], rng)


def mouldings(name, x, y, z, span, depth, collection, m, rng):
    for lift, width, overhang, thickness in ((0, 1.05, .84, .36), (.26, 1.01, .60, .27),
                                            (.49, .96, .40, .22), (.66, .91, .16, .20)):
        hewn_stone(f"{name} · projecting layer", (x, y - .23 * overhang, z + lift),
                   (span * width, depth + overhang, thickness), collection,
                   rng.choice(m["faces"]), rng, wear=.20)
    for dx in np.linspace(-span * .31, span * .36, 5):
        snow_patch(f"{name} · wind-packed snow", (x + dx, y - depth * .47, z + .737),
                   (span * rng.uniform(.092, .24), .36, .078), collection, m["snow"], rng)


def broken_backing(x, y, width, height, side, collection, m, rng):
    # The back and the fractured core carry the veneer and remain visible from either side.
    count = math.ceil(height / .83)
    for i in range(count):
        t = (i + .5) / count
        z = COURT + .83 + i * .83
        offset = side * width * (.15 * t - .08 * math.sin(t * 12))
        inner = width * (.49 - .062 * t) + .11 * math.sin(17 * t)
        outer = width * (.49 - .23 * t) + .23 * math.sin(14 * t)
        a, b = sorted((x + offset + side * outer, x + offset - side * inner))
        masonry_course("Fractured pier core", a, b, y + .51, z, 4.1 - .94 * t, .92,
                       3 if t < .77 else 2, collection, m["faces"], rng)


def pier(spec, collection, m, rng):
    x, width, height = spec
    side = math.copysign(1, x)
    y = GATE_Y + .61 * side
    broken_backing(x, y, width, height - .92, side, collection, m, rng)
    mouldings("Battered stone footing", x, y - .12, COURT + .35, width * 1.19, 5.3, collection, m, rng)
    mouldings("Stepped plinth collar", x + .1, y - .33, COURT + 1.25, width * .98, 4.91, collection, m, rng)
    tall = height > 15
    panel_width = 2.06 if tall else 1.33
    panel_height = 6.16 if tall else 3.92
    panel_mid = COURT + (6.17 if tall else 4.14)
    front = y - 2.15
    carved_panel("West incised gate panel" if tall else "East incised gate panel",
                 x - .14 * side, front + .14, panel_mid, panel_width, .82, panel_height,
                 collection, m["dressed"])
    for sign in (-1, 1):
        for layer, outset, depth in ((0, .12, .65), (1, .31, .75), (2, .58, .96)):
            cx = x - .14 * side + sign * (panel_width * .5 + outset)
            hewn_stone("Deeply rebated jamb", (cx, front - depth * .33, panel_mid + .03 * sign),
                       (.19 + .10 * layer, depth, panel_height + .41 + .34 * layer),
                       collection, rng.choice(m["faces"]), rng, wear=.18)
        cx = x + sign * width * .37
        for j, length in enumerate((2.6, 3.16, 2.31) if tall else (1.91, 2.72)):
            z = COURT + 2.57 + j * (2.67 if tall else 2.01)
            hewn_stone("Split dressed facing block", (cx, front + .051 * j, z), (1.11, 1.14, length),
                       collection, m["dressed"], rng, wear=.31, rotation=(.014 * j, .023 * sign, -.027 * sign))
    mouldings("Lintel seat remaining above the recess", x - side * .24, y - .33,
              panel_mid + panel_height * .5 + .11, width * .81, 4.37, collection, m, rng)
    if tall:
        mouldings("Fractured inner lintel shoulder", x - side * 1.04, y + .13, COURT + 12.68,
                  width * .94, 4.58, collection, m, rng)
    for j, (u, dx, rise) in enumerate(((.83, -.21, 2.12), (.94, .22, 1.63), (.92, -.54, 1.24))):
        hewn_stone("Jagged split crown", (x + width * dx * .52 + .19 * side, y + .27 * j, COURT + height * u),
                   (width * (.20 + .04 * j), 2.36 - .28 * j, rise), collection, rng.choice(m["faces"]), rng,
                   wear=.49, rotation=(.07 * j, .19 * side * (-1) ** j, .11))


def buttress(side, collection, m, rng):
    left = side < 0
    origin = LEFT[0] if left else RIGHT[0]
    y = 19.82 if left else 20.57
    stations = ((2.0, 11.7), (4.27, 10.5), (6.64, 8.34), (9.24, 5.88), (12.01, 3.53), (14.6, 1.69)) if left else (
        (2.41, 6.6), (4.57, 5.67), (6.76, 4.27), (8.96, 3.05), (11.25, 1.30))
    for index, (offset, height) in enumerate(stations):
        x = origin + side * offset
        depth = 4.8 - index * .27
        for row in range(math.ceil(height / .87)):
            level = .43 + row * .86
            if level > height:
                continue
            width = 2.99 - .68 * level / height
            rear = y + .46 * index + .91 * level / height
            masonry_course("Stepping wall broken into courses", x - width * .5, x + width * .5, rear,
                           COURT - .35 + level, depth, .92, 2, collection, m["faces"], rng)
        snow_patch("Snow lying along a broken curtain-wall lip", (x, y - depth * .35 + .46 * index,
                   COURT - .35 + .43 + math.floor((height - .43) / .86) * .86 + .455), (1.58, 1.14, .119),
                   collection, m["snow"], rng)
    for index, (offset, height, depth) in enumerate(((2.69, 8.86, 2.86), (5.76, 4.94, 2.64)) if left else ((3.70, 4.77, 2.47),)):
        x = origin + side * offset
        raw = ((-1.3, -.54), (1.51, -.53), (1.22, height * .55), (1.16, height * .94),
               (.47, height), (-.65, height * .93), (-.92, height * .72))
        foot = profile_prism("Sloping gate buttress", (x, y - 3.15 + .33 * index, COURT - .28),
                             raw, depth, collection, m["dressed"], bevel=.069)
        for vertex in foot.data.vertices:
            t = max(0, vertex.co.z) / height
            vertex.co.y += (depth * .61 + .31) * t
            vertex.co.x -= side * .38 * t
        foot.data.update()
        mouldings("Broken buttress cap", x - side * .13, y - 1.62, COURT + height - .37,
                  2.44, 2.04, collection, m, rng)


def gate_ruin(collection, m):
    rng = random.Random(6221)
    steps(collection, m, rng)
    for spec in (LEFT, RIGHT):
        pier(spec, collection, m, rng)
        buttress(math.copysign(1, spec[0]), collection, m, rng)
