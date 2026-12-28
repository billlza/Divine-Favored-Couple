"""Positions and moments shared by the participants and the auction camera."""

from company import gaze_at
from mathutils import Vector
from movement import FPS

LEVEL = 17.37
CHEN = Vector((4.337, -1.137, LEVEL - 0.00271))
DEBIAO = Vector((3.771, 2.053, LEVEL - 0.00571))
BIDDER = Vector((6.113, 1.219, LEVEL - 0.00271))
TURN = gaze_at(*CHEN.xy, DEBIAO)
PAUSE = 7.5
END = 20
CLOCK = tuple(i / FPS for i in range(round(END * FPS) + 1))
ZERO = (0.0, 0.0, 0.0)
WIPE = (8.911, 9.817)
POINT = (11.731, 13.193)
