"""A sword for the trial, a memory of the lamp and a visitor from the bank."""

from math import cos, sin, tau

from mathutils import Vector

from geometry import Model
from inspections import examine
from movement import FPS, bind, clip, joint
from replay_camera import dolly, moves
from stonework import blade
from summer_bank import LEVEL, summer_bank
from taiji import sign
from trial_cast import END, SIGNAL, actors

BLADE = Vector((4.873, 15.337, 2.57))
PAIR = Vector((6.917, 17.331, 0.879))


def object_lesson():
    m = Model("Trial | proffered sword")
    blade(m, BLADE, (0.117, 0.17, -0.99), 1.11, steel="silverline", handle="jade", guard="bronze", yaw=0.53)
    for i in range(3):
        m.rim(
            "gold",
            BLADE + Vector((-0.039, -0.056, 0.331 + 0.041 * i)),
            0.027,
            0.0037,
            angle=1.41 + 1.5708 * (i % 2),
            sides=15,
        )
    poses = []
    for i in range(int(END * FPS) + 1):
        t = i / FPS
        rise = 0.071 * sin(2.71 * t) + 0.039 * cos(1.37 * t)
        poses.append(
            (
                t,
                (0.071 * sin(1.31 * t), 0.051 * cos(1.7 * t), rise),
                (0.113 * sin(t), 0.071 * cos(1.371 * t), 0.431 * t),
            )
        )
    bind(m.build(), joint("Trial | flying sword", BLADE, poses))


def lamp():
    """Only the ornament and an unlit wick remain when the short
    recollection of the flame has passed."""
    x, y, z = SIGNAL
    m = Model("Bank | lampstand")
    m.lathe(
        "obsidian",
        (x, y, LEVEL),
        [(0.231, 0), (0.231, 0.117), (0.117, 0.23), (0.091, 0.331), (0.037, 0.957), (0.13, 1.013)],
        sides=29,
    )
    m.lathe(
        "bronze",
        SIGNAL,
        [
            (0.063, -0.183),
            (0.083, -0.141),
            (0.197, -0.083),
            (0.23, -0.019),
            (0.217, -0.017),
            (0.171, -0.057),
            (0.023, -0.083),
        ],
        sides=31,
    )
    for j in range(11):
        a = tau * j / 11
        point = Vector((cos(a), sin(a), 0))
        m.put(
            "jade",
            SIGNAL + point * 0.187 + Vector((0, 0, -0.061)),
            point + Vector((0, 0, 0.73)),
            [(0.011, -0.067), (0.037, -0.019), (0.027, 0.039), (0.007, 0.099)],
            sides=8,
        )
    m.hoop("gold", (x, y, z - 0.017), 0.23, 0.0071, sides=53)
    m.pole("ebony", (x, y, z - 0.083), (x, y, z + 0.017), 0.009, 0.006, sides=11)
    m.build()
    # Two pulses with a visible break. Neither is a constant local lamp.
    for i, (a, b) in enumerate(((5.431, 6.713), (6.937, 8.471))):
        m = Model(f"Soul light | wick {i}")
        prev = None
        for j in range(23):
            t = j / 22
            r = 0.004 + 0.069 * sin(t**0.57 * 3.14159)
            dx = 0.047 * t**2 * cos(t * 6.37)
            ring = [
                m.point((x + dx + r * cos(tau * k / 19), y + r * sin(tau * k / 19), z + 0.293 * t))
                for k in range(19)
            ]
            if prev:
                m.join("lamp" if j < 11 else "amberglass", prev, ring)
            else:
                m.face("lamp", *reversed(ring))
            prev = ring
        m.face("amberglass", *prev)
        frames = [
            (k / FPS, (0, 0, 0), (0.17 * sin(0.41 * k), 0.19 * cos(0.371 * k), 0.1 * k))
            for k in range(1 + round(FPS * END))
        ]
        bind(
            m.build(),
            joint(f"Soul light | pulse {i}", SIGNAL, frames, appearance=(a, a + 0.231, b - 0.193, b)),
        )


def eyes():
    visitor = ((6.371, 13.91, 3.137), (6.173, 12.417, 2.983), 21.731)
    mark = ((4.313, 14.737, 2.917), (4.391, 16.731, 2.397), 26.71)
    flying = ((3.937, 13.87, 2.713), (4.931, 15.317, 2.217), 37.31)
    glow = ((4.731, 12.131, 2.951), (4.931, 10.947, 2.713), 27.731)
    feet = ((5.173, 13.117, 2.31), (6.137, 11.713, 2.217), 51.37)
    pair = ((5.431, 15.31, 3.373), PAIR, 47.71)
    for name, pose in (
        ("trial", mark),
        ("blade", flying),
        ("signal", glow),
        ("footsteps", feet),
        ("pair", pair),
        ("third", visitor),
    ):
        examine(name, *pose)
    dolly(
        "trial",
        moves(
            (0, (2.431, 12.13, 3.713), (4.313, 16.71, 2.217), 47.13),
            (1.719, (3.573, 14.137, 3.173), (4.317, 16.71, 2.317), 33.71),
            (2.731, *mark),
            (3.973, *flying),
            (5.317, (3.937, 12.613, 3.17), (3.771, 10.37, 2.971), 36.13),
            (6.13, *glow),
            (7.913, (5.431, 11.831, 2.713), (4.931, 10.947, 2.731), 31.71),
            (9.31, (5.471, 11.913, 3.131), (6.171, 9.117, 2.671), 47.71),
            (10.83, (5.71, 12.471, 2.117), (6.171, 10.931, 1.831), 37.171),
            (12.17, (5.817, 13.471, 3.371), (6.171, 11.97, 3.0), 31.17),
            (13.31, *visitor),
            (14.713, (5.913, 14.731, 3.371), (6.831, 17.271, 1.13), 51.131),
            (15.537, *pair),
            (16.913, (5.31, 13.917, 3.113), (6.137, 12.341, 2.997), 26.313),
            (18.313, (5.31, 13.131, 3.137), (6.13, 12.417, 2.917), 23.171),
            (20, (4.171, 14.31, 3.971), (5.117, 11.431, 2.81), 47.113),
            turn=True,
        ),
    )


def soul_lamp(p, rng):
    clip(END, (5.13, 12.13, 2.713), 10.117, still=0)
    summer_bank(p)
    actors(p)
    object_lesson()
    lamp()
    sign(PAIR, 0.991, [(0, 0), (5, 1.131), (11, 2.073), (17, 3.413), (20, 3.931)])
    eyes()
