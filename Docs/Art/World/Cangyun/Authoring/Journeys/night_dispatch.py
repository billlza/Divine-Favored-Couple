"""Two views of the same night. The camera never jumps from the bridge
to a second map. It follows the messenger through the gap between towers.
"""

from city_link import crossing
from dispatch_cast import DECK, END, RIDER, reflection, transmission
from inspections import examine
from movement import clip
from replay_camera import dolly, moves


def studies():
    ponder = ((4.417, -3.917, 30.471), (3.67, -3.43, 30.23), 29.737)
    street = ((1.337, -5.117, 30.791), (6.431, -2.917, 30.0), 47.31)
    arrive = ((3.231, -2.817, 31.171), (8.71, -7.71, 32.571), 47.731)
    wind = ((6.03, 1.173, 31.173), (8.713, 0.071, 31.73), 47.137)
    signal = ((8.087, 0.537, 33.11), (8.646, 0.079, 32.755), 26.731)
    listen = ((9.547, 0.621, 32.891), (8.673, -0.037, 32.793), 25.131)
    sky = ((4.717, 5.813, 30.731), (9.417, 14.117, 32.317), 43.137)
    for key, lens, mount in (
        ("ponder", ponder, None), ("street", street, None),
        ("pass", ((4.813, 3.113, 31.03), (8.713, 0.0, 31.913), 31.137), "Courier | bank"),
        ("wind", wind, "Courier | bank"), ("signal", signal, RIDER + " | arm +1 | wrist"),
        ("listen", listen, RIDER + " | neck"), ("sky", sky, None),
    ):
        examine(key, *lens, mount=mount)
    dolly("pass", moves(
        (0.0, (3.917, -5.917, 30.813), (3.537, -3.473, 30.137), 39.13),
        (1.531, *ponder),
        (2.873, (4.917, -2.717, 30.371), (3.617, -3.47, 30.217), 34.17),
        (4.231, (3.131, -1.317, 30.917), (3.873, -3.917, 30.137), 53.731),
        (5.617, *arrive),
        (6.917, (5.17, -1.137, 31.33), (8.317, -4.471, 32.37), 41.317),
        (8.071, (6.973, -0.37, 32.713), (8.317, -1.973, 32.697), 31.113),
        (9.073, (7.83, -0.337, 32.913), (8.417, -0.811, 32.617), 27.131),
        (10.0, *signal),
        (10.937, (8.273, 1.917, 33.217), (8.931, 1.227, 32.861), 29.37),
        (11.917, (8.217, 3.237, 33.317), (9.337, 2.437, 33.117), 27.731),
        (13.173, (7.371, 4.337, 32.813), (9.771, 4.671, 32.813), 41.717),
        (14.371, (7.317, 5.417, 31.973), (9.917, 7.713, 32.33), 40.317),
        (15.771, (6.717, 6.117, 32.171), (10.13, 13.131, 32.973), 32.117),
        (17.417, (4.17, 7.713, 31.871), (10.71, 21.83, 34.13), 33.131),
        (END, (2.317, 9.931, 31.13), (17.817, 47.731, 37.137), 29.93),
        turn=True,
    ))


def night_dispatch(p, rng):
    clip(END, (6.317, -0.37, DECK + 2.604), 67.131, still=10)
    crossing()
    reflection()
    transmission()
    studies()
