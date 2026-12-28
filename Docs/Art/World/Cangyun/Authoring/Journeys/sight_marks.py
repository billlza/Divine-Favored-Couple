"""Witnesses under the pillar. All coordinates are in Blender metres."""

from mathutils import Vector
from movement import FPS

Z = 19.21
QINGRAN = Vector((4.257, 1.437, Z))
CHEN = Vector((4.371, -1.717, Z - 0.00271))
PILLAR = Vector((9.717, -0.13, Z))
BENEFICIARIES = ((7.17, -2.317), (6.317, -0.077), (7.33, 2.133))
FIRST, SECOND, END = 7.25, 13.75, 20.0
CLOCK = tuple(i / FPS for i in range(round(END * FPS) + 1))
