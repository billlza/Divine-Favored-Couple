"""Duan Feng's grip tightens after Su's answer. Joint pivots and the
cupped palm are in the wrist frame. The distal fold follows the middle
phalange and the thumb closes across the first two fingers last.
"""

from math import sin, cos, tau, exp
from mathutils import Vector
from arm_ik import sleeve_pair
from geometry import Model
from felines import rigid
from movement import FPS, joint
from garment import smooth

ZERO = (0.0, 0.0, 0.0)
HAND = "Duan Feng | near"
DYE = "tanned"


def hand(m):
    # Cross sections from the wrist to the knuckles.
    last = None
    for d, w, h in (
        (-0.021, 0.018, 0.021),
        (-0.003, 0.022, 0.026),
        (0.021, 0.023, 0.038),
        (0.047, 0.021, 0.046),
        (0.069, 0.019, 0.042),
        (0.081, 0.012, 0.04),
        (0.085, 0.004, 0.038),
    ):
        row = []
        for j in range(80):
            a = tau * j / 80
            z = h * sin(a)
            # Metacarpals spread from the wrist. Carry their contours and
            # underlying warmth across the smooth back of the hand.
            tendons = sum(
                exp(-(((z - (0.0311 - 0.0207 * i) * (0.613 + 0.387 * smooth(-0.004, 0.07, d))) / 0.0051) ** 2))
                for i in range(4)
            )
            back = max(0, -cos(a)) * smooth(-0.01, 0.037, d)
            pad = exp(-(((d - 0.069) / 0.014) ** 2))
            raised = (0.00114 + 0.00133 * pad) * back * tendons
            x = w * cos(a) + 0.003 * cos(2 * a) - raised
            index = m.point((x, -d, z))
            row.append(index)
            m.paint[index] = (0.483, 0.186, 0.121, 0.027 + 0.539 * pad * back * tendons)
        if last:
            m.smooth.extend(range(len(m.faces), len(m.faces) + len(row)))
            m.join(DYE, last, row)
        else:
            m.face(DYE, *reversed(row))
        last = row
    m.face(DYE, *last)
    m.cushion(DYE, (0.017, -0.027, 0.031), (0.011, 0.017, 0.016), sides=15, loops=9)
    m.cushion(DYE, (0.013, -0.027, 0.019), (0.015, 0.034, 0.02), sides=19, loops=11)


def phalanx(m, root, d, r, *, tip):
    p = root + Vector((0, -d, 0))
    m.pole(DYE, root, p, r, r * 0.913, sides=13)
    m.cushion(DYE, root, (r, r * 0.981, r * 1.013), sides=14, loops=9)
    if tip:
        q = p + Vector((r * 0.711, -r * 0.93, 0))
        m.cushion(DYE, p, (r * 0.976, r, r * 0.936), sides=14, loops=9)
        m.pole(DYE, p, q, r * 0.927, r * 0.817, sides=12)
        m.cushion(DYE, q, (r * 0.83, r * 0.863, r * 0.791), sides=14, loops=8)
        m.cushion(
            "hornNail",
            p + Vector((-0.69 * r, -0.51 * r, 0)),
            (0.194 * r, 0.783 * r, 0.591 * r),
            sides=13,
            loops=7,
            yaw=0.473,
        )
    else:
        m.cushion(DYE, p, (r * 0.86, r * 0.79, r * 0.849), sides=14, loops=7)
    return p


def curl(base, torso, end, coat, edge):
    times = [i / FPS for i in range(1 + round(end * FPS))]

    def place(t):
        ask = smooth(0.13, 1.424, t) * (1 - smooth(3.43, 4.841, t))
        drop = smooth(3.941, 5.464, t)
        return Vector(
            (
                -0.226 + 0.067 * ask - 0.031 * drop,
                -0.376 - 0.031 * ask + 0.074 * drop,
                1.181 + 0.111 * ask - 0.157 * drop,
            )
        )

    targets = [place(t) for t in times]
    sleeve_pair(
        HAND,
        base,
        -1,
        targets,
        coat,
        edge,
        1.731,
        parent=torso,
        tied=True,
        layered=True,
        outward=1.393,
        setback=0.081,
        wrist=DYE,
    )
    centre = base + targets[0]
    keys = []
    for t, p in zip(times, targets, strict=True):
        sink = smooth(3.481, 5.371, t)
        keys.append((t, p - targets[0], (-0.413 + 0.841 * sink, -0.081 + 0.26 * sink, 0.291 - 0.361 * sink)))
    pivot = joint(HAND + " | wrist", centre, keys, parent=torso)
    palm = Model(HAND + " | palm")
    hand(palm)
    rigid(palm, centre, 0, 1, pivot)
    for i in range(5):
        finger = HAND + f" | digit {i}"
        thumb = i == 4
        delay = 4.027 + (0.377 if thumb else 0.077 * (3 - i))
        root = (
            Vector((0.021, -0.027, 0.045)) if thumb else Vector((-0.001, -0.074 + 0.003 * i, 0.0311 - 0.0207 * i))
        )
        length, radius = ((0.036, 0.00931), (0.04, 0.00973), (0.037, 0.00901), (0.029, 0.00791), (0.041, 0.0114))[i]
        first = Model(finger + " | first")
        hinge = phalanx(first, root, length, radius, tip=False)
        endpiece = Model(finger + " | fold")
        phalanx(endpiece, hinge, length * 0.793, radius * 0.941, tip=True)
        roll = []
        fold = []
        for t in times:
            force = smooth(delay, delay + 0.813, t)
            follow = smooth(delay + 0.081, delay + 0.639, t)
            if thumb:
                roll.append((t, ZERO, (-0.307 - 0.069 * force, -0.037, 0.671 + 0.579 * force)))
                fold.append((t, ZERO, (0.246 + 1.51 * follow, 0.017, 0.174 - 0.3 * follow)))
            else:
                roll.append(
                    (
                        t,
                        ZERO,
                        (
                            (0.017 * i - 0.023) * (1 - force),
                            0.017 * cos(i),
                            0.141 + 0.06 * i + (1.302 - 0.046 * i) * force,
                        ),
                    )
                )
                fold.append((t, ZERO, (0, 0.029 * i, 0.144 + 1.367 * follow)))
        a = joint(finger + " | knuckle", centre + root, roll, parent=pivot)
        b = joint(finger + " | bend", centre + hinge, fold, parent=a)
        rigid(first, centre, 0, 1, a)
        rigid(endpiece, centre, 0, 1, b)
