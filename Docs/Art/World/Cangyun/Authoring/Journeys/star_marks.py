"""Shared surveyed marks for the gilded plate, the viewer and the sky."""

from math import pi

from garment import smooth
from mathutils import Quaternion, Vector
from movement import FPS

GROUND = 24.19
END = 20
PAUSE = 13
CLOCK = tuple(i / FPS for i in range(END * FPS + 1))
ZERO = (0.0, 0.0, 0.0)
UP = Vector((0.0, 0.0, 1.0))
# Platform metres. Chen faces the opening between the two peaks.
CHEN = Vector((4.327, -0.151, GROUND - 0.00271))
WANG = Vector((3.271, 2.909, GROUND - 0.00571))
YAW = pi
PLATE = Vector((4.327, 0.379, 25.597))
TURNTABLE = Vector((4.327, 0.379, 26.867))
HORIZON = 1.917
RADIUS = 0.286


def rise(t):
    return smooth(0.861, 3.017, t) - smooth(11.17, 12.713, t)


def centre(t):
    amount = rise(t)
    return PLATE + Vector((0, -0.011, -0.247)) * (1.0 - amount)


def moon_phase(t):
    return Quaternion(UP, 3.731 * smooth(2.197, 10.71, t))
