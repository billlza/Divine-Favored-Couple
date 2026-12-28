"""A private answer in an open gallery. One moving camera throughout."""

from geometry import light
from inspections import examine
from quiet_cast import END, cast
from quiet_pond import LEVEL, water
from quiet_shore import banks
from quiet_veranda import shelves, veranda
from replay_camera import dolly, moves


def quiet_reply(p, rng):
    shelves(p, rng)
    veranda(p, rng)
    cast()
    water(END)
    banks(LEVEL)
    light("Veranda | reflected skylight", (3.073, 6.341, 8.131), 0.87, color=(0.986, 0.937, 0.94), landmark=True)
    light("Veranda | reflection", (4.451, 7.113, 8.361), 0.861, color=(0.79, 0.87, 1.0), landmark=True)
    light("Veranda | lamplit gallery", (-2.17, -8.57, 9.231), 4.711, color=(1.0, 0.611, 0.284))
    examine("vine", (-0.831, -11.371, 8.031), (-2.447, -9.161, 9.317), 38.141)
    examine("reply", (3.393, 6.999, 7.994), (3.73, 6.179, 7.943), 24.731)
    examine("palm", (2.871, 6.313, 7.92), (3.831, 6.627, 7.87), 25.17)
    examine("pool", (3.077, 16.719, 7.747), (4.77, 17.19, 5.73), 54.097)
    dolly(
        "reply",
        moves(
            (0, (2.384, 6.211, 7.983), (3.79, 6.593, 7.867), 35.417),
            (1.283, (2.513, 6.931, 8.001), (3.78, 6.465, 7.881), 33.619),
            (2.067, (3.239, 7.017, 7.931), (3.717, 6.163, 7.931), 27.314),
            (3.331, (3.207, 7.047, 7.917), (3.736, 6.184, 7.931), 28.173),
            (4.187, (2.243, 6.527, 8.012), (3.831, 6.581, 7.819), 38.211),
            (5.731, (2.443, 6.17, 7.869), (3.823, 6.532, 7.802), 35.231),
            (7.041, (2.653, 6.113, 7.971), (3.847, 6.587, 7.839), 31.961),
            (8.713, (2.578, 6.617, 7.931), (3.829, 6.519, 7.764), 36.423),
            (END, (1.619, 7.011, 7.747), (3.817, 6.489, 7.484), 37.317),
            turn=True,
        ),
    )
