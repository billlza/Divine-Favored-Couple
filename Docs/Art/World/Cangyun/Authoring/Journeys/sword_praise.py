"""Stay on the same forecourt after the visitors leave.

Move in from the path, wait for the pause between the two sentences
to look at Chen, and return to the eyes for Qingran's question.
"""

from inspections import examine
from movement import clip
from praise_pose import END, asking
from rain_apron import courtyard
from replay_camera import dolly, moves


def studies():
    pair = ((1.171, -43.117, 6.491), (3.973, -42.413, 6.271), 43.917)
    sway = ((3.417, -42.831, 6.583), (3.903, -41.411, 6.583), 33.71)
    explain = ((4.273, -42.637, 6.931), (4.037, -41.383, 6.791), 18.137)
    wait = ((3.783, -42.211, 6.873), (4.117, -43.391, 6.777), 19.13)
    ask = ((4.171, -42.591, 6.913), (4.013, -41.433, 6.787), 17.93)
    still = ((5.831, -42.131, 6.473), (4.031, -42.371, 6.417), 48.73)
    for note, lens in (("pair", pair), ("sway", sway), ("explain", explain),
                       ("wait", wait), ("ask", ask), ("still", still)):
        examine(note, *lens)
    lens = moves(
        (0, (2.271, -46.713, 6.131), (3.93, -42.471, 6.217), 39.11),
        (2.717, *pair),
        (3.417, (1.837, -43.071, 6.317), (3.971, -41.673, 6.471), 39.713),
        (4.831, *sway),
        (5.913, (3.913, -42.713, 6.777), (3.971, -41.413, 6.781), 21.771),
        (7.317, *explain),
        (8.213, (4.717, -42.471, 6.871), (4.013, -41.371, 6.751), 23.131),
        (9.037, (5.971, -42.361, 6.897), (4.021, -42.431, 6.631), 47.31),
        (9.891, (4.917, -42.313, 6.753), (4.173, -43.453, 6.791), 26.137),
        (10.531, (4.771, -42.237, 6.891), (4.131, -43.427, 6.77), 23.31),
        (11.373, (5.831, -42.377, 6.741), (4.031, -42.317, 6.751), 47.37),
        (12.217, (4.71, -42.731, 6.871), (3.937, -41.391, 6.731), 27.73),
        (13.713, *ask),
        (15.131, (3.831, -42.493, 6.913), (4.011, -41.413, 6.791), 16.917),
        (16.741, (4.417, -42.691, 6.831), (3.97, -41.393, 6.691), 30.31),
        (18.713, *still),
        (END, (6.317, -41.731, 6.491), (4.117, -42.573, 6.191), 49.171),
    )
    dolly("pair", lens)


def sword_praise(p, rng):
    clip(END, (4.037, -42.413, 6.311), 7.71, still=0)
    courtyard()
    asking()
    studies()
