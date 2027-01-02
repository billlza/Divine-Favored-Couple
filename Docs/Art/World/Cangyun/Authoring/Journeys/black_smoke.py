"""The lesson gives way to a distracted practitioner by a different stove."""

from random import Random

from brief_chart import FLOOR
from concrete import break_wall
from failed_batch import END, X, Y, visitors
from furnace_bench import furnace
from inspections import examine
from movement import clip
from practice_lane import practice
from replay_camera import dolly, moves
from twin_manuals import rack
from weighing_station import balances


def studies():
    steam = ((3.21, 9.673, 6.831), (4.37, 10.13, 6.491), 47.17)
    stare = ((3.69, 10.417, 6.913), (4.49, 11.137, 6.637), 22.713)
    smoke = ((3.351, 9.77, 6.577), (4.37, 10.13, 6.543), 48.31)
    hurry = ((3.017, 10.113, 6.773), (4.417, 10.717, 6.41), 37.731)
    glance = ((3.341, 10.337, 6.731), (4.293, 9.731, 6.381), 40.137)
    words = ((3.713, 9.813, 6.861), (4.287, 9.331, 6.661), 23.131)
    tray = ((3.617, 10.073, 7.971), (4.37, 10.131, 6.197), 13.37)
    for note, lens in (
        ("steam", steam), ("stare", stare), ("smoke", smoke), ("catch", hurry),
        ("bend", glance), ("jest", words), ("dregs", tray),
    ):
        examine(note, *lens)
    dolly("steam", moves(
        (0, (1.417, 7.731, 7.517), (4.37, 10.131, 6.227), 47.13),
        (1.613, *steam),
        (2.671, (2.97, 10.71, 6.91), (4.47, 10.997, 6.61), 32.731),
        (3.317, *stare),
        (4.417, (3.717, 10.49, 6.767), (4.437, 10.89, 6.57), 27.731),
        (5.73, *smoke),
        (6.413, (3.041, 10.137, 6.451), (4.41, 10.573, 6.473), 42.713),
        (7.213, (3.513, 10.71, 6.811), (4.497, 11.113, 6.603), 32.713),
        (8.171, *hurry),
        (9.37, (2.571, 10.417, 7.311), (4.477, 10.53, 6.371), 46.731),
        (10.843, *glance),
        (11.73, (3.651, 10.03, 6.717), (4.171, 9.537, 6.473), 30.117),
        (12.571, (3.571, 9.797, 6.673), (4.217, 9.537, 6.47), 24.13),
        (14.137, *words),
        (15.713, (3.537, 9.713, 7.17), (4.37, 10.127, 6.33), 41.71),
        (17.237, *tray),
        (18.117, (3.513, 10.317, 7.537), (4.37, 10.113, 6.227), 19.317),
        (END, (1.971, 11.137, 7.131), (4.397, 10.073, 6.37), 44.713),
        turn=True,
    ))


def black_smoke(p, rng):
    clip(END, (X, Y, FLOOR + 1.311), 9.731, still=0)
    practice(p, Random("Cangyun.twin_manuals"), focus_wall=False)
    break_wall(settled=True)
    rack()
    furnace(X, Y, FLOOR, scorched=True)
    balances()
    visitors()
    studies()
