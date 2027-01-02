"""A flat-floor procession with changes of heading.

A foot turns on its own swing, never on the planted half of a stride.
At a reversal a series of short transfers goes through the direction of
the door. Keep the same boot profile, knee solver and cloth as the walk.
"""

from dataclasses import dataclass
from math import cos, pi, sin

from garment import smooth
from mathutils import Euler, Vector
from movement import FPS, joint
from procession import SIDES, SOLED, leg_pair, pleats

DEPTH = 1.581
HALF = 1.053
STRIDE = HALF / 3


@dataclass(frozen=True)
class Transfer:
    start: int
    ticks: int
    side: int
    x: float
    yaw: float
    turn: bool

    @property
    def finish(self):
        return self.start + self.ticks


def footsteps():
    """Three traversals with gathered feet and a final quarter turn."""
    for start, sign, strides, ticks in ((22, 1, 6, 11), (199, -1, 6, 10), (347, 1, 3, 11)):
        yaw = pi - sign * pi / 2
        for i in range(strides + 1):
            x = -HALF * sign + min(i + 1, strides) * sign * STRIDE
            yield Transfer(start + i * ticks, ticks, 1 if i % 2 else -1, x, yaw, False)
        at = start + (strides + 1) * ticks + 3
        angles = 3 if strides == 3 else 6
        for j in range(angles + 1):
            # Pause over the tray with both feet facing the same way.
            if start == 22 and j == 3:
                yield Transfer(at, 10, 1, x, pi, True)
                at += 22
            angle = yaw + sign * min(j + 1, angles) * pi / 6
            side = 1 if j % 2 else -1
            if start == 22 and j >= 3:
                side = -side
            yield Transfer(at, 10, side, x, angle, True)
            at += 10


STEPS = tuple(footsteps())


def placement(tick):
    feet = {s: (-HALF, 0.0, pi / 2) for s in SIDES}
    support = 0.0
    for step in STEPS:
        if step.start >= tick:
            break
        s = step.side
        if step.finish <= tick:
            feet[s] = (step.x, 0.0, step.yaw)
            continue
        x, _, yaw = feet[s]
        u = (tick - step.start) / step.ticks
        lift = sin(pi * u) ** 2
        support = -s * lift
        blend = smooth(0, 1, u)
        feet[s] = (x + blend * (step.x - x), lift * (0.037 if step.turn else 0.057),
                   yaw + blend * (step.yaw - yaw))
        break
    x_left, _, a = feet[-1]
    x_right, _, b = feet[1]
    heading = 0.5 * (a + b)
    # Project the stride along the body's forward direction, not the
    # corridor. Swivelling in place must not create a false long stride.
    split = (x_left - x_right) * sin(heading) / STRIDE
    shift = 0.023 * support
    centre = (
        0.5 * (x_right + x_left) + shift * cos(heading),
        shift * sin(heading),
        0.019 * abs(support) - 0.011 * abs(split),
    )
    angles = (0, 0.031 * support, heading - 0.043 * split)
    return centre, angles, feet, split


class Pacing:
    def swing(self, t):
        return -placement(t * FPS)[3]

    def gait(self, label, elevation, end, *, prelude=None):
        if prelude is not None or STEPS[-1].finish >= end * FPS:
            raise ValueError("Pacing must start and end standing")
        origin = Vector((0, DEPTH, elevation(DEPTH) - SOLED))
        keys, folds = [], []
        feet = {s: [] for s in SIDES}
        for i in range(1 + round(end * FPS)):
            t = i / FPS
            centre, angles, shoes, split = placement(i)
            keys.append((t, centre, angles))
            folds.append((max(0.0, split), max(0.0, -split)))
            for side in SIDES:
                x, h, yaw = shoes[side]
                feet[side].append((t, (x, 0, h), Euler((0, 0, yaw))))
        root = joint(label + " | stride", origin, keys)
        boots = {side: joint(f"{label} | sole {side:+}", origin, feet[side]) for side in SIDES}
        leg_pair(label, origin, keys, feet, end)
        return origin, root, boots, folds


def turning_hem(hem, weights):
    pleats(hem, weights, lift=0.057, stride=STRIDE)
