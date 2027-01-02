"""The forecourt from the return, viewed through a later bout of rain."""

from math import cos, pi, sin, tau
from random import Random

from agency_return import approach
from book import PathProfile
from geometry import Model, light
from mathutils import Vector
from returning_pair import GROUND
from tide_spider import still

WRECK = "Rain | broken shells behind the four"


def abdomen(m, x, y, height, width, length):
    """Close-set overlapping segments. Leave bare the two patches
    touched by the coat and the back of the head on landing."""
    previous = None
    for j in range(29):
        t = (j + 0.23) / 28.46
        a = pi * (t - 0.5)
        rim = 1 + 0.021 * cos(8 * a)
        row = []
        for i in range(41):
            b = i * tau / 40
            point = (
                x + width * cos(b) * cos(a) * rim,
                y + length * sin(a),
                GROUND + 0.5 * height * (1 + sin(b) * cos(a)),
            )
            row.append(m.point(point))
        if previous:
            m.band("shellBlack" if j % 5 == 2 else "chitin", row, previous, smooth=True)
        if j in (0, 28):
            m.face("charcoal", *(row[:-1] if not j else reversed(row[:-1])))
        previous = row
    for sign in (-1, 1):
        for j in range(5):
            a = -1.13 + 0.537 * j
            path = []
            for i in range(19):
                u = i / 18
                b = 0.33 + 0.413 * u
                path.append((x + sign * width * cos(b) * cos(a),
                             y + length * sin(a + 0.171 * u),
                             GROUND + 0.5 * height * (1 + sin(b) * cos(a))))
            m.cable("bronze" if j % 2 else "ink", path, 0.0031, sides=6, end_radius=0.00043)


def shells():
    m = Model(WRECK)
    abdomen(m, 3.963, -50.511, 0.2307, 0.157, 0.089)
    abdomen(m, 3.967, -50.937, 0.393, 0.113, 0.097)
    for x, y, size, angle in (
        (3.037, -51.271, 0.29, -0.913), (4.871, -51.531, 0.31, 0.71),
        (2.63, -52.177, 0.217, -2.113), (5.271, -52.43, 0.213, 1.217),
    ):
        still(m, (x, y, GROUND), size, angle, fallen=True, detailed=True)
    m.build()


def courtyard():
    # Reuse the full building profile, including its hidden rear arcade.
    # The witness's path ends in the lobby while the fight is outside.
    approach(PathProfile("scarred_gate"), feature_hall=False, rain=True)
    shells()
    m = Model("Rain | crossing the lights")
    rng = Random("South gate | rain")
    for _ in range(3671):
        x = rng.uniform(-11.71, 19.13)
        d = rng.uniform(-63.13, -31.71)
        z = GROUND if 1.713 < x < 6.57 and -53.71 < d < -38.713 else 5.11
        u, v = rng.random(), rng.random()
        origin = Vector((x, d, z))
        # Align the highlights with the actual squall velocity in
        # JourneyWeather. The span is the exposed length of a single drop.
        delta = Vector((2.914, 2.186, 15.1)) * rng.uniform(0.0041, 0.0117)
        width = Vector((1, -0.53, 0)) * rng.uniform(0.00093, 0.00371)
        m.face("downpour", *(m.mapped(origin + delta * t + width * s, u, v)
                               for t, s in ((0, -1), (0, 1), (1, 1), (1, -1))))
    m.build()
    light("Rain | low sidelight", (1.417, -48.73, 8.113), 7.317, color=(0.71, 0.871, 1.13), landmark=True)
    light("Rain | beside the hilt", (4.913, -43.117, 7.73), 3.713, color=(1.17, 0.731, 0.417), landmark=True)
