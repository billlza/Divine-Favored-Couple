"""Chapter 314. Water overtakes the bend in the timberline before the
second disturbance crosses the steps from below. No attacker is shown.
"""

from math import cos, sin

from afterglow import cascade
from craft import column, roof, stone_lamp
from crossings import lotus
from forest_landing import pine_stand
from garden import blades, tree
from geometry import Model, light, track
from inspections import examine
from mountains import mesa, watershed, wooded_peak
from movement import clip
from orders import rails
from reed_grove import bamboo
from replay_camera import dolly, moves
from sky_watch import DECK, END, answering_grove, watch
from stonework import boulder, cliff_path, ring_seal

WATER = DECK - 0.329


def high_pond(m, rng):
    from cliff_pines import cliff_pine, ledges
    from mathutils import Vector

    # The high pond closes against ledges on all four sides. Its spillway
    # runs under the south stairs. Keep the north pavilion on open water.
    m.panel(
        "pond", (0.347, 25.871, WATER - 0.134), (54.119, 42.217, 0.268), spacing=0.861
    )
    for side in (-1, 1):
        for k in range(15):
            x = side * rng.uniform(21.8, 24.9)
            y = 5.79 + 2.773 * k
            h = rng.uniform(4, 12)
            boulder(m, "ridge", (x, y, 7.376), (4.317, 4.617, h), rng, sides=17)
            if k % 2 == 1:
                pine_stand(
                    m, (x, y, 7.446 + 0.773 * h), rng.uniform(5.737, 9.32), rng, 3
                )
        ledges(m, side * 23.781, 21.641, 28.479, 6.683, 8.119, rng)
        for k in range(7):
            x = side * (7.371 + 3.216 * k)
            z = rng.uniform(5.161, 10.419)
            boulder(m, "ridge", (x, 5.119, 4.731), (3.731, 3.641, z), rng, sides=13)
            pine_stand(
                m, (x, 5.119, 4.827 + 0.753 * z), rng.uniform(4.761, 7.319), rng, 2
            )
        for k in range(13):
            x = side * (4.21 + 1.659 * k)
            y = 47.391 + rng.uniform(-0.36, 0.717)
            z = rng.uniform(8.015, 15.611)
            boulder(m, "shale", (x, y, 5.32), (3.164, 3.219, z), rng, sides=17)
        ledges(m, side * 11.97, 46.73, 30.347, 6.17, 6.343, rng)
        ledges(m, side * 18.81, 40.919, 32.319, 6.13, 8.43, rng)
    ledges(m, -1.831, 55.811, 41.163, 9.737, 7.412, rng)
    for x, y, h, width in ((-12.09, 35.369, 9.167, 3.11), (10.681, 35.127, 6.49, 2.43)):
        # The lip sits on a shelf leading back into the watershed.
        mesa(
            m,
            (x, y + 3.83, WATER + h - 0.331),
            (4.379, 4.338, 23),
            rng,
            key="shale",
            resolution=32,
        )
        m.slab(
            "ridge",
            [
                (x + u * width, y + d, WATER + h - 0.101)
                for u, d in (
                    (-0.717, 0.13),
                    (0.719, 0.11),
                    (0.816, 8.16),
                    (-0.831, 8.623),
                )
            ],
            WATER + h - 1.117,
            bevel=0.109,
        )
        m.panel(
            "pond",
            (x, y + 4.32, WATER + h - 0.059),
            (width, 8.736, 0.156),
            spacing=0.393,
        )
        for side in (-1, 1):
            for j in range(9):
                u = x + side * (0.53 * width + rng.uniform(0.436, 1.617))
                v = y + 0.421 + 0.924 * j
                r = rng.uniform(0.93, 2.34)
                boulder(
                    m,
                    "shale",
                    (u, v, WATER + h - 0.94),
                    (r, 1.743, 1.971),
                    rng,
                    sides=12,
                )
                if j % 4 == 0:
                    cliff_pine(
                        m, Vector((u, v - 0.341, WATER + h + 0.341)), side, 3.973, rng
                    )
        cascade(m, (x, y, WATER + h), width, h, rng)
    for x in (-5.841, 6.813):
        for j in range(12):
            y = 5.611 + j * 2.87
            m.pole("coal", (x, y, 4.031), (x, y, DECK - 0.427), 0.693, 0.916, sides=9)
    for side in (-1, 1):
        for j in range(38):
            y = rng.uniform(6.617, 33.913)
            x = (6.639 if side == 1 else -5.617) + side * rng.uniform(-0.331, 0.693)
            if 10.817 < y < 22.681 and side == -1:
                x -= 0.463
            r = rng.uniform(0.32, 0.969)
            boulder(
                m, "moss", (x, y, WATER - 0.191), (r * 1.371, r * 0.943, r * 0.816), rng
            )
            blades(
                m,
                (x - 0.17 * side, y + 0.31, WATER + 0.113),
                rng.uniform(0.49, 1.49),
                rng,
            )
            if j % 4 == 1:
                lotus(
                    m,
                    (x + side * rng.uniform(1.5, 3.63), y, WATER + 0.096),
                    rng.uniform(0.381, 0.773),
                    rng,
                )


def landing(m, rng):
    # Deck to water. The straight walk has a constant height from metre
    # five to the end. Inlay and parapet remain well outside the corridor.
    m.box("basalt", (0.531, 23.331, DECK - 3.931), (11.361, 36.662, 7.492))
    for j in range(23):
        for i in range(7):
            x = -4.32 + i * 1.617
            y = 5.797 + 1.594 * j
            tone = rng.choice(("grey", "shingle", "shingle", "pale"))
            m.panel(tone, (x, y, DECK - 0.103), (1.611, 1.588, 0.206), spacing=0.419)
    for x in (-4.93, 5.997):
        for k in range(26):
            y = 5.683 + k * 1.364
            m.box("jet", (x, y, DECK + 0.018), (0.487, 1.361, 0.174))
            m.box("brassThread", (x, y, DECK + 0.11), (0.031, 1.36, 0.016))
            if k % 4 == 1:
                stone_lamp(m, x, y, DECK + 0.119, 0.836)
        for side in (-1, 1):
            m.pole(
                "blackSteel",
                (x + 0.127 * side, 5.678, DECK + 0.114),
                (x + 0.127 * side, 40.41, DECK + 0.114),
                0.0143,
                sides=8,
            )
    ring_seal(m, (3.638, 15.941, DECK + 0.011), 1.497, key="brassThread", count=18)
    ring_seal(
        m, (3.638, 15.941, DECK + 0.008), 1.059, key="vitreous", count=24, offset=0.031
    )
    for y in (7.49, 25.71, 33.37):
        for s in (-1, 1):
            x = -4.334 if s < 0 else 5.191
            tree(
                m,
                (x, y, DECK - 0.117),
                rng.uniform(4.16, 6.49),
                rng,
                species="pine",
                full=True,
                fine=True,
            )
            for k in range(5):
                boulder(
                    m,
                    "moss",
                    (x + cos(k) * 0.609, y + sin(k) * 0.657, DECK - 0.134),
                    (0.436, 0.561, 0.519),
                    rng,
                )
    for x in (-1.694, 2.484):
        for y in (37.714, 41.31):
            column(m, x, y, DECK - 0.17, 4.76, 0.134, "ebony", "bronze")
    roof(
        m,
        (0.395, 39.512, DECK + 4.517),
        7.84,
        6.713,
        1.16,
        colour="tile",
        frame="ebony",
    )
    for j in range(2):
        m.box("elm", (0.395, 37.714 + j * 3.596, DECK + 4.261), (5.13, 0.193, 0.217))
    light(
        "Platform | pale water bounce",
        (1.913, 14.571, 13.411),
        1.918,
        color=(0.851, 0.931, 1.111),
    )
    light("Platform | last rim", (5.57, 17.173, 14.107), 2.31, color=(1, 0.705, 0.394))


def summit(p, rng):
    watershed(rng, base=-31, radii=(92, 165, 319), heights=(74, 141, 218), window=0.293)
    m = Model("Above the timberline")
    cliff_path(m, p, -51, 5, rng, apron=1.8, depth=54)
    track(
        m,
        p,
        -51,
        5,
        keys=("grey", "old", "shingle"),
        span=0.951,
        columns=5,
        bed="brick",
        apron=1.719,
        rng=rng,
    )
    for side in (-1, 1):
        rails(m, p, -43, 4.96, side, apron=1.411, key="grey")
        for j in range(6):
            y = -39.371 + j * 7.821
            x = p.edge(y, side) + side * 1.113
            z = p.elevation(y)
            stone_lamp(m, x, y, z, 0.837)
            boulder(
                m, "shale", (x + 1.936 * side, y, z - 3.01), (1.747, 2.737, 3.337), rng
            )
            tree(
                m,
                (x + 1.546 * side, y, z - 0.813),
                rng.uniform(3.37, 6.716),
                rng,
                species="pine" if j % 2 else "maple",
                full=j % 3 == 0,
            )
            bamboo(
                m,
                (x + 1.613 * side, y - 0.104, z - 0.679),
                rng.uniform(3.24, 5.113),
                rng,
                fine=False,
                facing=1.571 * (1 - side),
            )
        for j in range(12):
            x = side * rng.uniform(40.746, 63.191)
            y = -69.813 + 11.961 * j
            high = rng.uniform(12.84, 45.06)
            wooded_peak(
                m,
                (x, y, high),
                (rng.uniform(8.143, 15.659), 11.71, high + 36.419),
                high * 0.22 + 1.37,
                rng,
                6,
                resolution=26,
            )
        for j in range(7):
            y = -61 + 7.94 * j
            x = side * rng.uniform(14.19, 26.71)
            high = p.elevation(y) + rng.uniform(-5.41, 12.641)
            wooded_peak(
                m, (x, y, high), (7.713, 7.14, 51.439), 5.817, rng, 6, resolution=23
            )
    for y in (-64, 64):
        for j in range(5):
            x = -28 + j * 14.811
            h = rng.uniform(16.777, 39.671)
            wooded_peak(
                m, (x, y, h), (13.671, 12.316, h + 41), 7.311, rng, 7, resolution=24
            )
    high_pond(m, rng)
    landing(m, rng)
    m.build()


def lenses():
    examine("wind", (-1.267, -12.991, 12.741), (0.511, -5.413, 16.716), 43.71)
    examine("restraint", (1.877, 14.31, 12.719), (3.491, 15.796, 12.577), 36.41)
    examine("echo", (1.511, 21.391, 13.641), (4.316, 16.337, 13.881), 40.116)
    dolly(
        "restraint",
        moves(
            (0, (-1.441, 10.771, 13.613), (-3.531, 18.446, 16.941), 51.371),
            (1.436, (0.241, 12.579, 13.491), (2.489, 15.836, 13.471), 41.31),
            (2.847, (1.916, 14.671, 13.061), (3.367, 15.792, 12.763), 28.411),
            (4.123, (2.141, 15.783, 12.833), (3.379, 15.851, 12.882), 25.311),
            (5.491, (2.372, 15.417, 12.773), (3.366, 15.761, 12.601), 26.65),
            (7.831, (0.731, 13.117, 13.756), (4.37, 15.781, 13.219), 38.631),
            (9.363, (1.546, 12.837, 13.073), (3.719, 15.817, 12.816), 28.66),
            (10.994, (3.617, 13.889, 13.097), (3.587, 15.751, 12.929), 23.631),
            (12.481, (3.373, 13.419, 12.856), (3.697, 15.772, 12.77), 28.16),
            (END, (1.141, 11.447, 13.547), (4.977, 15.741, 13.83), 43.619),
            turn=True,
        ),
    )


def sky_trace(p, rng):
    summit(p, rng)
    clip(END, (3.621, 15.923, 12.713), 21, still=0)
    watch()
    answering_grove(rng)
    lenses()
