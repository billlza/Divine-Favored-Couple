"""Joinery and planting for the two sides of the Sword Pavilion walkway."""

from itertools import pairwise
from math import atan2, cos, pi, sin, tau
from random import Random

from mathutils import Vector

from garden import blades
from reed_grove import bamboo
from stonework import boulder

LEVEL = 9.37
UP = Vector((0, 0, 1))


def soffit(m):
    """Tie the lamp pins into the purlins. The recessed timber panels
    lie above the crossbeams and just below the concave glazed tiles.
    """
    for x in (-2.857, 6.218):
        m.box("elm", (x, -14.37, LEVEL + 4.197), (0.173, 16.341, 0.163))
    for index in range(20):
        x = 1.61 + (index - 9.5) * 0.581
        m.box("cedar" if index % 3 else "elm", (x, -14.37, LEVEL + 4.456), (0.579, 16.873, 0.109))
        m.box("ebony", (x + 0.29, -14.37, LEVEL + 4.377), (0.047, 16.87, 0.073))
    for x in (-3.91, 7.13):
        m.box("elm", (x, -14.37, LEVEL + 3.879), (0.137, 16.81, 0.451))
    for k in range(13):
        y = -22.119 + 1.307 * k
        for x in (-3.54, 6.87):
            m.box("bronze", (x, y, LEVEL + 4.213), (0.231, 0.26, 0.137))
            for i in (-1, 1):
                m.box("ormolu", (x + i * 0.211, y, LEVEL + 4.21), (0.033, 0.249, 0.123))


def balustrade(m, left, right):
    span = right - left
    axis = span.normalized()
    angle = atan2(axis.y, axis.x)
    middle = left.lerp(right, 0.5)
    outside = axis.cross(UP)
    for height, key, width, depth in (
        (0.163, "grey", 0.311, 0.331),
        (0.363, "elm", 0.211, 0.127),
        (0.841, "cedar", 0.123, 0.127),
        (0.937, "ebony", 0.173, 0.087),
        (0.811, "bronze", 0.129, 0.029),
        (3.657, "cedar", 0.239, 0.193),
        (3.793, "celadon", 0.441, 0.087),
        (3.527, "ebony", 0.181, 0.081),
    ):
        m.box(key, middle + UP * height, (span.length + 0.023, width, depth), angle)
    for j in range(9):
        q = left.lerp(right, (j + 0.5) / 9)
        m.box("elm", q + UP * 0.6, (0.071, 0.091, 0.37), angle)
        m.box("bronze", q + UP * 0.717, (0.081, 0.103, 0.049), angle)
        tip = q + UP * 3.429
        m.box("elm", tip, (0.049, 0.151, 0.17), angle)
        if j in (1, 4, 7):
            m.rim("bronze", tip - outside * 0.083, 0.1, 0.016, angle=angle, sides=17)
        if j != 8:
            m.rim("elm", q + axis * span.length / 18 + UP * 0.601, 0.121, 0.019, angle=angle, sides=15)
    for q, sign in ((left, 1), (right, -1)):
        m.cable(
            "elm",
            [q + UP * 2.819, q + sign * 0.27 * axis + UP * 3.237, q + sign * 0.907 * axis + UP * 3.513],
            0.063,
            sides=8,
        )


def terrace(m):
    """A crescent of paired beams. Preserve the gap facing the track."""
    rng = Random("Sword Pavilion | shaded courtyard")
    positions = [
        Vector((5.067 + 3.931 * cos(j * tau / 8), 21.81 + 3.931 * sin(j * tau / 8), LEVEL))
        for j in range(-2, 3)
    ]
    for a, b in pairwise(positions):
        balustrade(m, a, b)
    for i, y in enumerate((16.347, 18.131, 19.8, 22.271, 24.147, 26.971, 28.7)):
        x = 9.81 - abs(21.81 - y) * 0.213
        base = Vector((x, y, LEVEL - 0.113))
        boulder(m, "shale", base, (0.801, 0.971, 0.46), rng, sides=14, lean=0.037)
        for k in range(3 if i != 3 else 1):
            start = base + Vector((rng.uniform(-0.27, 0.31), rng.uniform(-0.73, 0.617), -0.041))
            bamboo(m, start, rng.uniform(3.731, 6.27), rng, facing=pi, fine=k == 1)
        for _ in range(7):
            blades(
                m,
                base + Vector((rng.uniform(-0.87, 0.137), rng.uniform(-0.97, 0.97), 0.041)),
                rng.uniform(0.51, 0.79),
                rng,
            )
    # Interlock with the lip of the black stone. The ochre leaves
    # gather in the lee of the posts and leave the seal unobscured.
    for _ in range(183):
        a = rng.uniform(-1.46, 1.46)
        radius = rng.uniform(2.831, 3.731)
        pos = Vector((5.067 + radius * cos(a), 21.81 + radius * sin(a), LEVEL + 0.007))
        theta = rng.uniform(0, tau)
        length = rng.uniform(0.037, 0.124)
        w = Vector((cos(theta), sin(theta), 0)) * length
        side = UP.cross(w) * rng.uniform(0.127, 0.411)
        ridge = m.point(pos + UP * (length * 0.093))
        idx = [m.point(p) for p in (pos + w * 0.53, pos + side * 0.5, pos - w * 0.5, pos - side * 0.5)]
        key = rng.choice(("elm", "moss", "bronze", "willow"))
        for j in range(4):
            m.face(key, ridge, idx[j - 1], idx[j])
