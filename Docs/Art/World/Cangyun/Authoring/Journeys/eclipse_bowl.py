"""The answer disappears into a dark cistern. The five carriers have
interleaved physical relief, not a count of the required fortune layers.
"""

from math import cos, sin, tau

from mathutils import Vector

from bargain import BREAK, END, FLOOR
from felines import rigid
from garment import smooth
from geometry import Model, light
from movement import FPS, joint
from stonework import ring_seal

CORE = Vector((5.173, 19.917, FLOOR + 0.917))
UP = Vector((0, 0, 1))
TIMES = tuple(i / FPS for i in range(round(END * FPS) + 1))


def bronze():
    m = Model("Veil | gouged stone bowl")
    m.lathe(
        "wet",
        CORE,
        [
            (1.37, -0.917),
            (1.51, -0.871),
            (1.53, -0.831),
            (1.17, -0.773),
            (0.97, -0.39),
            (1.437, -0.24),
            (1.631, -0.071),
            (1.63, 0.071),
            (1.57, 0.141),
            (1.493, 0.131),
            (1.479, 0.017),
            (1.49, -0.137),
            (0.53, -0.197),
            (0.49, -0.731),
        ],
        sides=109,
    )
    for r, z in ((1.51, -0.819), (1.63, -0.019), (1.617, 0.087), (1.531, 0.14)):
        m.hoop("bronze", CORE + UP * z, r, 0.021, sides=97)
    m.pole("lacquerGlass", CORE - UP * 0.149, CORE - UP * 0.133, 1.491, sides=101)
    for i in range(32):
        a = tau * i / 32
        x, y = cos(a), sin(a)
        p = CORE + Vector((x * 1.55, y * 1.55, 0.141))
        m.cushion("jade", p, (0.021, 0.041, 0.021), yaw=a, sides=11)
        for j in range(6):
            root = CORE + Vector((x * (1.171 - 0.019 * j), y * (1.171 - 0.019 * j), -0.73 + 0.037 * j))
            r = 0.067 if j % 2 else 0.09
            m.box("bronze", root, (0.113, r, 0.017), a)
    m.build()


def path(t, j):
    """The drop into the bowl is the refusal, not a new projection."""
    rise = smooth(BREAK + 0.19 + 0.137 * j, 14.17 + 0.17 * j, t)
    fall = smooth(16.151 + 0.179 * j, 17.417 + 0.193 * j, t)
    swing = smooth(12.117, 16.317, t)
    recoil = smooth(16.317, 17.41, t) - smooth(17.413, 18.71, t)
    height = (0.973 - 0.127 * j) * (rise - fall) + 0.041 * rise - 0.19 * fall
    a = (-1 if j % 2 else 1) * ((1.11 + 0.243 * j) * swing - 0.331 * recoil)
    return (0, 0, height), (0, 0, a)


def dial(j):
    name = f"Veil | inscribed {j}"
    m = Model(name)
    r = 0.431 + j * 0.219
    key = "silver" if j % 2 else "bronze"
    m.lathe(
        key,
        CORE,
        [(r - 0.069, -0.021), (r + 0.031, -0.021), (r + 0.053, 0.013), (r + 0.021, 0.027), (r - 0.069, 0.027)],
        sides=101,
        closed=True,
    )
    m.hoop("gold", CORE + UP * 0.026, r + 0.013, 0.0071, sides=79)
    for i in range(17 + j * 4):
        a = tau * i / (17 + j * 4)
        for n in range(3):
            u = a + 0.041 * n
            p = CORE + Vector(((r - 0.031) * cos(u), (r - 0.031) * sin(u), 0.037))
            k = "gilt" if (i + j + n) % 3 == 0 else "sealBlue"
            m.box(k, p, (0.053 if (i + 3 * n) % 5 else 0.019, 0.007, 0.013), u)
    spin = joint(f"Veil | turn {j}", CORE, [(t, *path(t, j)) for t in TIMES])
    rigid(m, (0, 0, 0), 0, 1, spin)


def veil():
    bronze()
    for j in range(5):
        dial(j)
    m = Model("Veil | empty centre")
    ring_seal(m, CORE, 0.271, count=9, key="silverline")
    grip = joint(
        "Veil | current",
        CORE,
        [
            (
                t,
                (
                    0,
                    0,
                    1.337 * (smooth(13.13, 14.937, t) - smooth(15.871, 16.631, t))
                    - 0.21 * smooth(16.39, 16.917, t),
                ),
                (0, 0, -1.97 * smooth(13.3, 16.71, t)),
            )
            for t in TIMES
        ],
    )
    rigid(m, (0, 0, 0), 0, 1, grip)
    for sign in (-1, 1):
        light(
            "Veil | water",
            (CORE.x + 0.731 * sign, CORE.y - 0.31, CORE.z + 0.437),
            1.191,
            color=(0.37, 0.93, 1.33),
            landmark=True,
        )
