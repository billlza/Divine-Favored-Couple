"""The three views of the same sword. Zhang has to lean on it, while
Yuyao watches him and Danyun knows where the misunderstanding lies.
"""

from dataclasses import replace
from functools import partial
from math import cos, exp, sin

import bpy
from mathutils import Vector

from court_dress import lashes, mistress
from disciple_groom import tied_knot
from garment import smooth
from hand_join import fit_join
from jade_players import moment, receiving_hand
from jiange_house import eyes, hand_pose, lowered
from offering import finery, restored
from palm_fit import blend
from seated_portrait import Portrait, heads
from speaking import act
from standing_cast import standing
from weight_sword import brace, palms, sword

END = 18.75
FLOOR = 13.381
HEIGHT = FLOOR + 0.123
ZHANG = Vector((3.63, 14.817, HEIGHT))
YU = Vector((4.037, 11.071, HEIGHT))
DAN = Vector((5.697, 13.137, HEIGHT))


def load(t):
    doubt = moment(t, 1.37, 2.86, 4.11, 5.37)
    gather = smooth(9.43, 11.617, t)
    weight = smooth(12.17, 13.811, t)
    look = smooth(13.79, 14.91, t)
    quiver = (0.021 * sin(21.371 * t + sin(3.17 * t)) + 0.0091 * cos(30.31 * t)) * gather
    chest = (
        0.089 + 0.067 * doubt + 0.083 * gather + 0.151 * weight + 0.009 * sin(t * 2.11) + 0.37 * quiver,
        0.039 + 0.071 * gather + quiver,
        0.131 - 0.113 * doubt + 0.119 * look,
    )
    gaze = (
        0.131 + 0.154 * doubt + 0.087 * gather - 0.421 * look - 0.277 * quiver,
        -0.137 + 0.114 * look + 0.71 * quiver,
        0.073 + 0.051 * cos(t * 2.71) - 0.157 * look,
    )
    return chest, gaze


def support(side, t):
    if side == 1:
        return brace(load(t)[0], t)
    hold = hand_pose(side, 0.26, -0.301, 1.117, (0.371, -0.693, -0.371))
    return blend(lowered(side), hold, moment(t, 8.31, 10.713, 15.93, 18.337))


def answer(name, role, base, neck, h):
    head = Portrait(name, role, base, h, iris="irisGlaze")
    head.pattern = replace(head.pattern, skin=(0.541, 0.315, 0.218), hair=(0.038, 0.031, 0.029))
    heads.build(head, beard=False, headwear=False)
    tied_knot(head, neck)
    words = (
        (13.43, 0.177, 0.33),
        (14.193, 0.241, 0.717),
        (14.63, 0.181, 0.51),
        (15.07, 0.21, 0.317),
        (15.5, 0.211, 1.0),
        (15.87, 0.213, 0.613),
        (16.21, 0.17, 0.86),
        (16.553, 0.167, 0.43),
        (17.5, 0.71, 0.0),
        (18.37, 0.31, 0.13),
    )
    arches = (
        (0, 0.11),
        (2.37, 0.413),
        (5.73, 0.23),
        (11.17, -0.27),
        (13.71, -0.41),
        (15.47, 0.61),
        (16.01, 0.37),
        (17.33, 0.077),
        (END, 0.071),
    )
    face = act(head, neck, END, name, words, arches, smile=True, astonished=True)
    # Into the skin's per-vertex colour. The corner follows the smile
    # and there is no loose decal to slip across the mouth as it opens.
    overlay = face.data.color_attributes.active_color
    if not overlay or overlay.domain != "POINT":
        raise ValueError("Missing lip tint on Zhang")
    count = 0
    for v, pigment in zip(face.data.vertices, overlay.data, strict=True):
        x, y, z = v.co
        down = h - z - 0.071
        line = 0.0187 + 0.0033 * smooth(0.0, 0.009, down)
        amount = exp(-(((x - line) / 0.0033) ** 2) - ((down - 0.0031) / 0.0107) ** 4) * smooth(
            -0.101, -0.114, y
        )
        if amount > 0.01:
            r, g, b, a = pigment.color
            pigment.color = (r * (1 - 0.39 * amount), g * (1 - 0.961 * amount), b * (1 - 0.877 * amount), a)
            count += 1
    if count < 6:
        raise ValueError(f"Lost Zhang's lip corner: {count}")
    head.attach(neck, eyes((0.81, 3.11, 4.33, 7.07, 11.81, 13.77, 15.91, 18.11), END))
    lashes(head)


def guess(t):
    lift = smooth(1.41, 3.417, t)
    sharp = moment(t, 5.41, 6.13, 7.11, 8.93)
    suspect = moment(t, 7.137, 8.271, 10.83, 13.217)
    frown = smooth(14.61, 16.713, t)
    body = (
        0.017 - 0.067 * lift + 0.097 * sharp + 0.059 * frown + 0.009 * sin(t * 2.91),
        0.013 * cos(1.7 * t),
        -0.17 + 0.219 * sharp + 0.111 * suspect,
    )
    glance = (
        0.031 - 0.073 * lift + 0.193 * sharp + 0.361 * suspect - 0.031 * frown,
        0.061 - 0.083 * sharp,
        0.217 - 0.109 * sharp + 0.19 * suspect - 0.071 * frown,
    )
    return body, glance


def silent(t):
    see = moment(t, 4.27, 7.131, 9.37, 10.47)
    turn = smooth(9.73, 11.17, t)
    slight = moment(t, 10.53, 11.23, 11.37, 12.071)
    body = (0.017 + 0.061 * turn + 0.009 * sin(2.3 * t), 0.017 * cos(t), 0.087 - 0.251 * turn)
    watch = (
        0.121 + 0.203 * see - 0.091 * turn,
        0.079 * turn - 0.121 * slight,
        0.47 - 0.91 * turn + 0.133 * slight,
    )
    return body, watch


def bystander(side, t):
    wait = hand_pose(side, 0.21, -0.271, 1.071 + side * 0.049, (-side * 0.89, 0.09, -0.631))
    return blend(lowered(side), wait, moment(t, 3.03, 5.371, 10.273, 13.171))


def cast():
    standing(
        "Zhang",
        ZHANG,
        -0.429,
        END,
        load,
        support,
        "indigo",
        "linen",
        "porter",
        answer,
        prop=lambda side, _: sword() if side > 0 else None,
        hand_fit=palms,
    )
    position, _ = support(1, 0)
    for label in ("palm", "wrist bone"):
        fit_join(bpy.context.scene.objects["Zhang | arm +1 | " + label], position)
    eyes_at = eyes((0.61, 3.41, 5.813, 7.09, 9.13, 12.27, 15.57, 17.21), END)
    phrases = (
        (6.07, 0.21, 0.71),
        (6.51, 0.17, 0.37),
        (6.831, 0.193, 0.61),
        (7.25, 0.241, 1.0),
        (7.71, 0.151, 0.59),
        (8.37, 0.271, 0.87),
        (9.125, 0.29, 0.0),
        (10.23, 0.23, 0.41),
    )
    brows = (
        (0, 0.071),
        (3.11, 0.231),
        (5.41, 0.093),
        (6.17, 0.913),
        (7.37, 0.51),
        (9.71, -0.31),
        (13.17, -0.21),
        (END, 0.13),
    )
    face = mistress(eyes_at, END, lambda t: guess(t)[1], words=phrases, brows=brows)
    standing(
        "Yuyao",
        YU,
        -2.83,
        END,
        guess,
        receiving_hand,
        "keeperSilk",
        "gold",
        "mender",
        face,
        belt="teal",
        adornments=finery,
    )
    dan = partial(restored, timing=eyes((0.71, 3.197, 5.471, 8.917, 10.13, 11.51, 14.81, 17.97), END))
    standing("Danyun", DAN, -1.47, END, silent, bystander, "oldLinen", "fadedIndigo", "dyer", dan)
