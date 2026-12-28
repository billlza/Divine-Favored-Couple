"""Relief map lifted out of a gilt astrolabe. The watershed is authored
in metres around the carrier joint; the two-component chart carries
elevation and water depth, including tributaries at different altitudes.
"""

from math import cos, sin, tau
from random import Random

import numpy as np
from garment import smooth
from geometry import Model
from mathutils import Vector
from mountains import value_noise
from movement import bind, joint
from star_marks import CLOCK, HORIZON, PLATE, TURNTABLE, UP, ZERO

LAND = "Star map | shore"
FLOW = "Star map | rivers"
GALAXY = "Star map | winding lights"
LIFT = "Star map | light well"
ON = (2.81, 3.31, 10.631, 11.073)


def river(y):
    return 0.51 * np.sin(2.67 * y + 0.13) + 0.217 * np.sin(6.31 * y + 0.77) + 0.073 * np.sin(10.77 * y - 0.817)


def landform(x, y):
    """Two main ridges and a lower, folded finger in front. Incise the
    three channels before adding the lake, floodplain and coastal shelf."""
    lattice = np.random.default_rng(6171).uniform(-1.0, 1.0, (64, 64))

    def noise(f):
        return value_noise(f * x + 17.13, f * y - 0.071, lattice)

    xy = x + 0.051 * noise(3.13)
    hill = 0.23 + 0.28 * np.exp(-(((xy + 0.931 + 0.279 * y) / 0.51) ** 2))
    hill += 0.13 * np.sin(y * 3.4) + 0.231 * np.exp(-(((xy - 0.87 + 0.47 * y) / 0.481) ** 2))
    hill += 0.463 * np.exp(-(((xy + 0.739) / 0.31) ** 2) - ((y - 0.37) / 0.31) ** 2)
    hill += 0.14 * noise(2.73) + 0.113 * noise(6.71) + 0.047 * noise(13.2) + 0.023 * noise(34.31)
    hill += 0.133 * (1.0 - np.abs(noise(4.37))) ** 2
    # A shelf dipping towards a blue sea. Lift the broadest basin on the
    # north side, with a gentle drop at its natural spillway.
    rim = np.hypot(x, y) / HORIZON
    coast = 1.0 - np.clip((rim + 0.039 * noise(6.71) - 0.53) * 2.91, 0.0, 1.0)
    hill = hill * coast - 0.237 * np.maximum(0.0, -y + 0.11)
    lake = np.hypot((x + 0.513) / 0.319, (y + 0.431) / 0.211)
    lake = np.clip(lake + 0.117 * noise(7.71) - 0.893, 0.0, 1.0)
    height = 0.057 + 0.11 * np.clip(y + 0.531, 0.0, 2.0)
    channel = np.minimum(np.abs(x - river(y)), np.abs(x - 0.89 - 0.29 * np.sin(4.713 * y - 0.71) - 0.63 * y))
    bank = np.clip((channel - 0.027) * 4.39, 0.0, 1.0)
    result = np.minimum(hill, height + bank * hill)
    bed = np.minimum(result, 0.047 + lake * lake)
    coast_sea = np.clip((-bed + 0.041) * 5.91, 0.0, 1.0)
    throat = np.clip((0.057 - channel) * 21.0, 0.0, 1.0)
    spring = np.maximum(0.0, 1.0 - lake * 7.0)
    water = np.maximum(np.maximum(throat, spring), coast_sea)
    return 0.017 + np.maximum(0.0, bed), water


def table():
    m = Model(LAND)
    # A single indexed surface. Mapping a square into a disc gives a
    # well-conditioned centre and no duplicated angular seam.
    n = 169
    u, v = np.meshgrid(np.linspace(-1.0, 1.0, n), np.linspace(-1.0, 1.0, n))
    x = HORIZON * u * np.sqrt(1.0 - 0.5 * v * v)
    y = HORIZON * v * np.sqrt(1.0 - 0.5 * u * u)
    h, water = landform(x, y)
    # Blender V grows up the chart. The game exporter reverses V, so
    # land occupies the upper edge here and the runtime receives wetness.
    last = []
    for i in range(n):
        row = [m.mapped((x[i, j], y[i, j], h[i, j]), h[i, j], 1.0 - water[i, j]) for j in range(n)]
        if last:
            m.band("skyRelief", last, row, smooth=True)
        last = row
    return m


def highlights():
    m = Model(FLOW)
    for branch in (0, 1):
        y = np.linspace(-1.53 if not branch else -1.11, 1.68 if not branch else 0.79, 413)
        x = river(y) if not branch else 0.89 + 0.29 * np.sin(4.713 * y - 0.71) + 0.63 * y
        height, _ = landform(x, y)
        spine = [(a, b, h + 0.0163) for a, b, h in zip(x, y, height, strict=True)]
        m.cable("mountainStream", spine, 0.0043 if branch else 0.0091, sides=6)
    for j in range(3):
        m.hoop("mountainStream", (0.0, 0.0, 0.009), HORIZON + j * 0.061, 0.0023 if j else 0.00461, sides=273)
    for i in range(84):
        a = tau * i / 84
        start = HORIZON + 0.021
        end = HORIZON + (0.149 if not i % 7 else 0.063)
        m.pole(
            "starGold",
            (start * cos(a), start * sin(a), 0.017),
            (end * cos(a), end * sin(a), 0.017),
            0.00571 if not i % 7 else 0.00231,
            sides=5,
        )
    return m


def galaxy():
    m = Model(GALAXY)
    rng = Random("East arm | luminous grains")
    for i in range(1163):
        v = rng.random()
        angle = v * tau * 1.77 + 0.17 + rng.gauss(0.0, 0.119)
        r = 0.41 + v * 1.93 + rng.gauss(0.0, 0.091)
        h = 0.143 + 0.43 * v + 0.61 * sin(angle * 2.13 + 1.171) * v + rng.gauss(0.0, 0.071)
        spot = Vector((r * cos(angle), r * sin(angle), h))
        size = 0.0033 + rng.random() ** 6 * 0.0171
        key = "starGold" if rng.random() < 0.59 else "mountainStream"
        m.cushion(key, spot, (size, size, size), sides=6, loops=4)
        if size > 0.017:
            m.pole(key, spot - size * UP * 3.0, spot + size * UP * 3.0, size * 0.164, sides=4)
    return m


def well():
    m = Model(LIFT)
    base = TURNTABLE.z - PLATE.z
    for j in range(31):
        line = []
        for i in range(77):
            u = i / 76
            a = j * 2.399963 + u * (2.14 + 0.19 * sin(j))
            r = 0.079 + u**2 * (0.411 + 1.37 * abs(sin(j * 0.813)))
            h = 0.131 - base + u * (base - 0.151)
            line.append((r * cos(a), r * sin(a), h))
        m.cable("starGold" if j % 3 else "mountainStream", line, 0.00183, end_radius=0.004, sides=5)
    return m


def sky():
    field = joint(
        "Hologram | range",
        TURNTABLE,
        [(t, ZERO, (0, 0, 0.91 * smooth(3.17, 10.713, t))) for t in CLOCK],
        appearance=ON,
    )
    cloud = joint(
        "Hologram | streams",
        TURNTABLE,
        [(t, ZERO, (0, 0, 2.31 * smooth(2.81, 10.937, t))) for t in CLOCK],
        appearance=ON,
    )
    for mesh, mount in ((table(), field), (highlights(), field), (galaxy(), cloud), (well(), cloud)):
        obj = mesh.build()
        obj.location = TURNTABLE
        bind(obj, mount)
