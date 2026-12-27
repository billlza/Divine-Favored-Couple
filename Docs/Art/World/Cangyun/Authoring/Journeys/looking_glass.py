"""Two sides of a meeting that neither participant can hear."""

from math import cos, sin, tau, pi
from geometry import Model, light, weather
from craft import column, lantern, screen
from inspections import examine
from movement import clip, bind, joint

STILL = (0, 0, 0)


def silk(m, x, y, z, side, height, width, shade):
    """Drawn-back curtains with anchored pleats; the lower hem picks up the draft."""
    last = None
    for i in range(37):
        t = i / 36
        row = []
        gather = 0.491 + 0.509 * abs(t - 0.64) ** 1.416
        for j in range(41):
            u = j / 40
            fold = 6.21 * tau * u + 0.589 * sin(3.74 * t + 1.15 * u)
            a = x + side * width * ((u - 0.5) * gather + 0.28 * sin(4.16 * t))
            d = y + 0.116 * cos(fold) * gather + 0.043 * sin(10.21 * u + 0.537 * t)
            h = z + height * (1 - t) + 0.074 * t * sin(11.24 * u) + 0.021 * t * cos(fold)
            row.append(m.mapped((a, d, h), t**1.97, u))
        if last:
            # The binding has to move with the adjoining cloth on both edges.
            m.band("silkBraid" if i in (22, 23, 35) else shade, last, row, smooth=True)
        last = row
    m.cable(
        "gold",
        [
            (x + side * width * v, y - 0.116, z + 0.371 * height + 0.063 * sin(v * 7))
            for v in (-0.123, 0.016, 0.137, 0.211, 0.376)
        ],
        0.017,
    )


def moon_window(m, x, y, z, r):
    for dy, thick, key in ((-0.16, 0.083, "bronze"), (-0.116, 0.137, "ebony"), (0.063, 0.126, "lacquer")):
        m.rim(key, (x, y + dy, z), r, thick, sides=68)
    for j in range(-7, 8):
        u = 0.127 * r * j
        top = (r * r - u * u) ** 0.5
        m.pole("elm", (x + u, y, z - top), (x + u, y, z + top), 0.023, sides=6)
        if j % 3 == 0:
            m.pole("elm", (x - top, y - 0.017, z + u), (x + top, y - 0.017, z + u), 0.024, sides=6)
    m.pole("office", (x, y + 0.24, z), (x, y + 0.29, z), r + 0.076, sides=67)


def upper_room(m, z, rng):
    from afterglow import coverlet
    from thresholds import chair, teatable

    for i in range(39):
        x = (i - 19) * 0.348
        m.box("waxed" if i % 7 else "elm", (x, 6.383, z - 0.067), (0.345, 28.741, 0.134))
    m.box("ebony", (0, 6.383, z - 0.231), (13.733, 28.841, 0.209))
    m.box("ebony", (0, 6.383, z + 6.499), (13.77, 28.84, 0.234))
    for s in (-1, 1):
        for j in range(5):
            x = 6.563 * s
            d = -4.916 + 5.644 * j
            m.box("putty", (x, d, z + 0.644), (0.233, 5.646, 1.462))
            m.box("walnut", (x, d, z + 5.298), (0.274, 5.646, 2.278))
            m.box("paperLight", (x + 0.166 * s, d, z + 2.777), (0.059, 5.644, 3.153))
            for i in (-1, 0, 1):
                screen(m, x - 0.074 * s, d + 1.854 * i, z + 1.316, 1.849, 0.116, 2.86, angle=pi / 2, key="walnut")
            column(m, x - 0.266 * s, d - 2.822, z - 0.057, 6.334, timber="walnut")
            light("Canglan | paper panes", (x - 1.066 * s, d, z + 2.944), 1.96, color=(0.649, 0.731, 1))
            if (j + s) % 2 == 0:
                lantern(m, (x - 1.441 * s, d - 0.616, z + 3.407), 0.961, shade="lamp", illuminated=True)
        for k in range(4):
            x = s * (1.771 + k * 1.347)
            m.box("walnut", (x, 6.37, z + 6.22), (0.168, 28.341, 0.283))
    for y in (-7.917, -1.033, 6.381, 13.343, 20.634):
        m.box("walnut", (0, y, z + 5.973), (13.276, 0.283, 0.376))
        m.box("bronze", (0, y, z + 5.764), (13.296, 0.304, 0.065))
    # The screen near the entrance is open along the central aisle.
    for s in (-1, 1):
        m.box("walnut", (4.024 * s, -7.801, z + 2.853), (5.137, 0.316, 5.804))
        screen(m, s * 4.01, -7.993, z + 0.493, 4.447, 0.126, 3.81, key="elm")
        silk(m, 1.912 * s, -7.693, z + 0.022, s, 4.68, 1.03, "satin")
    m.box("walnut", (0, -7.824, z + 5.243), (3.66, 0.276, 1.479))
    m.box("walnut", (0, 20.76, z + 3.41), (13.84, 0.191, 6.862))
    moon_window(m, 0, 20.387, z + 3.164, 2.281)
    light("Canglan | moon window", (-0.17, 19.381, z + 3.74), 3.461, color=(0.367, 0.726, 1))
    for s in (-1, 1):
        silk(m, s * 3.712, 19.996, z + 0.033, s, 5.71, 3.779, "satin")
        m.box("elm", (s * 2.681, 10.436, z + 0.011), (0.079, 18.421, 0.017))
        m.box("bronze", (s * 2.718, 10.436, z + 0.017), (0.029, 18.421, 0.021))
        column(m, s * 3.447, 7.716, z, 5.891, timber="walnut")
        lantern(m, (s * 2.879, 7.61, z + 3.647), 0.961, shade="lamp", illuminated=True)
    # A separate lit background for the live image seen through the northern gate.
    m.box("walnut", (-4.116, 13.143, z + 0.393), (3.249, 4.824, 0.777))
    for s in (-1, 1):
        for q in (-1, 1):
            column(m, -4.116 + s * 1.474, 13.143 + 2.219 * q, z + 0.631, 3.191, radius=0.081, timber="ebony")
            silk(m, -4.116 + 1.311 * s, 13.143 + 2.214 * q, z + 0.811, s, 3.21, 1.066, "satin")
        m.box("elm", (-4.116 + s * 1.437, 13.143, z + 3.823), (0.194, 4.71, 0.167))
        m.box("elm", (-4.116, 13.143 + 2.234 * s, z + 3.823), (2.974, 0.183, 0.167))
    coverlet(m, -4.116, 13.221, z + 0.801)
    teatable(m, -3.834, 3.674, z, 0.17)
    chair(m, -4.444, 5.193, z, -0.11, high=True)
    chair(m, -3.834, 2.031, z, pi - 0.044)
    for i in range(3):
        x = 3.311 + 1.09 * i
        screen(m, x, 2.397 + 0.41 * cos(i * pi), z, 1.391, 0.136, 3.173, angle=(-1) ** i * 0.516, key="walnut")
    for i in range(18):
        a = 0.47 * i + 0.021 * rng.random()
        x = 0.394 * sin(a) + 4.71
        y = 0.292 * cos(a) + 16.77
        m.cable(
            "ebony",
            [
                (4.731, 16.816, z + 0.664),
                (x, y, z + 1.431),
                (x + 0.417 * cos(a), y + 0.427 * sin(a), z + 1.83 + 0.811 * sin(2.381 * a)),
            ],
            0.017,
            end_radius=0.004,
        )
        for j in range(7):
            h = z + 1.83 + 0.811 * sin(2.381 * a) + 0.034 * cos(7 * j)
            m.cushion(
                "pinkSilk" if j % 3 else "pearl",
                (x + 0.417 * cos(a) + 0.044 * cos(j), y + 0.427 * sin(a) + 0.037 * sin(j), h),
                (0.049, 0.046, 0.027),
                sides=6,
                loops=4,
            )
    m.lathe(
        "ceramic",
        (4.731, 16.816, z),
        [
            (0.241, 0),
            (0.277, 0.057),
            (0.391, 0.514),
            (0.366, 0.763),
            (0.162, 1.064),
            (0.172, 1.239),
            (0.19, 1.26),
            (0.17, 1.27),
            (0.157, 1.17),
        ],
        sides=32,
    )


def slim_leg(m, x, y, z):
    """A small turned leg, tenon into the apron and two brass collars."""
    m.lathe(
        "walnut",
        (x, y, z),
        [
            (0.079, 0),
            (0.083, 0.047),
            (0.068, 0.069),
            (0.073, 0.12),
            (0.057, 0.157),
            (0.052, 0.553),
            (0.067, 0.647),
            (0.071, 0.801),
            (0.044, 0.914),
        ],
        sides=14,
    )
    for h in (0.111, 0.668):
        m.hoop("bronze", (x, y, z + h), 0.073, 0.007, sides=16)


def cabinet(m, x, y, z):
    m.panel("walnut", (x, y, z + 0.831), (1.857, 0.916, 0.151), spacing=0.117)
    for s in (-1, 1):
        for q in (-1, 1):
            slim_leg(m, x + 0.779 * s, y + 0.323 * q, z)
        m.box("elm", (x + 0.41 * s, y - 0.497, z + 0.731), (0.787, 0.051, 0.139))
        m.rim("bronze", (x + 0.41 * s, y - 0.534, z + 0.713), 0.046, 0.006, sides=17)
        m.pole("bronze", (x + 0.536 * s, y, z + 0.91), (x + 0.536 * s, y, z + 1.487), 0.028, sides=12)
        m.pole("bronze", (x + 0.421 * s, y, z + 1.447), (x + 0.551 * s, y, z + 1.447), 0.017, sides=9)
    m.pole("silver", (x, y, z + 1.447), (x, y + 0.031, z + 1.447), 0.417, sides=77)
    for r, w in ((0.417, 0.033), (0.469, 0.017)):
        m.rim("bronze", (x, y, z + 1.447), r, w, sides=77)
    m.lathe(
        "jade",
        (x - 0.461, y - 0.178, z + 0.914),
        [(0.073, 0), (0.099, 0.026), (0.098, 0.104), (0.053, 0.117), (0.057, 0.171)],
        sides=16,
    )
    for i in range(8):
        m.pole(
            "gold",
            (x - 0.46, y - 0.171, z + 1.046),
            (x - 0.574 + 0.036 * i, y - 0.207, z + 1.231 + 0.04 * sin(i * 1.74)),
            0.005,
            sides=6,
        )
    for j in range(12):
        m.cable(
            "pearl",
            [(x + 0.251 + 0.014 * j, y - 0.116, z + 0.924), (x + 0.261 + 0.014 * j, y - 0.267, z + 0.929)],
            0.006,
            sides=5,
        )
    m.pole("bronze", (x + 0.221, y - 0.154, z + 0.926), (x + 0.461, y - 0.154, z + 0.926), 0.016)
    light("Dressing mirror | petals", (x - 0.556, y - 1.16, z + 1.941), 1.117, color=(1, 0.631, 0.379))


def spatial_ring(m, x, y, z):
    """A magnified reading aid. Four planes of 25 lights stand for 100 cubic metres."""
    clip(6.25, (x, y, z + 1.261), 2.173, still=4.357)
    m.panel("walnut", (x + 0.417, y, z + 0.877), (1.761, 1.41, 0.246), spacing=0.081)
    for s in (-1, 1):
        for k in (-1, 1):
            slim_leg(m, x + 0.417 + 0.719 * s, y + 0.56 * k, z)
        m.box("bronze", (x + 0.417, y + 0.66 * s, z + 0.992), (1.723, 0.021, 0.021))
    m.box("redFelt", (x, y, z + 1.018), (0.584, 0.597, 0.036))
    m.hoop("gold", (x, y, z + 1.041), 0.164, 0.007, sides=36)
    ring = Model("Canglan | the storage ring")
    ring.hoop("gold", (x, y, z + 1.048), 0.038, 0.006, sides=48)
    ring.hoop("bronze", (x, y, z + 1.053), 0.037, 0.004, sides=37)
    ring.cushion("jade", (x, y - 0.036, z + 1.054), (0.014, 0.011, 0.013), loops=8, sides=14)
    frame = joint(
        "Canglan | test the ring",
        (x, y, z + 1.048),
        [
            (0, STILL, STILL),
            (0.49, STILL, STILL),
            (1.624, (0, 0, 0.106), (0.381, 0.027, -0.47)),
            (3.271, (0, 0, 0.111), (0.443, -0.161, 0.187)),
            (5.63, (0, 0, 0.078), (0.311, 0.027, 0.573)),
            (6.25, (0, 0, 0.084), (0.37, 0.217, 0.639)),
        ],
    )
    bind(ring.build(), frame)
    for i in range(4):
        plane = Model(f"Canglan | layer {i + 1}")
        h = z + 1.217 + 0.039 * i
        for row in range(5):
            for col in range(5):
                coord = (x + (row - 2) * 0.039, y + (col - 2) * 0.039, h)
                plane.cushion("aether", coord, (0.0051,) * 3, loops=4, sides=7)
        for s in (-1, 1):
            for a in (0, 1):

                def corner(sign):
                    u, v = (sign, s) if a else (s, sign)
                    return x + u * 0.098, y + v * 0.098, h

                plane.pole("gold", corner(-1), corner(1), 0.00123, sides=5)
        # The outer circles close down until the strata are equally spaced.
        d = (i - 1.5) * 0.22
        bind(
            plane.build(),
            joint(
                f"Layers | {i}",
                (x, y, h),
                [
                    (0, (0, 0, 0.491 + d), (0.27, -0.14, d * 2.13)),
                    (1.493, (0, 0, 0.426 + d), (0.063, 0.27, d * 1.94)),
                    (2.37 + 0.21 * i, (0, 0, 0.051 + 0.016 * i), (0.027, -0.041, d * 0.716)),
                    (3.87, STILL, STILL),
                    (6.25, STILL, STILL),
                ],
                appearance=(1.11, 1.748, 6.25, 6.25),
            ),
        )
    light("Canglan | reflected blue", (x - 0.394, y - 0.24, z + 1.77), 0.79, color=(0.096, 0.829, 1.0))
    light("Canglan | reading light", (x + 0.134, y + 0.637, z + 2.214), 1.367, color=(1.0, 0.517, 0.311))


def soul_room(p, rng):
    z = p.elevation(11)
    hall = Model("Yantun | inner passage")
    hall.panel("waxed", (0, -20.126, z - 0.117), (7.294, 24.716, 0.234), spacing=0.327)
    hall.box("walnut", (0, -20, z + 5.881), (7.791, 24.713, 0.334))
    hall.box("walnut", (0, -32.617, z + 2.976), (7.983, 0.217, 6.76))
    for s in (-1, 1):
        for j in range(6):
            y = -30.441 + j * 4.112
            x = 3.413 * s
            column(hall, x, y, z, 5.784, timber="walnut")
            hall.box("paperLight", (x + 0.19 * s, y, z + 2.846), (0.097, 4.111, 5.841))
            screen(hall, x, y, z + 0.091, 4.14, 0.189, 5.37, angle=pi / 2)
            if j % 2 == 0:
                lantern(hall, (x - 0.863 * s, y, z + 2.84), 1.07, shade="lamp", illuminated=True)
    hall.build()
    room = Model("Yantun | bedchamber above the city")
    upper_room(room, z, rng)
    cabinet(room, 3.413, -0.673, z)
    examine("room", (1.791, -2.423, z + 1.811), (3.167, -0.674, z + 1.163), 44.7)
    spatial_ring(room, 2.317, 14.63, z)
    lantern(room, (-1.983, 14.84, z + 3.11), 1.037, illuminated=True, shade="lamp")
    light("Paper window | indirect", (1.653, 15.846, z + 2.873), 1.49, color=(1, 0.717, 0.497))
    weather(room, "stars", ((-5, 5), (-5.77, 18.61), (3.61, 8.36)), 289, 0.012, rng)
    room.build()
    examine("ring", (1.841, 14.073, z + 1.491), (2.317, 14.594, z + 1.192), 35.39)


def settle_snow(model, bounds, spacing, depth):
    """Accumulate on upward facing surfaces, preserving the actual garment folds.

    Project the exposed upper envelope, not the underside of the sleeves.
    Fade the crust below the cloth at cliffs and at the edge of each patch.
    """
    import numpy as np
    from mathutils.bvhtree import BVHTree

    bvh = BVHTree.FromPolygons(model.points, model.faces)
    (x0, x1), (y0, y1), lo = bounds
    x, y = np.meshgrid(np.arange(x0, x1, spacing), np.arange(y0, y1, spacing))
    z = np.full_like(x, lo - 1.0)
    for cell in np.ndindex(x.shape):
        point, _, _, _ = bvh.ray_cast((x[cell], y[cell], 1.58), (0, 0, -1), 1.58 - lo)
        if point is not None:
            z[cell] = point.z
    drift = 0.43 * np.sin(36 * x + 14 * y) + 0.18 * np.cos(124 * y + 41 * x)
    drift += 0.11 * np.sin(313 * x - 73 * y) + 0.07 * np.cos(259 * y + x)
    slope = np.maximum.reduce([abs(z - np.roll(z, s, a)) / spacing for s in (-1, 1) for a in (0, 1)])
    thickness = depth * np.clip(1.31 + drift - 0.71 * slope, 0, 1.53)
    thickness[[0, -1], :] = thickness[:, [0, -1]] = 0
    mask = z > lo
    # Two short diffusion steps bridge strand and seam widths, but stop at
    # a steep drop from a cuff to the wrist, or from the knee to the boot.
    for _ in range(2):
        total, weight = 3 * thickness, np.full_like(z, 3)
        for s in (-1, 1):
            for a in (0, 1):
                same = abs(z - np.roll(z, s, a)) < 2.7 * spacing
                total += np.roll(thickness, s, a) * same
                weight += same
        thickness = np.where(mask, total / weight, 0)
    thickness[slope > 2.51] = 0
    height = z + thickness - 0.001
    vertices = {}
    for i in range(1, x.shape[0]):
        for j in range(1, x.shape[1]):
            quad = [(i - 1, j - 1), (i - 1, j), (i, j), (i, j - 1)]
            if not all(mask[c] for c in quad) or max(thickness[c] for c in quad) < 0.0011:
                continue
            if max(z[c] for c in quad) - min(z[c] for c in quad) > spacing * 3.4:
                continue
            for c in quad:
                if c not in vertices:
                    vertices[c] = model.point((x[c], y[c], height[c]))
            model.smooth.append(len(model.faces))
            model.face("cornSnow", *(vertices[c] for c in quad))
    if not vertices:
        raise ValueError(f"Missing visible snow on {model.name}")


def knee_drift(m):
    # A continuous bank disappears below the terrain and the figure.
    previous = None
    for i in range(16):
        u = i / 15
        row = []
        for j in range(101):
            a = tau * j / 101
            wind = 0.19 * sin(3 * a) + 0.117 * cos(7 * a) + 0.05 * sin(17 * a)
            ridge = 0.207 + u * (0.577 + 0.19 * wind)
            h = -0.037 + (0.154 + 0.19 * wind) * sin(pi * u) ** 1.64
            row.append(m.point((ridge * cos(a), -0.156 + 0.79 * ridge * sin(a), h)))
        if previous:
            m.band("cornSnow", row + [row[0]], previous + [previous[0]], smooth=True)
        previous = row


def crossed_collar(m):
    """Fit both plackets to the cut of the lap. Cord ends used to recede
    below the convex chest, leaving four disconnected spikes."""
    from math import sqrt

    profile = [
        (0.211, 0.177),
        (0.183, 0.354),
        (0.168, 0.46),
        (0.21, 0.687),
        (0.236, 0.797),
        (0.176, 0.864),
        (0.071, 0.916),
    ]
    m.lathe("indigo", (0, 0, 0), profile, oval=0.697, sides=51)

    def width(h):
        for (r0, h0), (r1, h1) in zip(profile, profile[1:]):
            if h0 <= h <= h1:
                return r0 + (r1 - r0) * (h - h0) / (h1 - h0)
        raise ValueError("Lapel beyond the collar")

    for s in (-1, 1):
        last = None
        for i in range(64):
            t = i / 63
            h = 0.891 - 0.447 * t
            r = width(h)
            row = []
            for j in range(7):
                u = j / 6
                x = s * (0.068 + 0.04 * sin(2 * t * pi) - 0.195 * t + 0.039 * (u - 0.5))
                d = -0.697 * sqrt(max(0, r * r - x * x))
                d -= 0.0051 + 0.0023 * sin(u * pi) + 0.0046 * s
                row.append(m.mapped((x, d, h), u, t))
            if last:
                for j in range(6):
                    key = "bronze" if j == 1 else "ink" if j in (0, 5) else "brocade"
                    m.smooth.append(len(m.faces))
                    m.face(key, last[j], row[j], row[j + 1], last[j + 1])
            last = row
    for i in range(5):
        t = i / 4
        m.hoop(
            "bronze" if i in (1, 4) else "ink",
            (0, 0, 0.362 + 0.018 * t * 4),
            0.186 - 0.005 * t,
            0.003,
            oval=0.733,
            sides=36,
        )
    for r, k in ((0.044, "bronze"), (0.034, "ink"), (0.021, "jade")):
        m.pole(k, (0, -0.133, 0.396), (0, -0.161 + 0.47 * r, 0.396), r, sides=21)


def sentinel(x, y, z, yaw, rng):
    from company import face, hand
    from felines import rigid, world
    from mathutils import Vector

    pose = (x, y, z)

    def at(point):
        return world(pose, yaw, 1.0, point)

    body = Model("Chen | crossed legs and frozen shoulders")
    body.cushion("indigo", (0, 0.017, 0.201), (0.296, 0.226, 0.167), loops=8, sides=23)
    crossed_collar(body)
    body.lathe("hemp", (0, 0, 0), [(0.119, 0.818), (0.102, 0.89), (0.073, 0.913)], sides=28)
    body.lathe("ebony", (0, 0, 0), [(0.181, 0.357), (0.18, 0.443)], oval=0.731, sides=29)
    for s in (-1, 1):
        knee = (0.453 * s, -0.226, 0.173)
        ankle = (-0.243 * s, -0.421, 0.174 + 0.069 * s)
        body.cable(
            "indigo", [(0.09 * s, 0.03, 0.217), (0.261 * s, -0.11, 0.194), knee], 0.137, end_radius=0.107, sides=14
        )
        body.cable(
            "charcoal",
            [knee, (0.327 * s, -0.363, 0.184), (0.117 * s, -0.42, 0.179 + 0.069 * s), ankle],
            0.116,
            end_radius=0.057,
            sides=14,
        )
        body.cushion("ink", (-0.263 * s, -0.418, 0.169 + 0.069 * s), (0.127, 0.067, 0.055), yaw=0.167 * s)
        body.cushion("indigo", knee, (0.147, 0.134, 0.117), sides=19)
        elbow = Vector((s * 0.276, 0.012, 0.481))
        wrist = Vector((s * 0.27, -0.27, 0.364))
        body.cable(
            "indigo",
            [(s * 0.141, 0, 0.797), (s * 0.217, 0.039, 0.731), elbow, wrist],
            0.106,
            end_radius=0.083,
            sides=14,
        )
        body.cushion("indigo", (s * 0.291, -0.129, 0.337), (0.106, 0.184, 0.16))
        hand(body, "porter", wrist, (wrist - elbow).normalized(), (1, 0, 0), s, gesture="rest")
        # A cloth return, contrasting lining and captured cuff on the wrist.
        forward = (wrist - elbow).normalized()
        for offset, radius, key, width in ((0.051, 0.091, "ebony", 0.042), (0.022, 0.089, "bronze", 0.007)):
            a = wrist - forward * offset
            body.pole(key, a, a + forward * width, radius, radius - 0.003, sides=22)
        for n in range(3):
            body.cable(
                "ebony" if n == 0 else "indigo",
                [
                    (s * (0.223 + 0.013 * n), -0.038, 0.769 - 0.012 * n),
                    (s * (0.287 + 0.024 * n), -0.056, 0.661),
                    (s * (0.301 + 0.026 * n), -0.036, 0.532),
                    (s * (0.31 + 0.019 * n), -0.121, 0.435),
                ],
                0.0071,
                end_radius=0.0033,
                sides=6,
            )
    settle_snow(body, ((-0.615, 0.615), (-0.569, 0.253), 0.142), 0.0093, 0.029)
    knee_drift(body)
    rigid(body, pose, yaw, 1.0)
    cap = Model("Chen | snow on his hair")
    portrait = Model("Chen | looking into the light")
    face(cap, "porter", portrait, 1.061, rng)
    # Snow catches on the knot and individual raised locks, not on a cylindrical cap.
    settle_snow(cap, ((-0.111, 0.111), (-0.146, 0.137), 1.104), 0.0029, 0.021)
    # Snow travels with the head. A small turn keeps his eyes on the image.
    gaze = joint(
        "Chen | his words do not reach her",
        at((0, 0.036, 0.916)),
        [
            (0, STILL, (0.13, 0.037, 0.127)),
            (1.036, STILL, (0.097, 0.007, 0.041)),
            (1.947, STILL, (0.276, -0.151, -0.033)),
            (2.839, STILL, (0.238, -0.152, -0.041)),
            (3.761, STILL, (0.146, -0.083, 0.01)),
            (4.641, STILL, (0.093, 0.011, 0.063)),
            (6.25, STILL, (0.167, -0.031, 0.013)),
        ],
    )
    for obj in (portrait, cap):
        rigid(obj, pose, yaw, 1.0, gaze)


def live_disk(name, key, x, y, z, radius):
    """A circular UV aperture. The game supplies a second live Metal pass."""
    mirror = Model(name)
    center = mirror.mapped((x, y, z), 0.5, 0.5)
    ring = []
    for i in range(132):
        a = tau * i / 132
        ring.append(
            mirror.mapped((x + radius * cos(a), y, z + radius * sin(a)), 0.5 + 0.5 * cos(a), 0.5 + 0.5 * sin(a))
        )
    for i in range(len(ring)):
        mirror.face(key, center, ring[i - 1], ring[i])
    return mirror.build()


def aperture(x, y, z, radius):
    live_disk("Boundary | unobstructed image", "livingGlass", x, y, z, radius)
    rim = Model("Boundary | a floating rim of frost")
    for key, dy, extra, w in (
        ("ice", 0.01, 0.054, 0.086),
        ("silver", -0.014, 0.023, 0.023),
        ("silverline", -0.047, 0.048, 0.012),
        ("ice", 0, 0.179, 0.013),
    ):
        rim.rim(key, (x, y + dy, z), radius + extra, w, sides=114)
    for i in range(52):
        a = tau * i / 52
        h = 0.179 if i % 4 else 0.276
        rim.pole(
            "silver",
            (x + (radius + 0.107) * cos(a), y, z + (radius + 0.107) * sin(a)),
            (x + (radius + h) * cos(a), y, z + (radius + h) * sin(a)),
            0.017,
            0.004,
            6,
        )
    rim.build()
    light("Mirror | cold reflected light", (x, y - 0.41, z + 0.16), 1.39, color=(0.271, 0.816, 1))
    light("Mirror | light on Chen's collar", (-1.383, 16.537, z - 0.591), 2.19, color=(0.556, 0.751, 1))


def trail(snow, p):
    """Imprints are depressions in the receiving snow. Increase the sample
    density only along the winding line of steps, not across the valley."""
    from math import exp
    from itertools import chain

    def course(d):
        t = min(1, max(0, (d + 16) / 31))
        return p.centre(d) - 1.47 - 0.693 * sin(0.096 * d) - 0.33 * t

    start, stride, count = -14.813, 0.547, 55
    steps = []
    for i in range(count):
        d = start + stride * i
        s = (-1) ** i
        steps.append((course(d) + s * 0.11, d, s))
    last = None
    for a, b in chain(p.bands(-59, -15.14, 0.47), p.bands(-15.14, 15.21, 0.037), p.bands(15.21, 75, 0.43)):
        for d in [a, b] if last is None else [b]:
            centre, offset, level = p.centre(d), course(d), p.elevation(d)
            n = round((d - start) / stride)
            row = []
            for j in range(-52, 53):
                x = offset + j * 0.0217 + 0.000617 * j**3
                outside = max(0.0, abs(x - centre) - 3.82)
                h = level + 0.008 * sin(2.36 * x + 1.06 * d) + 0.013 * sin(0.838 * x - 0.941 * d)
                h += min(1.0, outside / 5.73) * (0.47 * sin(0.65 * x) + 0.47 * sin(0.381 * d) + 0.113 * outside)
                pressed = 0
                if abs(j) <= 10 and 0 <= n < count:
                    u, v, side = steps[n]
                    width = 0.071 + 0.012 * sin(25 * (d - v))
                    dx, dy = (x - u - 0.137 * side * (d - v)) / width, (d - v) / 0.143
                    r = dx**2 + dy**2
                    fade = 0.37 + 0.63 * n / count
                    pressed = exp(-1.64 * r * r) * fade
                    h += 0.01 * exp(-6 * (r - 1.084) ** 2) * fade - 0.024 * pressed
                idx = snow.point((x, d, h))
                if pressed > 0.001:
                    snow.paint[idx] = tuple(1 - pressed * c for c in (0.55, 0.47, 0.38))
                row.append(idx)
            if last:
                snow.band("snowStone", last, row, smooth=True)
            last = row


def gate_mirror(p, rng):
    from mountains import watershed, mesa
    from stonework import ring_seal, boulder
    from forest_landing import pine_stand
    from company import gaze_at

    z = p.elevation(14)
    clip(6.25, (-1.741, 16.171, z + 1.433), 5.831, still=2.29)
    watershed(
        rng,
        base=-2.0,
        radii=(79.38, 163.4, 263.7),
        heights=(68.31, 139.7, 224.1),
        surface="alpine",
        terrain="snow",
        window=0.413,
    )
    snow = Model("Extreme north | the low trail")
    trail(snow, p)
    for s in (-1, 1):
        for j in range(26):
            x = s * rng.uniform(14.13, 54.72)
            y = rng.uniform(-44.37, 77.67)
            h = rng.uniform(9, 36.31)
            mesa(snow, (x, y, h), (8.713, 10.716, h + 7.34), rng, resolution=23, key="alpine")
        for j in range(13):
            y = -38 + j * 4.713
            x = p.edge(y, s) + s * rng.uniform(4.317, 7.417)
            h = p.elevation(y)
            boulder(snow, "snow", (x, y, h - 0.247), (1.317, 1.271, rng.uniform(0.41, 1.51)), rng)
            if j % 2 == 0:
                pine_stand(snow, (x, y, h - 0.517), rng.uniform(5.157, 10.46), rng, 2, wintry=True)
    for s in (-1, 1):
        x = s * 5.937
        column(snow, x, 23.38, z, 14.34, radius=0.868, timber="frostStone", metal="silver")
        for i in range(5):
            boulder(snow, "snow", (x + 0.143 * i * s, 23.131, z + 0.179 * i), (1.71, 1.31, 0.79), rng)
        for j in range(27):
            u = x + s * rng.uniform(-0.936, 1.137)
            y = 22.11 + rng.uniform(-0.273, 0.26)
            snow.pole(
                "ice", (u, y, z + 13.816), (u, y, z + 13.813 - rng.uniform(0.091, 0.916)), 0.043, 0.002, sides=6
            )
    snow.box("frostStone", (0, 23.37, z + 14.03), (15.434, 2.631, 1.973))
    snow.box("snow", (0, 23.37, z + 15.121), (15.587, 2.681, 0.227))
    ring_seal(snow, (0, 23.413, z + 8.42), 5.994, vertical=True, key="silver", count=25)
    weather(snow, "flakes", ((-12, 12), (-37.11, 24.46), (7.1, 27.41)), 9146, 0.039, rng)
    snow.build()
    target = (-0.143, 19.227)
    x, y = -2.549, 15.419
    sentinel(x, y, z, gaze_at(x, y, target), rng)
    aperture(*target, z + 2.139, 1.536)
    examine("watch", (-0.976, 16.448, z + 1.283), (-2.516, 15.511, z + 0.613), 43.91)
    examine("silent", (-0.483, 15.991, z + 2.241), (-0.141, 19.227, z + 2.128), 61.73)
