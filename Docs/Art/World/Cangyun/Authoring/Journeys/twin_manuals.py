"""Return to the fracture in the practice gallery. The teacher and
the learner stand further along the same uninterrupted window wall.
"""

from math import cos, sin

from mathutils import Vector

from concrete import break_wall
from geometry import Model, light
from inspections import examine
from movement import clip
from paired_slips import END, FLOOR, ORIGIN
from practice_lane import practice
from replay_camera import dolly, moves
from teach_lin import lessons


def stand(m, x, y, number):
    z = FLOOR + 0.137
    m.pole("ebony", (x, y, z), (x, y, z + 2.077), 0.031, sides=19)
    for k in range(11):
        m.hoop("brassThread", (x, y, z + 0.547 + k * 0.031), 0.031, 0.0043, sides=13)
    m.lathe(
        "silver",
        (x, y, z + 2.027),
        [
            (0.043, 0),
            (0.041, 0.147),
            (0.077, 0.217),
            (0.061, 0.271),
            (0.041, 0.343),
            (0.008, 0.531),
            (0.0011, 0.537),
        ],
        sides=23,
    )
    for k in range(23):
        a = 2.399 * k
        h = 0.17 + 0.017 * cos(k * 3.73 + number)
        m.cable(
            "vermillion",
            [
                (x + 0.031 * cos(a), y + 0.031 * sin(a), z + 2.03),
                (x + 0.091 * cos(a), y + 0.091 * sin(a), z + 1.973),
                (x + 0.093 * cos(a), y + 0.093 * sin(a), z + 1.93 - h),
            ],
            0.0071,
            end_radius=0.0017,
            sides=6,
        )


def rack():
    m = Model("Practice | lance stand")
    for j in range(2):
        x = 7.37
        y = 9.17 + j * 4.133
        for s in (-1, 1):
            m.box("walnut", (x, y + s * 1.471, FLOOR + 0.817), (0.23, 0.117, 1.631))
            m.box("iron", (x, y + s * 1.471, FLOOR + 0.061), (0.91, 0.213, 0.117))
            m.box("wheat", (x, y + s * 1.471, FLOOR + 1.537), (0.237, 0.131, 0.047))
        m.box("ebony", (x, y, FLOOR + 0.091), (0.37, 3.117, 0.113))
        m.box("walnut", (x + 0.091, y, FLOOR + 1.371), (0.113, 3.117, 0.171))
        for i in range(7):
            d = y + (i - 3) * 0.397
            stand(m, x, d, i + j * 7)
            m.hoop("bronze", (x, d, FLOOR + 1.377), 0.049, 0.013, sides=17)
    m.build()
    light(
        "Practice | high window",
        (4.737, 10.411, FLOOR + 2.973),
        2.917,
        color=(1.131, 1.093, 0.871),
        landmark=True,
    )
    light("Practice | jade", (3.713, 9.593, FLOOR + 1.931), 1.777, color=(0.731, 0.931, 1.137), landmark=True)


def twin_manuals(p, rng):
    clip(END, ORIGIN + Vector((0, 0, 1.211)), 5.713, still=14)
    practice(p, rng, focus_wall=False)
    break_wall(settled=True)
    rack()
    lessons()
    examine("pass", (3.873, 10.413, 6.441), (4.557, 10.441, 6.173), 31.731)
    examine("arts", (4.541, 9.971, 6.937), (4.573, 10.447, 6.21), 34.331)
    examine("accept", (4.111, 10.503, 6.571), (4.53, 10.113, 6.311), 33.317)
    examine("wave", (4.03, 10.137, 6.817), (4.507, 10.817, 6.587), 36.71)
    dolly(
        "pass",
        moves(
            (0, (1.673, 10.373, 6.737), (4.577, 10.51, 6.117), 47.137),
            (1.37, (3.413, 10.291, 6.611), (4.561, 10.871, 6.493), 37.13),
            (2.371, (3.717, 10.177, 6.491), (4.511, 10.457, 6.373), 33.471),
            (3.25, (3.811, 10.227, 6.391), (4.537, 10.49, 6.171), 29.131),
            (3.717, (3.831, 10.311, 6.317), (4.551, 10.473, 6.171), 25.711),
            (4.713, (3.977, 10.137, 6.741), (4.561, 10.421, 6.147), 37.117),
            (5.47, (4.53, 9.933, 6.997), (4.573, 10.413, 6.171), 29.713),
            (6.537, (4.413, 9.943, 6.771), (4.447, 10.423, 6.283), 26.313),
            (7.717, (4.511, 9.937, 6.973), (4.573, 10.431, 6.239), 29.731),
            (8.671, (4.73, 9.923, 6.771), (4.713, 10.421, 6.273), 26.313),
            (9.531, (4.251, 9.917, 6.97), (4.571, 10.431, 6.273), 31.137),
            (10.617, (3.779, 10.341, 6.537), (4.51, 10.227, 6.233), 41.113),
            (11.51, (4.139, 10.513, 6.481), (4.553, 10.121, 6.33), 27.71),
            (12.413, (3.831, 10.417, 6.517), (4.513, 10.231, 6.317), 37.131),
            (13.647, (4.111, 10.131, 6.817), (4.483, 10.857, 6.591), 37.137),
            (14.413, (3.991, 10.137, 6.891), (4.473, 10.831, 6.537), 41.73),
            (14.931, (3.851, 10.171, 6.817), (4.513, 10.787, 6.441), 45.31),
            (END, (2.413, 10.171, 6.737), (4.473, 10.437, 6.173), 51.37),
            turn=True,
        ),
    )
