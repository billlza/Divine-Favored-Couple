"""The startled orchid and the first volume of the Heavenly Demon Art."""

from cultivation import CENTRE, SECOND, cultivation
from inspections import examine
from movement import clip
from orchid import END
from orchid_garden import chamber, court
from orchid_lift import actor
from orchid_timber import braces, nursery, screens
from replay_camera import dolly, moves


def lenses():
    examine("roots", (3.417, -8.079, 6.879), (4.267, -8.711, 6.941), 31.713)
    examine("aside", (3.261, -7.741, 6.691), (4.117, -8.329, 6.564), 34.071)
    examine("soul", (2.531, 28.417, 7.696), (4.6205, 30.3895, 7.486), 21.174)
    examine("cocoon", (2.817, 32.119, 7.463), CENTRE, 46.311)
    dolly(
        "roots",
        moves(
            (0, (2.687, -9.437, 7.181), (4.387, -8.643, 6.876), 37.11),
            (1.861, (3.251, -9.037, 6.994), (4.281, -8.706, 6.711), 31.27),
            (2.497, (3.317, -8.913, 6.821), (4.273, -8.709, 6.669), 33.17),
            (3.117, (3.317, -8.721, 6.791), (4.271, -8.711, 6.917), 35.63),
            (4.167, (3.438, -8.339, 6.789), (4.243, -8.674, 6.921), 32.31),
            (5.671, (3.291, -8.069, 6.773), (4.08, -8.338, 6.866), 39.74),
            (6.571, (3.214, -7.913, 6.617), (4.079, -8.337, 6.614), 41.31),
            (7.343, (3.261, -7.739, 6.653), (4.079, -8.337, 6.577), 34.81),
            (SECOND, (3.441, -7.681, 6.617), (4.091, -8.337, 6.529), 26.371),
            turn=True,
        ),
        span=(0, SECOND),
    )
    start = ((3.713, 30.223, 7.894), (5.413, 31.047, 7.617), 26.313)
    dolly(
        "cocoon",
        moves(
            (0, *start),
            (SECOND, *start),
            (10.731, (4.263, 30.861, 7.718), (5.393, 31.04, 7.543), 23.71),
            (11.517, (4.194, 31.531, 7.693), (5.371, 31.039, 7.434), 34.77),
            (12.791, (3.673, 32.419, 7.75), (5.314, 31.062, 7.371), 38.13),
            (15.713, (2.541, 31.843, 7.426), CENTRE, 42.417),
            (17.931, (2.181, 30.341, 7.394), CENTRE, 43.591),
            (END, (1.429, 28.017, 7.796), CENTRE, 41.63),
            turn=True,
        ),
        span=(SECOND, END),
    )


def soul_bloom(p, rng):
    clip(END, CENTRE, 57, still=3 + 14 / 24)
    court(p, rng)
    chamber()
    actor(rng)
    cultivation(rng)
    braces()
    nursery(rng)
    screens(rng)
    lenses()
