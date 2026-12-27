"""The same mountain shoulder, streams and species on both Yaochi walks."""

from math import sin, cos, pi, tau
from mathutils import Vector

from afterglow import cascade
from blossom import flower
from craft import hall
from crossings import lotus
from forest_landing import pine_stand
from garden import blades, tree
from mountains import wooded_peak, watershed
from reed_grove import bamboo
from stonework import boulder

UP = Vector((0, 0, 1))


def ranges(m, rng):
    watershed(rng, base=-8.31, heights=(66.3, 153.47, 257.34), radii=(117, 198, 357), columns=433, rows=41)
    for side in (-1, 1):
        for j in range(12):
            x = rng.uniform(31.816, 52.173) * side
            y = -61.712 + j * 11.93
            h = rng.uniform(23.12, 63.431)
            wooded_peak(
                m, (x, y, h), (11.142, 14.763, h + 13.62), rng.uniform(6.11, 10.613), rng, 11, resolution=28
            )
            if j % 3 == 1:
                pine_stand(m, (x * 0.716, y, 6.957), 7.611, rng, 6)
        for j in range(6):
            x = side * rng.uniform(56, 107)
            y = rng.uniform(-77, 97)
            h = rng.uniform(48, 102)
            wooded_peak(m, (x, y, h), (14.271, 17.81, h + 11.3), 10.514, rng, 13, resolution=24)


def stand(m, x, y, z, rng):
    for j in range(7):
        a = j * tau / 7
        at = (x + 0.939 * cos(a), y + 0.936 * sin(a), z - 0.319)
        boulder(m, "moss", at, (0.621, 0.741, 0.509), rng, sides=9)
        bamboo(m, at, rng.uniform(3.911, 6.26), rng, fine=False)


def high_pool(m, rng, x, y, z):
    """The lower edge of the sill breaks up the lip of the upper stream."""
    m.panel("pond", (x, y, z - 0.087), (12.96, 15.23, 0.174), spacing=0.444)
    for side in (-1, 1):
        for j in range(23):
            a = x + side * rng.uniform(5.169, 6.767)
            b = y + rng.uniform(-7.763, 7.413)
            r = rng.uniform(0.447, 2.33)
            boulder(m, "shale" if j % 3 else "moss", (a, b, z - 0.47), (r * 1.241, r, r * 1.413), rng, sides=12)
            if j % 2:
                blades(m, (a + 0.144, b, z), r * 0.914, rng)
        stand(m, x + side * 6.55, y + 4.66, z, rng)
    for i in range(27):
        u = x + rng.choice((-1, 1)) * rng.uniform(1.771, 5.16)
        lotus(m, (u, y + rng.uniform(-6.321, 2.51), z), rng.uniform(0.907, 1.471), rng)
    crest = z + 8.131
    m.box("shale", (x, y + 8.961, z + 1.313), (13.26, 7.061, 12.63))
    m.box("pond", (x, y + 8.731, crest - 0.101), (4.91, 7.241, 0.202))
    m.box("shale", (x, y + 8.991, crest - 0.476), (12.104, 7.743, 0.747))
    # Separate streams part around a spine of moss-covered rock.
    for dx, width in ((-1.89, 0.561), (-0.996, 0.971), (0.723, 1.364), (1.84, 0.409)):
        cascade(m, (x + dx, y + 5.14, crest), width, 8.71, rng)
    for k in range(11):
        z0 = z + k * 0.51
        r = 1.217 - 0.073 * k
        boulder(
            m,
            "moss" if k % 3 == 0 else "shale",
            (x - 0.119, y + 4.917, z0),
            (r, 1.351 * r, 1.316 * r),
            rng,
            sides=13,
        )
    boulder(m, "moss", (x - 2.611, y - 2.713, z - 0.12), (2.417, 1.867, 1.531), rng, sides=16)
    tree(m, (x - 2.723, y - 2.71, z + 0.641), 6.789, rng, species="willow", full=True)
    stand(m, x + 3.123, y - 3.915, z, rng)
    for j in range(110):
        u = x + rng.uniform(-2.371, 2.357)
        v = y + rng.uniform(1.231, 2.811)
        w = rng.uniform(0.019, 0.149)
        m.cushion("poolSpray", (u, v, z + rng.uniform(-0.031, 0.103)), (w, w * 1.21, w * 0.7), sides=9, loops=5)
    for s in (-1, 1):
        for i in range(13):
            boulder(
                m,
                "ridge",
                (x + rng.uniform(4.961, 8.347) * s, y + 7.5, z + 3.5),
                (rng.uniform(1.133, 2.171), 3.11, rng.uniform(4.196, 9.516)),
                rng,
                sides=16,
            )
        tree(m, (x + s * 4.114, y + 6.22, crest - 0.126), 8.116, rng, full=False)
    hall(m, (x, y + 15.11, crest - 0.093), 13.317, 7.321, 4.61, timber="ebony", roof_key="celadon")
    m.box("brick", (x, y + 14.772, z + 0.63), (15.736, 10.74, 14.697))


def harebell(m, at, tangent, size, close):
    """Flare the five folded lobes away from the cup; the tip of each
    petal turns back, with the anthers suspended inside the corolla."""
    axis = (tangent * 0.287 - UP).normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    n = 25 if close else 10
    rows = (
        (0.071, 0.0, 0.0),
        (0.261, 0.127, 0.0),
        (0.349, 0.386, 0.0),
        (0.354, 0.647, 0.0),
        (0.287, 0.762, 0.0),
        (0.313, 0.831, 0.031),
        (0.364, 0.894, 0.091),
        (0.417, 0.916, 0.131),
    )
    if not close:
        rows = rows[::2] + rows[-1:]
    last = None
    for j, (r, h, lip) in enumerate(rows):
        row = []
        for k in range(n):
            a = tau * k / n
            flute = cos(5 * a)
            radial = u * cos(a) + v * sin(a)
            path = axis * (h + lip * flute) + radial * (r * (1.0 + 0.08 * flute) + 0.557 * lip * flute)
            row.append(m.mapped(at + size * path, k / n, h))
        if last:
            m.band("jadeTip" if j == 1 else "milkBell", last + [last[0]], row + [row[0]], smooth=True)
        last = row
    if close:
        for k in range(5):
            a = tau * k / 5
            radial = cos(a) * u + sin(a) * v
            m.cable(
                "iceSilk",
                [
                    at + size * (axis * z + radial * r)
                    for r, z in ((0.285, 0.137), (0.378, 0.394), (0.381, 0.641), (0.31, 0.757))
                ],
                0.012 * size,
                sides=4,
                end_radius=0.004 * size,
            )
            tip = at + size * (axis * (0.977 + 0.117 * sin(a)) + radial * 0.109)
            m.pole("pollen", at + axis * 0.071 * size, tip, 0.014 * size, sides=5)
            m.cushion("pollen", tip, (size * 0.043, size * 0.043, size * 0.064), sides=7, loops=4)


def medicinal(m, origin, scale, rng, *, close=False):
    """Layer an outer rosette of drooping leaves around a spiral of
    blue-veined lanceolate leaves and a nodding cluster of bells."""
    base = Vector(origin)
    rotation = rng.uniform(-0.711, 0.861)
    for i in range(13):
        a = rotation + i * 2.399
        u = Vector((cos(a), sin(a), 0))
        v = UP.cross(u)
        r = i / 12
        w = scale * (0.051 + 0.032 * r) * rng.uniform(0.733, 1.14)
        d = (0.163 + 0.327 * r) * rng.uniform(0.77, 1.137)
        h = rng.uniform(0.563, 0.757) - 0.19 * r
        last = None
        spine = []
        pieces = 13 if close else 6
        for j in range(pieces + 1):
            t = j / pieces
            growth = h * t - 0.316 * t * t - 0.127 * t**3 * r
            mid = base + scale * (UP * growth + u * d * t**1.43 + v * 0.086 * t * t * sin(a))
            spine.append(mid)
            width = w * (0.038 + 0.931 * sin(pi * t) ** 0.831) * (1 - 0.427 * t)
            row = []
            for f in (-1, 0, 1):
                curl = 0.034 * f * f * sin(pi * t) * (0.731 + 0.241 * sin(10.417 * t + a))
                row.append(m.mapped(mid + v * width * f + UP * scale * curl, (f + 1) * 0.5, t))
            if last:
                m.band("celadonLeaf" if i % 4 else "jadeTip", last, row, smooth=True)
            last = row
        if close:
            m.cable("jadeLine", spine, 0.0027 * scale, sides=5, end_radius=0.00041 * scale)
            if i % 3 == 1:
                at = spine[9] + UP * 0.008
                m.cushion("dew", at, (0.009, 0.008, 0.007), sides=10, loops=6)
    for side in (-1, 1):
        a = rotation + 1.421 * side
        u = Vector((cos(a), sin(a), 0))
        v = UP.cross(u)
        stalk = []
        droop = 0.193 + 0.071 * sin(rotation * 7.0 + side)
        for i in range(17):
            t = i / 16
            arc = u * (0.073 * t + 0.259 * t**4) + v * (0.127 * t * sin(5.223 * t + rotation))
            stalk.append(base + scale * (arc + UP * (0.94 * t - droop * t**5)))
        m.cable("spruce", stalk, 0.0069 * scale, sides=6, end_radius=0.0031 * scale)
        for j in range(4):
            angle = j * 2.417 + a * 0.611 + rotation
            spread = (v * cos(angle) + u * sin(angle)) * 0.87 + 0.43 * u
            width = 0.066 + j * 0.017
            root = stalk[16 - j * 2]
            # Arching pedicels: the smallest bells hang on the last, most
            # flexible section, biased by the same lean as the leaf tips.
            path = []
            count = 7 if close else 2
            for i in range(count + 1):
                t = i / count
                arc = spread * width * t + UP * t * (0.132 - (0.157 if side < 0 else 0.086) * t)
                path.append(root + arc * scale)
            m.cable("spruce", path, 0.0039 * scale, sides=5 if close else 3, end_radius=0.0021 * scale)
            size = scale * (0.057 + j * 0.011)
            if side > 0:
                flower(m, path[-1], UP * 0.719 + spread * 0.573 + u * 0.266, size * 0.747, rng, close)
            else:
                harebell(m, path[-1], spread, size, close)
