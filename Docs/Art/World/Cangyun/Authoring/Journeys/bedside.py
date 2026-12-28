"""A pair of passes along the same four beds, with six changes of support
between beds. Local +X is down the aisle, -Y is towards the pillow.
"""

from dataclasses import dataclass
from itertools import pairwise
from math import cos, pi, sin

from mathutils import Euler, Vector

from garment import sculpt, smooth
from medicine_chests import Z
from movement import FPS, joint
from procession import SIDES, SOLED, leg_pair

END = 20
COUNT = 1 + END * FPS
FRONT = 4.031
CENTRE = 31.713
GAP = 1.173
OFFSET = 0.137
BASE = Z - SOLED + 0.00042
BEARING = pi / 2
REST = (0, 0, BEARING)


@dataclass(frozen=True)
class Visit:
    tick: int
    bed: int
    index: int

    @property
    def y(self):
        return CENTRE + GAP * (self.bed - 1.5)

    @property
    def secondary(self):
        return self.index >= 4


ORDER = (0, 1, 2, 3, 3, 2, 1, 0)
BEATS = (33, 95, 157, 219, 265, 327, 389, 451)
VISITS = tuple(Visit(tick, n, i) for i, (tick, n) in enumerate(zip(BEATS, ORDER, strict=True)))
START = Vector((FRONT, VISITS[0].y + OFFSET, BASE))


def patient_visits(index):
    return VISITS[index], VISITS[7 - index]


def window(i, a, b, c, d):
    return smooth(a, b, i) * smooth(d, c, i)


def state(tick):
    """Gather at every pillow. In the turn both feet stay on the ground
    while the hands move to the second set of wells.
    """
    now = min(VISITS, key=lambda v: abs(tick - v.tick))
    for first, last in pairwise(VISITS):
        if first.bed == last.bed:
            continue
        start, stop = first.tick + 11, last.tick - 11
        if not start < tick < stop:
            continue
        sign = last.bed - first.bed
        # Three lateral pairs. The outside foot moves first in both directions.
        marks = (0, 7, 13, 20, 27, 33, 40)
        foot = {}
        lifts = {}
        for s in SIDES:
            pos = first.y
            height = 0.0
            for b in range(0 if s == sign else 1, 6, 2):
                u = min(1.0, max(0.0, (tick - start - marks[b]) / (marks[b + 1] - marks[b])))
                pos += sign * GAP * smooth(0.0, 1.0, u) / 3
                height += 0.047 * sin(pi * u) ** 2
            foot[s] = pos
            lifts[s] = height
        step = abs(foot[-1] - foot[1]) * 3 / GAP
        shift = (foot[1] + foot[-1]) * 0.5
        supporting = (lifts[-1] - lifts[1]) / 0.047
        body = Vector(
            (0.0, shift + OFFSET - START.y + 0.017 * supporting, 0.007 * abs(supporting) - 0.011 * step)
        )
        return body, {s: (0, foot[s] + OFFSET - START.y, lifts[s]) for s in SIDES}, step, sign
    position = Vector((0, now.y + OFFSET - START.y, 0))
    return position, {s: tuple(position) for s in SIDES}, 0.0, 0


class Bedside:
    def gait(self, label, elevation, end, *, prelude=None):
        if prelude or end != END or any(abs(elevation(v.y) - Z) > 0.00001 for v in VISITS):
            raise ValueError("A level four-bed aisle is required")
        centres = []
        feet = {s: [] for s in SIDES}
        folds = []
        for tick in range(COUNT):
            t = tick / FPS
            shift, ankles, step, sign = state(tick)
            centres.append((t, tuple(shift), REST))
            for s in SIDES:
                feet[s].append((t, ankles[s], Euler(REST)))
            folds.append((step, 0.0) if sign == 1 else (0.0, step))
        root = joint(label + " | stride", START, centres)
        soles = {s: joint(f"{label} | sole {s:+}", START, feet[s]) for s in SIDES}
        leg_pair(label, START, centres, feet, END)
        return START, root, soles, folds


def dressing(hem, weights):
    """Follow the widening stance and let the hem lag on the return."""
    for vertex in hem.data.vertices:
        x, y, z = vertex.co
        fall = smooth(0.957, 0.427, z)
        vertex.co = (
            x * (1 + 0.113 * fall),
            y * (1 + 0.31 * fall)
            - 0.031 * fall
            - 0.037 * smooth(0.933, 0.671, z) * smooth(0.387, 0.661, z) * smooth(0.017, -0.097, y),
            z + 0.017 * smooth(0.41, 0.091, z),
        )
    hem.data.update()

    def shapes(x, y, z):
        def moved(side):
            flare = smooth(0.882, 0.353, z)
            across = smooth(0.017, 0.241, abs(x))
            wave = sin(19 * x + 11 * z + 7 * y)
            return (
                x + flare * (0.149 * across * (1 if x > 0 else -1) - 0.017 * side + 0.011 * wave),
                y + 0.013 * flare * wave,
                z + 0.031 * flare * across * (1 + 0.47 * side * sin(17 * x)),
            )

        return moved(1), moved(-1)

    sculpt(hem, shapes, lambda i: weights[i], len(weights))


def lean(t):
    i = t * FPS
    v = min(VISITS, key=lambda b: abs(i - b.tick))
    d = i - v.tick
    bend = window(d, -15, -4, 5, 15)
    inspect = window(d, -29, -21, -14, -7)
    turn = smooth(449, 469, i)
    effort = state(i)[3]
    return (
        0.133 + 0.293 * bend - 0.069 * turn + 0.009 * sin(t * 3.31),
        -0.049 * effort - 0.031 * bend,
        -0.073 * bend + 0.077 * inspect - 0.31 * turn,
    ), (
        0.411 + 0.178 * bend + 0.201 * inspect - 0.617 * turn + 0.017 * cos(t * 4.31),
        0.033 * sin(t * 1.31) + 0.073 * turn,
        -0.111 * bend + 0.241 * inspect + 0.211 * effort - 0.477 * turn,
    )
