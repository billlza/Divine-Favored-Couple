"""The first Jiange shareholders' gathering, distinct from the send-off."""

from math import cos, sin

from company import attendant, gaze_at
from crowd import standing
from geometry import Model
from jiange_house import ORIGIN
from mathutils import Vector
from movement import joint

COUNT = 108
COATS = (
    "moonFlax",
    "iceSilk",
    "linen",
    "seaThread",
    "sandFlax",
    "sectSilk",
    "teal",
    "indigo",
    "keeperSilk",
    "mulberry",
)
BANDS = ("jade", "deepBand", "gold", "teal", "cerise", "pearlGlaze")


def near_guest(label, point, angle, side, idx, coat, band, end, rng):
    breath = rng.uniform(0.817, 1.289)
    reaction = 5.31 + 0.059 * (8 - idx) + rng.uniform(-0.083, 0.146)

    def listen(joint_name, parent, height, weight):
        keys = []
        for t, lean, turn in (
            (0, 0.031, 0.021),
            (3.491, 0.011, -0.086),
            (reaction - 0.32, 0.049, 0.01),
            (reaction + 0.246, -0.039, 0.14),
            (reaction + 1.271, 0.107, 0.69),
            (reaction + 1.86, 0.13, 0.702),
            (reaction + 2.733, 0.019, 0.061),
            (end, 0.031, 0.027),
        ):
            pitch = lean * breath * weight
            keys.append(
                (
                    t,
                    ORIGIN,
                    (pitch * cos(angle), pitch * sin(angle), side * weight * turn),
                )
            )
        return joint(
            label + joint_name, point + Vector((0, 0, height)), keys, parent=parent
        )

    chest = listen(" | shoulders", None, 0.984, 0.37)
    neck = listen(" | follow", chest, 1.447, 0.63)
    pieces = attendant(
        label,
        point,
        angle,
        rng,
        role="dyer" if idx % 3 else "mender",
        coat=coat,
        trim=band,
        belt=rng.choice(("teal", "deepBand", "indigo")),
        ranked=True,
        brocade=idx > 6,
        height=1.69,
        neck=neck,
        waist=chest,
        together=idx % 2 == 0,
    )
    return next(v for v in pieces if v.name.endswith(" | hem and shoes"))


def assembly_guests(base, lectern, end, rng):
    # Six files either side of the approach, nine rows following the
    # shallow arc of the court. No duplicated screen-space backdrop.
    index = 0
    for side in (-1, 1):
        for row in range(9):
            for rank in range(6):
                x = side * (
                    3.047
                    + (0, 1.262, 2.471, 4.312, 5.713, 6.977)[rank]
                    + 0.277 * sin(row * 2.16)
                    + rng.uniform(-0.091, 0.114)
                )
                y = (
                    (
                        -12.63,
                        -11.071,
                        -9.131,
                        -5.711,
                        -3.981,
                        -2.013,
                        2.141,
                        4.213,
                        6.141,
                    )[row]
                    + 0.061 * x * x
                    + 0.169 * sin(rank * 1.47)
                    + rng.uniform(-0.171, 0.171)
                )
                point = Vector((x, y, base - 0.006))
                heading = gaze_at(x, y, lectern) + rng.uniform(-0.421, 0.421)
                if (rank + row) % 4 == 2:
                    heading += 0.63 * side if rank % 2 else -0.63 * side
                coat = rng.choice(COATS)
                band = rng.choice(BANDS)
                label = f"Jiange visitor {index:03}"
                if rank == 0 and row % 2 == 0:
                    visitor = near_guest(
                        label, point, heading, side, row, coat, band, end, rng
                    )
                else:
                    robe = Model(label)
                    standing(
                        robe,
                        point,
                        heading,
                        rng,
                        coat=coat,
                        trim=band,
                        hats=False,
                        middle=rank < 3 or row > 4,
                        hairpin=True,
                        sword=rank > 0 and rng.random() < 0.23,
                    )
                    visitor = robe.build()
                visitor["assembly_guest"] = index
                visitor["assembly_mark"] = tuple(point)
                index += 1
    if index != COUNT:
        raise ValueError("Missing guests in the sword court")
