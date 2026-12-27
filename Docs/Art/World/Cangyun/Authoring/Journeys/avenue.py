"""The hundredth year. A single pedestrian route along the asphalt road
leads to the old office, with the distant sea visible over its roof."""

from math import cos, sin, pi, tau

from company import attendant, gaze_at
from craft import column, hall, lantern, roof, screen
from earth import block
from garden import tree, blades
from gate_lions import guardian
from geometry import Model, light, weather
from inspections import examine
from lettering import lettering
from motorcars import DECK, SECONDS, TRAVEL, traffic
from movement import FPS, bind, clip, joint
from stonework import blade

REST = (0, 0, 0)
PAVEMENT = 0.37


def street(m, p, rng):
    m.box("asphalt", (-8.437, 0, DECK - 0.34), (7.853, 394, 0.68))
    for y in (-70.17, 70.17):
        sign = 1 if y > 0 else -1
        for x in (-12.917, -4.129):
            m.box("concrete", (x, y + 58 * sign, 2.71), (0.917, 117.517, 5.871))
            for h in (0.743, 1.03):
                m.box("ochre", (x, y + 58 * sign, h), (0.944, 117.911, 0.16))
        m.box("cement", (-8.37, y + 58 * sign, 5.877), (11.47, 118.07, 0.761))
        m.box("tyre", (-8.37, y + 114 * sign, 2.99), (9.61, 0.33, 6.441))
        for i in range(12):
            m.box("office", (-8.37, y + sign * 1.438 * i, 5.453), (3.196, 0.31, 0.116))
        for j in range(2):
            m.box("concrete", (-8.43, y - sign * 0.51, 5.47 + j * 0.341), (15.721, 0.781, 0.221))
        for x in (-6.31, -10.517):
            m.box("ink", (x, y - sign * 0.83, 4.833), (1.131, 0.253, 0.419))
            m.pole("jade", (x, y - 0.98 * sign, 4.81), (x, y - 1.013 * sign, 4.81), 0.13, sides=21)
    for s in (-1, 1):
        m.box("ochre", (-8.417 + 0.087 * s, 0, DECK + 0.004), (0.067, 158, 0.008))
        m.box("pale", (-8.417 + s * 3.516, 0, DECK + 0.007), (0.087, 167, 0.011))
    for j in range(-17, 17):
        d = j * 3.311
        m.box("pale", (-8.413, d, DECK + 0.012), (0.049, 1.326, 0.004))
    for x in (-12.033, -4.762):
        for i in range(-7, 7):
            y = 0.67 + 8.47 * i
            m.box("iron", (x, y, DECK + 0.013), (0.341, 0.576, 0.019))
            for k in range(11):
                m.box("tyre", (x, y - 0.241 + 0.048 * k, DECK + 0.023), (0.263, 0.021, 0.008))
    m.box("cement", (-17.817, 0, 0.091), (10.897, 137, 0.553))
    m.box("cement", (11.827, 0, 0.091), (13.857, 137, 0.553))
    m.box("grey", (25.371, 0, -0.161), (40.871, 156, 0.951))
    m.box("grey", (-33.17, 0, -0.167), (41.27, 156, 0.95))
    for i in range(-28, 24):
        d = i * 2.17
        for x0, x1 in ((5.04, 24.1), (-24.0, -12.48)):
            m.slab("grey", [(x, y, 0.371) for x, y in ((x0, d), (x1, d), (x1, d + 2.16), (x0, d + 2.16))], 0.311)
    for i in range(21):
        v = -46 + 3.66 * i
        m.box("pale", (8.371, v, 0.389), (0.247, 3.63, 0.044))
        for k in (-1, 0, 1):
            m.box("ochre", (8.371 + k * 0.061, v, 0.413), (0.031, 3.56, 0.01))
    # This is the support mesh, not a facade below an invisible plane.
    for a, b in p.bands(-67, 52, 0.861):

        def z(t):
            return p.elevation(t)

        bed = [(x, y, z(y) - 0.036) for x, y in ((-4.497, a), (5.001, a), (5.001, b), (-4.497, b))]
        m.slab("cement", bed, min(pt[2] for pt in bed) - 0.16, bevel=0.006)
        for i in range(13):
            u = -4.497 + 0.732 * i
            v = u + 0.729
            corners = [
                (x, y, z(y) - 0.0013) for x, y in [(u, a + 0.003), (v, a + 0.003), (v, b - 0.003), (u, b - 0.003)]
            ]
            key = "grey" if i in (0, 1, 10, 11, 12) else rng.choice(("shingle", "quartz", "pale"))
            m.slab(key, corners, min(c[2] for c in corners) - 0.24, bevel=0.0091)
        lo, hi = z(a), z(b)
        m.box("cement", (-4.52, (a + b) * 0.5, (lo + hi) * 0.5 - 0.073), (0.141, b - a - 0.009, 0.184))
    # Edge guards stop short of the lions, leaving the main entrance clear.
    for i in range(21):
        d = -39.631 + 3.091 * i
        m.pole("iron", (-4.016, d, 0.311), (-4.016, d, 1.012), 0.073, sides=14)
        m.pole("pale", (-4.016, d, 0.841), (-4.016, d, 0.931), 0.074, sides=14)
        m.cushion("iron", (-4.016, d, 1.014), (0.073, 0.073, 0.043), sides=13)
        if i:
            m.cable(
                "iron",
                [(-4.016, d - j * 3.091 / 18, 0.931 - 0.37 * sin(pi * j / 18)) for j in range(19)],
                0.014,
                sides=6,
            )
    for i in range(10):
        d = -39.211 + 6.681 * i
        side = -1 if i % 3 else 1
        x = -4.319 if side < 0 else 4.316
        m.lathe(
            "iron",
            (x, d, PAVEMENT),
            [(0.177, 0), (0.176, 0.197), (0.126, 0.427), (0.079, 1.261), (0.069, 4.796)],
            sides=18,
        )
        m.pole("iron", (x, d, 4.871), (x + side * 0.931, d, 5.771), 0.053, 0.047, sides=8)
        m.box("cement", (x + side * 1.213, d, 5.741), (1.243, 0.329, 0.179))
        m.box("office", (x + side * 1.213, d, 5.649), (0.964, 0.31, 0.044))
        m.pole("bronze", (x, d, 3.389), (x - side * 0.691, d, 3.389), 0.037, sides=8)
        lantern(m, (x - side * 0.496, d, 2.893), 0.856, shade="redlamp", illuminated=True)


def roofline(m, rng):
    for i in range(9):
        d = -52.379 + 13.69 * i
        for s in (-1, 1):
            x = -22.817 if s < 0 else 15.871
            if s > 0 and d > 21:
                continue
            if (i + int(s > 0)) % 3 == 1:
                for j in range(4):
                    span = 10.73 - 0.976 * j
                    hall(
                        m,
                        (x, d, PAVEMENT + 4.147 * j),
                        span,
                        span,
                        3.93,
                        timber="lacquer",
                        gate=(j == 0),
                        roof_key="celadon" if j % 2 else "tile",
                        lit=j == 1,
                    )
            elif i % 2:
                block(m, x, d, 0.31, 11.41, 10.831, 9 + i % 3, rng, frontage_distance=43)
            else:
                office(m, x, d, 0.351, 9.891, 10.453, 11 + i % 4, rng)
        for s in (-1, 1):
            x = s * rng.uniform(46.71, 61.71) - 4.291
            if i % 4 == 1:
                pagoda(m, x, d + 3.117, 7, 0.347, rng)
            else:
                block(m, x, d + 1.76, 0.117, 13.47, 11.71, rng.randint(11, 22), rng, frontage_distance=0)
    for i in range(11):
        x = -69.137 + i * 13.17
        setback = -203.1 if -18 < x < 6 else -82.14
        block(m, x, setback, 0.273, 10.117, 11.71, rng.randint(8, 21), rng, frontage_distance=0)
        if abs(x) > 22:
            office(m, x, 79.61, 0.171, 12.37, 13.71, rng.randint(9, 18), rng)
    for i in range(13):
        d = -43.47 + 5.137 * i
        x = 5.737 + 0.071 * sin(d)
        m.box("grey", (x, d, 0.613), (1.317, 2.316, 0.57))
        m.box("earth", (x, d, 0.909), (1.091, 2.13, 0.051))
        for s in (-1, 1):
            m.box("pale", (x + 0.614 * s, d, 0.939), (0.091, 2.326, 0.141))
            m.box("pale", (x, d + 1.111 * s, 0.939), (1.17, 0.081, 0.14))
        for j in range(11):
            blades(
                m,
                (x + rng.uniform(-0.4, 0.4), d + rng.uniform(-0.97, 0.97), 0.907),
                rng.uniform(0.219, 0.816),
                rng,
                stems=7,
            )
        if i % 2 == 0:
            tree(m, (x, d, 0.914), 4.793, rng, species="pine", full=False, fine=True)
        else:
            for j in range(7):
                m.box("elm", (4.981 - 0.063 * j, d, 0.826), (0.053, 1.97, 0.071))
            for v in (-0.67, 0.67):
                m.box("iron", (4.77, d + v, 0.594), (0.389, 0.113, 0.43))
    for i in range(12):
        x = -14.79
        d = -46.17 + i * 8.533
        tree(m, (x, d, 0.313), rng.uniform(4.711, 7.134), rng, species="pine", full=False, fine=True)


def office(m, x, y, z, w, d, floors, rng):
    """Alternating curtain wall, pale mullions, spandrels and a roof plant."""
    height = 3.41 * floors
    m.box("slateGlass", (x, y, z + height / 2), (w, d, height))
    for s in (-1, 1):
        for i in range(floors):
            h = z + 3.41 * (i + 0.5)
            for j in range(6):
                u = (j - 2.5) / 6
                key = rng.choice(("avenueGlass", "avenueGlass", "avenueGlass", "slateGlass", "blueglass"))
                m.box(key, (x + s * (w * 0.5 + 0.032), y + d * u, h), (0.093, d / 6 - 0.081, 3.279))
                m.box(key, (x + w * u, y + s * (d * 0.5 + 0.042), h), (w / 6 - 0.079, 0.096, 3.279))
            m.box("cement", (x + s * w * 0.507, y, h - 1.617), (0.223, d * 1.021, 0.121))
            m.box("cement", (x, y + s * d * 0.507, h - 1.617), (w * 1.017, 0.223, 0.121))
        for j in range(7):
            a = j / 6 - 0.5
            m.box("concrete", (x + s * w * 0.509, y + d * a, z + height * 0.5), (0.297, 0.089, height + 0.47))
            m.box("concrete", (x + w * a, y + s * d * 0.509, z + height * 0.5), (0.089, 0.297, height + 0.47))
    m.box("cement", (x, y, z + height + 0.329), (w + 1, d + 1, 0.69))
    m.box("concrete", (x, y, z + height + 1.241), (0.639 * w, 0.579 * d, 1.43))
    m.pole("iron", (x, y, z + height + 1.81), (x, y, z + height + 6.73), 0.077, 0.044, 8)


def pagoda(m, x, y, levels, z, rng):
    for j in range(levels):
        w = 13.441 - 0.671 * j
        h = 4.837 * j + z
        m.box("plasterwork", (x, y, h + 2.417), (w - 2.371, w - 2.371, 4.821))
        for s in (-1, 1):
            for k in range(5):
                u = w * 0.17 * (k - 2)
                m.box("lacquer", (x + u, y + s * (w * 0.5 - 1.137), h + 2.166), (0.137, 0.19, 4.813))
                m.box("lacquer", (x + s * (w * 0.5 - 1.137), y + u, h + 2.166), (0.194, 0.137, 4.813))
        roof(m, (x, y, h + 4.311), w, w, 2.473, colour="tile", frame="lacquer", pitch=0.653)


def bureau(m, p, rng):
    """A repaired entrance surrounds the old wooden sign. The small
    change in elevation from the sidewalk ends before the first beam."""
    for side in (-1, 1):
        x = 3.639 * side
        y = 27.317
        # Set the face of the base on a level plinth at the higher side.
        z = p.elevation(y + 1.137)
        m.box("coal", (x, y, z - 0.059), (2.149, 2.357, 0.119))
        guardian(x, y, z, side)
        # The older courtyard turns up the eastern side. Leave the entire
        # avenue and its two moving lanes clear on the west.
        wall = 9.967 if side > 0 else 1.117
        end = side * (3.337 + wall * 0.5)
        m.box("plasterwork", (end, 33.43, 2.319), (wall, 0.671, 4.106))
        for j in range(4):
            m.box("grey", (end, 33.041, 0.637 + j * 0.277), (wall + 0.103, 0.163, 0.269))
        for j in range(32 if side > 0 else 3):
            d = 3.613 + 0.317 * j
            m.pole("tile", (d * side, 32.16, 4.017), (d * side, 33.479, 4.621), 0.191, sides=9)
            m.pole("tile", (d * side, 33.479, 4.621), (d * side, 34.37, 4.129), 0.191, sides=9)
        for d in (32.336, 35.119):
            for a in (2.811, 4.437):
                column(m, a * side, d, 0.713, 5.76, 0.263, timber="lacquer", metal="bronze", stone="stone")
            if side == 1:
                m.box("ebony", (0, d, 5.512), (11.546, 0.483, 0.567))
                m.box("teal", (0, d, 6.081), (11.19, 0.561, 0.421))
                for k in range(29):
                    m.box("cedar", (-5.143 + k * 0.367, d, 6.303), (0.147, 1.471, 0.151))
        screen(m, side * 3.921, 32.587, 1.23, 1.891, 0.181, 3.673)
        lantern(m, (side * 3.81, 31.317, 4.093), 1.441, shade="redlamp", illuminated=True)
        m.pole("bronze", (side * 3.81, 31.317, 4.767), (side * 3.81, 31.317, 6.317), 0.023, sides=9)
        # Retreating entrance leaves, iron studs and ring handles.
        for j in range(9):
            d = 32.831 + 0.237 * j
            m.box("lacquer", (side * 2.509, d, 2.943), (0.19, 0.233, 4.281))
            for k in range(6):
                h = 1.13 + 0.671 * k
                m.cushion("bronze", (side * 2.41, d, h), (0.049, 0.069, 0.062), sides=9)
        m.rim("bronze", (side * 2.341, 33.477, 2.323), 0.154, 0.033, sides=31, angle=pi / 2)
    m.box("walnut", (0, 31.957, 5.277), (4.481, 0.239, 1.383))
    m.box("ebony", (0, 31.791, 5.277), (4.23, 0.113, 1.271))
    for s in (-1, 1):
        for t in (0, 0.073):
            m.box("gold", (0, 31.728, 5.277 + s * (0.593 - t)), (4.106 - 2 * t, 0.026, 0.026))
            m.box("gold", (s * (2.036 - t), 31.728, 5.277), (0.026, 0.026, 1.207 - 2 * t))
        m.box("iron", (1.394 * s, 31.941, 6.064), (0.08, 0.099, 0.771))
    lettering(m, "斩妖司", (0, 31.711, 5.271), 0.927)
    roof(m, (0, 33.719, 6.429), 13.43, 6.837, 2.119, colour="tile", frame="lacquer")
    roof(m, (0, 33.719, 8.119), 8.271, 4.271, 1.793, colour="tile", frame="lacquer")
    m.box("grey", (6.137, 48, 0.461), (21.11, 31.013, 0.579))
    hall(m, (3.841, 55, 0.755), 14.617, 9.33, 5.173, timber="lacquer", lit=True)
    for s in (-1, 1):
        x = 3.938 + 7.143 * s
        for i in range(3):
            tree(m, (x, 37.79 + 4.28 * i, 0.78), rng.uniform(4.11, 7.49), rng, full=False)
        for d in (36.361, 41.33):
            lantern(m, (s * 3.397, d, 2.114), 1.174, shade="lamp")
            m.pole("ebony", (s * 3.397, d, 0.647), (s * 3.397, d, 1.653), 0.081, sides=8)
    light("Office | returned plaque", (0, 29.343, 6.746), 3.41, color=(1, 0.717, 0.416), landmark=True)
    light("Office | court", (0, 34.7, 3.61), 2.01, color=(0.847, 0.611, 0.449))


def return_sea(m):
    """Pale edges of the swirling blades within the live black and white mist."""
    for j in range(84):
        previous = None
        base = j * 2.39996
        level = 21.61 + 49.177 * (j * 0.61803 % 1)
        r = 23.07 + 12.11 * sin(base) + 7.391 * cos(3 * base)
        for i in range(51):
            u = i / 50
            a = base + u * (0.77 + 0.36 * sin(1.27 * base))
            x = -6.31 + r * sin(a)
            d = 191.11 - r * cos(a)
            h = level + (u - 0.5) * (3.191 + 16.91 * sin(2.71 * base))
            span = 0.241 * sin(pi * (u * 0.984 + 0.008))
            row = [m.mapped((x, d, h + offset * span), u, float(j % 2)) for offset in (-1, 1)]
            if previous:
                m.band("returningCloud", previous, row, smooth=True)
            previous = row


def riders():
    """Flying swords use their own level above the asphalt. The three
    altitudes, rolls and directions are independent of nearby traffic."""
    for i, (x, z, offset, s) in enumerate(
        ((-5.13, 12.731, 19.47, -1), (-8.31, 16.867, -31.11, 1), (-1.291, 13.947, -2.81, 1))
    ):
        poses = []
        for j in range(FPS * SECONDS + 1):
            t = j / (FPS * SECONDS)
            phase = t * tau + i * 2.39996
            p = (0.461 * sin(phase), s * TRAVEL * (t - 0.5), 0.617 * cos(phase))
            poses.append((j / FPS, p, REST))
        road = joint(f"Sky lane {i}", (x, 0, z), poses)
        for k in (-1, 0, 1):
            y = offset + k * TRAVEL
            pivot = (x, y, z)
            m = Model(f"Swift steel {i}.{k}")
            blade(m, pivot, (0, s, 0.038), scale=3.021, handle="ink", guard="gold", steel="questBlade", yaw=pi / 2)
            for j in range(4):
                way = []
                for number in range(18):
                    t = number / 17
                    way.append(
                        (
                            x + 0.079 * (j - 1.5) + 0.101 * sin(6.1 * t + j * 2.671) * t,
                            y - s * (0.89 + t * (3.17 + 0.96 * j)),
                            z - 0.029 - 0.241 * t + 0.13 * t * sin(7 * t + 1.227 * j),
                        )
                    )
                m.cable("questBlade", way, 0.036, end_radius=0.0047, sides=5)
            bind(m.build(), road)


def century_avenue(p, rng):
    clip(SECONDS, (-5, -5, 5), 67.31, still=4.51)
    base = Model("Avenue | tarmac, kerbstones and pavement")
    street(base, p, rng)
    base.build()
    places = Model("Avenue | two skylines")
    roofline(places, rng)
    sidewalk(places,rng)
    places.build()
    office_gate = Model("Avenue | carving and red doors")
    bureau(office_gate, p, rng)
    office_gate.build()
    storm = Model("Avenue | distant sanctuary")
    return_sea(storm)
    weather(storm, "petals", ((2.83, 13.67), (-51, 49), (5.41, 11.93)), 927, 0.032, rng)
    storm.build()
    traffic()
    riders()
    residents(rng)
    examine("traffic", (-2.741, -35.771, 1.942), (-6.731, -31.73, 1.671), 52.37)
    examine("city", (0.61, -5.417, 3.041), (-3.37, -1.37, 5.971), 72.11)
    examine("lions", (1.347, 23.721, 2.051), (3.479, 27.071, 2.317), 41.97)


def sidewalk(m, rng):
    """Shuttered stalls and occupied shopfronts behind the two actual walks.
    No boards or vehicles occupy the visitor's lane.
    """
    from thresholds import teatable
    from garden import flowers

    for row in range(6):
        d = -43.8 + row * 12.29
        x = 9.513
        m.box("brick", (x, d, 1.791), (1.417, 7.47, 2.878))
        m.box("teal", (x - 0.711, d, 2.933), (0.164, 7.44, 0.494))
        for k in range(7):
            u = d - 3.174 + 1.063 * k
            m.box("avenueGlass", (x - 0.723, u, 1.711), (0.059, 1.013, 1.871))
            m.box("ebony", (x - 0.769, u - 0.521, 1.761), (0.12, 0.117, 2.579))
            for h in (0.776, 2.31):
                m.box("bronze", (x - 0.789, u, h), (0.062, 1.04, 0.047))
            if k in (2, 3):
                m.pole("gold", (x - 0.814, u + 0.342, 1.193), (x - 0.814, u + 0.342, 1.649), 0.023, sides=7)
            else:
                for j in range(4):
                    v = u + (j - 1.5) * 0.209
                    m.pole(
                        "sienna",
                        (x - 0.801, v, 0.811),
                        (x - 0.801, v, 1.191 + 0.08 * sin(j + row)),
                        0.051,
                        0.031,
                        sides=11,
                    )
        for i in range(19):
            v = d + (i - 9) * 0.404
            key = ("teal" if row % 2 else "plum") if i % 2 else "silkHem"
            last = None
            for j in range(6):
                t = j / 5
                u = x - 0.637 - 1.317 * t
                h = 3.177 - 0.48 * t + 0.094 * sin(t * pi)
                rim = [m.point((u, v + side * 0.201, h)) for side in (-1, 1)]
                if last:
                    m.band(key, last, rim, smooth=True)
                last = rim
            m.box(key, (x - 1.948, v, 2.59), (0.031, 0.402, 0.231))
        for s in (-1, 1):
            v = d + 3.284 * s
            m.pole("ebony", (x - 0.731, v, 1.933), (x - 1.841, v, 2.719), 0.037, sides=8)
            lantern(m, (x - 1.59, v, 2.037), 0.617, shade="lamp", illuminated=True)
    for i in range(5):
        x = -15.536
        d = -35.31 + i * 13.41
        m.box("ink", (x, d, 1.651), (0.167, 4.961, 2.573))
        for k in range(5):
            m.box("studio", (x + 0.096, d + 0.957 * (k - 2), 1.639), (0.063, 0.848, 1.841))
        m.box("teal", (x + 0.593, d, 3.179), (1.671, 5.117, 0.193))
        for s in (-1, 1):
            m.pole("iron", (x + 1.111, d + 2.361 * s, 0.371), (x + 1.111, d + 2.361 * s, 3.131), 0.067, sides=9)
        m.box("elm", (x + 0.811, d, 0.871), (0.387, 3.91, 0.143))
        for k in (-1, 0, 1):
            m.box("ink", (x + 0.821, d + 1.731 * k, 0.616), (0.21, 0.114, 0.531))
    for d in (36.67, 41.37, 45.78):
        teatable(m, 8.611, d, 0.759, yaw=pi / 2, size=1.167)
        for q in (0.97, -0.97):
            m.lathe(
                "elm",
                (8.611 + q, d, 0.754),
                [(0.221, 0), (0.219, 0.037), (0.116, 0.176), (0.173, 0.416), (0.229, 0.439), (0.223, 0.496)],
                sides=17,
            )
    for s in (-1, 1):
        x = 3.467 * s
        light(f"Office | relief {s}", (x - 0.237 * s, 24.673, 3.673), 2.411, color=(1, 0.747, 0.497), landmark=True)
        for j in range(7):
            y = 36.051 + 1.718 * j
            x = 11.31 if s == 1 else -3.879
            m.lathe("sienna", (x, y, 0.786), [(0.217, 0), (0.371, 0.411), (0.39, 0.473), (0.36, 0.536)], sides=13)
            blades(m, (x, y, 1.267), 0.57, rng, stems=11)
            flowers(m, (x, y, 1.267), rng, heads=9)


def residents(rng):
    from civilian import person
    from felines import world

    stops = (
        (4.091, -30.33),
        (3.896, -23.71),
        (-3.494, -17.931),
        (4.096, -10.61),
        (4.013, -2.011),
        (-3.514, 7.11),
        (4.133, 14.33),
        (3.914, 20.03),
        (-3.371, 22.261),
        (-1.527, 38.37),
        (1.841, 39.21),
    )
    for i, (x, y) in enumerate(stops):
        target = (-7, y + 3.3) if i % 3 else (0, 32.37)
        pos = (x, y, PAVEMENT if y < 28 else 0.788)
        label = f"Passer {i}"
        heading = gaze_at(x, y, target)
        coat = ("teal", "plum", "sandFlax", "indigo")[i % 4]
        head = None
        if i % 2:
            centre = world(pos, heading, 1, (0, -0.014, 1.454))
            curve = []
            for j in range(41):
                u = tau * j / 40
                curve.append(
                    (SECONDS * j / 40, REST, (0.087 * sin(2 * u + i), 0.04 * cos(3 * u + i), 0.383 * sin(u + i)))
                )
            head = joint(f"Passer turn {i}", centre, curve)
        if i % 3 == 2 or i == 1:
            person(label, pos, heading, rng, role="dyer" if i == 2 else "porter", coat=coat, neck=head)
        else:
            attendant(label, pos, heading, rng, coat=coat, together=bool(i % 2), neck=head, height=1.69)
