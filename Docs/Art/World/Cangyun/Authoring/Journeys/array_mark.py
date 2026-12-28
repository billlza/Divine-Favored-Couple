"""The high shelf and the moving pair share one 24 Hz time line."""

from mathutils import Vector
from movement import FPS

Z = 18.67
END = 20.0
PAUSE = 12.5
TIME = tuple(i / FPS for i in range(1 + round(END * FPS)))
MARK = Vector((5.133, -1.487, Z))
QINGRAN = Vector((3.871, 0.433, Z))
CHEN = Vector((6.574, 0.311, Z))
LIN = Vector((5.116, -3.351, Z))
