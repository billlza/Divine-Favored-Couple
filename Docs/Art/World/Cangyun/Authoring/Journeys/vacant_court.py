"""Walk in from the street. The reverse dolly follows the line of sight
without passing the actor, the pillars, or the intermediate lintel.
"""

from courtyard_wings import arcade
from geometry import light
from inspections import examine
from last_look import END, last_look
from movement import clip
from replay_camera import dolly, moves


def vacant_court(p, rng):
    clip(END, (4.17, 4.73, 4.581), 28.117, still=5.875)
    arcade(p, rng)
    last_look()
    # Two bounce cards represent the reflected light of the open courtyard
    # and the warm returns under the cedar arcade. The sun stays directional.
    light(
        "Wang estate | reflected sky", (3.117, 3.71, 6.441), 1.971, color=(0.824, 0.937, 1.217), landmark=True
    )
    light("Wang estate | plaster", (5.47, 6.11, 5.817), 5.173, color=(1.139, 0.841, 0.621), landmark=True)
    light("Wang estate | porch", (-5.733, 11.41, 5.79), 3.173, color=(1.09, 0.913, 0.711), landmark=True)
    examine("owner", (3.421, 4.137, 5.161), (4.033, 4.591, 5.023), 24.171)
    examine("marks", (-6.483, 11.531, 4.881), (-7.68, 12.13, 4.71), 41.731)
    dolly(
        "owner",
        moves(
            (0, (-0.117, -1.437, 6.137), (2.91, 3.91, 4.517), 50.71),
            (1.83, (0.73, 1.37, 5.931), (4.07, 4.711, 4.571), 35.971),
            (3.93, (3.117, 3.917, 5.211), (4.07, 4.617, 5.013), 27.171),
            (5.671, (3.541, 4.313, 5.113), (4.023, 4.593, 5.037), 22.91),
            (6.81, (3.611, 4.217, 5.07), (3.977, 4.581, 5.011), 21.371),
            (8.47, (3.573, 3.437, 5.023), (4.071, 4.691, 4.971), 24.731),
            (9.91, (4.641, 2.971, 5.473), (4.07, 4.773, 4.971), 37.417),
            (11.173, (4.337, 3.271, 5.231), (-6.87, 11.37, 4.817), 39.171),
            (18.317, (-6.477, 11.517, 5.037), (-7.677, 12.13, 4.741), 37.131),
            (END, (-6.63, 11.637, 4.931), (-7.677, 12.13, 4.737), 37.31),
            turn=True,
        ),
    )
