"""The same needlework desk in daylight. One pan leads from the two
speakers to the green thread, then to the much smaller mark above it.
"""

from craft import column, roof, stone_lamp
from embroidered_reply import END, ask_again
from embroidery_desk import desk
from garden import blades, flowers, tree
from geometry import Model
from inspections import examine
from movement import clip
from needle_light import FLOOR, HEIGHT, court
from replay_camera import dolly, moves
from silk_pattern import folded_gift
from terraces import dais


def walk(p, rng):
    m = Model("Pattern | approach")
    bed = next(iter(p.islands.values()))
    x, y = dais(m, bed, HEIGHT, FLOOR, key="fern")
    for s in (-1, 1):
        d = y + 2.83 * s
        for u in (x - 1.317, x + 1.317):
            column(m, u, d, FLOOR, 2.91, radius=0.073, timber="walnut")
        stone_lamp(m, x, d + 0.779 * s, FLOOR, size=0.71)
    roof(m, (x, y, FLOOR + 2.97), 4.31, 7.113, 0.97, frame="walnut", accent="ebony")
    for d in (-1.17, 1.917):
        tree(m, (x + 0.43 * d, y + d, FLOOR), 2.31, rng, species="peach", fine=True)
    for j in range(27):
        pos = (x + rng.uniform(-1.33, 1.33), y + rng.uniform(-3.97, 3.97), FLOOR + 0.017)
        if j % 2:
            flowers(m, pos, rng, heads=7)
        else:
            blades(m, pos, 0.391, rng, stems=17)
    m.build()


def follow():
    ask = ((4.117, 14.591, 3.49), (4.757, 15.637, 3.477), 21.37)
    green = ((4.253, 15.171, 3.083), (4.417, 14.491, 2.77), 26.31)
    lower = ((4.583, 14.437, 3.411), (4.131, 13.341, 3.417), 21.73)
    reply = ((4.283, 14.317, 3.279), (4.133, 13.371, 3.407), 21.17)
    shell = ((4.347, 15.047, 3.073), (4.417, 14.491, 2.771), 19.17)
    agree = ((4.043, 14.717, 3.391), (4.771, 15.661, 3.461), 21.917)
    red = ((4.443, 14.891, 3.149), (4.437, 14.433, 2.891), 15.37)
    glance = ((4.271, 14.631, 3.397), (4.763, 15.641, 3.491), 22.917)
    for note, lens in (("ask", ask), ("green", green), ("lower", lower), ("reply", reply),
                       ("shell", shell), ("agree", agree), ("red", red), ("glance", glance)):
        examine(note, *lens)
    dolly("ask", moves(
        (0, (2.313, 14.713, 3.71), (4.487, 14.531, 3.071), 51.37),
        (1.413, *ask),
        (2.19, (3.853, 14.743, 3.471), (4.737, 15.591, 3.413), 27.31),
        # Retreat beyond the end of the table for both reversals. A pan
        # from inside the pair would pass over the open garden.
        (2.957, (2.871, 15.313, 3.451), (4.537, 15.027, 3.073), 44.13),
        (3.713, *green),
        (4.213, (4.191, 15.167, 3.13), (4.417, 14.47, 2.803), 22.137),
        (4.903, (4.037, 14.931, 3.217), (4.237, 13.877, 3.17), 39.71),
        (5.613, *lower),
        (6.817, *reply),
        (7.813, (4.793, 14.173, 3.243), (4.141, 13.367, 3.413), 17.417),
        (8.597, (4.853, 14.717, 3.281), (4.287, 13.947, 3.093), 39.11),
        (9.39, *shell),
        (10.013, (4.211, 15.093, 3.031), (4.417, 14.471, 2.811), 21.113),
        (10.873, (3.037, 15.421, 3.511), (4.563, 15.053, 3.051), 42.31),
        (11.731, *agree),
        (12.913, (4.217, 14.813, 3.473), (4.747, 15.637, 3.47), 20.37),
        (13.713, (3.073, 15.337, 3.57), (4.557, 14.981, 3.097), 41.731),
        (14.571, *red),
        (15.31, (4.317, 14.961, 3.117), (4.41, 14.453, 2.847), 20.371),
        (16.057, (3.053, 15.417, 3.591), (4.573, 15.072, 3.137), 41.37),
        (16.817, *glance),
        (17.171, (4.017, 14.47, 3.347), (4.717, 15.631, 3.473), 24.71),
        (17.931, (2.513, 14.471, 3.417), (4.377, 14.473, 3.317), 47.131),
        (18.773, (3.497, 14.117, 3.391), (4.143, 13.357, 3.421), 23.917),
        (END, (2.313, 14.073, 3.63), (4.473, 14.531, 3.117), 56.17),
    ))


def stitched_turtle(p, rng):
    clip(END, (4.413, 14.431, 3.123), 4.13, still=0)
    court(p, rng, planting=(0.371, 3.517))
    walk(p, rng)
    desk()
    folded_gift()
    ask_again()
    follow()
