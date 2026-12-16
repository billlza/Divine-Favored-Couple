"""The same tapered, inlaid pair on the table, in the right hand and at the wash tub."""

import math

from mathutils import Vector
from workshop import empty, material, mesh, tube

LENGTH = .260
INLAYS = (.024, .06)
REST = (-.109, -.299, 0.)
CHANNEL = .006


def finishes():
    material("Polished boxwood", (.176, .062, .021), .35)
    material("Handle band", (.5, .383, .196), .27, .54)


def make(name, inlay, a, b, parent=None):
    """The rig binds each gold band separately. Static instances move with the shaft."""
    if not math.isclose(math.dist(a, b), LENGTH, abs_tol=1.e-6):
        raise ValueError(f"{name} does not fit the hand")
    wood = tube(name, [a, a * .83 + b * .17, b], [.004, .0036, .0021], "Polished boxwood", parent, 16)
    for j, t in enumerate(INLAYS):
        tube(f"{inlay}_{j}", [a + (b - a) * r for r in (t, t + .013)], .0041, "Handle band",
             None if parent is None else wood, 16)
    return wood


def cradle(meal):
    """Two shallow saddles and upturned ears. The foot is flat on the wood."""
    material("Chopstick porcelain", (.346, .547, .501), .246)
    vertices, faces = [], []
    n = 11
    for row in range(49):
        y = (row - 24) * .001
        edge = (y / .024) ** 4
        width = .0081 - .0016 * edge
        level = .0063 + .0062 * edge + .00152 * (1 - math.exp(-((abs(y) - CHANNEL) / .0048) ** 2))
        for x, z in ((-.65, 0.), (-.91, .00058), (-1, .002), (-.98, level - .00156),
                     (-.75, level - .00032), (0, level), (.75, level - .00032),
                     (.98, level - .00156), (1, .002), (.91, .00058), (.65, 0.)):
            vertices.append((width * x, y, z))
        if row:
            for i in range(n):
                a, b = (row - 1) * n + i, (row - 1) * n + (i + 1) % n
                faces.append((a, b, b + n, a + n))
    faces.extend((tuple(reversed(range(n))), tuple(range(len(vertices) - n, len(vertices)))))
    obj = mesh("Chopstick rest", vertices, faces, "Chopstick porcelain", meal, loc=REST, smooth=True)
    for cap in obj.data.polygons[-2:]:
        cap.use_smooth = False


def lay(meal):
    cradle(meal)
    sticks = empty("MealChopsticks", (-.28, REST[1], .004124), meal)
    # The back end bears on the wood. Allow for the taper where each shaft rests in its saddle.
    axis = Vector((1., 0., .02952)).normalized()
    for index, y in enumerate((-CHANNEL, CHANNEL)):
        start = Vector((0., y, 0.))
        make("Chopstick", f"Gilt ferrule {index}", start, start + LENGTH * axis, sticks)
