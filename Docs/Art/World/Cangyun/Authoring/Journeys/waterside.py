"""Rows of herbs, grazing light and the damp edge of the Lingxi watercourse."""

from math import cos, sin

from crossings import lotus
from forest_landing import pine_stand
from garden import blades, flowers, tree, tuft
from stonework import boulder


def beds(m, base, rng, *, rows=4):
    x, y, z = base
    for row in range(rows):
        cy = y + 3.911 * row
        m.panel("earth", (x, cy, z + 0.076), (1.782, 3.498, 0.34), spacing=0.281)
        for s in (-1, 1):
            a = x + 0.898 * s
            m.box("elm", (a, cy, z + 0.137), (0.091, 3.665, 0.249))
            m.box("bark", (x, cy + 1.788 * s, z + 0.134), (1.897, 0.109, 0.244))
            for j in range(5):
                h = rng.uniform(0.297, 0.431)
                m.pole(
                    "bark",
                    (a, cy + 1.761 - 0.873 * j, z - 0.064),
                    (a + 0.016 * s, cy + 1.769 - 0.873 * j, z + h),
                    0.046,
                    sides=7,
                )
            m.box("jet", (a + 0.281 * s, cy, z - 0.047), (0.36, 3.787, 0.161))
            m.box("pond", (a + 0.281 * s, cy, z + 0.042), (0.348, 3.811, 0.027))
        for k in range(3):
            for i in range(7):
                origin = (
                    x + 0.481 * (k - 1) + rng.uniform(-0.06, 0.06),
                    cy - 1.449 + i * 0.48 + rng.uniform(-0.09, 0.09),
                    z + 0.231,
                )
                blades(
                    m,
                    origin,
                    rng.uniform(0.211, 0.574),
                    rng,
                    stems=11,
                    keys=("reed", "spruce", "willow"),
                )
                if (i + k + row) % 3 == 0:
                    flowers(m, origin, rng, heads=4)


def wet_edge(m, rng):
    """Small stones, self-shaded grass and low crowns break up the long banks."""
    for j in range(338):
        y = rng.uniform(-42, 41)
        opposite = j % 3 != 0
        x = (
            20.41 + 0.619 * sin(0.381 * y)
            if opposite
            else 10.41 - 0.459 * cos(0.33 * y)
        ) + rng.uniform(-1.127, 1.094)
        size = rng.uniform(0.077, 0.621)
        z = 8.826 - 0.163 * size
        boulder(
            m,
            rng.choice(("shale", "rock", "moss", "basalt")),
            (x, y, z),
            (size * 1.423, size * 0.9, size * 0.631),
            rng,
            sides=11,
        )
        if j % 2:
            blades(m, (x, y, z + 0.216 * size), rng.uniform(0.37, 1.49), rng)
    for j in range(49):
        y = rng.uniform(-33, 39)
        x = rng.choice((11.07, 18.73)) + rng.uniform(-0.839, 0.818)
        lotus(m, (x, y, 8.896), rng.uniform(0.34, 0.71), rng)
    for j in range(24):
        y = -43 + 3.673 * j
        x = 23.391 + rng.uniform(-0.681, 1.661)
        height = rng.uniform(1.47, 4.771)
        boulder(
            m,
            "shale" if j % 3 == 2 else "moss",
            (x, y, 8.37),
            (3.197, 3.293, height),
            rng,
            sides=14,
        )
        tuft(
            m,
            (x - 0.97, y, 8.277 + 0.61 * height),
            (1.791, 1.88, 1.239),
            rng,
            density=61,
        )
        if j % 3 == 0:
            tree(
                m,
                (x - 0.881, y, 8.021),
                rng.uniform(8.14, 13.17),
                rng,
                species="willow",
                full=False,
            )
        if j % 2 == 1:
            pine_stand(m, (x + 3.724, y, 9.079), rng.uniform(8.723, 14.74), rng, 4)
    for s in (-1, 1):
        for j in range(6):
            y = s * (31 + j * 3.171)
            pine_stand(
                m, (27.0 - j * 0.57, y, 8.471), rng.uniform(7.317, 11.719), rng, 2
            )
        pine_stand(m, (0.631, s * 57.141, 7.113), 16.391, rng, 6)
    for i in range(86):
        y = rng.uniform(-9, 27)
        x = rng.uniform(6.19, 8.06)
        size = rng.uniform(0.121, 0.731)
        h = 9.014
        boulder(
            m,
            rng.choice(("rock", "moss", "shale")),
            (x, y, h),
            (size * 1.294, size * 1.117, size * 0.709),
            rng,
            sides=10,
        )
        blades(m, (x - 0.71 * size, y, h + 0.211), rng.uniform(0.369, 1.017), rng)
        if i % 4 == 0:
            flowers(m, (x - 0.694, y, h + 0.259), rng, heads=7)
