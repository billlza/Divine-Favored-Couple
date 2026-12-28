"""Chapter 260 and the memory at the opening of 261. This is the
lower ward as seen by Dan Bai, including the swordsman ahead of her.
"""

from math import cos, pi, sin
from random import Random

from mathutils import Vector

from chen_portrait import portrait
from company import attendant, gaze_at
from garment import smooth
from jade_players import moment
from jiange_house import eyes
from movement import FPS, joint
from offering import finery
from standing_cast import close_face
from wind_cut import single_cut

END = 20
HOLD = 10
FLOOR = 4.37
NAME = "Memory | Chen"
ORIGIN = Vector((4.971, -14.417, FLOOR))
BAI = Vector((4.117, -16.113, FLOOR - 0.00371))
LING = Vector((4.33, -10.871, FLOOR - 0.00371))
QUAN = Vector((5.997, -10.511, FLOOR - 0.00371))
ZERO = (0.0, 0.0, 0.0)
TIMES = tuple(i / FPS for i in range(1 + round(END * FPS)))


def memory_face(name, base, neck):
    head = portrait(name, base, 1.568)
    head.attach(neck, eyes((0.317, 3.37, 5.93, 9.371, 13.43, 16.37, 18.71), END))


def robe(name, origin, target, role, coat, edge, pose, skin, blinks, formal):
    station = joint(
        name + " | feet", origin, [(t, ZERO, (0.0, 0.0, gaze_at(*origin.xy, target))) for t in (0, END)]
    )
    chest = joint(
        name + " | chest",
        origin + Vector((0, 0, 0.983)),
        [(t, ZERO, pose(t)[0]) for t in TIMES],
        parent=station,
    )
    neck = joint(
        name + " | neck",
        origin + Vector((0, -0.011, 1.447)),
        [(t, ZERO, pose(t)[1]) for t in TIMES],
        parent=chest,
    )
    face = close_face(END, blinks, skin=skin, formal=formal)
    items = attendant(
        name,
        origin,
        0,
        Random(name),
        role=role,
        height=1.69,
        coat=coat,
        trim=edge,
        belt="deepBand",
        ranked=not formal,
        together=True,
        waist=chest,
        hem=station,
        feet={s: station for s in (-1, 1)},
        neck=neck,
        portrait=face,
        brocade=True,
        adornments=finery if formal else None,
    )
    for s in (-1, 1):
        shoe = next(m for m in items if m.name == f"{name} | boot {s}")
        shoe["sole_marks"] = (0.107 * s, -0.052 + 0.046 * s, 0.006, 0.133 * s)


def recognition(s):
    def react(raw):
        t = min(HOLD, raw)
        heard = smooth(1.17 + 0.131 * s, 1.713 + 0.117 * s, t)
        alarm = moment(t, 1.17 + 0.087 * s, 1.913, 2.01, 3.137)
        other = moment(t, 2.317, 3.217, 3.917, 5.071)
        wait = moment(t, 6.317, 7.371, 8.19, 8.741)
        flinch = smooth(8.337, 8.771, t)
        return (
            (
                0.071 - 0.139 * heard - 0.121 * alarm + 0.049 * wait - 0.147 * flinch,
                0.073 * s * alarm,
                -s * 0.171 * other,
            ),
            (
                0.031 - 0.137 * alarm + 0.017 * sin(t * 3.71) + 0.093 * flinch,
                -0.047 * s * alarm,
                -s * 0.57 * other + 0.037 * cos(t * 2.41),
            ),
        )

    return react


def defend(raw):
    t = min(HOLD, raw)
    wait = smooth(2.97, 5.13, t)
    strike = smooth(8.31, 8.727, t)
    return (0.027 + 0.057 * wait - 0.117 * strike, -0.037, 0.031 * wait), (
        -0.079 + 0.073 * strike + 0.011 * cos(t * 3.13),
        0.033 * wait,
        -0.137 * wait + 0.271 * strike,
    )


def recall():
    single_cut(NAME, ORIGIN, pi, END, lambda t: min(t, HOLD), memory_face, "litCoat")
    robe(
        "Memory | Ling",
        LING,
        ORIGIN,
        "mender",
        "keeperSilk",
        "gold",
        recognition(-1),
        (0.547, 0.293, 0.197),
        (0.493, 1.517, 2.371, 4.131, 5.177, 7.147, 8.513),
        True,
    )
    robe(
        "Memory | Quan",
        QUAN,
        ORIGIN,
        "dyer",
        "peacockCloth",
        "silver",
        recognition(1),
        (0.689, 0.43, 0.31),
        (0.91, 1.71, 2.437, 4.613, 6.131, 8.511),
        True,
    )
    robe(
        "Memory | Bai",
        BAI,
        QUAN,
        "dyer",
        "iceSilk",
        "deepBand",
        defend,
        (0.721, 0.407, 0.317),
        (0.971, 3.191, 4.731, 7.517, 8.63),
        False,
    )
