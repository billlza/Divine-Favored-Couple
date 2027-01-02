"""Half an hour later, at the Agency table."""

from random import Random

from agency_hall import buildings
from inspections import examine
from movement import clip
from qingfeng_cast import END, praise, recipients
from qingfeng_table import table
from replay_camera import dolly, moves


def studies():
    welcome = ((1.137, 5.317, 7.417), (4.537, 6.31, 6.271), 43.73)
    admire = ((3.013, 6.331, 6.761), (3.637, 5.343, 6.627), 24.17)
    group = ((2.631, 5.737, 6.913), (4.831, 7.213, 6.517), 35.31)
    show = ((3.171, 6.213, 6.843), (3.891, 6.673, 6.431), 26.713)
    dose = ((3.501, 6.271, 6.589), (3.847, 6.596, 6.31), 17.713)
    cases = ((4.171, 5.371, 6.871), (5.317, 6.237, 6.137), 37.317)
    for note, lens in (
        ("welcome", welcome), ("praise", admire), ("guests", group),
        ("leave", show), ("medicine", dose), ("gifts", cases),
    ):
        examine(note, *lens)
    dolly("welcome", moves(
        (0.0, (0.731, 3.117, 7.871), (4.637, 6.617, 6.313), 47.131),
        (1.317, *welcome),
        (2.713, (2.477, 6.717, 6.743), (3.617, 5.393, 6.531), 31.713),
        (4.113, *admire),
        (5.313, (1.971, 6.137, 6.851), (3.731, 6.137, 6.413), 57.137),
        (6.517, *group),
        (7.83, (3.071, 6.013, 6.673), (3.697, 6.991, 6.659), 27.113),
        (9.113, (3.331, 5.937, 6.831), (4.717, 7.117, 6.571), 43.17),
        (10.33, (3.131, 6.117, 6.817), (3.831, 6.841, 6.417), 41.13),
        (11.873, *show),
        (13.717, *dose),
        (14.917, (3.571, 6.217, 6.557), (3.847, 6.593, 6.303), 19.13),
        (15.523, (3.137, 5.831, 6.873), (4.033, 6.513, 6.231), 37.137),
        (16.217, *cases),
        (16.919, (3.017, 6.073, 7.273), (4.147, 6.017, 6.373), 53.73),
        (17.531, (3.317, 6.317, 7.117), (3.613, 5.47, 6.453), 37.13),
        (18.317, (2.917, 6.31, 6.731), (3.637, 5.373, 6.437), 26.13),
        (END, (1.437, 6.371, 7.417), (4.617, 6.31, 6.37), 49.73),
    ))


def qingfeng_visit(p, rng):
    clip(END, (4.417, 6.271, 6.217), 14.31, still=0)
    buildings(p, Random("Cangyun.hunt_briefing"))
    table()
    praise()
    recipients()
    studies()
