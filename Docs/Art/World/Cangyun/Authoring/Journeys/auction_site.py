"""Temporary field camp where the mountain trail meets the car park."""

from math import pi, sin
from random import Random

from auction_marks import LEVEL
from barter_goods import field_trunk, stock
from camp_footing import PARKING, apron, footings
from cliff_pines import ledges, roots
from encampment import tent
from geometry import Model, light, track, weather
from hill_tracks import edges, ramble
from motorcars import AXLES, DECK, SEATS, axle, shell
from mountains import watershed, wooded_peak
from printing_street import AMBER, WHITE, pin_lamp, standard
from siege import cloud_floor
from stonework import cliff_path
from summit_spurs import fold, timberline


def mooring(m, x, y, z, height):
    m.pole("iron", (x, y, z - 0.19), (x, y, z + height + 0.21), 0.043, 0.027, sides=9)
    for k in range(3):
        h = z + 0.13 + k * 0.143
        m.pole("silver", (x, y, h), (x, y, h + 0.063), 0.057, sides=11)


def lighting(m, a, b, z, run, count):
    # The hooks and the coloured lamps both hang from the same catenary.
    from math import cosh

    side = 1 if b > a else -1
    h = 3.437
    for d in (a, b):
        mooring(m, run, d, z, h)

    def point(t):
        d = a + (b - a) * t
        sag = 0.917 * (cosh(t * 2.0 - 1) - cosh(1.0))
        return run, d, z + h + sag

    m.cable("vinyl", [point(j / 96) for j in range(97)], 0.013, sides=6)
    for j in range(count):
        x, d, v = point((j + 0.5) / count)
        m.pole("iron", (x, d, v), (x, d, v - 0.149), 0.021, sides=7)
        m.cushion("paperLight" if j % 3 == 1 else "lamp", (x, d, v - 0.211), (0.057, 0.057, 0.079), sides=13)
        if j % 2 == 1:
            light("Camp | bridge", (x - 0.041 * side, d, v - 0.29), 0.71, color=AMBER)


def forecourt():
    pad = Model("Camp | deck")
    pad.panel("wornFloor", (8.017, 1.31, LEVEL - 0.163), (12.079, 17.317, 0.326), spacing=0.427)
    pad.build()
    m = Model("Camp | canopy")
    m.box("shale", (7.71, 1.413, LEVEL - 14.611), (13.683, 18.617, 28.737))
    for j in range(23):
        d = -6.713 + j * 0.731
        x = 11.391 + 0.37 * sin(j * 5.117)
        m.box("ridge", (x, d, LEVEL - 9.331), (4.073, 1.441, 17.91))
    lighting(m, -5.117, 5.31, LEVEL, 8.81, 17)
    lighting(m, 5.37, -5.11, LEVEL, 2.413, 11)
    # Rolled over each beam. Curved grain and shallow hand-tensioned flutes
    # follow the seams over the whole span.
    for s in (-1, 1):
        d = -5.117 if s < 0 else 5.33
        mooring(m, 5.617, d, LEVEL, 4.691)
        m.pole("iron", (2.413, d, LEVEL + 3.591), (5.617, d, LEVEL + 4.731), 0.047, sides=9)
        m.pole("iron", (8.81, d, LEVEL + 3.591), (5.617, d, LEVEL + 4.731), 0.047, sides=9)
    m.pole("iron", (5.617, -5.147, LEVEL + 4.69), (5.617, 5.41, LEVEL + 4.69), 0.047, sides=9)
    for s in (-1, 1):
        previous = None
        for j in range(97):
            v = j / 96
            d = -5.17 + 10.61 * v
            row = []
            for i in range(31):
                u = i / 30
                crest = 4.783 - 1.277 * u - 0.091 * sin(pi * v) - 0.17 * sin(pi * u)
                fold = 0.043 * sin(pi * u) * sin(31 * pi * v + u)
                row.append(m.mapped((5.617 + s * 3.517 * u, d, LEVEL + crest + fold), 3.18 * u, 10.61 * v))
            if previous:
                m.band("fadedIndigo" if j % 24 in (0, 1) else "moonFlax", previous, row, smooth=True)
            previous = row
    for i, (x, d) in enumerate(((5.731, 7.713), (10.413, -4.057), (11.397, 3.911))):
        tent(m, (x, d, LEVEL), 1.67 + 0.187 * i, shade=("linen", "sandFlax", "fadedIndigo")[i])
    for j in range(3):
        field_trunk(m, 6.761 + j * 0.991, -5.819, LEVEL, 0.839)
    for x, d, h in ((3.17, -2.63, 3.347), (6.33, 1.11, 4.117), (5.17, 3.13, 3.91)):
        m.pole("vinyl", (x, d, LEVEL + h), (x, d, LEVEL + 4.737 - 0.39 * abs(x - 5.617)), 0.013, sides=6)
        pin_lamp(m, (x, d, LEVEL + h), 0.811, 2.417, cool=x > 5.73)
    m.build()
    light("Camp | softbox", (3.413, 0.177, LEVEL + 2.137), 2.671, color=(1.0, 0.729, 0.533), landmark=True)
    light("Camp | edge", (6.491, -2.83, LEVEL + 1.97), 2.13, color=WHITE, landmark=True)
    light("Camp | bidder", (5.057, 0.613, LEVEL + 2.091), 1.671, color=(1.0, 0.77, 0.49), landmark=True)
    light("Camp | aloft", (3.513, 2.437, LEVEL + 2.391), 2.217, color=(0.87, 0.761, 0.531), landmark=True)


def supplies(rng):
    z = 17.331
    pad = Model("Camp | stores")
    pad.box("wornFloor", (4.513, -18.171, z - 0.127), (7.117, 8.117, 0.254))
    pad.box("shale", (4.971, -18.171, z - 8.717), (6.731, 8.391, 16.971))
    tent(pad, (5.517, -17.773, z), 1.719)
    stock(pad, 2.571, -19.017, z, rng)
    field_trunk(pad, 2.747, -16.783, z)
    field_trunk(pad, 2.747, -15.911, z)
    field_trunk(pad, 2.711, -16.317, z + 0.493, 0.741)
    field_trunk(pad, 4.391, -20.71, z, 1.091)
    lighting(pad, -21.73, -14.731, z, 3.093, 7)
    pad.build()


def parking_surface(m, x, d, z, side):
    m.panel("concrete", (x, d, z - 0.173), (7.73, 6.31, 0.346), spacing=0.41)
    m.box("shale", (x, d, z - 17.331), (7.61, 6.23, 34.13))
    for k in (-1, 1):
        m.box("oldLinen", (x + k * 2.861, d, z + 0.001), (0.077, 5.77, 0.003))
        m.box("tyre", (x + k * 1.437, d + side * 2.13, z + 0.083), (1.891, 0.261, 0.166))
        m.box("bronze", (x + k * 1.437, d + side * 2.13, z + 0.163), (1.311, 0.213, 0.016))
    mooring(m, x + side * 3.313, d, z, 4.13)
    pin_lamp(m, (x + side * 3.313, d, z + 4.031), 1.133, 6.13, cool=True)


def cars(p):
    for j, (d, x) in enumerate(PARKING):
        z = p.elevation(d) - 0.137
        side = 1 if x > 0 else -1
        floor = Model(f"Camp | car park {j}")
        parking_surface(floor, x, d, z, side)
        apron(floor, p, x, d, z, side)
        floor.build()
        for k in (-1, 1):
            label = f"Camp | vehicle {j} {k}"
            v = Model(label)
            w = Model(label + " | running gear")
            shell(v, 0.0, 0.0, 1, SEATS[(j + (k + 1) // 2) % 4], k == 1)
            for y in AXLES:
                axle(w, 0.0, y)
            for part in (v, w):
                obj = part.build()
                obj.rotation_euler.z = -0.071 * side if side > 0 else pi
                obj.location = (x + k * 1.437, d, z - DECK)
            light("Camp | headlight", (x + k * 1.437, d - 2.49 * side, z + 0.711), 1.91, color=WHITE)


def ground(p, rng):
    m = Model("Camp | track")
    for a, b in ((-57.0, -23.91), (26.0, 67.0)):
        ramble(m, p, a, b, 1.417)
        edges(p, a + 0.41, b - 0.41, sparse=True)
    track(
        m,
        p,
        -23.91,
        26.0,
        keys=("wet", "wornFloor", "wornFloor"),
        columns=6,
        span=0.791,
        apron=0.417,
        base=0.391,
        bed="shale",
        rng=rng,
    )
    cliff_path(m, p, -57.0, 67.0, rng, apron=1.371, depth=57.0)
    for j in range(18):
        d = -54.71 + j * 6.89
        s = 1 if j % 2 else -1
        if s > 0 and -24.91 < d < 12.71:
            s = -1
        standard(m, p, d, s, 2.713 + 0.231 * sin(d))
    weather(m, "stars", ((-11.0, 12.0), (31.0, 67.0), (14.47, 23.0)), 711, 0.013, rng)
    m.build()


def horizon(p):
    rng = Random("The summit at dusk")
    hills = watershed(
        rng,
        base=-39.0,
        centre=(0.171, -6.71),
        radii=(87.0, 143.0, 203.0),
        heights=(81.31, 141.0, 163.0),
        terrain="gorge",
        columns=391,
        rows=43,
        sculpt=fold,
    )
    timberline(hills)
    m = Model("Camp | shale and pines")
    for s in (-1, 1):
        for j in range(13):
            d = -61.0 + j * 9.97 + rng.uniform(-1.0, 2.0)
            x = s * rng.uniform(25.0, 53.0)
            h = rng.uniform(11.31, 37.81)
            if j % 3 == 2:
                ledges(m, x, d, h, 6.31, 8.931, rng)
            else:
                wooded_peak(m, (x, d, h), (6.11, 7.871, h + 33.71), 3.117, rng, 9, resolution=27)
        for j in range(21):
            d = -55.411 + j * 5.83
            if s > 0 and -24.31 < d < 12.51:
                continue
            if any(abs(d - mark) < 4.117 for mark, _ in PARKING):
                continue
            roots(m, p.edge(d, s) + s * 1.31, d, p.elevation(d), s, rng.uniform(2.1, 5.9), rng)
    cloud_floor(m, 0.0, 5.11)
    m.build()


def camp(p, rng):
    ground(p, rng)
    forecourt()
    supplies(rng)
    cars(p)
    horizon(p)
    footings(p)
