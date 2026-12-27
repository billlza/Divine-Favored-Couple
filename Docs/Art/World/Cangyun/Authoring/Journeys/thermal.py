"""Coherent local coordinates for the fire bowls and lava ejections."""

from math import cos, sin, tau


def brazier(m, x, y, z, rng):
    for i in range(14):
        a = i * 2.399963
        h = rng.uniform(0.493, 1.086) * (1.21 - 0.041 * i)
        u = x + 0.076 * (i**0.5) * cos(a)
        v = y + 0.076 * (i**0.5) * sin(a)
        phase = (a * 1.293 + x * 0.73 + y * 0.614) % tau
        previous = None
        for j in range(10):
            t = j / 9.0
            centre = (u + 0.161 * t * t * cos(phase + 3.7 * t), v + 0.14 * t * t * sin(phase + 3.1 * t))
            r = (0.096 + 0.043 * sin(t * 6.18)) * (1.0 - t * 0.956)
            row = []
            for k in range(8):
                angle = k * tau / 8
                p = (centre[0] + r * cos(angle), centre[1] + r * sin(angle), z + h * t)
                row.append(m.mapped(p, t, 1.0 - phase))
            if j:
                m.join("flame", previous, row)
            previous = row


def spray(m, origin, radius, phase, rng):
    # All six corners of a droplet share a launch time and velocity. A
    # randomised azimuth keeps independent jets from repeating in unison.
    x, y, z = origin
    for _ in range(62):
        seed = rng.random()
        a = seed * 33.121
        r = radius * rng.uniform(0.27, 1.75)
        u, v = x + cos(a) * r, y + sin(a) * r
        h = z + rng.uniform(-1.41, 0.33)
        size = rng.uniform(0.013, 0.066)
        stretch = rng.uniform(1.316, 2.613)
        ids = []
        for dx, dy, dz in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, stretch), (0, 0, -stretch)):
            ids.append(m.mapped((u + dx * size, v + dy * size, h + dz * size), seed, 1.0 - phase))
        for j in range(4):
            m.face("spray", ids[(j - 1) % 4], ids[j], ids[4])
            m.face("spray", ids[j], ids[(j - 1) % 4], ids[5])


def eruption(m, xyz, height, radius, phase, rng):
    x, y, z = xyz
    # A broader broken fan with several secondary tongues. Keep the centre
    # of the walk clear even at maximum lateral displacement.
    for i in range(6):
        a = phase + i * 2.39996
        scale = 1.0 if i == 0 else rng.uniform(0.421, 0.913)
        width = radius * (0.761 if not i else rng.uniform(0.13, 0.456))
        reach = radius * (0.37 if not i else rng.uniform(0.93, 1.52))
        twist = rng.uniform(0.53, 1.77)
        sides = 16 if not i else 8
        last = None
        for j in range(29):
            t = j / 28.0
            speed = scale * (1.0 - 0.067 * t)
            u = x + cos(a + twist * t) * reach * (0.36 + t) + width * 0.28 * sin(t * 7.73 + a)
            v = y + sin(a + twist * t) * reach * (0.36 + t) + width * 0.36 * cos(t * 6.81 + a)
            h = z + t * height * speed
            path = []
            for k in range(sides):
                angle = k * tau / sides
                shape = 0.972 + 0.178 * cos(4.0 * angle + 15 * t) + 0.127 * sin(2.0 * angle - 11 * t)
                r = width * (1.053 - t**1.313) * shape * rng.uniform(0.83, 1.17)
                path.append(m.mapped((u + r * cos(angle), v + r * sin(angle), h), t, 1.0 - phase))
            if last:
                m.join("eruption", last, path)
            last = path
        if i in (0, 1, 4):
            spray(m, (u, v, h), max(0.531, width), phase, rng)
    for j in range(13):
        a = tau * j / 13
        u, v = x + radius * 1.21 * cos(a), y + radius * 1.21 * sin(a)
        m.pole(
            "sulphur",
            (u, v, z - 0.207),
            (u + 0.41 * cos(a), v + 0.39 * sin(a), z + rng.uniform(0.461, 2.461)),
            0.176,
            0.012,
            6,
        )
