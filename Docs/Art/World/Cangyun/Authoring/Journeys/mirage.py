"""The aperture is centred on the moving steel, on the first contact
sample. Eight adjoining sectors leave in different directions.
"""

from math import cos, pi, sin, tau

import bpy
from mathutils import Vector

from felines import rigid
from garment import smooth
from geometry import Model, light
from movement import FPS, joint
from recalled_guard import NAME, TIMES

IMPACT = 201
CUT = IMPACT / FPS
COUNT = 8
SPAN = tau / COUNT
RIM = 1.731


def at(p, angle, r, h=0):
    return p + Vector((r * cos(angle), h, r * sin(angle)))


def engrave(m, p, i):
    if i == 0:
        m.cushion("silverline", p, (0.039, 0.029, 0.039), sides=28, loops=17)
    low = i * SPAN + 0.053
    centre = low + SPAN * 0.5
    for radius, key, width in (
        (0.107, "silverline", 0.011),
        (0.311, "gilt", 0.013),
        (0.671, "soul", 0.007),
        (1.271, "gold", 0.017),
        (1.513, "silverline", 0.013),
        (RIM, "soul", 0.023),
    ):
        m.cable(key, [at(p, low + SPAN * k / 31, radius) for k in range(32)], width, sides=6)
    for j in range(4):
        u0 = low + j * SPAN / 4
        m.cable(
            "gilt",
            [
                at(p, u0 + (0.147 + 0.71 * k / 12) * SPAN / 4, 1.391 + 0.039 * sin(k * pi / 3))
                for k in range(13)
            ],
            0.011,
            sides=5,
        )
        m.pole("silverline", at(p, u0, 1.517), at(p, u0, 1.731), 0.011, 0.0051, sides=6)
    for s in (-1, 1):
        line = []
        for j in range(29):
            u = j / 28
            a = centre + s * 0.341 * sin(pi * u) ** 1.21
            line.append(at(p, a, 0.121 + 1.11 * u, 0.011))
        m.cable("gilt" if s < 0 else "soul", line, 0.011, end_radius=0.0067, sides=5)
    m.pole("silverline", at(p, centre, 0.013), at(p, centre, 0.313), 0.013, 0.003, sides=6)
    for j in range(7):
        a = low + 0.083 + j * 0.103
        m.cushion("soul", at(p, a, 1.623), (0.017, 0.017, 0.031), sides=7)


def release(t, i):
    dt = min(1.137, max(0, t - CUT))
    scale = smooth(0, 0.433, dt)
    heading = (i + 0.5) * SPAN + 0.053
    radius = (0.371 + 0.059 * (i % 3)) * scale
    offset = (
        cos(heading) * radius,
        0.731 * dt + 0.091 * scale,
        sin(heading) * radius + 0.21 * dt - 0.193 * dt * dt,
    )
    sign = 1 if i % 2 else -1
    return offset, (sign * 0.337 * scale, 0.17 * sin(1.117 * dt) * sign, 0.073 * (i % 3) * scale)


def shatter():
    scene = bpy.context.scene
    blade = scene.objects[NAME + " | sword"]
    try:
        scene.frame_set(IMPACT + 1)
        contact = sum((blade.matrix_world @ v.co for v in blade.data.vertices[-10:]), Vector()) / 10
    finally:
        scene.frame_set(scene["chapter_still"])
    for i in range(COUNT):
        m = Model(f"Mirage | tracery {i}")
        engrave(m, contact, i)
        heading = (i + 0.5) * SPAN + 0.053
        pivot = at(contact, heading, 0.841)
        carrier = joint(
            f"Mirage | split {i}",
            pivot,
            [(t, *release(t, i)) for t in TIMES],
            appearance=(0, 0, CUT + 0.153 + 0.031 * (i % 3), CUT + 0.531 + 0.091 * (i % 4)),
        )
        rigid(m, (0, 0, 0), 0, 1, carrier)
    light(
        "Mirage | blue spill",
        contact + Vector((0, -0.237, 0.217)),
        3.11,
        color=(0.331, 0.937, 1.731),
        landmark=True,
    )
