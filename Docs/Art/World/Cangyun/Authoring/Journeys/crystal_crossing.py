"""The packed ball disappears only for the passage between worlds.
Each side of the transfer has one continuous camera and the same clock.
"""

from inspections import examine
from meditation import ROOM, stillness
from movement import clip
from one_use import screen
from pocket import END, deposit
from quiet_room import chamber
from quiet_visit import return_visit
from replay_camera import dolly, moves
from roof_study import night
from threshold_grove import headland

BRIDGE = 9.5


def glass():
    held = ((4.397, 5.791, 14.517), (4.927, 6.276, 14.484), 19.97)
    land = ((4.241, 5.883, 14.311), (4.81, 6.154, 14.127), 22.171)
    packed = screen(-0.021, 0.259, 0.537, 23.117)
    examine("orb", *held)
    examine("glass", *land)
    examine("pocket", *packed)
    dolly(
        "glass",
        moves(
            (0, (4.117, 4.591, 14.637), (4.791, 6.371, 14.417), 38.17),
            (1.173, (5.137, 5.631, 14.783), (4.769, 6.517, 14.631), 23.417),
            (2.171, (5.37, 5.771, 14.571), (4.861, 6.254, 14.526), 21.717),
            (3.037, (4.827, 5.717, 14.477), (4.85, 6.235, 14.481), 17.147),
            (4.117, (4.343, 5.771, 14.499), (4.831, 6.171, 14.353), 28.713),
            (4.971, (4.151, 6.13, 14.311), (4.81, 6.154, 14.209), 30.117),
            (5.937, (4.137, 6.391, 14.211), (4.81, 6.154, 14.143), 25.917),
            (6.53, (4.241, 6.271, 14.219), (4.81, 6.154, 14.122), 22.171),
            (6.797, (4.281, 6.271, 14.251), (4.81, 6.154, 14.113), 22.41),
            (7.637, *packed),
            (8.273, *packed),
            (BRIDGE, (4.071, 6.731, 14.771), (4.817, 6.291, 14.219), 41.113),
            turn=True,
        ),
        span=(0, BRIDGE),
    )


def visit():
    wide = ((2.031, 105.147, 20.411), (3.817, 106.517, 20.081), 39.917)
    gift = ((2.927, 106.107, 20.397), (3.437, 106.471, 20.207), 22.917)
    cloth = ((4.183, ROOM - 0.153, 19.667), (5.931, ROOM, 19.597), 39.713)
    face = ((4.913, ROOM - 0.217, 19.801), (5.917, ROOM, 19.867), 23.73)
    pull = ((3.551, 104.957, 20.291), (4.017, 105.479, 20.137), 29.117)
    answer = ((3.103, 102.951, 20.437), (3.561, 103.55, 20.43), 24.417)
    examine("again", *gift)
    examine("quiet", *cloth)
    examine("shut", *pull)
    examine("waiting", *answer)
    dolly(
        "again",
        moves(
            (0, *wide),
            (BRIDGE, *wide),
            (10.391, (2.831, 105.993, 20.291), (3.367, 106.517, 20.129), 25.171),
            (10.997, *gift),
            (11.937, *cloth),
            (12.547, *face),
            (13.037, (4.91, ROOM + 0.021, 19.793), (5.917, ROOM, 19.867), 20.117),
            (13.511, (4.39, ROOM - 0.073, 19.793), (5.917, ROOM, 19.803), 34.317),
            # Pull back through the opening. Let the hand and door enter
            # the moving frame before the gaze leaves the seated figure.
            (13.997, (3.543, 105.691, 20.063), (4.717, 106.69, 19.971), 48.317),
            (14.547, (3.207, 105.357, 20.271), (4.011, 106.311, 20.103), 32.117),
            (15.027, (3.439, 105.081, 20.218), (3.993, 105.913, 20.117), 24.11),
            (15.71, *pull),
            (16.617, (2.43, 104.31, 20.117), (3.673, 105.53, 19.817), 41.117),
            (17.617, (1.857, 103.031, 20.131), (3.57, 104.481, 19.917), 43.731),
            (18.371, (1.743, 103.027, 20.237), (3.673, 103.157, 20.207), 41.73),
            (19.173, *answer),
            (19.73, (3.097, 102.941, 20.387), (3.561, 103.53, 20.413), 23.113),
            (END, (2.967, 102.817, 20.391), (3.53, 103.473, 20.371), 27.37),
            turn=True,
        ),
        span=(BRIDGE, END),
    )


def crystal_crossing(p, rng):
    clip(END, (4.53, 56.117, 17.53), 56.91, still=0)
    night(p, threshold=True)
    headland(p)
    chamber()
    deposit()
    return_visit()
    stillness(END)
    glass()
    visit()
