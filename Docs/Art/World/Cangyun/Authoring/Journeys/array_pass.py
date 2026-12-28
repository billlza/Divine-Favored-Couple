"""A notch in the southern spur carrying the trail out of sight."""

from math import cos, pi, sin

from array_mark import Z
from cliff_pines import cliff_pine
from garden import blades
from geometry import Model
from mathutils import Vector
from stonework import boulder


def pass_through(rng):
    m = Model("Pass | trail under the overhang")
    # Roof springings are clear of both walking tracks. The inspection
    # camera can travel just inside the left jamb with the sword.
    for x, s in ((2.37, -1), (8.257, 1)):
        m.box("shale", (x, -8.561, Z + 1.31), (0.36, 5.861, 3.427))
        for i in range(14):
            y = -11.33 + 0.401 * i
            w = rng.uniform(0.291, 0.503)
            boulder(
                m,
                rng.choice(("shale", "ridge", "moss")),
                (x + 0.123 * s, y, Z + 1.237),
                (w, 0.663, rng.uniform(1.613, 2.731)),
                rng,
                lean=0.073,
                sides=10,
            )
        for j in range(3):
            blades(m, (x + 0.193 * s, -5.317 + j * 0.186, Z - 0.03), rng.uniform(0.317, 1.171), rng)
    # Courses narrow toward the intrados under a broken stone brow.
    for j in range(23):
        a = pi * (j + 0.517) / 23
        x = 5.238 + 2.787 * cos(a)
        z = Z + 1.987 + 1.23 * sin(a)
        m.box("shale", (x, -8.979, z + 0.741), (0.427, 6.573, 1.315))
        boulder(m, "rock", (x, -5.791, z + 0.169), (0.343, 0.461, 0.307), rng, lean=0.173, sides=11)
    m.box("shale", (5.238, -8.931, Z + 3.927), (5.709, 6.11, 0.723))
    for j in range(14):
        x = rng.uniform(2.671, 8.391)
        y = rng.uniform(-11.37, -6.131)
        h = rng.uniform(1.341, 3.78)
        boulder(m, "ridge", (x, y, Z + 3.914 + h * 0.69), (1.491, 1.479, h), rng, sides=11)
    for i in range(4):
        cliff_pine(m, Vector((3.714 + i * 1.231, -5.917, Z + 3.481)), 1, 2.371 + 0.31 * i, rng)
    for i in range(7):
        boulder(m, "moss", (8.117 + 0.137 * i, -5.22 - 0.91 * i, Z + 0.461), (0.549, 0.897, 1.147), rng, sides=11)
    m.build()
    descent(rng)


def descent(rng):
    # The path continues into the sun on the far side. The eastern
    # lookout is perched above it without blocking the open slot.
    trail = Model("Pass | far slope")
    last = None
    for i in range(76):
        t = i / 75
        x, d, z = 5.103 + 2.13 * t * t, -10.61 - 21.31 * t, Z - 0.023 - 4.91 * t * t
        half = 2.731 - 0.957 * t + 0.171 * sin(13.77 * t)
        row = []
        for j in range(18):
            u = (j - 8.5) / 8.5
            row.append(
                trail.point((x - u * half, d, z + 0.171 * abs(u) ** 3 * sin(2.5 * u + 11.71 * t) - 0.053 * u * u))
            )
        if last:
            trail.band("earth", last, row, smooth=True)
        last = row
        if i % 3 == 0:
            boulder(
                trail, "shale", (x, d, z - 5.614), (half + 0.327, 1.317, 5.431), rng, lean=0.07, fracture=0.061
            )
        for s in (-1, 1):
            # Until the trails diverge, only the east shoulder can hold a
            # full canopy without the lower boughs reaching either path.
            if i % 11 == 6 and (d < -19.37 or s > 0):
                cliff_pine(trail, Vector((x + s * half * 0.953, d, z)), s, 2.537 + 0.437 * sin(i), rng)
            if i % 2 == 1:
                blades(trail, (x + s * half * 0.901, d, z - 0.13), rng.uniform(0.31, 0.853), rng, stems=9)
    trail.build()
