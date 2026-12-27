"""Danyun in the two visits to the dungeon. Keep the worn hem, hairline,
facial marks and sitting height identical when the furnace is brought in.
"""

from dataclasses import replace
from math import sin, exp
from random import Random
from mathutils import Euler, Vector
from company import attendant
from worn_cloth import tunic, sleeves
from movement import FPS, joint
from garment import smooth
from arm_ik import free_hand
from unbound_hair import unpinned
from palm_fit import glove, frame, blend
from speaking import act
from seated_portrait import heads, Portrait

FLOOR = 1.281
SEAT = Vector((-1.317, 23.813, FLOOR + 0.034))
RISE = Vector((0, 0, 0.416))
BASE = SEAT - RISE
HIPS = Vector((0, 0, 0.982))
NECK = Vector((0, -0.019, 1.464))
ZERO = (0, 0, 0)
COAT = "oldLinen"
HEM = "fadedIndigo"
FIRST_WORD = 2.625
PROTEST = 13.75
STUDY = 11.75


def skin(face, level):
    """Healed scars and faint discolouration, using the facial mesh's
    pigment layer so the jaw moves the markings with the skin."""
    mesh = face.data
    dye = mesh.color_attributes.active_color
    if dye.domain != "POINT":
        raise ValueError("Missing complexion")
    lines = (
        (0.043, -0.032, 0.81, 0.021, 0.0041),
        (0.052, -0.034, 0.64, 0.013, 0.0018),
        (-0.043, -0.061, -0.467, 0.022, 0.0047),
        (-0.016, 0.038, -0.721, 0.023, 0.0033),
        (0.018, -0.128, -0.56, 0.037, 0.0032),
        (-0.027, -0.143, 0.82, 0.021, 0.0039),
    )
    for v, tint in zip(mesh.vertices, dye.data, strict=True):
        x, y, z = v.co
        z -= level
        edge = smooth(-0.039, -0.102, y)
        if edge == 0:
            continue
        h = 0
        for a, b, s, l, w in lines:
            local = x - a
            q = z - b - s * local + 0.00051 * sin(x * 494)
            h += exp(-((local / l) ** 2 + (q / w) ** 2))
        weight = min(1, edge * h)
        r, g, b, opacity = tint.color
        tint.color = (
            r * (1 - 0.517 * weight),
            g * (1 - 0.734 * weight),
            b * (1 - 0.697 * weight),
            opacity * (1 - 0.951 * weight),
        )


def protest(t):
    start = FIRST_WORD
    rise = smooth(start + 0.096, start + 0.873, t)
    shock = max(0, t - start)
    jolt = sin(41 * shock) * exp(-5.17 * shock)
    brace = smooth(3.55, 4.47, t) * (1.0 - smooth(6.77, 7.42, t))
    refuse = smooth(5.991, 6.323, t) * (1 - smooth(7.113, 7.76, t))
    turn = smooth(9.497, 10.46, t) * (1.0 - smooth(11.116, 11.876, t))
    chase = smooth(11.71, 13.197, t)
    shake = 0.051 * jolt + 0.014 * sin(3.917 * t)
    chest = Euler(
        (
            0.249 - 0.191 * rise + 0.069 * brace + shake,
            0.037 * (1 - rise) - 0.081 * jolt,
            0.317 * rise - 0.116 * chase,
        )
    )
    neck = Euler(
        (
            0.354 - 0.523 * rise + 0.124 * jolt - 0.077 * brace + 0.087 * turn + 0.024 * sin(4.616 * t),
            -0.061 * (1 - rise) + 0.057 * refuse,
            0.264 + 0.071 * rise + 0.231 * sin(10.44 * t) * refuse + 0.09 * turn - 0.513 * chase,
        )
    )
    return chest, neck


WORDS = (
    (3.91, 0.203, 0.631),
    (4.132, 0.164, 0.147),
    (4.41667, 0.214, 1),
    (4.779, 0.253, 0.09),
    (5.063, 0.231, 0.667),
    (5.411, 0.203, 0.326),
    (5.708, 0.331, 0.113),
    (6.116, 0.21, 0.71),
    (6.391, 0.173, 0.361),
    (6.633, 0.213, 0.671),
    (6.917, 0.27, 0),
    (7.411, 0.317, 0.106),
    (7.79, 0.264, 0.847),
    (8.061, 0.263, 0.413),
    (8.327, 0.241, 0.911),
    (8.694, 0.276, 0.153),
)
BROWS = (
    (0, -0.337),
    (1.67, -0.27),
    (2.58, -0.383),
    (2.81, 0.361),
    (3.497, -0.661),
    (4.29, -0.811),
    (5.391, -0.481),
    (6.827, -0.79),
    (7.317, -0.614),
    (8.611, -0.896),
    (10.471, -0.486),
    (12.11, 0.169),
    (PROTEST, -0.419),
)
LIDS = (
    (0, 0.841),
    (1.87, 0.681),
    (2.614, 0.71),
    (2.673, 0.947),
    (2.836, -0.031),
    (3.617, 0.027),
    (4.917, 0.267),
    (5.041, 1),
    (5.197, 0.187),
    (6.617, 0.263),
    (6.74, 0.873),
    (6.917, 0.169),
    (9.517, 0.027),
    (9.716, 0.946),
    (9.917, 0.013),
    (10.49, 0.064),
    (10.59, 0.707),
    (10.727, 0.037),
    (PROTEST, 0.026),
)


def brace(s, t, palm):
    rest = (Vector((s * 0.284, -0.298, 1.139)), frame((-s * 0.344, -1, -0.44), (0.019, 0.136, -1)))
    press = (Vector((s * 0.25, -0.337, 1.175)), frame((-0.697 * s, -0.163, -0.717), (-s, 0.171, -0.037)))
    guard = (Vector((s * 0.331, -0.431, 1.267)), frame((-0.813 * s, -0.413, 0.871), (-s, -0.743, -0.217)))
    alarm = smooth(FIRST_WORD, FIRST_WORD + 0.254, t) * (1 - smooth(3.271, 3.917, t))
    insist = smooth(4.28, 5.313, t) * (1 - smooth(8.794, 11.417, t))
    return blend(blend(rest, press, alarm), guard if s < 0 else press, insist)


def captive(end, pose, arms, lids, *, words=(), brows=(), saucer=None):
    times = [i / FPS for i in range(1 + round(end * FPS))]
    chest = joint("Danyun | chest", BASE + HIPS, [(t, ZERO, pose(t)[0]) for t in times])
    gaze = joint("Danyun | neck", BASE + NECK, [(t, ZERO, pose(t)[1]) for t in times], parent=chest)

    def appearance(name, role, origin, neck, h):
        head = Portrait(name, role, origin, h)
        head.pattern = replace(head.pattern, skin=(0.547, 0.311, 0.209), hair=(0.021, 0.018, 0.017))
        heads.build(head, beard=False, headwear=False)
        face = next(item for item in head.pieces if item.name == "Danyun | visage")
        skin(face, h)
        if words:
            act(head, neck, end, name, words, brows)
        head.attach(neck, lids)
        unpinned(origin, head, neck, end, pose)

    pieces = attendant(
        "Danyun",
        SEAT,
        0,
        Random("Yaochi.captive"),
        role="dyer",
        height=1.69,
        coat=COAT,
        trim=HEM,
        belt=HEM,
        waist=chest,
        neck=gaze,
        portrait=appearance,
        plain=True,
        seated=True,
        together=False,
        separate_arms=True,
    )
    tunic(pieces)
    for s in (-1, 1):
        label = f"Danyun | arm {s:+}"
        palm = glove(label, s)
        targets = [arms(s, t, palm) for t in times]
        parts = free_hand(
            label,
            BASE,
            s,
            targets,
            COAT,
            HEM,
            chest,
            palm=palm,
            held=saucer(palm) if s == 1 and saucer is not None else None,
            tied=True,
            outward=1.593,
            setback=0.079,
            phase=0.732 + s,
        )
        sleeves(*parts)
    return chest, gaze
