"""The opening pair and the aerial confrontation share one mountain shelf."""

from mathutils import Vector
from movement import FPS

Z = 23.671
END = 20.0
PAUSE = 8.25
TIME = tuple(i / FPS for i in range(1 + round(END * FPS)))
QINGRAN = Vector((4.037, 1.513, Z))
CHEN = Vector((4.243, -0.43, Z))
STEPS = (32 / FPS, 2.5)
WALK = 0.937
CLOUD = Vector((20.781, 1.471, Z + 6.217))
