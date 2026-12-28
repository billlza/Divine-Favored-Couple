"""Stone aprons below the lay-bys. Each threshold follows the actual camber."""

from math import cos, sin
from random import Random

from garment import smooth
from geometry import Model
from mathutils.bvhtree import BVHTree
from slope_stand import slope_stand
from stonework import boulder
from summit_range import grass

PARKING = ((-38.0, 7.31), (-31.31, -8.941), (21.0, 10.597), (29.031, -6.731))


def footings(p):
    rng = Random("Camp | abutments")
    m = Model("Camp | granite foothills")
    for s in (-1, 1):
        initial = len(m.faces)
        last = None
        for j in range(318):
            d = -63.11 + j * 0.441
            e = p.edge(d, s)
            z = p.elevation(d)
            row = []
            for k in range(60):
                u = k / 59
                width = 0.17 + u**1.47 * 34.7
                x = e + s * width
                notch = 0.173 * cos(0.73 * d + 1.7 * x) + 0.111 * sin(2.11 * x - 0.9 * d)
                spur = (
                    2.7 * sin(d * 0.27 + s) + 3.11 * cos(x * 0.93 + d * 0.17) + 2.17 * sin(0.493 * d + 0.041 * x)
                )
                uneven = notch + 0.37 * sin(x * 1.917) * cos(d * 1.73) + 0.171 * cos(0.617 * x + 2.97 * d)
                slope = -0.17 * width + smooth(7.0, 23.0, width) * spur
                # The car parks and the level deck are cut into these flanks.
                cap = 1.0
                for y, w in PARKING:
                    if s * w > 0 and abs(d - y) < 7.13:
                        cap = min(cap, smooth(2.87, 7.1, abs(d - y)) + smooth(12.0, 19.0, width))
                if s > 0:
                    cap = min(cap, smooth(10.0, 18.0, abs(d)) + smooth(14.0, 18.0, width))
                extent = smooth(1.57, 9.71, width)
                h = (
                    z
                    - 0.193
                    - rng.uniform(0.01, 0.111) * extent
                    + extent * (min(0.97, cap) * slope - 1.33 * (1.0 - cap) + uneven)
                )
                if width > 25:
                    h -= 0.17 * (width - 25) ** 2
                row.append(m.point((x, d, h)))
            if last:
                if s > 0:
                    m.band("shale", last, row, smooth=True)
                else:
                    m.band("shale", row, last, smooth=True)
            last = row
        surface = BVHTree.FromPolygons(m.points, m.faces[initial:])
        for j in range(92):
            d = -58.13 + j * 1.41
            width = rng.uniform(8.31, 28.17)
            if s > 0 and -26.0 < d < 13.0 and width < 16.0:
                continue
            if any(x * s > 0 and abs(d - y) < 5.91 for y, x in PARKING) and width < 14.11:
                continue
            x = p.edge(d, s) + s * width
            # The roots can be on opposite sides of a steep rock. Cast
            # individually from above the bank, never from the valley floor.
            slope_stand(m, surface, x, d, rng.uniform(3.13, 8.191), rng)
        for j in range(187):
            d = -56.31 + j * 0.651
            x = p.edge(d, s) + s * rng.uniform(0.741, 4.217)
            if s > 0 and -24.31 < d < 11.37:
                continue
            if any(w * s > 0 and abs(d - y) < 3.371 for y, w in PARKING):
                continue
            v = surface.ray_cast((x, d, 31.0), (0, 0, -1))[0]
            if v is None:
                raise ValueError("Missing grass bank")
            grass(m, x, d, v.z - 0.017, rng.uniform(0.17, 0.83), rng, 9, leaf="reed")
            if j % 3 == 0:
                r = rng.uniform(0.23, 0.63)
                boulder(m, "rock", v, (r * 0.731, r, r * 0.81), rng, sides=7)
    m.build()


def apron(m, p, x, d, z, side):
    """Fill the whole gap between the ridge edge and the level surface."""
    for a, b in p.bands(d - 3.147, d + 3.147, 0.31):

        def section(y):
            near = p.edge(y, side) + side * 0.273
            far = x - side * 3.861
            if (far - near) * side <= 0.107:
                raise ValueError("Pad overlaps the road shoulder")
            return [(near, y, p.elevation(y) - 0.041), (far, y, z - 0.003)]

        left, right = section(a), section(b)
        points = left + right[::-1]
        m.slab(
            "asphalt",
            points if side > 0 else points[::-1],
            min(z, p.elevation(a), p.elevation(b)) - 2.0,
            bevel=0.0017,
        )
    for j in range(3):
        for s in (-1, 1):
            x0 = x + 3.671 * side
            y0 = d - 2.81 + j * 1.87
            x1 = x0 - 2.31 * (j + 1) * side
            y = d + 3.017 * s
            if s > 0:
                m.pole("iron", (x0, y0, z - 0.117), (x0, y0, z + 0.811), 0.059, sides=8)
                m.pole("silver", (x0, y0, z + 0.641), (x0, y0 + 1.87, z + 0.641), 0.071, sides=9)
            m.pole("iron", (x1, y, z - 0.131), (x1, y, z + 0.73), 0.057, sides=8)
            m.pole("iron", (x1, y, z + 0.571), (x1 + 2.31 * side, y, z + 0.571), 0.067, sides=9)
            m.box("lamp", (x1, y, z + 0.73), (0.137, 0.127, 0.071))
    m.pole("iron", (x0, y0 + 1.87, z - 0.117), (x0, y0 + 1.87, z + 0.811), 0.059, sides=8)
