"""Along a high ridge overlooking the encirclement. The cloud deck
sits below the stone, with an open channel through the nearer spires.
"""

from math import cos, sin, tau

from mathutils import Vector

from cloud_players import ALTITUDE, CHEN, NING
from empty_hall import distance
from garden import blades, tree
from geometry import Model, light, track
from hill_tracks import edges
from siege import cloud_floor
from stonework import boulder, cliff_path


def shelves(m, p, rng):
    # Keep the saddle beside the actor free of a balustrade. The eye
    # line across the gulf is the central subject of the route.
    track(
        m,
        p,
        p.d[0],
        p.d[-1],
        rng=rng,
        span=1.117,
        apron=0.739,
        columns=4,
        bed="ridge",
        keys=("rock", "quartz", "grey", "shale"),
    )
    cliff_path(m, p, p.d[0], p.d[-1], rng, apron=0.851, depth=34.137)
    edges(p, p.d[0], -11.31, sparse=True)
    edges(p, -11.31, 14.317, signs=(-1,), sparse=True)
    edges(p, 14.317, p.d[-1], sparse=True)
    for y in (-51, -39, -31, -21, -13, -5, 7, 13, 19, 23, 33, 39, 49, 59):
        for s in (-1, 1):
            if s > 0 and -11 < y < 17:
                continue
            # The pines lean above a bend. Carry the trunk and its whole
            # root rock past the outer envelope of the adjacent path.
            edge = max(s * p.edge(y + dy, s) for dy in (-2.3, 0, 2.3))
            x = s * (edge + rng.uniform(2.71, 3.137))
            z = p.elevation(y)
            rise = rng.uniform(5.3, 11.73)
            boulder(m, "ridge", (x, y, z - rise), (2.071, 2.1, rise + 0.317), rng, sides=13, lean=0.03)
            tree(m, (x, y, z - 0.971), rng.uniform(3.71, 7.717), rng, full=False)
            for j in range(11):
                blades(
                    m, (x - s * 0.571, y + rng.uniform(-1.13, 1.13), z - 0.23), rng.uniform(0.37, 0.913), rng
                )
    m.panel("shale", (3.473, NING.y, ALTITUDE - 0.419), (2.291, 3.917, 0.838), spacing=0.317)
    for j in range(3):
        h = rng.uniform(14, 19)
        boulder(
            m,
            "ridge",
            (3.277, NING.y + (j - 1) * 1.33, ALTITUDE - h - 0.131),
            (0.97, 2.13, h),
            rng,
            sides=13,
            lean=0.053,
        )
    # The tower is cut into tessellated strata. No slab floats over the valley.
    m.lathe(
        "charcoal",
        CHEN,
        [(2.913, -25), (4.617, -3.817), (4.931, -0.311), (4.911, -0.057), (4.811, -0.019)],
        sides=53,
    )
    for i in range(43):
        a = tau * i / 43
        r = rng.uniform(4.317, 4.811)
        h = rng.uniform(13, 24)
        boulder(
            m,
            "ridge",
            CHEN + Vector((r * cos(a), r * sin(a), -h - 0.313)),
            (0.737, 0.863, h),
            rng,
            sides=8,
            lean=0.057,
        )
    # Triangular split flags around a single central stone; the two soles
    # rest on the latter throughout, clear of the grout.
    m.lathe("rock", CHEN, [(0.49, -0.047), (0.49, -0.009), (0.481, 0)], sides=37)
    for k in range(5):
        r = 0.491 + 0.831 * k
        n = 11 + k * 5
        for i in range(n):
            corners = []
            for j, radius in ((0, r), (0, r + 0.827), (1, r + 0.827), (1, r)):
                a = tau * (i + j) / n + 0.17 * k + (0.006 if j == 0 else -0.006) / radius
                corners.append(CHEN + Vector((radius * cos(a), radius * sin(a), -0.0037)))
            m.slab(rng.choice(("charcoal", "shale", "rock")), corners, CHEN.z - 0.079, bevel=0.011)
    for i in range(31):
        a = tau * i / 31
        x = CHEN.x + cos(a) * 4.771
        y = CHEN.y + sin(a) * 4.771
        boulder(m, "shale", (x, y, CHEN.z - 0.071), (0.179, 0.231, rng.uniform(0.17, 0.441)), rng)
        blades(m, (x, y, CHEN.z - 0.073), rng.uniform(0.317, 0.91), rng, stems=9)


def landscape(p, rng):
    distance("Cloud gap | spires")
    m = Model("Cloud gap | ridge")
    shelves(m, p, rng)
    m.build()
    m = Model("Cloud gap | lateral ranges")
    cloud_floor(m, -1.31, -2.57)
    for i in range(47):
        a = tau * i / 47
        x = 8.1 + cos(a) * rng.uniform(19, 44)
        y = 1.37 + sin(a) * rng.uniform(28, 79)
        if abs(x) < 11.77:
            continue
        w = rng.uniform(1.39, 5.113)
        height = rng.uniform(2, 39.73)
        boulder(m, "ridge", (x, y, -8.31), (w, w * 1.47, height + 8.317), rng, sides=17, lean=0.171)
        if i % 2:
            tree(m, (x, y, height - 3.21), rng.uniform(3.1, 7.137), rng, full=False)
    m.build()
    light(
        "Cloud gap | rim",
        NING + Vector((1.717, -0.517, 2.17)),
        4.177,
        color=(0.637, 0.871, 1.417),
        landmark=True,
    )
    light(
        "Cloud gap | reflection",
        NING + Vector((1.113, 1.37, 1.467)),
        3.113,
        color=(1.237, 0.831, 0.417),
        landmark=True,
    )
