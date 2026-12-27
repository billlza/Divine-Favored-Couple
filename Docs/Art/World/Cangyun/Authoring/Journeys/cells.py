"""The passage below the sect ruins. Two wings open before the
disciples move. The woman watching them is the same Yue as at Lingxi.
"""

from math import cos, sin, pi
from random import Random
from mathutils import Vector
from company import attendant, gaze_at
from craft import column, lantern
from felines import rigid
from geometry import Model, light
from inspections import examine
from replay_camera import moves, dolly
from movement import FPS, clip, joint
from garment import smooth
from sect_pupils import unsteady, ZERO
from stonework import boulder

END = 12.5
FLOOR = -3.551
CENTRE = 45.431
IRON = -4.531
LEAF = 2.19


def doors(stone):
    """Low threshold. The grate moves with its crossbars and hanging ring."""
    for s in (-1, 1):
        pivot = Vector((IRON, CENTRE + s * LEAF, FLOOR))
        column(stone, *pivot, 3.867, 0.131, "ebony", "bronze", "jet")
        stone.box("brick", (IRON, CENTRE + 2.952 * s, FLOOR + 1.895), (0.35, 1.342, 3.997))
        label = f"Inner grate {s:+}"
        keys = []
        for i in range(1 + round(END * FPS)):
            t = i / FPS
            u = t - (0.216 if s > 0 else 0)
            angle = 1.51 * smooth(0.397, 2.393, u) - 0.037 * smooth(2.41, 2.733, u)
            keys.append((t, ZERO, (0, 0, angle * s)))
        hinge = joint(label + " | hinge", pivot, keys)
        grate = Model(label)
        for i in range(12):
            y = -s * (0.153 + i * 0.179)
            grate.pole("iron", (0, y, 0.079), (0, y, 3.118), 0.037 if i in (0, 11) else 0.023, sides=11)
            for h in (0.334, 1.021, 1.174, 2.768):
                grate.put(
                    "bronze",
                    (0, y, h - 0.043),
                    (0, 0, 1),
                    [(0.035, 0), (0.047, 0.01), (0.044, 0.078), (0.034, 0.091)],
                    sides=9,
                )
        for h in (0.129, 1.107, 1.937, 3.067):
            grate.box("ebony", (0, -s * LEAF * 0.5, h), (0.119, 2 * 1.058, 0.093))
            for i in range(8):
                grate.cushion(
                    "bronze", (0.066, -s * (0.137 + i * 0.273), h), (0.017, 0.019, 0.019), loops=4, sides=7
                )
        for h in (0.13, 1.107, 3.067):
            grate.pole("bronze", (0, 0, h), (0, -s * 0.313, h), 0.057, 0.049, sides=10)
        y = -s * 1.903
        grate.box("iron", (0.063, y, 1.119), (0.033, 0.183, 0.251))
        grate.pole("bronze", (0.064, y, 1.16), (0.162, y, 1.16), 0.038, sides=10)
        grate.rim("bronze", (0.157, y, 1.073), 0.104, 0.013, angle=pi / 2, sides=23)
        rigid(grate, pivot, 0, 1, hinge)
        # Mortises are above both the ring handle and the actors.
        for i in range(16):
            stone.pole(
                "iron",
                (IRON, CENTRE + s * (i + 0.511) * LEAF / 16, FLOOR + 3.21),
                (IRON, CENTRE + s * (i + 0.511) * LEAF / 16, 0.791),
                0.029,
                sides=7,
            )
    stone.box("elm", (IRON, CENTRE, FLOOR + 3.286), (0.461, 5.33, 0.261))
    stone.box("bronze", (IRON + 0.228, CENTRE, FLOOR + 3.22), (0.033, 4.581, 0.059))


def room(m, rng):
    # Dark channels at floor level and broken mortar behind the prisoners.
    for x in (-2.181, -4.631, -7.381):
        m.box("jet", (x, CENTRE, FLOOR + 0.001), (0.104, 6.237, 0.004))
        for i in range(34):
            y = CENTRE + (i - 16.5) * 0.181
            m.box("iron", (x, y, FLOOR + 0.003), (0.08, 0.031, 0.006))
    for j in range(13):
        for i in range(10):
            y = CENTRE + (i - 4.11) * 0.724 + 0.315 * (j % 2)
            m.box(
                rng.choice(("jet", "brick", "shale")),
                (-7.749, y, FLOOR + 0.162 + j * 0.321),
                (0.217 + rng.random() * 0.04, 0.708, 0.303),
            )
    for j in range(67):
        y = CENTRE + rng.uniform(-2.913, 3.377)
        r = rng.uniform(0.032, 0.176)
        boulder(
            m,
            "rock",
            (-7.378 + rng.uniform(-0.177, 0.273), y, FLOOR + 0.009),
            (r, 0.87 * r, r * 0.537),
            rng,
            sides=6,
        )
    for side in (-1, 1):
        # Old sockets, wax drops and a worn strip of the inner jamb.
        y = CENTRE + side * 2.683
        for x in (-6.93, -4.396):
            z = FLOOR + 2.77
            m.pole("ebony", (x, y, z), (x + 0.329, y, z + 0.121), 0.043, 0.034, sides=10)
            m.pole("bronze", (x + 0.329, y, z + 0.12), (x + 0.329, y, z - 0.266), 0.019, sides=8)
            lantern(m, (x + 0.329, y, z - 0.41), size=0.613, shade="lamp", frame="iron")
            light("Grate | taper", (x + 0.361, y - side * 0.244, z - 0.411), 3.117, color=(1, 0.531, 0.207))
            for i in range(12):
                m.cushion(
                    "linen",
                    (x + 0.312 + rng.uniform(-0.15, 0.163), y + rng.uniform(-0.126, 0.133), FLOOR + 0.003),
                    (0.021, 0.019, 0.009),
                    loops=4,
                    sides=6,
                )
    light(
        "Grate | light from the upper stairs", (-1.541, CENTRE - 0.684, -0.376), 4.733, color=(0.391, 0.574, 0.901)
    )


def witnesses():
    for label, spot, target, coat, edge, belt in (
        ("Yue Qianchi", (-2.751, 42.637, FLOOR), (-3.297, 45.711), "whiteCloth", "mulberry", "indigo"),
        ("Song Chiyue", (-2.683, 48.341, FLOOR), (-3.219, 43.01), "mulberry", "gold", "deepBand"),
    ):
        yue = label == "Yue Qianchi"
        base = Vector(spot)
        yaw = gaze_at(base.x, base.y, target)
        chest = []
        looks = []
        for i in range(round(END * FPS) + 1):
            t = i / FPS
            watch = smooth(2.317, 3.691, t) * (1 - smooth(7.217, 9.114, t))
            plea = smooth(8.531, 9.73, t) * (1 - smooth(9.841, 11.419, t))
            dip = 0.031 + 0.013 * sin(3.261 * t) + (0.114 * watch + 0.167 * plea if yue else -0.028 * watch)
            consider = 0.594 * watch - 0.153 * plea if yue else -0.353 * watch - 0.074 * plea
            chest.append((t, ZERO, (dip * cos(yaw), dip * sin(yaw), consider * 0.431)))
            glance = 0.017 + 0.037 * watch + (0.116 * sin(6.879 * t) * plea if yue else -0.047 * plea)
            looks.append((t, ZERO, (glance * cos(yaw), glance * sin(yaw), consider)))
        torso = joint(label + " | appeal", base + Vector((0, 0, 0.978)), chest)
        neck = joint(label + " | look", base + Vector((0, 0, 1.423)), looks, parent=torso)
        pieces = attendant(
            label,
            spot,
            yaw,
            Random(label),
            coat=coat,
            trim=edge,
            belt=belt,
            role="dyer",
            height=1.688 if yue else 1.712,
            weapon=yue,
            ranked=not yue,
            brocade=True,
            waist=torso,
            neck=neck,
            together=not yue,
        )
        hem = next(o for o in pieces if o.name == label + " | hem and shoes")
        hem["sole_marks"] = [a for s in (-1, 1) for a in (0.107 * s, -0.052 + 0.046 * s, 0.006, 0.133 * s)]


def prisoners(chamber):
    clip(END, (-3.281, CENTRE, FLOOR + 1.38), 6.186, still=10.291667)
    doors(chamber)
    room(chamber, Random("Cells.mortar"))
    witnesses()
    for i in range(3):
        d = CENTRE + 1.173 * (i - 1)
        unsteady(i, (-6.613 + 0.081 * i, d, FLOOR), (-3.349 - 0.107 * i, d, FLOOR), END)
    examine("cells", (-1.581, 45.431, -2.078), (-4.19, 45.431, -2.582), 63.37)
    dolly(
        "cells",
        moves(
            (0, (-1.641, 45.431, -2.291), (-5.671, 45.431, -2.513), 45.2),
            (2.827, (-1.71, 45.431, -2.197), (-6.413, 45.431, -2.686), 33.4),
            (5.436, (-1.715, 45.449, -2.234), (-5.047, 45.386, -2.601), 48.13),
            (7.687, (-1.586, 45.353, -2.279), (-3.459, 45.202, -2.596), 74.619),
            (11.9, (-1.62, 43.067, -2.121), (-2.913, 42.769, -2.211), 38.412),
        ),
    )
