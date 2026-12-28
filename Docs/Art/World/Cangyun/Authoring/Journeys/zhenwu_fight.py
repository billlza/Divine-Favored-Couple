"""Mistaken volley at the mountain gate. The flying elder has the same
face and robe as at the pool. Recognition follows the deflection and the
swords continue circulating when their operators have run out of strength.
"""

from math import cos, pi, sin, tau
from random import Random

import bpy
from mathutils import Vector

from company import attendant, gaze_at
from garment import smooth
from geometry import Model
from jade_players import moment
from movement import bind, joint
from silver_drape import silver_portrait
from standing_cast import HIPS, NECK, close_face
from stonework import blade, ring_seal
from yaochi_seeds import END, FLOOR, GROUP, TIMES, ZERO, woman

ALTAR = Vector((6.417, 8.31, FLOOR))
CHEN = Vector((3.713, 13.137, FLOOR))
FRONT = Vector((4.131, 7.917, FLOOR))
WATCH = Vector((8.731, 7.73, FLOOR))
LINE = Vector((6.417, 11.517, FLOOR + 1.47))
HIT = 9.5
TOWER = "Zhenwu | volley"
HELD = "Zhenwu | light"
OUTSIDE = "Zhenwu | outer circle"


def ziping(t):
    approach = smooth(5.117, 8.917, t)
    fly = 1.0 - (1.0 - min(1.0, max(0.0, (t - HIT) / 1.473))) ** 2
    rest = smooth(10.37, 14.173, t)
    recover = smooth(14.137, 17.117, t)
    arc = sin(pi * fly)
    shift = Vector(
        (
            3.573 * (1 - approach) + 1.913 * fly,
            0.83 * (1 - approach) + 2.631 * fly,
            3.17 * (1 - approach) + 1.43 * arc - 0.713 * rest + 0.27 * recover,
        )
    )
    angle = (
        -(1.0 - approach) * 0.173 - 0.91 * fly + 0.73 * rest + 0.17 * recover,
        -0.223 * arc + 0.073 * rest,
        -0.241 * (1.0 - approach) - 0.671 * fly + 0.197 * recover,
    )
    return t, shift, angle


def elder():
    carrier = joint("Ziping | returning", LINE, [ziping(t) for t in TIMES], appearance=(4.713, 5.71, END, END))

    def look(t):
        raise_chin = moment(t, 8.83, 9.31, 9.5, 10.61)
        hurt = moment(t, HIT, 9.87, 12.71, 16.93)
        return (0.107 - 0.331 * raise_chin + 0.269 * hurt, 0.13 * hurt, 0.071 * sin(1.731 * t) + 0.313 * hurt)

    neck = joint("Ziping | neck", LINE + NECK, [(t, ZERO, look(t)) for t in TIMES], parent=carrier)
    timing = (
        6.71,
        8.317,
        9.61,
        10.71,
        11.813,
        13.131,
        16.113,
        18.731,
        21.13,
        23.31,
        26.731,
        29.171,
        31.717,
        33.71,
    )
    face = close_face(END, timing, skin=(0.553, 0.317, 0.217))
    attendant(
        "Ziping",
        LINE,
        0,
        Random("Ziping"),
        role="porter",
        coat="tideWeave",
        trim="silver",
        belt="deepBand",
        height=1.69,
        neck=neck,
        waist=carrier,
        hem=carrier,
        feet={s: carrier for s in (-1, 1)},
        together=False,
        portrait=face,
        ranked=True,
        brocade=True,
    )


def thought():
    # The sword stays strapped to his back throughout. The twelve forms
    # are a thought, not twelve cuts played against the women.
    bearing = gaze_at(CHEN.x, CHEN.y, GROUP[0].base + Vector((0.0, 3.37, 0.0)))
    root = joint("Chen | stance", CHEN, [(0.0, ZERO, (0.0, 0.0, bearing)), (END, ZERO, (0.0, 0.0, bearing))])

    def turn(t):
        query = moment(t, 17.13, 18.937, 20.31, 21.73)
        strain = moment(t, 25.73, 27.71, 30.71, 33.13)
        return (0.031 + 0.071 * query - 0.093 * strain, 0.017 * query, 0.11 * strain + 0.417 * query - 0.173)

    neck = joint("Chen | neck", CHEN + NECK, [(t, ZERO, turn(t)) for t in TIMES], parent=root)
    face = silver_portrait(
        END,
        (
            1.37,
            3.71,
            5.91,
            7.171,
            9.317,
            11.317,
            13.73,
            15.91,
            17.17,
            19.31,
            21.71,
            24.173,
            26.17,
            29.71,
            32.13,
            34.31,
        ),
        wind=False,
        compensation=lambda t: -0.217,
    )
    attendant(
        "Chen",
        CHEN,
        0,
        Random("Chen"),
        role="porter",
        coat="inkSatin",
        trim="silver",
        belt="night",
        height=1.69,
        neck=neck,
        waist=root,
        hem=root,
        feet={s: root for s in (-1, 1)},
        together=False,
        portrait=face,
        ranked=True,
        brocade=True,
    )
    # Keep the back scabbard below the silver nape.
    m = Model("Chen | resting scabbard")
    a = Vector((0.217, 0.157, 1.319))
    axis = Vector((-0.491, 0.017, -0.87)).normalized()
    m.pole("ebony", a, a + axis * 0.993, 0.031, 0.027, sides=12)
    for d in (0.0, 0.057, 0.77, 0.943, 0.971):
        m.pole("silver", a + axis * d, a + axis * (d + 0.017), 0.033, 0.033, sides=12)
    m.pole("silver", a + Vector((-0.071, 0, 0.041)), a + Vector((0.071, 0, -0.041)), 0.017, sides=10)
    m.pole("ink", a, a - axis * 0.237, 0.02, sides=12)
    for j in range(9):
        p = a - axis * (0.01 + j * 0.027)
        m.pole("gold" if j in (0, 8) else "boundBraid", p, p - axis * 0.0061, 0.021, sides=8)
    obj = m.build()
    obj.location = CHEN
    bind(obj, root)


def pupil(name, loc, side):
    # The foot and hem are stationary. The torso drops and stays down
    # instead of continuing the casting motion after recognition.
    yaw = gaze_at(loc.x, loc.y, LINE)

    def sag(t):
        panic = moment(t, 10.13, 11.731, 12.137, 13.713)
        spent = smooth(12.137 + side * 0.371, 15.73 + side * 0.37, t)
        beats = 0.031 * sin(3.731 * t + side) * (1.0 - spent)
        bend = 0.037 - 0.11 * panic + 0.231 * spent + beats
        return (bend, 0.073 * side * spent, yaw + 0.071 * panic)

    chest = joint(name + " | exhaustion", loc + HIPS, [(t, ZERO, sag(t)) for t in TIMES])

    def turn(t):
        fear = moment(t, 10.137, 11.47, 11.917, 13.31)
        exhausted = smooth(12.731, 16.13, t)
        return (-0.241 - 0.131 * fear + 0.473 * exhausted, 0.091 * side * fear, 0.31 * side * fear)

    neck = joint(name + " | witness", loc + NECK, [(t, ZERO, turn(t)) for t in TIMES], parent=chest)
    # Build facing the altar and let only the upper segments yaw on
    # their local hinges. Base and swinging chest share the same bearing.
    attendant(
        name,
        loc,
        0,
        Random(name),
        role="porter",
        coat="indigo",
        trim="silver",
        belt="deepBand",
        height=1.69,
        neck=neck,
        waist=chest,
        together=True,
        ranked=True,
        brocade=True,
    )
    base = bpy.context.scene.objects[name + " | hem and shoes"]
    base.rotation_euler.z = yaw


def volley(t):
    flight = min(1.0, max(0.0, (t - 8.23) / (HIT - 8.23)))
    withdraw = smooth(HIT, 10.417, t)
    return 2.37 * (flight**1.41 - withdraw)


def swords():
    for j, key in enumerate((OUTSIDE, HELD)):
        c = ALTAR + Vector((0.0, 0.0, (7.317, 0.147)[j]))
        m = Model(key + " | wheels")
        radius = (4.71, 1.103)[j]
        ring_seal(m, c, radius, key="arrayDawn", count=23 + j * 8)
        for i in range(17 + 6 * j):
            a = tau * i / (17 + 6 * j)
            axis = Vector((cos(a), sin(a), 0.0))
            centre = c + axis * (radius + 0.13)
            blade(
                m,
                centre,
                axis,
                0.53 if j else 1.17,
                steel="arrayDawn",
                handle="gold",
                guard="bronze",
                yaw=0.43,
            )

        def turn(t, speed=1.0 if j else -0.613):
            # Holding the threshold pauses both wheels at the same age.
            active = t * 0.57 + 0.413 * smooth(6.317, 9.73, t)
            return t, ZERO, (0.0, 0.0, active * speed)

        bind(m.build(), joint(key, c, [turn(t) for t in TIMES]))
    # Approach along +Y, stopping at the woven chest, then let the elder
    # fly free while the line folds back into the outer circle.
    radius = 1.371
    beam = Model("Defence | mistaken strike")
    # Distance to the near fold, including a 0.7 mm margin at full
    # extension. Check all four vertices of the bevel at half ticks.
    tabard_depth = 0.1138
    home = Vector((LINE.x, LINE.y - tabard_depth - radius * 0.99 - 2.37, LINE.z + 1.171))
    blade(beam, home, (0.0, 1.0, 0.0), radius, steel="arrayDawn", guard="gold", handle="ebony", yaw=pi * 0.25)
    for i in range(27):
        a = tau * i / 27
        q = []
        for j in range(19):
            u = j / 18.0
            d = (1.0 - u) * 0.271
            q.append(home + Vector((d * cos(a + 1.73 * u), u * 1.913 - 0.91, d * sin(a + 1.73 * u))))
        beam.cable("arrayDawn", q, 0.0117, end_radius=0.0031, sides=5)
    keys = [(t, (0.0, volley(t), 0.0), ZERO) for t in TIMES]
    bind(beam.build(), joint(TOWER, home, keys, appearance=(6.73, 7.613, 10.031, 10.731)))


def battle():
    for guest in GROUP:
        woman(guest)
    elder()
    thought()
    pupil("Front", FRONT, 1)
    pupil("Second", WATCH, -1)
    swords()
