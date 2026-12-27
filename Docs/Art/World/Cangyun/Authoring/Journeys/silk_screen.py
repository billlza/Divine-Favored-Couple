"""Articulated folds hanging from the phoenix carriage rail.

The two edges of each adjacent pair share a vertical hinge. The gathered
width changes, never the length of the silk between hinges. The leading
braid follows Yuyao's hand until release and swings under its own weight.
"""

from math import acos, cos, exp, pi, sin, sqrt

from garment import smooth
from geometry import Model
from mathutils import Quaternion, Vector
from movement import FPS, bind, joint
from palm_fit import frame
from phoenix_exit import AT_SCREEN, END, FLOOR, SCREEN, X

BEGIN = 259 / FPS
LET_GO = 279 / FPS
INSET = 0.101
PULLED = 0.536
BRAID = 0.015
TOP = FLOOR + 3.039
BOTTOM = FLOOR + 0.143
PITCH = 0.171
WIDTH = 1.841
FOLDS = 12


def draw(palm):
    # Seat the pad with greatest reach on the embroidered edge. The
    # neighbouring silk lies wholly behind its raised gold cord.
    rotation = frame((0.081, -0.891, 0.413), (1, 0.203, 0.091))
    pad = max((rotation @ Vector(q) for q in palm.points), key=lambda p: p.x)

    def fit(x):
        return Vector((x - BRAID - 0.00051, SCREEN - AT_SCREEN, 1.371)) - pad, rotation

    point, orientation = fit(INSET)
    approach = point + Vector((-0.019, 0.076, -0.033))
    return [
        (10.515, (approach, orientation)),
        (BEGIN, fit(INSET)),
        (LET_GO, fit(PULLED)),
    ]


def slide(t):
    grasp = INSET + (PULLED - INSET) * smooth(BEGIN, LET_GO, t)
    elapsed = max(0, t - LET_GO)
    inertia = smooth(0, 0.51, elapsed) * (
        0.25 + 0.067 * cos(6.27 * (elapsed - 0.51)) * exp(-1.43 * elapsed)
    )
    return grasp + inertia


def pleat(m, length, idx):
    """Woven in metres along each unfolding panel. Seal the ridged hem
    on the very same vertices as the silk across the rest of the strip.
    """
    h = TOP - BOTTOM
    prior = None
    piping = []
    for j in range(61):
        s = j / 60
        points = []
        for k in range(9):
            u = k / 8
            vertical = h * (s - 1)
            depth = sin(pi * u) * (
                0.0057 * sin(7.361 * s + idx) + 0.0024 * cos(19 * s + 2 * u)
            )
            depth += 0.0033 * sin(4 * pi * u) * sin(17 * s + idx * 1.233)
            ripple = 0.013 * (1 - s) ** 2 * sin(pi * (u + idx))
            points.append((u * length, depth, vertical + ripple))
        row = [
            m.mapped(q, (idx + u / 8) * 0.371, 7.37 * s) for u, q in enumerate(points)
        ]
        if prior:
            key = (
                "moonFlax"
                if j in (3, 58)
                else "seaThread"
                if j in (1, 2, 4, 5, 56, 57, 59, 60)
                else "keeperSilk"
            )
            m.band(key, prior, row, smooth=True)
        prior = row
        if j in (1, 4, 6, 56, 59):
            piping.append(points)
    # Preserve the ordered silk grid for checking shared hinges. Trims
    # are separate tubes and must not interrupt either edge column.
    for path in piping:
        m.cable("brassThread", path, 0.00284, sides=6)
    m.cable(
        "brassThread" if idx == 0 else "seaThread",
        [(0, 0, (-h - 0.017) * (1 - j / 24)) for j in range(25)],
        BRAID if idx == 0 else 0.0026,
        sides=32 if idx == 0 else 7,
    )
    if idx % 2 == 0:
        m.rim("brassThread", (0, 0, 0.039), 0.066, 0.0091, angle=1.571, sides=26)
    if idx % 2 == 1:
        m.pole("gold", (0, 0, -h + 0.027), (0, 0, -h - 0.041), 0.023, 0.012, sides=8)
        for k in range(9):
            x = 0.0077 * cos(k * 2.411)
            y = 0.0082 * sin(k * 2.411)
            m.cable(
                "seaThread",
                [
                    (x, y, -h - 0.037),
                    (x * 1.29, y * 1.31, -h - 0.117 + 0.009 * sin(2.17 * k)),
                ],
                0.0033,
                sides=4,
            )


def layout(index, t):
    x = slide(t)
    projection = (WIDTH - x) / FOLDS
    across = -sqrt(PITCH**2 - projection**2)
    yaw = -acos(projection / PITCH) * (1 if index % 2 == 0 else -1)
    age = max(0, t - LET_GO)
    flutter = -0.073 * sin(6.17 * age) * exp(-1.18 * age)
    swing = Quaternion((1, 0, 0), flutter)
    crest = Vector((X + x, SCREEN, TOP)) + swing @ Vector(
        (projection * index, across * (index % 2), 0)
    )
    return crest, swing @ Quaternion((0, 0, 1), yaw)


def hang():
    for i in range(FOLDS):
        title = f"Silk | panel {i:02d}"
        m = Model(title)
        pleat(m, PITCH, i)
        keys = []
        previous = None
        for j in range(round(END * FPS) + 1):
            t = j / FPS
            point, rotation = layout(i, t)
            previous = (
                rotation.to_euler("XYZ", previous) if previous else rotation.to_euler()
            )
            keys.append((t, point, previous))
        bind(m.build(), joint(title + " | hinge", (0, 0, 0), keys))
    # The other half is already caught up on the outside peg.
    for j in range(10):
        m = Model(f"Looped silk | {j}")
        pleat(m, PITCH, j)
        obj = m.build()
        obj.location = (
            X - 1.119 - 0.076 * j,
            SCREEN + sqrt(PITCH**2 - 0.076**2) * (j % 2),
            TOP,
        )
        obj.rotation_euler.z = acos(-0.076 / PITCH) * (1 if j % 2 == 0 else -1)
