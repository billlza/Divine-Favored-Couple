"""The Qingyun party descends through the stream cut in Wanqing."""

from math import sin, cos, pi, exp
from company import attendant
from craft import hall, stone_lamp
from forest_landing import pine_stand
from garden import blades, tree
from geometry import Model, track, weather
from inspections import examine
from mountains import watershed, distant_grove
from movement import joint, bind, clip, FPS
from reed_grove import bamboo
from stonework import boulder
from travellers import approach

STILL = (0.0, 0.0, 0.0)


def path_bank(m, p, rng, lo, hi):
    """Dark, worn centre with a broken ferngreen shoulder; no raised road slab."""
    lengths = [y for y, _ in p.bands(lo, hi, 0.491)] + [hi]
    prev = None
    for y in lengths:
        row = []
        for i in range(-45, 46):
            side = -1 if i < 0 else 1
            u = abs(i)
            # Give both ranks of walkers a level shoulder. At the edge, the
            # verge and the exposed earth share the same boundary vertices.
            half = p.edge(y, 1) - p.centre(y)
            run = half + 2.69
            gap = run * u / 19 if u <= 19 else run + (u - 19) * (0.56 + 0.104 * (u - 19))
            x = p.centre(y) + gap * side
            detail = (
                0.41 * sin(y * 0.383 + 0.911 * x)
                + 0.28 * cos(0.731 * y + 0.496 * x)
                + 0.21 * sin(2.167 * x - y * 1.937)
            )
            h = p.elevation(y)
            if u <= 19:
                h += 0.0061 * detail + rng.uniform(-0.0021, 0.0021)
            else:
                delta = gap - run
                rise = 0.61 if side == 1 else 0.138
                h += (detail + rise) * (0.813 * min(1.0, delta / 2.61) + 0.013 * delta)
                h += delta * (0.077 + 0.076 * side) + rng.uniform(-0.13, 0.13)
            # Keep continuous UVs across the verge. Vary scale and skew
            # over several metres to break the scan's grid along the road.
            slot = m.mapped(
                (x, y, h),
                0.319 * x + 0.126 * y + 0.089 * sin(0.71 * y + 0.31 * x),
                -0.137 * x + 0.321 * y + 0.081 * cos(0.471 * x - 0.51 * y),
            )
            rim = abs(gap - 1.771 + 0.361 * detail)
            soil = exp(-0.29 * gap * gap)
            # Colour only partially covers the scanned soil.
            grass = min(0.67, max(0.0, 0.47 * detail + 0.63 * (gap - 2.99)))
            m.paint[slot] = (
                0.158 - 0.091 * grass,
                0.091 + 0.082 * grass,
                0.049,
                0.111 + grass + 0.39 * soil + 0.121 * exp(-rim * rim * 4.1),
            )
            row.append(slot)
        if prev:
            m.band("earth", prev, row, smooth=True)
        if y == 8 or y == 22:
            # Carry the actual last terrain row down into the water. A
            # ground strip alone exposes holes from under the arch.
            direction = 1 if y == 8 else -1
            contour = row if direction == 1 else row[::-1]
            old = contour
            for t in (0.119, 0.288, 0.579, 0.79, 1.0):
                shelf = []
                for corner in contour:
                    x, edge, top = m.points[corner]
                    opening = max(0.0, min(1.0, (abs(x - 1.64) - 2.29) / 2.51))
                    run = 0.063 + opening * (2.17 + 0.67 * sin(0.51 * x + 0.31 * edge) + 0.43 * cos(1.19 * x))
                    z = top * (1 - t) + 0.47 * t + 0.2 * opening * sin(1.231 * x + 4 * t) * sin(pi * t)
                    channel = edge + direction * run * t
                    shelf.append(m.point((x, channel, z)))
                m.band("moss" if t < 0.4 else "shale", old, shelf, smooth=True)
                old = shelf
        prev = row


def stream(p, rng):
    m = Model("Wanqing | arch with individual voussoirs and capstones")
    cx = 1.64
    # The ring is a segment rising from two banks. The top is trimmed flush
    # with the lowest edge of the paved bed, even on the approach slopes.
    for i in range(34):
        a = pi * (i + 0.013) / 34
        b = pi * (i + 0.987) / 34
        vertices = []
        for x in (cx - 2.49, cx + 2.49):
            arc = []
            for phi, outer in ((a, False), (b, False), (b, True), (a, True)):
                d = 15 + 6.88 * cos(phi)
                z = p.elevation(d) - 0.242 if outer else 0.552 + 3.206 * sin(phi)
                arc.append(m.point((x, d, z)))
            vertices.append(arc)
        material = rng.choice(("wet", "old", "grey", "jet"))
        m.join(material, *vertices)
        m.face(material, *vertices[0])
        m.face(material, *reversed(vertices[1]))
    track(
        m,
        p,
        8,
        22,
        keys=("old", "grey", "shale", "grey"),
        columns=6,
        span=0.621,
        apron=0.59,
        base=0.281,
        bed="jet",
        rng=rng,
    )
    for sign in (-1, 1):
        x = cx + sign * 2.267
        last = None
        for k in range(11):
            y = 8.171 + 1.364 * k
            z = p.elevation(y)
            m.lathe(
                "old",
                (x, y, z),
                [(0.164, -0.159), (0.16, 0.167), (0.12, 0.211), (0.117, 0.728), (0.151, 0.81), (0.13, 0.926)],
                sides=8,
            )
            m.cushion("moss", (x, y, z + 0.931), (0.105, 0.102, 0.064), sides=9)
            if last:
                for level in (0.265, 0.619):
                    m.pole("grey", (x, last[0], last[1] + level), (x, y, z + level), 0.067, sides=8)
            last = y, z
    for sign in (-1, 1):
        edge = 15 + 7 * sign
        for j in range(-40, 41):
            x = cx + 2 * j
            if abs(j) <= 1:
                m.box("shale", (x, edge + 0.467 * sign, 1.849), (2.016, 1.26, 4.501))
                continue
            # The middle reach carries pebbles while the outer bank
            # falls in broken shelves. Avoid rows of identical rock faces.
            shelf = 0.67 + 0.41 * sin(0.63 * x) + 0.26 * cos(0.17 * x + sign)
            for offset in (-0.42, 0.38):
                boulder(
                    m,
                    rng.choice(("shale", "moss", "stone")),
                    (x + offset, edge - sign * (rng.uniform(0.17, 1.28) + shelf), 1.91),
                    (rng.uniform(0.61, 1.68), rng.uniform(0.814, 1.526), rng.uniform(1.217, 2.717)),
                    rng,
                )
            if abs(j) == 3:
                stone_lamp(
                    m,
                    x + 0.071,
                    edge + 1.68 * sign,
                    p.elevation(edge + sign * 1.68) - 0.113,
                    size=0.873,
                    lit=False,
                )
        # Bank soil overlaps the retaining courses under the bridge ends.
        for i in range(86):
            x = rng.uniform(-34, 34)
            y = 15 + sign * rng.uniform(4.231, 6.89)
            size = rng.uniform(0.193, 0.671)
            boulder(
                m, rng.choice(("wet", "jet", "shale")), (x, y, 1.21), (size, size * 0.71, 0.37 + size), rng, sides=6
            )
        for j in range(96):
            x = rng.uniform(-27, 27)
            gap = rng.uniform(4.61, 6.58)
            if abs(x - cx) < 2.1:
                continue
            edge_point = (x, 15 + sign * gap, 1.519)
            blades(m, edge_point, rng.uniform(0.21, 1.11), rng, stems=7, flower="pollen" if j % 7 == 0 else None)
            if j % 4 == 0:
                boulder(m, "moss", edge_point, (0.219, 0.167, 0.117), rng, sides=6)
    # The channel narrows around small shingle islands. Two offset clusters
    # give the side view of the river a nearby bank and a bend to look past.
    for x, y, r in ((15.41, 16.91, 2.87), (-21.17, 13.12, 3.86), (8.47, 11.04, 1.16), (-11.31, 18.36, 1.67)):
        boulder(m, "moss", (x, y, 1.241), (r * 1.26, r, 0.757), rng)
        for _ in range(17):
            a = rng.random() * 2 * pi
            t = rng.uniform(0.43, 1.07)
            dx, dy = r * t * cos(a), r * t * sin(a)
            h = rng.uniform(0.167, 0.819)
            boulder(
                m,
                rng.choice(("shale", "wet", "moss")),
                (x + dx, y + dy, 1.348),
                (h, h * 0.831, h * 0.74),
                rng,
                sides=7,
            )
            blades(m, (x + dx, y + dy, 1.52), rng.uniform(0.527, 1.034), rng, stems=6)
    m.panel("pond", (cx, 15, 1.468), (141.0, 15.21, 0.16), spacing=0.647)
    m.build()


def woodland(m, p, rng):
    for side in (-1, 1):
        for y0, y1 in ((-54, 6.6), (23.7, 52)):
            for _ in range(round((y1 - y0) * 2.84)):
                y = rng.uniform(y0, y1)
                x = p.edge(y, side) + side * rng.uniform(2.517, 4.643)
                z = p.elevation(y)
                blades(m, (x, y, z - 0.013), rng.uniform(0.113, 0.516), rng, stems=11)
            for k in range(round((y1 - y0) / 1.54)):
                y = rng.uniform(y0, y1)
                x = p.edge(y, side) + side * rng.uniform(3.137, 8.41)
                z = p.elevation(y)
                r = rng.uniform(0.317, 1.819)
                boulder(m, rng.choice(("moss", "shale", "stone")), (x, y, z - 0.32), (r, r * 0.71, r * 0.63), rng)
            for k in range(round((y1 - y0) / 4.17)):
                y = rng.uniform(y0, y1)
                x = p.edge(y, side) + side * rng.uniform(6.631, 22.41)
                height = rng.uniform(8.27, 17.18)
                pine_stand(m, (x, y, p.elevation(y) - 0.26), height, rng, 2)
            for k in range(7):
                x = side * rng.uniform(38, 68)
                # Oversized background silhouettes end before the river.
                y = rng.uniform(y0, y1 - 11) if y1 < 15 else rng.uniform(y0 + 11, y1)
                height = rng.uniform(10.21, 16.91)
                distant_grove(m, (x, y, p.elevation(y) - 1.41), height, rng, 8)
        for x, y in ((16.92, 6.57), (26.4, 23.87), (37.741, 5.61), (47.73, 24.72)):
            top = p.elevation(y) + max(0, x - 5) * (0.153 if side > 0 else 0.001)
            tree(m, (side * x, y, top - 1.21), rng.uniform(8.94, 14.37), rng, species="willow", full=x < 30)
            for _ in range(4):
                v = side * x + rng.uniform(-3.41, 3.81)
                h = rng.uniform(1.47, 3.61)
                boulder(m, rng.choice(("moss", "shale")), (v, y, top - 0.49), (2.31, 1.81, h), rng)
        for x, y in ((39.46, 12.057), (45.87, 15.81), (61.08, 16.031)):
            boulder(m, "moss", (side * x, y, 1.211), (6.79, 5.87, 3.117), rng)
            tree(m, (side * x, y, 2.11), rng.uniform(8.39, 13.79), rng, species="pine", full=False)
        for j, y0 in enumerate((-41, -23, -10, 1.42, 29, 39)):
            x = p.edge(y0, side) + side * rng.uniform(2.751, 4.161)
            for i in range(4):
                y = y0 + rng.uniform(-1.681, 1.477)
                bamboo(
                    m,
                    (x + side * rng.uniform(0.136, 1.32), y, p.elevation(y) - 0.237),
                    rng.uniform(5.81, 10.27),
                    rng,
                    fine=i == 0 or j == 3,
                    facing=pi if side == -1 else 0,
                )
        tree(
            m,
            (1.64 + side * 7.741, 2.71, p.elevation(2.71) - 0.617),
            10.785,
            rng,
            species="peach",
            full=True,
            fine=True,
        )


def party(p, rng):
    """The lead pair glance across the open path, followed by two stragglers."""
    clip(15.5, (0, -9.477, 8.371), 13.871, still=7.51)
    for i, (x, y, delta, height, role, cloth, edging) in enumerate(
        (
            (2.971, -16.11, 0.0, 1.779, "porter", "brocade", "indigo"),
            (-2.867, -17.231, 0.41, 1.648, "dyer", "whiteCloth", "teal"),
            (3.046, -20.281, 0.913, 1.678, "mender", "hemp", "indigo"),
            (-2.867, -21.93, 1.417, 1.714, "porter", "linen", "teal"),
        )
    ):
        d = y + 12.837
        name = f"Downhill | disciple {i + 1}"
        origin = (x, y, p.elevation(y))
        body, feet, yaw = approach(
            name,
            origin,
            (x, d, p.elevation(d)),
            delta,
            delta + 13.13,
            25,
            heave=0.023,
            lift=0.116,
            ground=lambda _, s: p.elevation(s),
        )
        side = 1 if x > 0 else -1
        neck = joint(
            name + " | converse",
            (x, y, origin[2] + height * 0.829),
            [
                (0, STILL, (0, 0, 0.07 * side)),
                (1.913 + delta, STILL, (0.057, 0, 0.04 * side)),
                (2.61 + delta, STILL, (0.014, 0.082, side * 0.667)),
                (3.02 + delta, STILL, (0.104, 0.02, side * 0.701)),
                (5.61 + delta, STILL, (-0.041, 0.01, side * 0.476)),
                (6.63 + delta, STILL, (0.039, 0, 0.194 * side)),
                (9.414 + delta, STILL, (0.091, 0, side * 0.579)),
                (10.061 + delta, STILL, (-0.02, -0.061, side * 0.523)),
                (11.37 + delta, STILL, (0.061, 0, 0.08 * side)),
                (15.5, STILL, STILL),
            ],
            parent=body,
        )
        wrists = conversation(name, body, origin, height, delta, i, side)
        for obj in attendant(
            name,
            origin,
            yaw,
            rng,
            role=role,
            coat=cloth,
            trim=edging,
            weapon=True,
            together=False,
            feet=feet,
            wrists=wrists,
            neck=neck,
            height=height,
        ):
            if not obj.parent:
                bind(obj, body)


def mountain_patrol(p, rng):
    watershed(rng, base=-22, radii=(82, 164, 307), heights=(68, 113, 215), terrain="gorge", columns=299, rows=29)
    m = Model("Wanqing | high bank, dry track and worn verge")
    path_bank(m, p, rng, -71, 8)
    path_bank(m, p, rng, 22, 76)
    m.build()
    stream(p, rng)
    m = Model("Wanqing | bamboo, moss, cedar and last blossom")
    woodland(m, p, rng)
    verge(m, p, rng)
    weather(m, "petals", ((-13, 14), (-41, 41), (3.8, 18.711)), 874, 0.026, rng)
    m.build()
    m = Model("Wanqing | lower roofs between the trees")
    for i in range(2):
        for side in (-1, 1):
            hall(m, (side * (12.3 + i * 5.46), 50 + i * 8.14, -0.33), 9.38, 5.31, 4.77, timber="cedar")
    m.build()
    party(p, rng)
    examine("company", (0.127, -2.16, 8.033), (-0.213, -11.11, 8.21), 36.74)
    examine("stream", (-7.847, 12.937, 2.37), (0.814, 15.488, 3.151), 41.74)


def conversation(name, body, origin, height, delay, order, side):
    """Swing from the actual elbow. One walker asks, the man beside him
    answers. The following pair continue stepping on different beats."""
    from garment import smooth

    wrists = {}
    scale = height / 1.69
    for arm in (-1, 1):
        hinge = (origin[0] - arm * 0.265 * scale, origin[1] + 0.077 * scale, origin[2] + 1.101 * scale)
        keys = []
        for k in range(1 + round(15.5 * FPS)):
            t = k / FPS
            u = min(1, max(0, (t - delay) / 13.13))
            swing = cos(pi * 26 * u + 0.09) * arm * min(1, 26 * u, 26 * (1 - u))
            cue = 0
            if arm == side:
                start = (4.31, 1.97, 8.11, 9.29)[order]
                cue = smooth(start, start + 0.63, t) * (1 - smooth(start + 1.35, start + 2.13, t))
            angle = 0.107 + 0.187 * swing + (0.79 + 0.061 * sin(7 * t)) * cue
            keys.append((t, STILL, (angle, 0.063 * arm + 0.271 * cue * arm, 0.37 * cue * arm)))
        wrists[arm] = joint(f"{name} | converse sleeve {arm:+}", hinge, keys, parent=body)
    return wrists


def verge(m, p, rng):
    """Low clumps and loose twigs intervene between the verge and the
    vertical bamboos. The descending party has a reserved path on each side."""
    for sign in (-1, 1):
        for lo, hi in ((-47, 7.6), (22.67, 47)):
            for _ in range(round((hi - lo) * 2.1)):
                d = rng.uniform(lo, hi)
                x = p.edge(d, sign) + sign * rng.uniform(1.977, 3.231)
                h = p.elevation(d)
                blades(
                    m,
                    (x, d, h - 0.041),
                    rng.uniform(0.24, 0.74),
                    rng,
                    stems=9,
                    flower="pinkSnow" if rng.random() < 0.087 else None,
                )
                if rng.random() < 0.46:
                    dx = rng.uniform(0.091, 0.316)
                    boulder(
                        m,
                        rng.choice(("shale", "moss", "stone")),
                        (x, d, h - 0.033),
                        (dx, 0.16, 0.139),
                        rng,
                        sides=6,
                    )
            for _ in range(round((hi - lo) * 2.87)):
                d = rng.uniform(lo, hi)
                x = p.edge(d, sign) + sign * rng.uniform(0.18, 0.71)
                if -22.66 < d < -2 and 2.33 < abs(x) < 3.69:
                    continue
                h = p.elevation(d)
                dx = rng.uniform(0.028, 0.112)
                boulder(
                    m,
                    "shale" if rng.random() < 0.61 else "moss",
                    (x, d, h - 0.011),
                    (dx, dx * 0.74, dx * 0.49),
                    rng,
                    sides=5,
                )
                if rng.random() < 0.71:
                    blades(m, (x, d, h - 0.013), rng.uniform(0.071, 0.197), rng, stems=5)
