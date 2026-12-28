"""Wisteria pond. Only the shoals loop independently of the exchange."""

from math import cos, pi, sin, tau

from felines import rigid
from geometry import Model
from mathutils import Vector
from movement import FPS, joint

LEVEL = 5.913
ZERO = (0.0, 0.0, 0.0)


def carp(m, spine, patch):
    """Transverse sections, countershaded belly and a pair of barbels."""
    last = None
    for j, (d, r, h) in enumerate(
        (
            (0.207, 0.009, 0.011),
            (0.196, 0.027, 0.031),
            (0.17, 0.046, 0.041),
            (0.127, 0.061, 0.056),
            (0.056, 0.063, 0.071),
            (-0.013, 0.057, 0.074),
            (-0.091, 0.044, 0.061),
            (-0.144, 0.029, 0.047),
            (-0.199, 0.016, 0.024),
            (-0.213, 0.013, 0.021),
        )
    ):
        row = []
        for k in range(28):
            a = tau * k / 28
            z = h * sin(a)
            x = r * cos(a)
            spot = cos(47 * d + patch + 4.6 * x) + 0.59 * sin(4 * a + patch) + 0.38 * cos(29 * x + 71 * d)
            colour = (0.87, 0.823, 0.671) if spot < 0.43 else (0.93, 0.077, 0.011)
            if sin(a) > -0.4 and spot < -1.261:
                colour = (0.016, 0.073, 0.079)
            if sin(a) < -0.7:
                colour = (0.61, 0.431, 0.291)
            glint = 0.801 + 0.14 * cos(8.41 * k + 17.11 * j) + 0.123 * sin(a)
            i = m.point((x, d, z + 0.0051 * cos(d * 14)))
            m.paint[i] = tuple(glint * v for v in colour)
            row.append(i)
        if last:
            m.smooth.extend(range(len(m.faces), len(m.faces) + len(row)))
            m.join(spine, last, row)
        else:
            m.face(spine, *reversed(row))
        last = row
    m.face(spine, *last)
    for s in (-1, 1):
        m.cushion("gold", (s * 0.044, 0.167, 0.013), (0.007, 0.01, 0.009), sides=9, loops=5)
        m.cushion("ink", (s * 0.049, 0.168, 0.016), (0.004, 0.007, 0.007), sides=9, loops=5)
        m.cable(
            "carpScale",
            [(0.018 * s, 0.197, -0.009), (0.036 * s, 0.201, -0.018), (0.057 * s, 0.182, -0.024)],
            0.0029,
            end_radius=0.0004,
            sides=5,
        )
        for d, w in ((0.093, 0.079), (-0.063, 0.039)):
            last = None
            for j in range(6):
                t = j / 5
                row = [
                    m.point(
                        (
                            s * (0.024 + w * t * (1.0 - 0.31 * u)),
                            d - w * (0.16 + 0.69 * t + 0.637 * u),
                            -0.019 - 0.026 * sin(pi * t) + 0.006 * cos(5 * u),
                        )
                    )
                    for u in (0.0, 0.26, 0.55, 0.81, 1.0)
                ]
                if last:
                    m.band("carpScale", last, row, smooth=True)
                last = row
    for j in range(12):
        d = 0.087 - 0.018 * j
        m.pole("carpBack", (0, d, 0.044), (0, d - 0.051, 0.068 + 0.026 * sin(j * 0.317)), 0.0043, 0.0011, sides=5)


def fork(m):
    for s in (-1, 1):
        last = None
        for j in range(10):
            u = j / 9
            row = []
            for i in range(7):
                t = i / 6
                y = -0.18 - u * (0.078 + 0.063 * t)
                z = s * (0.014 + 0.069 * u) * (0.021 + 0.979 * t)
                row.append(m.point((0.017 * sin(4 * u) + 0.004 * t, y, z)))
            if last:
                m.band("carpBack" if j < 8 else "carpScale", last, row, smooth=True)
            last = row


def swim(label, radius, phase, base, size, end, *, direction):
    """The swimmer follows a closed curve about the root. Local tail
    rotations turn with the spine, independent of the camera direction.
    """
    x, y, z = base
    anchor = Vector(base)
    poses, beats = [], []
    for tick in range(1 + round(end * FPS)):
        t = tick / FPS
        a = tau * t / end
        q = direction * a + phase + 0.119 * sin(2 * a + phase)
        pulse = sin(13 * a + phase)
        offset = Vector((radius * cos(q), 0.71 * radius * sin(q), 0.062 * sin(2 * q) - 0.019 * pulse))
        yaw = q + (pi if direction < 0 else 0) + 0.146 * sin(2 * q) + 0.07 * pulse
        poses.append((t, offset, (0.062 * cos(2 * q), 0.067 * pulse, yaw)))
        beats.append((t, ZERO, (0.067 * pulse, 0, 0.576 * sin(13 * a + phase - 0.91))))
    prefix = f"Carp | {label}"
    body = joint(prefix + " shoal", anchor, poses)
    tail = joint(prefix + " turn", (x, y - 0.19 * size, z), beats, parent=body)
    for obj in (body, tail):
        obj["ambient_cycle"] = True
    m = Model(prefix + " scales")
    carp(m, "carpScale", phase)
    rigid(m, anchor, 0, size, body)
    m = Model(prefix + " fan")
    fork(m)
    rigid(m, anchor, 0, size, tail)


def water(end):
    pool = Model("Veranda | reflecting pool")
    # Keep one unbroken receiver for the planar reflection.
    edge = [pool.point((x, d, LEVEL)) for x, d in ((-56, -23), (53, -23), (53, 43), (-56, 43))]
    pool.face("reedPool", *edge)
    pool.build()
    for band, (x, d, r, count, spin) in enumerate(
        ((4.81, 17.09, 1.134, 4, 1), (-5.713, -8.7, 1.731, 3, -1), (7.81, 6.3, 1.781, 3, -1))
    ):
        for i in range(count):
            swim(
                f"{band}.{i}",
                r * (1.0 - 0.051 * sin(1.81 * i)),
                0.517 + tau * i / count + 0.113 * cos(3.6 * i),
                (x, d, LEVEL - 0.211 - 0.029 * i),
                0.853 + 0.047 * i,
                end,
                direction=spin,
            )
