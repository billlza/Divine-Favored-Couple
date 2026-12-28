"""A continuous shoulder-to-shoulder ridge. The path, landing field and
inside floor share one mesh, cut at each grade change of the walking motor.
"""

from math import cos, sin, tau

from garden import tree
from garment import smooth
from geometry import Model
from mountains import watershed
from stonework import boulder
from summit_cottage import BACK, FRONT, E, W
from summit_spurs import fold, timberline


def edges(p, d):
    # Broaden the summit on the hut side well before reaching the skids.
    width = smooth(-42, -18, d) * (1 - smooth(23, 46, d))
    west = p.edge(d, -1) - 1.41 - 4.7 * width
    east = p.edge(d, 1) + 1.41 + 13.7 * width
    return west, east


def height(x, d, h, west, east):
    outside = max(0, west - x, x - east)
    lip = 0.41 * sin(0.371 * x + 0.319 * d) + 0.281 * cos(0.491 * d - 0.241 * x)
    shelf = outside * (1 + 0.137 * sin(0.59 * d + 0.341 * x) + 0.071 * cos(0.371 * x - 0.213 * d))
    return h - smooth(0.1, 4.37, outside) * (0.51 + lip) - 0.107 * shelf**1.54


def field(m, p):
    last = None
    for d in [a for a, _ in p.bands(-81, 81, 0.617)] + [81]:
        west, east = edges(p, d)
        h = p.elevation(d)
        shoulder = [0.217 * k + 0.0387 * k * k for k in range(1, 39)]
        across = [west - a for a in reversed(shoulder)]
        across.extend(west + (east - west) * i / 59 for i in range(60))
        across.extend(east + a for a in shoulder)
        row = []
        for x in across:
            z = height(x, d, h, west, east)
            # Vary the grain across the saddle, with a continuous chart on
            # both sides of the path. Otherwise footprints repeat in rows.
            u = 0.83 * x + 0.39 * d + 0.421 * sin(0.784 * d + 0.13 * x) + 0.16 * sin(0.93 * x - 1.17 * d)
            v = 0.87 * d - 0.39 * x + 0.39 * sin(0.637 * x + 0.69 * d) + 0.121 * cos(0.47 * x - 1.41 * d)
            point = m.mapped((x, d, z), u / 2.79, v / 2.79)
            row.append(point)
            patch = 0.497 + 0.231 * sin(x * 1.93 + d * 0.784) + 0.149 * cos(0.371 * x - 3.714 * d)
            patch += 0.077 * cos(0.417 * x - 0.97 * d)
            inside = 1 - smooth(-0.13, 0.31, max(abs(x - 1.281) - 5.081, abs(d - 14.08) - 5.08))
            worn = 1 - smooth(0.19, 2.541, abs(x - p.centre(d) + 0.717 * cos(0.171 * d)))
            grain = 0.091 * sin(x * 5.84 + cos(3.117 * d)) + 0.147 * cos(3.41 * x - 6.017 * d)
            threshold = (1 - smooth(1.47, 4.113, abs(x - 2.117))) * (1 - smooth(0.0, 2.71, abs(d - FRONT)))
            dust = min(1.0, max(inside, threshold + grain * 0.57))
            wear = min(1.0, max(dust, worn) + 0.13 * patch)
            moss = 0.471 * patch + 0.53
            m.paint[point] = (
                0.134 * moss + 0.073 * wear + 0.091 * dust,
                0.187 * moss - 0.051 * wear + 0.039 * dust,
                0.061 * moss + 0.019 * wear,
                0.247 + 0.097 * patch + 0.293 * dust,
            )
        if last:
            for j in range(1, len(across)):
                x = (across[j] + across[j - 1]) * 0.5
                key = "moss" if x < west - 4 or x > east + 6 else "meadow"
                m.smooth.append(len(m.faces))
                m.face(key, last[j - 1], last[j], row[j], row[j - 1])
        last = row


def grass(m, x, d, z, scale, rng, count, *, leaf="ridgeBlade"):
    """A cut ribbon narrows, curls and lightens at its free end. U is the
    length in metres along each blade from the fixed root.
    """
    phase = rng.uniform(0, tau)
    shade = 0.77 + 0.24 * cos(0.743 * x - 0.913 * d) + 0.067 * cos(2.41 * d)
    for _ in range(count):
        angle = rng.uniform(0, tau)
        w = rng.uniform(0.004, 0.013)
        dx, dy = cos(angle), sin(angle)
        length = scale * rng.uniform(0.071, 0.27)
        reach = rng.uniform(0.037, 0.189)
        bow = rng.uniform(0.16, 0.73)
        previous = None
        shadow = rng.uniform(0.637, 1.073)
        for u in (0.0, 0.41, 0.771, 1.0):
            width = (0.057 + (1 - u * u)) * w
            lead = reach + length * bow * (0.39 * u + 0.61 * u * u)
            lift = length * u * (1 - 0.477 * bow * u * u)
            east = x + dx * lead + 0.027 * u * u
            depth = d + dy * lead + 0.009 * sin(angle * u * 3.81) * u
            value = shadow * (0.371 + 0.73 * u)
            row = []
            for s in (-1, 1):
                q = m.mapped(
                    (east - dy * width * s, depth + dx * width * s, z + lift + 0.27 * width * s), length * u, phase
                )
                m.paint[q] = (
                    (0.133 + 0.133 * u) * value * shade,
                    (0.277 + 0.09 * shade) * value,
                    0.087 * value,
                    0.954,
                )
                row.append(q)
            if previous:
                m.band(leaf, previous, row, smooth=True)
            previous = row


def meadow(m, p, rng):
    for _ in range(4193):
        d = rng.uniform(-75, 76) if rng.random() < 0.37 else rng.uniform(-24, 27)
        west, east = edges(p, d)
        x = rng.uniform(west - 0.781, east + 0.781)
        if W - 0.571 <= x <= E + 0.571 and FRONT - 0.51 <= d <= BACK + 0.57:
            continue
        if p.edge(d, -1) - 0.591 <= x <= p.edge(d, 1) + 0.591:
            continue
        # Only the landing footprint and passengers’ path stay bare.
        if 1.71 < x < 7.14 and -4.911 < d < -2.317:
            continue
        if 3.49 < x < 5.911 and -3.18 < d < FRONT:
            continue
        altitude = height(x, d, p.elevation(d), west, east)
        wind = 0.46 if abs(d + 3.61) < 5.113 and abs(x - 4.797) < 5.161 else 0.93
        grass(m, x, d, altitude - 0.039, rng.uniform(0.53, 1.293) * wind, rng, 13 if abs(d) < 24 else 8)


def mountain(p, rng):
    m = Model("Summit | granite saddle and plateau")
    field(m, p)
    m.build()
    ridges = watershed(
        rng,
        centre=(0, 1),
        base=-27.91,
        radii=(82.0, 137.0, 224.0),
        heights=(72.0, 127.0, 191.0),
        columns=538,
        rows=55,
        sculpt=fold,
    )
    timberline(ridges)
    m = Model("Summit | broken rim and crags")
    for side in (-1, 1):
        for i in range(31):
            d = -79.7 + 5.137 * i
            west, east = edges(p, d)
            x = (west if side < 0 else east) + side * rng.uniform(0.61, 4.37)
            grade = height(x, d, p.elevation(d), west, east)
            boulder(
                m,
                rng.choice(("moss", "ridge", "rock")),
                (x, d, grade - 1.491),
                (rng.uniform(1.67, 3.163), rng.uniform(2.31, 4.783), rng.uniform(1.651, 2.461)),
                rng,
            )
            if (side > 0 and -29 < d < 24) or rng.random() < 0.29:
                continue
            tree(m, (x, d, grade - 0.257), rng.uniform(3.31, 9.67), rng, full=False)
    m.build()
    m = Model("Summit | highland scrub")
    meadow(m, p, rng)
    m.build()
