"""Return to the same fracture and practice racks after the tide."""

from random import Random

from concrete import break_wall
from inspections import examine
from movement import clip
from practice_lane import practice
from replay_camera import dolly, moves
from scent_cast import END, interrupted
from twin_manuals import rack


def studies():
    look = ((3.313, 7.971, 6.791), (4.37, 6.717, 6.537), 32.731)
    slips = ((3.971, 9.767, 6.913), (4.784, 10.541, 6.387), 41.131)
    question = ((3.47, 10.231, 6.771), (4.321, 9.819, 6.591), 24.711)
    closer = ((3.531, 10.317, 6.761), (4.321, 10.347, 6.573), 31.171)
    breath = ((3.847, 10.137, 6.577), (4.347, 10.303, 6.497), 25.531)
    hand = ((4.771, 9.831, 6.291), (5.291, 9.573, 6.031), 27.713)
    second = ((5.071, 10.671, 6.817), (5.471, 10.937, 6.347), 29.371)
    for key, lens in (
        ("look", look), ("slips", slips), ("question", question),
        ("closer", closer), ("breath", breath), ("hand", hand), ("second", second),
    ):
        examine(key, *lens)
    dolly("look", moves(
        (0.0, (1.213, 8.937, 7.371), (4.83, 8.913, 6.317), 53.73),
        (1.717, *look),
        (2.317, (3.613, 8.071, 6.871), (4.371, 6.831, 6.537), 31.13),
        (3.413, (2.631, 8.913, 7.171), (4.53, 9.117, 6.437), 61.73),
        (4.971, *slips),
        (6.171, (3.117, 10.131, 6.913), (4.83, 10.217, 6.511), 47.317),
        (7.037, *question),
        (8.137, *closer),
        (9.371, *breath),
        (10.717, (3.843, 10.413, 6.531), (4.347, 10.287, 6.497), 25.137),
        (11.37, (3.831, 10.737, 6.953), (4.961, 9.847, 6.357), 37.731),
        (12.613, *hand),
        (13.437, (4.897, 9.237, 6.131), (5.311, 9.517, 6.113), 31.13),
        (14.33, (4.931, 9.513, 6.737), (5.63, 9.671, 6.631), 24.137),
        (15.47, (4.811, 10.437, 6.961), (5.47, 10.631, 6.311), 36.173),
        (16.537, *second),
        (17.713, (4.417, 10.137, 7.157), (5.431, 11.117, 6.513), 41.131),
        (19.037, (2.713, 9.617, 7.417), (4.87, 10.271, 6.517), 51.917),
        (END, (1.31, 9.137, 7.537), (4.713, 10.237, 6.311), 41.731),
        turn=True,
    ))


def unfamiliar_jade(p, rng):
    clip(END, (4.37, 10.13, 6.27), 11.0, still=0)
    practice(p, Random("Cangyun.twin_manuals"), focus_wall=False)
    break_wall(settled=True)
    rack()
    interrupted()
    studies()
