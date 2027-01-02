"""A single move from the encroaching tide to the two people on the bridge."""

from inspections import examine
from movement import clip
from replay_camera import dolly, moves
from tide_city import HUNTERS, blocks, viaduct
from tide_spider import hunt
from tide_voices import END, exchange


def exchange_shots():
    tide = ((-8.73, 11.13, 9.83), (-13.571, 17.117, 3.173), 43.713)
    home = ((-10.331, 11.617, 6.317), (-12.4, 14.83, 3.071), 39.17)
    kin = ((-1.317, 11.131, 8.431), (3.647, 12.77, 7.537), 23.41)
    king = ((3.717, 14.213, 7.87), (4.677, 15.371, 7.681), 22.713)
    alone = ((3.137, 13.761, 7.87), (3.701, 12.831, 7.733), 23.417)
    why = ((4.017, 14.537, 7.811), (4.691, 15.341, 7.749), 21.137)
    silent = ((3.831, 13.941, 7.817), (3.691, 12.813, 7.73), 21.717)
    for note, lens in (
        ("tide", tide),
        ("home", home),
        ("kin", kin),
        ("king", king),
        ("alone", alone),
        ("why", why),
        ("silent", silent),
    ):
        examine(note, *lens)
    dolly(
        "tide",
        moves(
            (0.0, (-7.61, 10.41, 11.53), (-13.473, 18.31, 3.453), 61.113),
            (1.37, *tide),
            (3.423, *home),
            (4.731, (-8.713, 11.317, 8.413), (1.171, 14.17, 7.41), 51.37),
            (8.813, (0.017, 13.371, 8.417), (4.471, 14.837, 7.547), 36.37),
            (10.613, *king),
            (11.179, (3.137, 14.737, 7.841), (4.703, 15.373, 7.717), 34.71),
            (11.817, (2.107, 14.937, 7.911), (4.17, 14.11, 7.553), 53.31),
            (12.517, *alone[:2], 33.17),
            (13.391, (1.973, 14.87, 7.91), (4.231, 14.07, 7.533), 51.17),
            (14.293, (3.347, 13.73, 7.87), (3.713, 12.847, 7.73), 28.73),
            (15.273, (1.931, 14.817, 7.891), (4.19, 14.11, 7.417), 55.317),
            (16.431, *why[:2], 24.71),
            (17.457, (2.17, 14.971, 7.817), (4.211, 14.137, 7.471), 53.171),
            (18.617, *silent),
            (END, (1.791, 15.317, 8.931), (3.791, 13.173, 7.531), 41.17),
            turn=True,
        ),
    )


def black_tide(p, rng):
    clip(END, (-3.137, 13.317, 6.671), 30.0, still=0)
    viaduct(p, rng)
    blocks(p)
    for spider in HUNTERS:
        hunt(spider, END)
    exchange()
    exchange_shots()
