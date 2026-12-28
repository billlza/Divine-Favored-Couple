"""Individual pillow poses and soft swallows. Coordinates for the lip
target come from each actor's fitted inner roll, not the bed centre.
"""

from dataclasses import replace
from math import cos, pi, sin

from mathutils import Euler, Vector

from bedside import COUNT, END, patient_visits, window
from court_dress import lashes, lip_colour
from medicine_chests import Z
from movement import FPS, joint
from seated_portrait import Portrait, heads
from speaking import MOUTHS, act

PATTERNS = (
    ("porter", (0.523, 0.301, 0.216), (0.121, 0.119, 0.117)),
    ("dyer", (0.637, 0.387, 0.289), (0.033, 0.027, 0.021)),
    ("mender", (0.581, 0.347, 0.293), (0.113, 0.089, 0.061)),
    ("porter", (0.43, 0.233, 0.171), (0.029, 0.022, 0.019)),
)
HEAD = 4.663
REST = Z + 0.899


def pillow(bed):
    return Vector((HEAD, patient_visits(bed)[0].y, REST))


def pose(bed, tick):
    """Pillow support and a brief lift of the chin after each transfer."""
    delta = min((tick - v.tick for v in patient_visits(bed)), key=abs)
    turn = window(delta, -17, -7, 8, 19)
    swallow = window(delta, 1, 5, 6, 12)
    breath = sin(1.531 * tick / FPS + bed)
    shift = Vector((-0.0037 * swallow, 0, 0.0017 * breath + 0.0041 * turn))
    roll = (0.091 + bed * 0.027) * (-1 if bed % 2 else 1)
    angles = Euler(
        (
            -pi / 2 + 0.139 - 0.061 * turn - 0.071 * swallow + 0.013 * breath,
            0.027 * cos(tick / FPS * 1.137 + bed),
            pi / 2 + roll * (1.0 - turn),
        )
    )
    return shift, angles


def lip(bed, tick):
    role = PATTERNS[bed][0]
    fit = MOUTHS[role]
    offset, tilt = pose(bed, tick)
    seam = Vector((0, fit.depth - 0.131, fit.height - 0.079))
    return pillow(bed) + offset + tilt.to_matrix() @ seam


def portrait(bed):
    label = f"Bed {bed + 1}"
    role, skin, hair = PATTERNS[bed]
    origin = pillow(bed)
    keys = [(i / FPS, *pose(bed, i)) for i in range(COUNT)]
    hinge = joint(label + " | neck", origin, keys)
    head = Portrait(label, role, origin, 0.0, iris="irisGlaze")
    head.pattern = replace(head.pattern, skin=skin, hair=hair)
    heads.build(head, beard=bed == 0, headwear=False)
    if role != "porter":
        lip_colour(head)
    intake = []
    brow = [(0, -0.17)]
    lids = [(0, 1)]
    for v in patient_visits(bed):
        i = v.tick
        intake.extend([(i / FPS, 0.363, 1), ((i + 9) / FPS, 0.259, 0)])
        brow.extend(
            [((i - 13) / FPS, -0.13), ((i - 2) / FPS, 0.37), ((i + 6) / FPS, -0.43), ((i + 19) / FPS, -0.17)]
        )
        lids.extend(
            [
                ((i - 11) / FPS, 1),
                ((i + 3) / FPS, 0.981 + 0.003 * bed),
                ((i + 8) / FPS, 1),
                ((i + 15) / FPS, 1),
            ]
        )
    act(head, hinge, END, label, intake, brow + [(END, -0.19)], astonished=True)
    head.attach(hinge, lids + [(END, 1)])
    lashes(head)
