"""A single dolly through the gap holds the lookout and the seal in
the same geography. The middle of the descent follows her eye line.
"""

import bpy

from cloud_players import END, cast
from cloud_seal import mark
from cloud_valley import landscape
from inspections import examine
from movement import clip
from replay_camera import dolly, moves


def studies():
    examine("smile", (4.917, -1.837, 25.063), (4.335, -2.153, 25.601), 21.31)
    examine("below", (5.731, -0.173, 25.411), (9.731, 1.317, 19.617), 65.311)
    examine("seal", (7.117, 5.917, 24.831), (9.831, 1.713, 18.73), 69.113)
    dolly(
        "below",
        moves(
            (0, (1.113, 0.67, 26.93), (4.813, -1.717, 25.171), 44.31),
            (1.813, (3.971, -0.641, 25.513), (4.171, -2.113, 25.449), 32.117),
            (3.731, (4.917, -1.837, 25.063), (4.335, -2.153, 25.601), 21.31),
            (4.79, (5.167, -3.213, 25.43), (4.271, -2.113, 25.451), 34.131),
            (5.63, (4.517, -4.087, 26.171), (4.57, -1.811, 25.331), 45.0),
            (6.87, (5.937, -3.617, 25.987), (9.417, 1.117, 19.931), 63.31),
            (8.37, (6.131, -2.391, 23.917), (9.83, 1.717, 19.141), 69.31),
            (10.437, (7.437, -0.137, 20.967), (9.713, 1.637, 19.617), 43.37),
            (11.713, (8.913, 1.031, 21.263), (9.861, 1.697, 20.071), 24.117),
            (13.31, (7.97, 3.013, 21.611), (9.673, 1.617, 19.517), 47.371),
            (16, (6.937, 4.417, 26.617), (9.771, 1.71, 18.913), 61.117),
            turn=True,
        ),
    )


def immortal_array(p, rng):
    clip(END, (7.417, -0.03, 21.613), 14.171, still=0.747)
    bpy.context.scene["mist_bank"] = [-13.7, 18.1, 7.31, 0.057]
    # The upper ledge stays in the clear. Only the downward look passes into fog.
    bpy.context.scene["mist_ceiling"] = [20.71, 23.837]
    landscape(p, rng)
    cast()
    mark()
    studies()
