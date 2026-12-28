"""A single-edged sabre and a return path for the strength it takes.

The grip is the origin for the rising blade, its inlays and the first coil.
The owner is deliberately absent from this explanatory view.
"""

from math import cos, pi, sin, tau

from mathutils import Vector

from geometry import Model
from movement import bind, joint

UP = Vector((0, 0, 1))
BASE = Vector((4.831, -6.77, 10.751))
GUARD = BASE + 1.837 * UP
ZERO = (0, 0, 0)


def spine(t):
    return GUARD + Vector((0.019 * sin(2.7 * t), 0.161 * t**3 - 0.052 * t, -1.316 * t))


def steel(m):
    """The back stays thick until the last fifth. Trace the temper line
    on each face in three dimensions rather than drawing over the metal.
    """
    previous = None
    inlay = [[], []]
    for i in range(81):
        t = i / 80
        c = spine(t)
        wide = (0.043 + 0.021 * sin(pi * t) + 0.017 * t) * (1 - 0.966 * t**10)
        thick = (0.0117 - 0.0047 * t) * (1 - 0.93 * t**14)
        ring = []
        for x, y in (
            (-0.08, -1.19),
            (0.08, -1.19),
            (0.79, -0.81),
            (1.0, 0.39),
            (0.72, 0.741),
            (0.44, 0.81),
            (-0.44, 0.81),
            (-0.72, 0.741),
            (-1.0, 0.39),
            (-0.79, -0.81),
        ):
            ring.append(m.point(c + Vector((x * thick, y * wide, 0))))
        if previous:
            for j in range(10):
                k = (j + 1) % 10
                shade = (
                    "silver",
                    "blade",
                    "blackSteel",
                    "oxblood",
                    "bronze",
                    "blackSteel",
                    "bronze",
                    "oxblood",
                    "blackSteel",
                    "blade",
                )[j]
                m.face(shade, previous[k], previous[j], ring[j], ring[k])
        else:
            m.face("blackSteel", *ring)
        previous = ring
        if 2 <= i <= 68:
            for n, sign in enumerate((-1, 1)):
                y = -0.17 + 0.057 * sin(61 * t) + 0.083 * cos(22 * t)
                inlay[n].append(c + Vector((sign * (0.935 + 0.175 * y) * thick, y * wide, 0)))
    m.face("silver", *reversed(previous))
    for line in inlay:
        m.cable("sulphur", line, 0.0017, end_radius=0.00045, sides=6)


def fittings(m):
    # Two nonintersecting lanes under the binding. Narrow gold rings
    # hold the cut ends of the leather below the pommel.
    m.lathe("ebony", GUARD, [(0.024, 0.013), (0.023, 0.194), (0.021, 0.267), (0.029, 0.404)], sides=27)
    for i in range(17):
        t = i / 16
        z = 0.061 + 0.307 * t
        r = 0.025 - 0.002 * sin(pi * t) + 0.004 * t**5
        m.lathe("charredBraid", GUARD, [(r, z - 0.009), (r + 0.001, z - 0.007), (r, z + 0.009)], sides=21)
    for s in (-1, 1):
        line = []
        for j in range(229):
            t = j / 228
            a = (s * 0.25 + 6.5 * t) * tau
            r = 0.026 - 0.002 * sin(pi * t) + 0.004 * t**5
            line.append(GUARD + Vector((r * cos(a), r * sin(a), 0.049 + 0.324 * t)))
        m.cable("oxblood", line, 0.0032, sides=7)
    for z in (-0.029, 0.032, 0.047, 0.376, 0.393):
        m.lathe("ormolu", GUARD, [(0.033, z - 0.005), (0.034, z), (0.033, z + 0.006)], sides=32)
    m.rim("bronze", GUARD + UP * 0.451, 0.049, 0.009, angle=pi / 2, sides=48)
    m.cushion("redEnamel", GUARD + UP * 0.451, (0.015, 0.021, 0.024), loops=9, sides=19)
    m.cushion("blackSteel", GUARD, (0.049, 0.084, 0.051), loops=13, sides=31)
    for s in (-1, 1):
        horn = []
        for j in range(29):
            t = j / 28
            horn.append(GUARD + Vector((0, s * (0.057 + 0.154 * t), -0.041 * sin(t * pi) + 0.059 * t**4)))
        m.cable("bronze", horn, 0.031, end_radius=0.007, sides=13)
        m.cable(
            "ormolu",
            [p + Vector((-0.97 * (0.031 - 0.024 * j / 28), 0, 0)) for j, p in enumerate(horn)],
            0.0021,
            sides=5,
        )
    for side in (-1, 1):
        m.cushion("sulphur", GUARD + Vector((side * 0.048, 0, 0)), (0.008, 0.031, 0.017), sides=24)


def temper():
    blade = Model("Abyss | dark steel and plaited hilt")
    steel(blade)
    fittings(blade)
    control = joint(
        "Abyss | recoil",
        GUARD,
        [
            (0, ZERO, (0.037, -0.21, -0.16)),
            (1.7, (0.04, 0, 0.16), (0.09, -0.27, 0.213)),
            (2.84, (0.017, -0.031, 0.19), (0.16, -0.14, 0.37)),
            (3.83, (0, -0.043, 0.295), (-0.34, 0.157, -0.7)),
            (4.27, (0, 0.071, 0.221), (0.17, 0.081, 0.53)),
            (4.71, (0, 0.01, 0.25), (-0.06, 0.043, -0.21)),
            (5.71, (0, 0.01, 0.31), (0.089, -0.17, 0.197)),
            (7.63, (0.017, 0.013, 0.091), (0.047, -0.21, 0.131)),
            (9, ZERO, (0.037, -0.21, -0.16)),
            (18, ZERO, (0.037, -0.21, -0.16)),
        ],
    )
    bind(blade.build(), control)
    for i in range(9):
        spectral_return(i, control)


def spectral_return(index, axis):
    # A train of thorned quills leaves the cutting edge and recoils up
    # the grip. A distributed delay keeps the tips from moving as one ring.
    m = Model(f"Backwash | thorn {index:02d}")
    phase = index * tau / 9
    span = 0.247 + 0.09 * sin(phase)
    prev = None
    gild = []
    filaments = [[], [], []]
    for j in range(81):
        t = j / 80
        a = phase + (3.9 + 0.7 * sin(phase)) * t + 0.037 * sin(21.7 * t + phase)
        h = -0.571 * t + 0.061 * sin(9 * t + phase) + 0.017 * sin(31 * t + phase * 3.17)
        radial = Vector((cos(a), sin(a), 0))
        centre = GUARD + radial * (span + 0.149 * sin(pi * t)) + UP * h
        width = (0.0017 + 0.017 * (1 - t**2)) * (1 + 0.37 * sin(37 * t + phase))
        ring = [
            m.point(centre + width * (radial * x + UP * y))
            for x, y in ((0, 1), (0.25, 0), (0, -1), (-0.25, 0))
        ]
        if prev:
            m.join("shellBlack" if index % 3 else "oxblood", prev, ring)
        prev = ring
        gild.append(centre + UP * width)
        for k, path in enumerate(filaments):
            u = (k + 1) * 0.631 + phase + t * (13 + 3 * k) + 0.29 * cos(31 * t)
            drift = (0.014 + 0.019 * k + 0.007 * sin(17 * t + phase)) * sin(pi * t) ** 0.73 + 0.007
            path.append(centre + drift * (radial * cos(u) + 1.77 * UP * sin(u)))
    for k, path in enumerate(filaments):
        m.cable(
            "sulphur" if k == 1 else "oxblood", path, 0.0027 if k != 2 else 0.0039, end_radius=0.00051, sides=4
        )
    m.cable("sulphur", gild, 0.0031, end_radius=0.00051, sides=5)
    root = gild[0]
    for k in range(9):
        a = phase + 0.19 * sin(17.11 * k) + 0.039 * k
        d = Vector((cos(a), sin(a), 0))
        r = 0.013 + 0.018 * sin(11 * k + phase) ** 2
        q = root + r * k * d + UP * (0.027 * k + 0.021 * cos(1.71 * k + phase))
        m.cable(
            "sulphur" if k % 3 else "slag",
            [q, q + UP * r * 0.53 + d * 0.007, q + UP * r * 1.47 + d * 0.009],
            0.003 + 0.004 * sin(a * 29) ** 2,
            end_radius=0.00061,
            sides=5,
        )
    delay = 0.113 * index
    keys = []
    for j, z in enumerate(
        (-0.94, -0.77, -0.731, -0.617, -0.93, -0.881, -0.41, -0.083, 0.201, 0.347, 0.483, 0.551)
    ):
        a = j * 0.658
        t = 0.917 + delay + 0.553 * j
        keys.append((t, (0, 0, z), (0, 0, a)))
    start = keys[0][0]
    end = keys[-1][0]
    wing = joint(
        f"Backwash | turn {index:02d}",
        GUARD,
        keys,
        parent=axis,
        appearance=(start, start + 0.817, end - 0.861, end),
    )
    bind(m.build(), wing)
