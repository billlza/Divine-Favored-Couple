"""Windward stands where the player is close enough to see between the branches."""

from math import cos, sin

from mathutils import Vector

from cliff_pines import cliff_pine
from garden import blades
from stonework import boulder


def pine_group(m, centre, height, rng, count, *, ground, sign, verge=False):
    """Anchor each trunk on the undecorated slope rather than stacking trees
    on the stones or on other trees. Keep a window under the highest boughs.
    """
    x, y, z = centre
    phase = rng.uniform(0, 6.28)
    for i in range(count):
        angle = phase + i * 2.399
        distance = height * (i / count) ** 0.57 * 0.77
        tx, ty = x + distance * cos(angle), y + distance * sin(angle)
        contact = ground.ray_cast((tx, ty, z + height + 12.0), (0, 0, -1))[0]
        if contact is None:
            raise ValueError(f"Missing soil below pine at {tx:.3f}, {ty:.3f}")
        scale = height * rng.uniform(0.817, 1.17) * (1.0 - 0.43 * i / count)
        cliff_pine(m, contact, sign if i % 3 != 2 else -sign, scale, rng, verge=verge and i == 0)
        if i % 2 == 0:
            r = rng.uniform(0.17, 0.47)
            pebble = contact - Vector((0.073 * sign, 0, 0.31 * r))
            boulder(m, "moss" if i else "wet", pebble, (1.61 * r, 1.23 * r, r), rng, sides=8)
        if verge:
            blades(m, contact, 0.37 * scale / 5.0, rng, stems=11)
