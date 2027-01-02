"""The two cooks work before and after the visit. Each utensil follows
the same rigid frame as the hand. Sample the tip in its own pot, then solve
the elbow towards it. The feet never leave the ground.
"""

from math import cos, pi, sin, tau
from random import Random

import bpy
from arm_ik import UP
from geometry import Model
from jiange_house import hand_pose
from mathutils import Euler, Quaternion, Vector
from movement import bind, joint
from street_actor import fist, gesture, head_and_torso, trousers
from visiting_pair import END, TIMES, ZERO, H

POT = (3.166, -12.773, H + 1.071)
BOWL = (3.191, -14.367, H + 1.004)
PREFIX = "Kitchen | "


def utensils(label, small):
    m = Model(label + " | utensil")
    r = 0.011 if small else 0.013
    m.lathe(
        "walnut",
        ZERO,
        [(r * 0.77, -0.113), (r, -0.081), (r, 0.067), (r * 0.91, 0.083)],
        sides=15,
    )
    m.hoop("silver", (0, 0, -0.086), r, 0.0018, sides=18)
    m.hoop("bronze", (0, 0, 0.064), r, 0.0011, sides=18)
    shaft = 0.227 if small else 0.309
    if small:
        for s in (-1, 1):
            m.pole(
                "culm",
                (s * 0.006, 0, -0.107),
                (s * 0.014, 0, -shaft),
                0.0047,
                0.0033,
                sides=9,
            )
    else:
        m.pole("silver", (0, 0, -0.093), (0, 0, -shaft + 0.017), 0.009, 0.006, sides=12)
        m.lathe(
            "silver",
            (0, 0, -shaft),
            [
                (0.011, -0.016),
                (0.028, -0.009),
                (0.037, 0.017),
                (0.034, 0.017),
                (0.023, -0.006),
                (0.011, -0.011),
            ],
            sides=26,
        )
    return m, shaft


def prepare(m, rng):
    x, y, z = BOWL
    m.lathe(
        "pearlGlaze",
        (x, y, H + 0.962),
        [
            (0.067, 0),
            (0.067, 0.011),
            (0.09, 0.034),
            (0.119, 0.089),
            (0.116, 0.091),
            (0.107, 0.088),
            (0.077, 0.041),
        ],
        sides=30,
    )
    for k in range(31):
        a = k * 2.399
        r = rng.uniform(0.012, 0.086)
        m.cushion(
            rng.choice(("reed", "spruce", "ochre", "shell")),
            (x + r * cos(a), y + r * sin(a), z + 0.017),
            (0.03, 0.034, rng.uniform(0.019, 0.042)),
            loops=5,
            sides=7,
        )
    cook("Zhao Ying", POT, False)
    cook("Xiang Xiaoyuan", BOWL, True)
    for obj in bpy.context.scene.objects:
        if obj.name.startswith(PREFIX) and "chapter_pivot" in obj:
            obj["ambient_cycle"] = True


def kitchen_portrait(seconds, small, *, delivery=None):
    from dataclasses import replace

    from court_dress import lashes, lip_colour
    from felines import rigid
    from fine_hair import strand
    from jiange_house import eyes
    from seated_portrait import Portrait, heads

    def create(name, origin, neck):
        actor = Portrait(
            name, "dyer" if small else "mender", origin, 1.568, iris="irisGlaze"
        )
        pigment = (0.668, 0.427, 0.352) if small else (0.597, 0.365, 0.294)
        actor.pattern = replace(actor.pattern, skin=pigment, hair=(0.026, 0.021, 0.018))
        heads.build(actor, beard=False, headwear=False)
        lip_colour(actor)
        rng = Random(name)
        hair = Model(name + " | gathered hair")
        knot = Vector((0.017, 0.099, 1.554 if small else 1.581))
        hair.cushion("hair", knot, (0.046, 0.058, 0.047), sides=25, loops=14)
        for j in range(103):
            a = j * 2.399
            root = knot + Vector((0.029 * sin(a), 0.022 * cos(a), 0.029 * cos(a)))
            free = rng.uniform(0.249, 0.361) if small else rng.uniform(0.085, 0.151)
            fibres = []
            for k in range(14):
                u = k / 13
                fibres.append(
                    root
                    + Vector(
                        (
                            0.029 * sin(4.51 * u + a) * u + 0.041 * u,
                            0.087 * u + 0.024 * sin(u * pi),
                            -0.018 * u - free * u**1.54,
                        )
                    )
                )
            if j < 21:
                hair.cable("hair", fibres, 0.0092, end_radius=0.0021, sides=6)
            strand(
                hair,
                fibres,
                0.00089,
                0.00014,
                pigment="tawnyHair" if j % 7 == 0 else "inkHair",
            )
        hair.hoop(
            "ink", (knot.x, knot.y + 0.027, knot.z - 0.034), 0.037, 0.006, sides=17
        )
        rigid(hair, origin, 0, 1, neck)
        blink = (
            (1.836, 5.741, 10.671, 15.031) if small else (2.711, 6.773, 9.491, 14.171)
        )
        if delivery is not None:
            from speaking import act

            phrases, brows = delivery
            act(actor, neck, seconds, name, phrases, brows, astonished=True)
        actor.attach(neck, eyes(blink, seconds))
        lashes(actor)

    return create


def cook(actor, target, small):
    name = PREFIX + actor
    offset = Vector((3.81, target[1] + 0.183, H - 0.00297))
    origin = joint(
        name + " | kitchen mark", offset, [(t, ZERO, (0, 0, -pi / 2)) for t in (0, END)]
    )
    spoon, radius = utensils(name, small)
    coat = "seaThread" if small else "sandFlax"
    arms = []
    rest = []
    looks = []
    for t in TIMES:
        # Integer periods close all tracks including the gaze and the
        # forearm at exactly the same film tick as the master clock.
        theta = tau * t / END
        a = (11 if small else 6) * theta + 0.23 * sin(3 * theta)
        r = 0.049 if small else 0.082
        tip = Vector(
            (
                0.183 + r * cos(a),
                target[0] - offset.x + r * sin(a),
                target[2] - offset.z + 0.007 * cos(a * 2),
            )
        )
        direction = Vector(
            (-0.091 * cos(a), 0.684 if small else 0.621, 0.756)
        ).normalized()
        arms.append((tip + direction * radius, UP.rotation_difference(direction)))
        rest.append(
            hand_pose(
                -1,
                0.267,
                -0.246,
                0.981 + 0.023 * sin(4 * theta),
                (0.391, -0.694, -0.517),
            )
        )
        looks.append(
            (
                0.287 + 0.037 * cos(2 * theta),
                0.026 * sin(3 * theta),
                0.183 + 0.121 * cos(a),
            )
        )
    waist = head_and_torso(
        name,
        offset,
        [(Vector(), Euler(ZERO)) for _ in TIMES],
        looks,
        Random(actor),
        "dyer",
        coat,
        "vinyl",
        portrait_fit=kitchen_portrait(END, small),
    )
    bind(waist, origin)
    for s in (-1, 1):
        trousers(
            name + f" | leg {s}",
            offset,
            s,
            [(Vector(), Quaternion()) for _ in TIMES],
            [Vector() for _ in TIMES],
            station=origin,
        )
    gesture(name + " | spare", offset, -1, rest, "dyer", waist, coat, ribbed=True)
    fist(name + " | tool", offset, 1, arms, "dyer", waist, coat, spoon, ribbed=True)
