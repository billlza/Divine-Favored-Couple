"""Two silent sword intentions, carried on the same clock above the forest.
The point where they meet is shared in 3-D, including on a reverse view.
"""

from itertools import pairwise
from math import cos, pi, sin, tau

from mathutils import Vector

from garment import smooth
from geometry import Model
from movement import FPS, bind, joint

END = 19.25
CONTACT = Vector((-0.713, 24.317, 32.713))
JOIN = 11.25
SKY = "Milky Way"
TIDE = "Tianlan"
UP = Vector((0, 0, 1))
SIDE = Vector((1, 0, 0))
TIMES = tuple(i / FPS for i in range(round(END * FPS) + 1))


def strip(m, key, line, width, axis, *, turns=0.41):
    """Parallel-transport a cross section along the arc. UVs measure
    distance so the radiance pulse has a physical speed around corners."""
    tangents = [(line[min(i + 1, len(line) - 1)] - line[max(0, i - 1)]).normalized() for i in range(len(line))]
    side = tangents[0].cross(axis).normalized()
    if side.length < 0.999:
        raise ValueError("An independent axis is required for a star current")
    stations = [0.0]
    for a, b in pairwise(line):
        if (b - a).length < 0.0001:
            raise ValueError("Repeated section on a current")
        stations.append(stations[-1] + (b - a).length)
    previous = None
    for i, (point, tangent, distance) in enumerate(zip(line, tangents, stations, strict=True)):
        if previous:
            side = tangents[i - 1].rotation_difference(tangent) @ side
        u = distance / stations[-1]
        a = turns * tau * u
        span = (side * cos(a) + tangent.cross(side) * sin(a)) * width * (0.211 + 0.789 * sin(pi * u) ** 0.57)
        row = [m.top_origin(point + span * s, u, 0.5 + 0.5 * s) for s in (-1, 0, 1)]
        if previous:
            m.band(key, previous, row, smooth=True)
        previous = row


def thread(name, j, t):
    """Offsets from the crossing. Both sides wind toward the same point."""
    out = 1.0 - t
    if name == SKY:
        d = Vector((-10.71 * out + 9.11 * sin(5.51 * out), 7.53 * out + 2.71 * sin(6.71 * out), 23.171 * out))
        sweep = Vector((1.0, 0.13, 0.33))
    else:
        d = Vector((25.9 * out, 6.31 * sin(4.11 * out) - 8.071 * out, 1.73 * sin(7.11 * out) + 4.31 * out))
        sweep = Vector((-0.11, 0.13, 1.0))
    a = j * 2.39996 + (tau * 1.31 if name == SKY else -tau * 1.47) * t
    radius = (0.271 + 0.31 * (j % 6)) * sin(pi * out) ** 0.579 * (1.27 + 0.173 * sin(t * j * 1.74))
    return d + radius * (cos(a) * sweep + sin(a) * Vector((0, 1, 0)))


def motion(name, t, phase):
    hit = smooth(JOIN, JOIN + 1.07, t)
    lock = smooth(JOIN, 18.87, t)
    if name == SKY:
        down = smooth(5.417, JOIN, t)
        travel = Vector((-4.71, 10.31, 16.731)) * (1 - down)
        angles = (0.277 * (1 - down), -0.17 * hit + 0.21 * lock, 0.413 * (1 - down) + 0.251 * lock)
    else:
        inward = smooth(8.713, JOIN, t)
        travel = Vector((15.91, -0.71, 2.713)) * (1 - inward)
        angles = (0.317 * lock, -0.237 * hit + 0.097 * lock, -0.411 * (1 - inward) - 0.37 * lock)
    ripple = sin(2.31 * t + phase) * 0.031 + hit * 0.0071 * sin(13.37 * t + 0.5 * phase)
    return travel, (angles[0] + ripple, angles[1], angles[2] - 0.53 * ripple)


def skyfall(rng):
    """Stars travel with each turn. A central point, never the leading glow,
    is the reference for the arrival time and separation of both attacks."""
    for name, mat, reveal in ((SKY, "milkyWay", (4.231, 6.371)), (TIDE, "waterIntent", (8.03, 9.273))):
        for k in range(4):
            label = f"{name} | arm {k}"
            m = Model(label + " | stream")
            phase = 1.973 * k
            for j in range(k * 4, k * 4 + 4):
                line = [CONTACT + thread(name, j, i / 96) for i in range(97)]
                strip(
                    m,
                    "leadStar" if name == SKY and j in (3, 11) else mat,
                    line,
                    1.131 if j == 0 else rng.uniform(0.13, 0.531),
                    SIDE if name == SKY else UP,
                    turns=rng.uniform(-0.53, 0.53),
                )
            if name == SKY:
                for _ in range(186):
                    station = rng.uniform(0.041, 0.961)
                    g = 0.031 + 1.7 * (1.0 - station)
                    star = CONTACT + thread(name, k * 4 + 1, station)
                    star += Vector(tuple(g * rng.gauss(0, 0.61) for _ in range(3)))
                    r = 0.013 + 0.083 * rng.random() ** 5
                    m.cushion(
                        "strikeCold" if rng.random() < 0.83 else "strikeGold",
                        star,
                        (r, r, r),
                        loops=3,
                        sides=5,
                    )
            controller = joint(
                label, CONTACT, [(t, *motion(name, t, phase)) for t in TIMES], appearance=(*reveal, END, END)
            )
            bind(m.build(), controller)
    for k in range(7):
        m = Model(f"Entwined | luminous thread {k}")
        points = []
        for i in range(99):
            t = i / 98
            a = 2.399 * k + t * tau * 1.07
            r = 0.17 + (2.731 + 0.861 * sin(k * 2.91)) * sin(pi * t) ** 0.93
            points.append(CONTACT + Vector((r * cos(a), r * sin(a), 5.37 * (t - 0.47) + 0.311 * sin(2 * a))))
        strip(m, "waterIntent" if k % 2 else "milkyWay", points, 0.17 + 0.037 * k, SIDE, turns=0.761)
        start = JOIN + 0.173 * k
        turns = -1 if k % 2 else 1
        keys = [
            (t, (0, 0, 0), (0.157 * sin(t * 2.1 + k), 0.36 * turns, turns * max(0, t - start) * 1.371))
            for t in TIMES
        ]
        bind(
            m.build(), joint(f"Entwined | turn {k}", CONTACT, keys, appearance=(start, start + 0.61, END, END))
        )
