"""Pines on the crags passing alongside the barge, in Blender metres."""

from math import cos, sin, tau

from garden import tree as distant_tree
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from needle_growth import brush
from windward_ridges import spurs, summit

UP = Vector((0, 0, 1))


def bough(m, at, direction, length, rng, *, shoots, needles):
    """Bent limbs carry separate tufts. Leave gaps in the underside."""
    out = Vector((direction.x, direction.y, 0)).normalized()
    side = UP.cross(out)
    turn = rng.uniform(-0.29, 0.23)

    def branch(t):
        height = t * (0.37 * t - 0.14) + 0.057 * sin(t * 6.4)
        return at + length * (out * t + side * turn * t * t + UP * height)

    m.cable("bark", [branch(j / 6) for j in range(7)], 0.039 * length,
            sides=5, end_radius=0.009 * length)
    for j in range(shoots):
        t = 0.29 + 0.642 * j / (shoots - 1)
        root = branch(t)
        fan = 1 if j % 2 else -1
        slope = rng.uniform(-0.13, 0.41)
        leaf = (out + side * fan * (1.43 - t) + slope * UP).normalized()
        extent = length * rng.uniform(0.337, 0.501)
        end = root + extent * leaf
        m.pole("bark", root, end, 0.012 * length, 0.004 * length, 4)
        for k in (-1, 0, 1):
            tilt = rng.uniform(0.03, 0.54)
            aim = (leaf + side * (0.71 * k) + tilt * UP).normalized()
            tip = root.lerp(end, rng.uniform(0.34, 0.93))
            brush(m, tip, aim, extent * rng.uniform(0.831, 1.37), rng, needles)


def tree(m, foot, size, rng, distance):
    lean = rng.uniform(-0.171, 0.261)
    wind = rng.uniform(0.173, 0.397)
    twist = rng.uniform(0, tau)

    def trunk(t):
        y = -wind * t + 0.063 * sin(8 * t)
        x = lean * t + 0.043 * sin(11 * t)
        return foot + size * Vector((x, y, t - 0.074))

    m.cable("bark", [trunk(j / 17) for j in range(18)], size * 0.041,
            sides=8, end_radius=size * 0.0047)
    # Keep the secondary silhouette on the nearest crowns. The short
    # trees below the ledges subtend much smaller angles from the deck.
    close = size / distance >= 0.101
    branches, shoots, needles = (13, 7, 13) if close else (9, 5, 9)
    for j in range(branches):
        t = j / branches
        a = j * 2.399 + twist + rng.uniform(-0.31, 0.31)
        direction = Vector((cos(a), sin(a) - wind, 0)).normalized()
        reach = size * (0.31 - 0.193 * t) * rng.uniform(0.67, 1.17)
        bough(m, trunk(0.273 + 0.763 * t), direction, reach, rng, shoots=shoots, needles=needles)


def ledges(m, start, begin):
    faces = [[i - start for i in face] for face in m.faces[begin:]]
    return BVHTree.FromPolygons(m.points[start:], faces)


def distant_islands(m, rng, grove):
    """A second belt of windbreaks behind the six foreground crags.
    Cast against the whole spur group so a root cannot hang over a gully.
    """
    for side in (-1, 1):
        for j in range(14):
            x = side * rng.uniform(27, 93)
            y = rng.uniform(-68, 87)
            z = rng.uniform(-14, 19)
            width = rng.uniform(5.3, 11.2)
            start, begin = len(m.points), len(m.faces)
            spurs(m, x, y, z, width, rng)
            if j % 2 or z < -4:
                continue
            stone = ledges(m, start, begin)
            phase = grove.uniform(0, tau)
            for i in range(5):
                a = phase + i * 2.399
                r = width * (0.11 + 0.093 * i)
                source = Vector((x + r * cos(a), y + r * sin(a), z + width))
                foot, normal, _, _ = stone.ray_cast(source, -UP)
                if foot is None or foot.z < -6 or normal.z < 0.31:
                    continue
                height = grove.uniform(2.31, 4.17) * (1 - i * 0.093)
                distant_tree(m, foot, height, grove, full=False)


def crag(m, centre, width, height, rng):
    """Cast down onto the final ledges, including the sloping lower lip."""
    start, begin = len(m.points), len(m.faces)
    summit(m, centre, (width, 0.81 * width, 48), rng, resolution=76)
    stone = ledges(m, start, begin)
    phase = rng.uniform(0, tau)
    for j, extent in enumerate((0.067, 0.291, 0.413, 0.511, 0.621, 0.701)):
        angle = phase + 2.399 * j
        source = Vector(centre) + Vector((width * extent * cos(angle), 0.81 * width * extent * sin(angle), height))
        hit, _, _, _ = stone.ray_cast(source, -UP)
        if hit is None:
            raise ValueError(f"No crown below the pine at {source}")
        near = Vector((0, min(29, max(-32, hit.y)), 5))
        tree(m, hit, height * (1 - extent) * rng.uniform(0.71, 1.14), rng, (near - hit).length)
