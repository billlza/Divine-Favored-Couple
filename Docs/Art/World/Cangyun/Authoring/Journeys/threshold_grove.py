"""A walkable transition, not a geographical claim. The slats of the
enclosed ascent open first toward the bamboo, then toward the court.
"""

from math import pi
from random import Random

from craft import column, hall, lantern, roof
from garden import blades, tree
from geometry import Model, light, track
from meditation import FIRST_LIGHT as FLOOR
from meditation import ROOM
from mountains import mesa, wooded_peak
from reed_grove import bamboo


def ascent(m, p, rng):
    track(
        m,
        p,
        72,
        94,
        keys=("elm", "cedar", "elm", "walnut"),
        span=0.43,
        apron=1.437,
        columns=3,
        base=0.27,
        bed="ebony",
        rng=rng,
    )
    for j, (a, b) in enumerate(p.bands(72, 94, 2.27)):
        height = 3.71
        x = (p.edge(a, -1) + p.edge(a, 1)) * 0.5
        z = p.elevation(a)
        middle = 0.5 * (a + b)
        down = p.elevation(b)
        opening = max(0, min(1, (a - 79) / 12))
        m.box("ebony", (x, a, z + height), (6.79, 0.173, 0.29))
        m.box("walnut", (x, a, z + height - 0.31), (6.77, 0.097, 0.103))
        # Open the timber frame toward the ridge on the last bays.
        for s in (-1, 1):

            def put(y, h, s=s):
                return p.edge(y, s) + s * 1.097, y, p.elevation(y) + h

            x0, _, _ = put(a, 0)
            m.pole("grey", (x0, a, 0.01), (x0, a, z - 0.13), 0.199, sides=11)
            m.pole("walnut", put(a, -0.237), put(a, height), 0.113, sides=11)
            for h, r, key in (
                (-0.23, 0.17, "ebony"),
                (0.17, 0.057, "walnut"),
                (1.067, 0.073, "elm"),
                (3.27, 0.097, "walnut"),
            ):
                m.pole(key, put(a, h), put(b, h), r, sides=9)
            for i in range(8):
                y = a + (b - a) * (i + 0.5) / 8
                m.pole("ebony", put(y, 0.15), put(y, 1.071), 0.039, sides=6)
                if y < 90:
                    m.pole(
                        "cedar" if j > 2 else "ink",
                        put(y, 1.13),
                        put(y, 3.31),
                        0.079 - 0.048 * opening,
                        sides=7,
                    )
            if a < 85:
                for h1, h2 in ((0.0, 1.057), (1.081, 3.31)):
                    corners = [put(a, h1), put(b, h1), put(b, h2), put(a, h2)]
                    # Separate the window backing and the receiving face.
                    ids = [m.point((u + s * 0.096, v, w)) for u, v, w in corners]
                    m.face("panel" if j < 3 else "brocade", *(ids if s < 0 else ids[::-1]))
        if a < 88:
            top = [
                m.point((p.edge(y, s) + 1.35 * s, y, p.elevation(y) + 3.83))
                for y, s in ((a, -1), (b, -1), (b, 1), (a, 1))
            ]
            m.face("ebony", *top)
        if not j % 2:
            m.cushion("lamp", (x, a, z + 3.193), (0.127, 0.127, 0.211), sides=13)
            m.pole("bronze", (x, a, z + 3.193), (x, a, z + 3.69), 0.027)
            light(
                f"Passage | hanging light {j}",
                (x, middle, 0.5 * (z + down) + 2.673),
                2.81,
                color=(0.63 + 0.53 * opening, 0.91, 0.97 - 0.36 * opening),
            )


def veranda(m, p, rng):
    # Level broad cedar boards under both the walking path and the cast.
    m.box("ebony", (2.36, 110, FLOOR - 0.351), (13.98, 32, 0.547))
    for j in range(80):
        y = 94.2 + 0.4 * j
        m.box(rng.choice(("elm", "cedar", "elm")), (2.36, y, FLOOR - 0.047), (13.98, 0.398, 0.094))
        for x in (-3.89, 2.39, 8.97):
            m.cushion("bronze", (x, y, FLOOR - 0.009), (0.019, 0.019, 0.011), loops=4, sides=7)
    for s, x in [(-1, -4.01), (1, 8.71)]:
        # Carry the east lintel on paired uprights to either side of the
        # round window. A post and a crossbar used to bisect the face.
        stations = list(range(94, 127, 4))
        if s > 0:
            stations[3:4] = [ROOM - 1.79, ROOM + 1.79]
        for j, y in enumerate(stations):
            m.pole("brick", (x, y, -0.01), (x, y, FLOOR - 0.341), 0.307, sides=9)
            column(m, x, y, FLOOR, 3.97, 0.137, "walnut")
            if y in (98, 106, 114, 122):
                lantern(m, (x - s * 0.417, y, FLOOR + 2.813), 0.79, frame="bronze", illuminated=True)
            if j == len(stations) - 1:
                continue
            end = stations[j + 1]
            width = end - y
            bay = s > 0 and y < ROOM < end
            beams = ((0.17, 0.14), (3.37, 0.31)) if bay else ((0.171, 0.141), (0.93, 0.171), (3.37, 0.211))
            for h, d in beams:
                m.box("walnut", (x, y + 0.5 * width, FLOOR + h), (0.187, width + 0.11, d))
            if bay:
                continue
            posts = max(5, round(width / 0.37))
            for k in range(posts):
                u = y + (k + 0.5) * width / posts
                m.box("ebony", (x, u, FLOOR + 0.551), (0.081, 0.081, 0.79))
                if k % 2:
                    m.rim("bronze", (x, u, FLOOR + 0.551), 0.149, 0.017, vertical=True, angle=pi / 2, sides=13)
    for y in [97.71, 106.11, 114.41, 122.41]:
        m.box("ebony", (2.36, y, FLOOR + 3.91), (13.97, 0.27, 0.27))
        roof(m, (2.36, y, FLOOR + 4.071), 15.03, 9.31, 1.937, frame="walnut", pitch=0.39)
    track(m, p, 126, 146, span=0.81, apron=1.411, columns=4, bed="shingle", rng=rng)
    for i, (a, b) in enumerate(p.bands(126, 146, 2.17)):
        for s in (-1, 1):

            def at(y, h, s=s):
                return p.edge(y, s) + s * 1.11, y, p.elevation(y) + h

            m.pole("grey", at(a, 0.93), at(a, -0.83), 0.093, sides=8)
            m.pole("elm", at(a, 0.83), at(b, 0.83), 0.063, sides=9)
            if i % 2 == 0:
                blades(m, at(a, -0.093), 0.41, rng)
            if i % 4 == 1 and s > 0:
                lantern(m, at(a, 1.33), 0.617, illuminated=True)
                m.pole("walnut", at(a, 0.3), at(a, 1.37), 0.037, sides=9)


def valley_crossing(m):
    """A small lit crossing in the valley, off the playable approach.

    The bridge is below eye level in the seated view. Shorter piers at
    the ends disappear into the two promontories under the tiled roofs.
    """
    x = 25.73
    length = 15.82
    start = ROOM - length / 2
    crown = FLOOR - 1.19

    def deck(t):
        return crown - 1.31 * (2 * t - 1) ** 2

    for i in range(36):
        t = (i + 0.5) / 36
        y = start + t * length
        m.box("elm", (x, y, deck(t)), (2.13, length / 36 + 0.003, 0.174))
    for side in (-1, 1):
        u = x + 0.981 * side

        def under(t, u=u):
            return (u, start + t * length, deck(t) - 0.359 - 2.67 * (2 * t - 1) ** 2)

        for i in range(13):
            t = i / 12
            y = start + t * length
            h = deck(t)
            m.pole("walnut", (u, y, h - 0.361), (u, y, h + 1.163), 0.071, sides=8)
            m.put(
                "bronze",
                (u, y, h + 1.146),
                (0, 0, 1),
                [(0.121, 0), (0.138, 0.061), (0.081, 0.163), (0.037, 0.183)],
                sides=8,
            )
            if i % 3 == 0:
                m.box("cedar", (u, y, h - 0.153), (0.21, 0.161, 0.321))
            if i < 12:
                v = start + (i + 1) * length / 12
                for shift in (-0.177, 0.43, 0.941):
                    m.pole(
                        "walnut",
                        (u, y, h + shift),
                        (u, v, deck((i + 1) / 12) + shift),
                        0.091 if shift < 0 else 0.047,
                        sides=7,
                    )
            if i % 4 == 0 and side < 0:
                m.pole("ebony", (u, y, h + 0.71), (u, y, h + 2.37), 0.051, sides=8)
                m.pole("ebony", (u, y, h + 2.29), (u - 0.58, y, h + 2.29), 0.049, sides=8)
                m.pole("bronze", (u - 0.47, y, h + 2.29), (u - 0.47, y, h + 1.97), 0.019, sides=7)
                lantern(m, (u - 0.47, y, h + 1.81), 0.657, shade="lamp", illuminated=True)

        # The arch meets both piers below the profile of the deck.
        for j in range(24):
            a, b = j / 24, (j + 1) / 24
            m.pole("cedar", under(a), under(b), 0.169, sides=8)
            if j % 2 == 0 and abs(a - 0.5) > 0.11:
                m.pole("walnut", under(a), (u, start + length * a, deck(a) - 0.15), 0.103, sides=7)
    rng = Random("temple at the end of the moon bridge")
    for side in (-1, 1):
        y = ROOM + side * (length * 0.5 + 3.693)
        h = deck(0) - 0.14
        mesa(m, (x, y, h), (6.31, 7.86, 23.73), rng, resolution=23)
        m.box("stone", (x, y, h - 0.53), (5.43, 7.69, 1.26))
        hall(m, (x, y, h + 0.051), 4.63, 4.58, 3.11, timber="walnut", lit=True)
        for j in range(2):
            tree(m, (x + 1.37 + j * 1.13, y + 3.63 * side, h - 0.39), 5.91 + j * 1.37, rng, full=False)

    # Lit upper pavilion on a separate pinnacle beyond the left pier.
    tx, ty = 39.71, ROOM + 5.73
    foot = FLOOR - 0.117
    mesa(m, (tx, ty, foot), (8.73, 9.73, 27.71), rng, resolution=27)
    m.box("stone", (tx, ty, foot - 0.417), (6.37, 5.51, 1.17))
    for floor in range(2):
        width = 5.73 - 1.44 * floor
        hall(m, (tx, ty, foot + 0.111 + floor * 3.537), width, width - 0.431, 2.97, timber="walnut", lit=True)
    for j in range(4):
        tree(m, (tx - 2.51 + j * 1.37, ty + 3.173, foot - 0.47), 3.97 + j * 0.791, rng, full=False)
    for u, v, h in ((67, -25, 33), (91, 7, 23), (78, 25, 28), (96, -11, 26)):
        wooded_peak(m, (u, ROOM + v, h), (16.93, 14.91, h + 17.27), 6.37, rng, 8, resolution=19)


def headland(p):
    rng = Random("The quiet side of the door")
    m = Model("Passage | timber and stone")
    ascent(m, p, rng)
    veranda(m, p, rng)
    m.build()
    m = Model("Passage | islands behind bamboo")
    for s in (-1, 1):
        for j in range(7):
            y = 78 + j * 11.97
            h = rng.uniform(12.37, 18.71)
            x = s * (13.73 + rng.uniform(-1.71, 1.13))
            if s > 0 and j == 2:
                # The eaves recede to the south, leaving the valley in
                # sight from the meditation cushion and the sliding door.
                x += 2.68
                y -= 5.713
            summit = (x, y, h)
            mesa(m, summit, (6.27, 11.74, 23.97), rng, resolution=17)
            if j in (2, 5):
                hall(m, (x, y, h - 0.617), 7.113, 6.91, 3.91, timber="walnut", lit=True)
            else:
                tree(m, (x, y, h - 0.41), rng.uniform(4.73, 7.71), rng, full=False)
            for k in range(3):
                bamboo(
                    m,
                    (x - 2.31 * s, y + 1.317 * (k - 1), h - 1.237),
                    rng.uniform(5.91, 10.71),
                    rng,
                    fine=(j == 3 and k == 2),
                    facing=0 if s < 0 else pi,
                )
        for j in range(5):
            h = rng.uniform(33, 65)
            # A shoulder on either side screens the city beyond the eaves.
            x, y = s * rng.uniform(37, 63), 83 + 19.17 * j
            if s > 0 and j in (0, 1, 2):
                # Cut a real saddle for the sightline from the round window.
                y += (j - 1) * 7.91
                if j == 1:
                    x += 15.31
                    h = 10.71
            wooded_peak(
                m,
                (x, y, h),
                (15.77, 15.97, h + 7.13),
                6.911 if s < 0 or j != 1 else 4.27,
                rng,
                6,
                resolution=18,
            )
    for j, (x, h) in enumerate([(-17, 35), (24, 43), (6, 61)]):
        wooded_peak(m, (x, 176 + 8 * j, h), (13, 17, h + 7), 7.33, rng, 7, resolution=17)
    # Keep a gap in the culms at eye level. Foreground leaves, the dim
    # south eaves and distant shoulders move at three different depths.
    bank = Random("bamboo under the moon window")
    for side in (-1, 1):
        y = ROOM + side * 2.17
        mesa(m, (11.17, y, FLOOR - 1.97), (2.03, 2.41, 19.37), bank, resolution=11)
        for i in range(3):
            bamboo(
                m,
                (10.49 + 0.54 * i, y + side * (0.36 * i - 0.53), FLOOR - 2.68),
                (5.13, 4.51, 6.83)[i],
                bank,
                fine=i == 0,
                facing=side * 0.51,
            )
    valley_crossing(m)
    base = len(m.points)
    for y in (133.73, 141.87, 151.47):
        mesa(m, (0, y, p.elevation(min(146, y)) - 0.83), (7.41, 11.91, 23.71), rng, resolution=23)
    # The cap must cover the entire triangle, not just the endpoints
    # of its longest edge. Both planes stay below the descending path.
    for i in range(base, len(m.points)):
        x, y, z = m.points[i]
        grade = FLOOR - 0.31 - 0.205 * max(0, y - 126)
        m.points[i] = (x, y, min(z, grade))
    m.build()
