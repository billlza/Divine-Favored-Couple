"""Five minutes earlier. One clock for the terrace, the cup and the fight."""

from abandoned_site import sightline, yard
from alley_spear import END, advance
from inspections import examine
from movement import clip
from replay_camera import dolly, moves
from roof_wine import LEVEL, drinking, spectators
from spear_enemy import brace


def see():
    earlier = ((3.113, 8.817, 6.417), (8.973, 10.31, 1.417), 36.13)
    eye = ((2.104, 10.771, 6.691), (1.005, 11.431, 6.565), 19.71)
    drink = ((2.162, 8.813, 6.615), (1.462, 9.313, 6.551), 19.171)
    sect = ((2.258, 9.891, 6.649), (1.462, 9.387, 6.585), 23.173)
    step = ((5.471, 8.717, 2.971), (9.0, 11.171, 1.317), 27.73)
    sweep = ((6.817, 10.731, 1.537), (9.313, 11.817, 1.319), 44.73)
    back = ((6.013, 12.47, 1.917), (9.171, 10.71, 1.331), 34.171)
    for note, lens in (
        ("earlier", earlier),
        ("eye", eye),
        ("drink", drink),
        ("sect", sect),
        ("advance", step),
        ("sweep", sweep),
        ("returning", back),
    ):
        examine(note, *lens)
    # Look over the parapet before passing back between the observers.
    # Keep the guest and Ren on the same side of the line of action.
    dolly(
        "earlier",
        moves(
            (0.0, (2.917, 9.817, 6.537), (9.031, 10.913, 1.437), 28.717),
            (1.41, (0.137, 10.531, 7.737), (8.971, 10.73, 1.471), 53.171),
            (2.47, (-0.196, 10.437, 6.709), (1.052, 11.317, 6.529), 37.171),
            (3.313, (0.945, 10.117, 6.649), (1.002, 11.417, 6.549), 27.13),
            (4.217, *eye[:2], 40.117),
            (4.971, (2.762, 10.137, 6.708), (1.245, 10.413, 6.411), 62.717),
            (5.713, (2.358, 10.31, 6.648), (1.404, 9.417, 6.448), 41.417),
            (6.617, (2.538, 9.217, 6.508), (1.562, 9.317, 6.309), 37.31),
            (7.713, *drink),
            (8.713, (2.158, 8.637, 6.708), (1.484, 9.31, 6.597), 18.071),
            (9.513, (1.162, 8.071, 6.615), (1.458, 9.317, 6.509), 27.31),
            (10.131, (0.358, 8.673, 6.669), (1.428, 9.313, 6.509), 38.71),
            (10.817, (0.462, 9.031, 7.408), (1.975, 9.473, 6.348), 53.117),
            (12.292, (2.917, 9.617, 6.771), (9.137, 11.717, 1.317), 34.71),
            (14.777, (4.917, 10.113, 4.117), (9.371, 11.837, 1.371), 35.13),
            (16.317, (6.71, 11.371, 2.131), (9.371, 11.957, 1.33), 45.37),
            (17.131, *sweep),
            (18.107, *back),
            (20.0, (5.317, 12.717, 4.417), (9.413, 11.131, 1.171), 44.71),
            turn=True,
        ),
    )


def roof_watch(p, rng):
    clip(END, (1.413, 9.31, 4.317), 19.0, still=0)
    yard()
    sightline(p, LEVEL, rng)
    advance()
    brace()
    drinking()
    spectators()
    see()
