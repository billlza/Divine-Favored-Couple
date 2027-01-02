"""A side part on the actor's own combed scalp.

A lock starts below the occipital whorl, travels over the sampled
parietal ring and breaks into tapered ends over the forehead. The
distance along a guide is independent of how far the head turns.
"""

from math import cos, pi, sin
from random import Random

from fine_hair import strand
from geometry import Model
from mathutils import Vector
from street_portrait import glasses, untrimmed


class Crown:
    def __init__(self, head):
        cap = next(m for m in head.pieces if m.name.endswith(" | Combed hair"))
        self.points = [v.co.copy() for v in cap.data.vertices]
        # Portrait.make closes the six added rings with a centre fan.
        # The last face now describes a single wedge, not the whole rim.
        pole = len(self.points) - 1
        self.columns, spare = divmod(pole, 29)
        if spare or self.columns < 81 or len(cap.data.polygons) < self.columns:
            raise ValueError("Cropped hair needs the combed fitting and its six closing rings")
        first = pole - self.columns
        for j in range(self.columns):
            triangle = tuple(cap.data.polygons[-self.columns + j].vertices)
            if triangle != (pole, first + (j - 1) % self.columns, first + j):
                raise ValueError(f"Open or reversed crown wedge {j} on {head.name}")
        self.centre = Vector((0.0, -0.034, head.h - 0.003))

    def at(self, t, row, lift):
        index = t * self.columns / (2 * pi)
        col = int(index // 1)
        p, q = (self.points[row * self.columns + (col + k) % self.columns] for k in (0, 1))
        a = p.lerp(q, index - col)
        return a + (a - self.centre).normalized() * lift


def smooth_lock(rail, count):
    rows = [rail[0], *rail, rail[-1]]
    result = []
    for j in range(count):
        v = j * (len(rail) - 1) / (count - 1)
        i = min(int(v), len(rail) - 2)
        t = v - i
        a, b, c, d = rows[i : i + 4]
        result.append(b + 0.5 * t * ((c - a) + t * ((2 * a - 5 * b + 4 * c - d) + t * (3 * (b - c) + d - a))))
    return result


def comb(points):
    # Smooth in the guide frame before sweeping the fibres. Keep both
    # ends fixed, including the root below the sampled scalp.
    line = list(points)
    for _ in range(8):
        line = [line[0], *[(a + b * 2 + c) * 0.25 for a, b, c in zip(line, line[1:], line[2:])], line[-1]]
    return line


def bangs(scalp, m, hair, formal, seed):
    rng = Random(seed)
    for j in range(35):
        a = -1.027 + j / 34 * 2.047 + rng.uniform(-0.023, 0.023)
        sign = 1 if a > (0.57 if formal else -0.19) else -1
        swept = (0.123 if formal else 0.067) * sign
        height = rng.uniform(0.0067, 0.0171)
        depth = rng.uniform(0.0031, 0.0123)
        edge = scalp.at(a, 1, 0.0043)
        length = rng.uniform(0.0041, 0.0143) if formal else rng.uniform(0.021, 0.043)
        length *= 0.27 + 0.73 * cos(1.57 * a) ** 2
        if not formal and -0.31 < a < -0.121:
            length *= 0.47
        outward = Vector((sin(a), -cos(a), 0))
        across = Vector((cos(a), sin(a), 0))
        peak = Vector((0.0, 0.0, 1.0))
        root = scalp.at(a - 0.41 * swept, 20, -0.0027)
        end = edge + outward * depth + across * (0.033 * swept) - length * peak
        rise = (0.003 if formal else -0.009) * peak
        line = [
            root,
            scalp.at(a - 1.3 * swept, 17, 0.0059),
            scalp.at(a - 0.37 * swept, 14, height),
            scalp.at(a + 0.61 * swept, 10, height + 0.001),
            scalp.at(a + swept, 7, depth + 0.0031) + rise,
            edge + across * (0.081 * swept) + outward * (depth + 0.0043) + rise,
            end,
        ]
        path = comb(smooth_lock(line, 21))
        # Vary the path and thickness together. The tapered core remains
        # opaque in a wide shot while the edges resolve into single fibres.
        for k in range(3):
            w = k - 1
            strips = []
            for i, p in enumerate(path):
                t = i / 20
                strips.append(
                    p + across * (0.0023 * w + 0.00057 * sin(11 * t + 0.81 * j)) * t + peak * (0.0013 * w * t)
                )
            m.cable("hair", strips, 0.00231 - 0.00053 * abs(w), end_radius=0.00017, sides=5)
        for _ in range(13):
            drift = rng.uniform(-0.0039, 0.0039)
            extension = rng.uniform(-0.0039, 0.0093)
            lift = rng.uniform(0.00031, 0.00471)
            wave = rng.uniform(-0.003, 0.003)
            filament = []
            for i, p in enumerate(path):
                t = i / 20
                push = across * (drift + wave * sin(7 * t)) + lift * (
                    peak * cos(t * 1.47) + outward * sin(t * 1.47)
                )
                filament.append(p + push * (0.21 + 0.79 * t) - peak * (extension * t**5))
            strand(hair, comb(filament), rng.uniform(0.00017, 0.00046), 0.000039, density=rng.uniform(0.69, 0.95))


def contour(scalp, hair):
    rng = Random(636)
    for j in range(136):
        a = -pi + j * pi / 68
        for k in range(2):
            # Adjacent hairs leave the scalp on distinct roots even after
            # conversion to world-space single-precision positions.
            root_angle = a + (0.0117 if k else -0.0117)
            lift = rng.uniform(0.00037, 0.0041)
            wave = rng.uniform(-0.073, 0.073)
            points = [
                scalp.at(root_angle + wave * sin(i * 0.21), i, lift * sin(i * pi / 21) - 0.00061)
                for i in range(21)
            ]
            strand(hair, comb(points), 0.00034, 0.000041, density=0.91)
    for s in (-1, 1):
        for _ in range(27):
            a = s * rng.uniform(1.13, 1.341)
            root = scalp.at(a, 7, -0.0011)
            edge = scalp.at(a, 1, rng.uniform(0.0003, 0.0027))
            end = edge + Vector((0.0013 * s, rng.uniform(-0.009, 0.003), rng.uniform(-0.033, -0.011)))
            strand(hair, comb(smooth_lock([root, scalp.at(a, 5, 0.0017), edge, end], 13)), 0.00043, 0.000049)


def side_part(name, base, eye_height, *, spectacles=False):
    head = untrimmed(name, base, eye_height, spectacles=spectacles, iris="irisGlaze")
    scalp = Crown(head)
    outline = Model(name + " | temple locks")
    flyaways = Model(name + " | short fibres")
    bangs(scalp, outline, flyaways, spectacles, 103 if spectacles else 227)
    contour(scalp, flyaways)
    if spectacles:
        glasses(outline, eye_height)
    for piece in (outline, flyaways):
        cloth = piece.build()
        cloth.location = base
        head.pieces.append(cloth)
    return head
