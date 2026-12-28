"""Yue Qianchi wakes on her own clock and tests the dream with her palm."""

from dataclasses import replace
from math import sin

import bpy
import numpy as np
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree

from arm_ik import free_hand
from company import fittings
from court_dress import lip_colour
from cylindrical_grip import carpal
from garment import smooth
from hand_join import fit_join
from jade_players import moment
from jasmine import jasmine
from jiange_house import hand_pose
from palm_fit import blend, frame, glove, sample
from phoenix_exit import lift
from procession import NECK, procession
from quiet_portrait import lids
from quiet_seat import Seated, skirt, witness
from seated_portrait import Portrait, heads
from speaking import act

END = 18.5
FLOOR = 16.349
TOP = FLOOR + 0.124
YUE = (3.817, 15.137)
CHEN = Vector((5.697, 12.117, TOP))
CONTACT = 12.0
COAT = "tideWeave"
EDGE = "oldLinen"


def waking(t):
    wake = smooth(1.31, 3.07, t)
    focus = smooth(3.0, 4.7, t)
    watch = moment(t, 3.21, 6.31, 8.63, 10.17)
    prepare = moment(t, 9.211, 11.33, 12.17, 13.27)
    recoil = moment(t, CONTACT, 12.18, 12.25, 12.931)
    blink = moment(t, 11.91, 12.121, 12.341, 13.541)
    laugh = moment(t, 13.71, 14.91, 16.13, 17.2)
    breath = 0.017 * sin(2.371 * t) + 0.019 * sin(13.17 * t) * laugh
    lean = (
        0.213
        - 0.17 * wake
        - 0.097 * focus
        + 0.067 * watch
        + 0.071 * prepare
        + 0.059 * recoil
        + 0.043 * laugh
        + 0.57 * breath,
        -0.049 + 0.051 * focus - 0.051 * prepare - 0.057 * recoil,
        0.041 + 0.107 * focus - 0.13 * prepare + 0.041 * laugh,
    )
    gaze = (
        0.291
        - 0.311 * wake
        - 0.111 * focus
        - 0.067 * watch
        + 0.111 * prepare
        + 0.137 * blink
        + 0.16 * laugh
        - 0.53 * breath,
        0.033 + 0.057 * watch - 0.071 * prepare - 0.175 * recoil - 0.079 * laugh,
        0.031 + 0.339 * focus + 0.071 * watch - 0.274 * prepare - 0.193 * recoil + 0.13 * laugh,
    )
    return lean, gaze


def awake(name, role, base, neck, h):
    head = Portrait(name, role, base, h, iris="irisGlaze")
    head.pattern = replace(head.pattern, skin=(0.617, 0.351, 0.243), hair=(0.039, 0.026, 0.02))
    heads.build(head, beard=False, headwear=False)
    lip_colour(head)
    jasmine(head, neck, formal=True, tucked=1)
    smiles = (
        (13.97, 0.291, 0.31),
        (14.27, 0.197, 0.171),
        (14.62, 0.193, 0.79),
        (14.939, 0.17, 0.47),
        (15.31, 0.18, 0.33),
        (15.597, 0.13, 0.717),
        (16.013, 0.23, 0.413),
        (393 / 24, 0.181, 1.0),
        (16.593, 0.157, 0.71),
        (17.031, 0.217, 0.39),
        (17.271, 0.177, 0.531),
        (18.0, 0.37, 0.0),
    )
    brows = (
        (0, -0.23),
        (1.91, -0.17),
        (2.71, 0.23),
        (4.73, 0.81),
        (7.41, 0.531),
        (9.917, 0.37),
        (11.91, 0.19),
        (12.21, -0.61),
        (13.53, 0.317),
        (14.173, 0.77),
        (15.43, 0.231),
        (17.317, 0.13),
        (END, 0.217),
    )
    act(head, neck, END, name, smiles, brows, smile=True, astonished=True)
    head.attach(neck, witness(2.291, (3.33, 5.671, 8.171, 10.713, 12.037, 12.571, 14.21, 16.217, 17.71), END))
    lids(head)


def palm_surface(palm, head):
    """Solve first contact against the actual cheek at rest. The hand
    subsequently inherits the changing jaw frame during the brief hold."""
    skin = BVHTree.FromPolygons(
        [v.co for v in head.data.vertices], [f.vertices[:] for f in head.data.polygons]
    )
    outward = Vector((0.58, -1.079, -0.082)).normalized()
    pose = frame((-0.818, 0.081, 0.91), -outward)
    shape = [pose @ Vector(q) for q in palm.points]
    wrist = Vector((0.127, -0.11985, 1.435))

    def collides(d):
        hand = BVHTree.FromPolygons([q + wrist + outward * d for q in shape], palm.faces)
        return bool(skin.overlap(hand))

    low, high = -0.073, 0.097
    if not collides(low) or collides(high):
        raise ValueError("Unable to find the surface at Yue's cheek")
    for _ in range(19):
        mid = 0.5 * (low + high)
        if collides(mid):
            low = mid
        else:
            high = mid
    return wrist + outward * (high + 0.00061), pose


def touch_cheek(fit, t):
    wrist, pose = fit
    r = Euler(waking(t)[1]).to_quaternion()
    return NECK + r @ (wrist - NECK), r @ pose


def settle(s, t):
    wait = hand_pose(s, 0.343, -0.235, 1.091, (-0.293 * s, -0.89, -0.37))
    ease = hand_pose(s, 0.293, -0.297, 1.117, (-0.413 * s, -0.897, -0.217))
    return blend(wait, ease, moment(t, 1.47, 3.317, 12.337, 15.31))


def test_dream(fit, t):
    if t < 9.0:
        return settle(1, t)
    touch = touch_cheek(fit, t)
    ready = hand_pose(1, 0.391, -0.279, 1.177, (-0.23, -0.914, 0.341), (-0.93, 0.073, 0.173))
    lift = hand_pose(1, 0.321, -0.193, 1.373, (-0.317, -0.61, 0.71), (-0.93, 0.071, 0.13))
    near = (touch[0] + Vector((0.079, -0.017, 0.006)), touch[1])
    away = hand_pose(1, 0.257, -0.291, 1.307, (-0.47, -0.573, 0.71), (-0.831, 0.041, 0.271))
    return sample(
        (
            (9.0, settle(1, t)),
            (10.57, ready),
            (11.281, lift),
            (11.473, lift),
            (11.909, near),
            (CONTACT, touch),
            (12.051, touch),
            (12.271, near),
            (13.171, away),
            (14.73, ready),
            (16.31, settle(1, t)),
        ),
        t,
    )


def arms(name, base, chest, times):
    for s in (-1, 1):
        key = f"{name} | arm {s:+}"
        palm = glove(key, s, role="dyer", gesture="clap" if s > 0 else "rest")
        fit = fittings("dyer")["hand"]
        # Hand frames mirror across the transverse wrist axis.
        reflect = np.array([1.0, 1.0, float(s)])
        points = np.asarray(palm.points) * reflect
        palm.points = list(map(tuple, carpal(points, fit, (0.0, -1.0, -0.016)) * reflect))
        if s > 0:
            contact = palm_surface(palm, bpy.context.scene.objects[name + " | visage"])
            poses = [test_dream(contact, t) for t in times]
        else:
            poses = [settle(s, t) for t in times]
        free_hand(
            key,
            base,
            s,
            poses,
            COAT,
            EDGE,
            chest,
            role="dyer",
            palm=palm,
            tied=True,
            layered=True,
            phase=1.17 + s * 0.81,
            outward=1.37,
            setback=0.089,
        )
        for part in ("palm", "wrist bone"):
            fit_join(bpy.context.scene.objects[key + " | " + part], poses[0][0])


def recover():
    procession(
        "Yue",
        Seated(*YUE),
        lambda _: TOP,
        END,
        waking,
        awake,
        arms,
        role="dyer",
        coat=COAT,
        edge=EDGE,
        belt="indigo",
        prelude=lambda _: lift(0),
        drape=skirt,
    )
