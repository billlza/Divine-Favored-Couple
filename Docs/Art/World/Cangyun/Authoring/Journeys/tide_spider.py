"""The advancing spider and fallen specimens share a shell and a stance.
Forward is -Y. Footfalls are prescribed on the asphalt, then each raised
knee is solved from two constant link lengths without scaling the bones.
"""

from dataclasses import dataclass
from math import cos, floor, pi, sin, tau

from arm_ik import UP, carried, elbow
from felines import rigid
from geometry import Model
from mathutils import Quaternion, Vector
from movement import FPS

PERIOD = 20 / FPS
STRIDE = 0.817
LIFT = 0.171
FLEX = 8 / 20
PAD = 0.0237
FACING = Vector((0, -1, 0))


@dataclass(frozen=True)
class Hunter:
    label: str
    base: tuple
    offset: int = 0

    def limb(self, side, k):
        return f"{self.label} {side:+} {k}"


JOINTS = tuple((s, k) for s in (-1, 1) for k in range(4))


def shell(m, centre, scale, *, eyes=True, detail=True, abdomen=None):
    def at(x, y, z):
        return centre + scale * Vector((x, y, z))

    count = 27 if detail else 15
    m.cushion(
        "shellBlack", centre, scale * Vector((0.461, 0.561, 0.313)), loops=11 if detail else 7, sides=count
    )
    if abdomen is None:
        m.cushion(
            "chitin",
            at(0, 0.651, 0.091),
            scale * Vector((0.527, 0.739, 0.417)),
            loops=12 if detail else 6,
            sides=count,
        )
    else:
        abdomen(m, centre, scale)
    m.cushion("shellBlack", at(0, -0.381, 0.071), scale * Vector((0.311, 0.269, 0.246)), loops=9, sides=count)
    for side in (-1, 1):
        for j in range(5 if abdomen is None else 0):
            t = j / 4
            arc = []
            for k in range(13):
                a = (k / 12) * 1.17
                b = 0.641 + t * 0.713 - 0.307 - 0.191 * sin(a)
                f = (1 - ((b - 0.651) / 0.739) ** 2) ** 0.5
                arc.append(at(side * (0.019 + 0.527 * sin(a)) * f, b, 0.091 + (0.417 * cos(a) + 0.009) * f))
            m.cable("lapis" if j % 2 else "shellBlack", arc, 0.019 * scale, sides=5, end_radius=0.01 * scale)
        for k in range(4):
            a = 0.231 * k + 0.082
            radius = (0.033 if k else 0.061) * scale
            pos = at(side * (0.057 + 0.239 * sin(a)), -0.373 - 0.257 * cos(a), 0.137 + 0.067 * sin(k * 1.43))
            m.cushion("blackSteel", pos, (radius * 1.23,) * 3, sides=11)
            m.cushion(
                "thunder" if eyes else "ink", pos + scale * Vector((0, -0.023, 0)), (radius,) * 3, sides=13
            )
        for i in range(2):
            fang = [
                at(side * x, y, z)
                for x, y, z in (
                    (0.157 + i * 0.063, -0.517, 0.013),
                    (0.217 + i * 0.083, -0.683, -0.043),
                    (0.147 + i * 0.081, -0.727, -0.167),
                    (0.077 + i * 0.117, -0.651, -0.219),
                )
            ]
            m.cable("chitin", fang, 0.057 * scale, sides=9, end_radius=0.0031 * scale)


def step(side, k, t):
    # Each foot rests for 60% of the cycle. Opposite legs have disjoint
    # swing phases. Unwrap at the planted position, never during a swing.
    shift = 0.5 * ((k + (side == 1)) % 2) + (k - 1) / 20
    cycle = t / PERIOD + shift
    frac = cycle - floor(cycle)
    phase = max(0.0, (frac - (1 - FLEX)) / FLEX)
    advance = phase**3 * (10 + phase * (-15 + 6 * phase))
    run = STRIDE * (floor(cycle) - shift + advance + 0.5 * (1 - FLEX))
    return run, LIFT * sin(pi * phase) ** 2


def stance(t):
    a = t * tau / PERIOD
    xyz = Vector((0.027 * sin(a), -STRIDE * t / PERIOD, 0.827 + 0.021 * cos(2 * a - 0.317)))
    roll = Quaternion(FACING, 0.033 * sin(a + 0.33))
    return xyz, roll


def joints(side, k, t):
    centre, q = stance(t)
    hip = centre + q @ Vector((side * (0.317 + 0.053 * sin(k * 1.07)), 0.191 * (k - 1.5), -0.073))
    run, lift = step(side, k, t)
    toe = Vector((side * (1.877 - 0.247 * abs(k - 1.5)), 0.937 * (k - 1.5) - run, PAD + lift))
    knee = elbow(hip, toe, Vector((side * 0.37, 0.297 * (k - 1.5), 1)), 1.269, 1.391)
    return hip, knee, toe


def limb(m, p, q, scale, *, distal, detail=True):
    axis = (q - p).normalized()
    length = (q - p).length

    def along(t):
        return p + (q - p) * t

    m.put(
        "shellBlack",
        p,
        axis,
        [
            (0.083 * scale, 0),
            (0.103 * scale, 0.073 * length),
            (0.069 * scale, 0.37 * length),
            (0.017 * scale if distal else 0.057 * scale, length),
        ],
        sides=12 if detail else 7,
    )
    if distal:
        m.cushion("blackSteel", q, (0.023 * scale,) * 3, sides=11)
    if not detail:
        return
    side = axis.cross(FACING).normalized()
    tangent = axis.cross(side)
    for t in (0.083, 0.147, 0.233):
        m.put(
            "chitin",
            along(t),
            axis,
            [
                (0.114 * scale * (1 - t), 0),
                (0.119 * scale * (1 - t), 0.013 * scale),
                (0.101 * scale * (1 - t), 0.049 * scale),
            ],
            sides=11,
        )
    for j in range(13):
        angle = j * 2.39996
        t = 0.139 + 0.0591 * j
        towards = side * cos(angle) + tangent * sin(angle)
        origin = along(t) + towards * scale * (0.041 if distal else 0.059)
        tip = along(t - 0.117) + towards * scale * (0.187 - 0.091 * t)
        m.pole("chitin", origin, tip, 0.021 * scale, 0.0017 * scale, sides=6)


def hunt(hunter, end):
    base = Vector(hunter.base)
    t = tuple((i + hunter.offset) / FPS for i in range(1 + round(end * FPS)))
    body = Model(hunter.label + " | plated shell")
    shell(body, stance(t[0])[0], 1.0)
    rigid(body, base, 0, 1, carried(hunter.label, base, [stance(a) for a in t]))
    for side, k in JOINTS:
        poses = [joints(side, k, a) for a in t]
        articulated_leg(hunter.limb(side, k), base, poses, 1.0)


def articulated_leg(prefix, base, poses, scale):
    """Anchor both links to the same fitted knee in the unscaled world."""
    for start, part in enumerate(("upper", "lower")):
        tag = f"{prefix} | {part}"
        link = Model(tag + " | armour")
        p, q = poses[0][start : start + 2]
        limb(link, p, q, scale, distal=start == 1)
        axis = (q - p).normalized()
        motion = []
        for row in poses:
            a, b = row[start : start + 2]
            motion.append((a, axis.rotation_difference(b - a)))
        rigid(link, base, 0, 1, carried(tag, base, motion))


def still(m, base, scale, yaw, *, fallen=False, detailed=False, abdomen=None):
    rot = Quaternion(UP, yaw)

    def at(v):
        return Vector(base) + scale * (rot @ v)

    z = 0.341 if fallen else 0.789
    centre = Vector((0, 0, z))
    # Body and markings turn in the same local frame as the folded legs.
    start = len(m.points)
    shell(m, centre, 1.0, eyes=not fallen, detail=detailed, abdomen=abdomen)
    for j in range(start, len(m.points)):
        m.points[j] = at(Vector(m.points[j]))
    for side, k in JOINTS:
        hip = centre + Vector((side * 0.29, 0.191 * (k - 1.5), -0.071))
        if fallen:
            knee = Vector(
                (side * (0.917 + 0.113 * sin(k * 1.97)), 0.537 * (k - 1.5), 0.347 + 0.193 * cos(k * 2.73))
            )
            foot = Vector((side * (1.273 - 0.419 * sin(k * 1.131)), 0.937 * (k - 1.5), PAD))
        else:
            foot = Vector((side * (1.893 - 0.251 * abs(k - 1.5)), 0.931 * (k - 1.5), PAD))
            knee = elbow(hip, foot, Vector((side * 0.31, 0.317 * (k - 1.5), 1)), 1.269, 1.391)
        limb(m, at(hip), at(knee), scale, distal=False, detail=detailed)
        limb(m, at(knee), at(foot), scale, distal=True, detail=detailed)
