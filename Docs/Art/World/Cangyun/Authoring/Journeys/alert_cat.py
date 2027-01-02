"""One black cat listens to the chorus, then faces Elder Liu.

The grounded body retains its four contacts. Ears turn before the head
and the six linked tail sections react from the root outwards.
"""

from math import cos, pi, sin

from felines import ZERO, groom, mandible, rigid, skull, torso, world
from garment import smooth
from geometry import Model
from movement import FPS, joint
from tide_voices import beat

END = 20
CLOCK = tuple(i / FPS for i in range(1 + END * FPS))


def scan(keys, time):
    last, a = keys[0]
    for second, b in keys[1:]:
        if second >= time:
            u = smooth(last, second, time)
            return a * (1 - u) + u * b
        last, a = second, b
    return a


def attention(t, elder):
    if elder:
        az = scan(((0, -0.19), (1.73, 0.43), (3.71, 0.57), (5.73, -0.277),
                   (7.73, 0.59), (10.11, 0.63), (11.13, 0.39), (12.71, 0.53)), t)
        lift = 0.221 + 0.513 * smooth(0.33, 2.13, t) - 0.119 * beat(t, 4.43, 5.33, 6.13, 7.77)
    else:
        az = scan(((0, 0), (0.73, 0.037), (1.43, -0.71), (2.61, -0.53), (3.37, 0.61),
                   (5.31, 0.43), (6.53, -0.37), (7.31, -0.913), (8.71, -0.79),
                   (9.53, 0.171), (11.31, 0.437), (12.71, 0.119),
                   (14.31, -0.217), (15.713, 0.137), (17.33, 0.717), (19.17, 0.11)), t)
        lift = scan(((0, 0.073), (1.47, 0.33), (3.33, 0.417), (5.317, 0.19),
                     (7.37, 0.41), (9.71, 0.17), (11.113, 0.441), (12.93, 0.191),
                     (15.317, 0.331), (17.117, 0.37), (19.37, 0.119)), t)
    return lift + 0.011 * sin(3.713*t), az


def flick(t, side, elder):
    if elder:
        return beat(t, 9.473, 9.77, 10.13, 10.77) + beat(t, 12.13, 12.47, 19.73, 20.77)
    times = (1.017, 5.71, 9.13, 13.31) if side < 0 else (2.913, 6.513, 10.73, 16.597)
    return sum(beat(t, a - 0.271, a, a + 0.13, a + 0.437) for a in times)


def eyelids(head, at, yaw, scale, elder):
    """The two rims close over the inset iris on offset arcs."""
    blinks = (0.97, 4.37, 7.27, 10.19, 10.79, 14.41, 17.71) if elder else (2.117, 5.79, 8.937, 13.11, 16.13)
    for sign in (-1, 1):
        shell = Model(f"Baji | lids {sign:+}")
        angle = 0.739 if sign > 0 else 0.621
        for side in (-1, 1):
            previous = []
            for i in range(10):
                row = []
                for j in range(28):
                    u = j / 27 - 0.5
                    x = 0.139 * u
                    a = sign * (angle + (1.941 - angle) * i / 9)
                    radius = (0.071 if sign > 0 else 0.0691) * max(0.071, 1 - 3.67*u*u) ** 0.5
                    row.append(shell.point((side*0.161 + x, -0.319 - radius*cos(a),
                                             0.046 + radius*sin(a))))
                if previous:
                    shell.band("sable", previous if sign < 0 else row,
                               row if sign < 0 else previous, smooth=True)
                previous = row

        def close(t, swing=(angle + 0.031) * sign):
            amount = sum(beat(t, a - 0.133, a, a + 0.051, a + 0.21) for a in blinks)
            return swing * amount

        origin = world(at, yaw, scale, (0, -0.319, 0.046))
        bone = joint(shell.name + " hinge", origin,
                     [(t, ZERO, (close(t)*cos(yaw), close(t)*sin(yaw), 0)) for t in CLOCK], parent=head)
        rigid(shell, at, yaw, scale, bone)


def trail(at, yaw, scale, elder):
    def path(u):
        return (0.43 * sin(2.617 * u), 0.873 + 1.313 * u, 0.923 - 0.471 * sin(pi * u) + 0.117 * u)

    parent = None
    for j in range(6):
        start = path(j / 6)
        tail = Model(f"Baji | tail fur {j}")
        knots = [path((j + k / 8) / 6) for k in range(9)]
        r = 0.117 - 0.011*j
        tail.cable("sable", knots, r, sides=17, end_radius=r - 0.011)
        tail.cushion("sable", start, (r, r, r), loops=7, sides=13)
        if j == 5:
            tail.cushion("sable", knots[-1], (0.053, 0.059, 0.057), loops=9, sides=15)
        groom(tail, 1137, 0.037)
        anchor = world(at, yaw, scale, start)
        keys = []
        for t in CLOCK:
            lag = t - 0.11*j
            swing = 0.077 * sin(1.773 * lag) + 0.051 * sin(2.37 * lag)
            if elder:
                swing *= 1 - smooth(3.7, 6.3, lag)
            else:
                swing += 0.061 * beat(lag, 7.513, 8.193, 8.57, 9.73)
            keys.append((t, ZERO, (0, 0, swing)))
        parent = joint(f"Baji | tail {j}", anchor, keys, parent=parent)
        rigid(tail, at, yaw, scale, parent)


def listen(at, yaw, scale, *, elder=False):
    trunk = Model("Baji | four paws")
    torso(trunk, True)
    groom(trunk, 1917, 0.043)
    # Seat each pad on its own local minimum. Keep a small shadow gap
    # under the claws without shearing the upper leg or any guard hair.
    for side in (-1, 1):
        for pair in (-1, 1):
            ids = [i for i, (x, y, z) in enumerate(trunk.points) if x * side > 0 and y * pair > 0 and z < 0.077]
            bottom = min(trunk.points[i][2] for i in ids)
            for i in ids:
                x, y, z = trunk.points[i]
                trunk.points[i] = (x, y, z + (0.00051 / scale - bottom) * (1 - smooth(bottom, 0.077, z)))
    rigid(trunk, at, yaw, scale)
    trail(at, yaw, scale, elder)
    base = world(at, yaw, scale, (0, -0.993, 1.197))
    neck = world(at, yaw, scale, (0, -0.812, 1.143))
    keys = []
    for t in CLOCK:
        lift, az = attention(t, elder)
        keys.append((t, ZERO, (-lift*cos(yaw), -lift*sin(yaw), az)))
    head = joint("Baji | look", neck, keys)
    face = Model("Baji | mask and whiskers")
    ears = {side: Model(f"Baji | pinna {side:+}") for side in (-1, 1)}
    skull(face, onyx=True, ears=ears)
    groom(face, 3171, 0.033, facial=True)
    rigid(face, base, yaw, scale, head)
    eyelids(head, base, yaw, scale, elder)
    for s, ear in ears.items():
        pivot = world(base, yaw, scale, (s * 0.231, 0.018, 0.237))
        keys = []
        for t in CLOCK:
            amount = flick(t, s, elder)
            keys.append((t, ZERO, (0.13*s*amount*sin(yaw), -0.13*s*amount*cos(yaw), s*0.591*amount)))
        bone = joint(f"Baji | twitch {s:+}", pivot, keys, parent=head)
        groom(ear, 2371, 0.033)
        rigid(ear, base, yaw, scale, bone)
    chin = Model("Baji | jaw and fangs")
    mandible(chin, True)
    words = []
    for t in CLOCK:
        jaw = 0.037
        if not elder:
            jaw += sum(beat(t, a - 0.147, a, a + 0.047, a + 0.197) * level
                       for a, level in ((11.77, 0.39), (12.17, 0.57), (12.61, 0.337),
                                        (13.47, 0.571), (13.87, 0.31), (14.37, 0.613), (14.91, 0.43)))
        words.append((t, ZERO, (jaw*cos(yaw), jaw*sin(yaw), 0)))
    hinge = world(base, yaw, scale, (0, -0.127, -0.124))
    lower = joint("Baji | answer", hinge, words, parent=head)
    rigid(chin, base, yaw, scale, lower)
