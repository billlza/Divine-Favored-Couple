"""The local Y axis points away from the offered blade."""

from mathutils import Vector
from movement import FPS

Z = 15.13
BASE = Vector((5.213, 0.771, Z))
YAW = -0.733
PAUSE = 8.5
END = 20.0
CLOCK = tuple(i / FPS for i in range(round(END * FPS) + 1))
SEAL = (1.917, 3.217)
WAKE = (8.59, 8.773)
RAISE = 10.713
DESCENT = 11.79
KNEES = 13.917
FOLD = (14.337, 16.311, 17.361, 19.317)
RACK = Vector((0.0, -0.477, 1.071))
COAT = "nightWool"
TRIM = "bronze"
