"""Arrival above the ridge and the walk through the grass to the empty hut."""

from geometry import light
from inspections import examine
from mathutils import Vector
from movement import clip
from replay_camera import dolly, moves
from summit_airframe import END, GROUND, PARKED, arrival, transport
from summit_cottage import cottage, single_flag
from summit_crew import passengers
from summit_range import mountain


def cameras():
    examine("flight", (-2.417, -12.71, 35.017), (2.071, -7.061, 34.69), 36.731)
    examine("colour", (-1.981, -0.773, 35.16), (-4.913, 3.121, 37.723), 36.419)
    examine("entrance", (1.171, 5.421, 34.343), (4.793, 8.631, 34.231), 46.47)
    examine("nothing", (0.397, 10.941, 34.917), (4.513, 12.913, 34.62), 59.317)

    approach = moves(
        (0, (-4.317, -15.697, 38.071), (0.0, 0.0, 0.0), 13.931),
        (2.271, (-3.171, -14.131, 36.817), (0.0, 0.0, 0.0), 19.31),
        (3.81, (-2.951, -11.917, 35.161), (0.0, 0.0, 0.0), 31.671),
        (5.917, (-2.317, -8.381, 34.261), (0.0, 0.0, 0.0), 44.693),
        (8, (-1.913, -5.927, 34.011), (0.0, 0.0, 0.0), 44.971),
    )

    def follow(t, scene):
        eye, _, lens = approach(t, scene)
        delta, _ = arrival(t)
        focus = PARKED + Vector(delta) + Vector((0.913, 0, 1.319))
        return eye, focus, lens

    dolly("flight", follow, span=(0, 8))
    first = ((2.443, 0.131, 34.46), (4.751, -2.881, 34.146), 39.79)
    dolly(
        "entrance",
        moves(
            (0, *first),
            (8, *first),
            (8.611, (2.751, 0.417, 34.217), (4.719, -2.841, 34.173), 37.61),
            (9.447, (3.014, 1.411, 33.831), (4.741, -2.171, 33.931), 34.173),
            (11.821, (2.037, 3.053, 34.317), (4.934, 1.31, 34.13), 35.219),
            (13.071, (0.313, 4.771, 34.711), (4.97, 3.414, 34.31), 37.91),
            (14.129, (-0.671, 5.413, 34.317), (4.971, 4.697, 34.441), 41.33),
            (15.773, (1.447, 5.971, 34.517), (4.614, 7.13, 34.171), 47.491),
            (17.514, (3.914, 7.431, 34.617), (4.471, 9.041, 34.317), 56.911),
            (19.439, (4.031, 10.717, 34.703), (4.417, 11.931, 34.413), 62.41),
            (END, (3.614, 11.117, 34.681), (4.93, 13.649, 34.737), 65.171),
            turn=True,
        ),
        span=(8, END),
    )


def summit_post(p, rng):
    clip(END, PARKED, 66, still=6.75)
    mountain(p, rng)
    cottage(rng)
    single_flag()
    body = transport()
    passengers(body, rng)
    light(
        "Summit | open doorway", (4.173, 8.61, GROUND + 2.717), 5.731, color=(0.913, 0.847, 0.714), landmark=True
    )
    light("Summit | grass fill", (4.873, -1.61, GROUND + 2.411), 3.171, color=(0.861, 0.943, 1.027), landmark=True)
    cameras()
