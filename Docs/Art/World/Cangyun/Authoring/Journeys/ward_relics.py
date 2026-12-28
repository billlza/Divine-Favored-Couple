"""The second court shows what Dan Bai sees now, after the cut.
The fallen figures and their folded panels remain on the paving.
"""

from math import cos, pi, sin
from random import Random

import bpy
from mathutils import Euler, Quaternion, Vector
from mathutils.bvhtree import BVHTree

from chen_portrait import MOUTH, portrait
from garment import smooth
from geometry import Model
from jade_players import moment
from jiange_house import eyes
from palm_fit import blend, frame
from quiet_portrait import lids
from recalled_guard import END, FLOOR, HOLD, TIMES, robe
from sleepers import fallen
from speaking import act
from street_actor import HIP, gesture, head_and_torso, trousers

UP = Vector((0, 0, 1))
BASE = Vector((4.971, 21.213, FLOOR))
REMAINS = Vector((4.657, 20.401, FLOOR))
OTHER = Vector((6.741, 19.611, FLOOR))
WITNESS = Vector((4.131, 18.49, FLOOR - 0.00371))


def aftermath():
    rng = Random("East ward | fallen")
    first = fallen(
        "East | Ling",
        REMAINS,
        -pi / 2,
        rng,
        role="mender",
        coat="keeperSilk",
        trim="gold",
        turn=-0.251,
        fold=-0.09,
        belt="deepBand",
    )
    fallen(
        "East | Quan",
        OTHER,
        0.617,
        rng,
        role="dyer",
        coat="peacockCloth",
        trim="silver",
        turn=0.371,
        fold=0.143,
        belt="deepBand",
    )
    bpy.context.view_layer.update()
    points = []
    faces = []
    for o in first:
        j = len(points)
        points.extend([o.matrix_world @ v.co for v in o.data.vertices])
        faces.extend([[i + j for i in f.vertices] for f in o.data.polygons])
    return BVHTree.FromPolygons(points, faces)


def clasp(ground):
    x, y = -0.131, -0.803
    # Follow the top of the folded sash. The outer lip of the medallion
    # is above it, while the convex back supports the centre.
    m = Model("East | buckle")
    m.lathe(
        "gold",
        (0, 0, 0),
        [(0.013, 0), (0.041, 0.0037), (0.049, 0.009), (0.047, 0.014), (0.041, 0.015), (0.037, 0.011)],
        sides=47,
    )
    m.hoop("bronze", (0, 0, 0.0137), 0.044, 0.0027, sides=47)
    m.cushion("jade", (0, 0, 0.012), (0.037, 0.037, 0.0117), loops=17, sides=34)
    for j in range(14):
        a = 2 * pi * j / 14
        m.cushion("pearlGlaze", (0.041 * cos(a), 0.041 * sin(a), 0.0153), (0.0027, 0.0027, 0.0031), sides=7)
    contact = BASE + Vector((x, y, 0))

    def hits(z):
        points = [contact + Vector(v) + UP * z for v in m.points]
        return bool(ground.overlap(BVHTree.FromPolygons(points, m.faces)))

    high = 0.351
    for _ in range(80):
        low = high - 0.003
        if hits(low):
            break
        high = low
    else:
        raise ValueError("Missing support under the clasp")
    for _ in range(12):
        mid = (high + low) / 2
        if hits(mid):
            low = mid
        else:
            high = mid
    m.points = [tuple(contact + Vector(v) + UP * (high + 0.00029)) for v in m.points]
    m.build()
    return Vector((x, y, max(v[2] for v in m.points) - FLOOR))


def attention(t):
    look = moment(t, 10.411, 11.673, 14.417, 16.317)
    wary = smooth(15.31, 17.317, t)
    return (0.031 + 0.107 * look - 0.097 * wary + 0.017 * sin(t * 2.13), 0.031 * look, -0.137 * look), (
        0.167 + 0.241 * look + 0.113 * wary + 0.013 * cos(t * 1.71),
        0.047 * look - 0.093 * wary,
        0.137 * look + 0.017 * cos(t * 2.17),
    )


def grin(name, base, neck):
    head = portrait(name, base, 1.568)
    breaths = (
        (15.377, 0.19, 0.391),
        (15.771, 0.177, 0.337),
        (16.0, 0.173, 1),
        (16.41, 0.181, 0.171),
        (16.771, 0.317, 0.051),
        (17.117, 0.29, 0.091),
        (17.5, 0.287, 0),
        (18.01, 0.31, 0.091),
    )
    brows = (
        (0, 0.0),
        (10, 0.0),
        (11.37, 0.33),
        (13.317, 0.117),
        (15.711, 0.471),
        (16.71, 0.873),
        (17.77, 0.531),
        (19.13, 0.19),
        (END, 0.057),
    )
    act(head, neck, END, name, breaths, brows, smile=True, astonished=True, mouth=MOUTH)
    head.attach(neck, eyes((2.71, 6.71, 10.77, 13.413, 15.791, 17.331, 19.471), END))
    lids(head)


def squat(t):
    examine = moment(t, 10.717, 13.317, 15.53, 17.131)
    rest = moment(t, 16.47, 17.931, 18.331, 19.871)
    offset = Vector((-0.011 * examine, 0.117 - 0.091 * examine, -0.213 - 0.157 * examine + 0.031 * rest))
    torso = Euler(
        (0.491 + 0.523 * examine - 0.091 * rest, 0.027 * examine, -0.013 - 0.041 * examine + 0.079 * rest)
    )
    look = (
        0.237 + 0.031 * examine - 0.369 * rest + 0.019 * sin(t * 2.91),
        -0.073 * rest,
        0.071 + 0.091 * rest,
    )
    return offset, torso, look


def finger(peak):
    from palm_fit import glove

    hand = glove("Measure", -1, role="porter", gesture="indicate")
    rot = frame((0.271, -0.617, -0.731), (0.913, 0.073, -0.27))
    bottom = min((rot @ Vector(p) for p in hand.points), key=lambda p: p.z)
    return peak + UP * 0.00041 - bottom, rot


def search(s, t, hip, bend, target):
    if s == 1:
        return Vector((0.391, -0.153, 1.017)), frame((0.273, 0.271, -1), (-0.893, -0.117, -0.227))
    point, angles = target
    a = moment(t, 11.171, 13.571, 15.413, 17.313)
    weight = moment(t, 13.67, 14.117, 15.271, 15.411)
    inv = bend.to_quaternion().inverted()
    local = HIP + inv @ (point + UP * (0.057 * (1 - weight)) - hip - HIP)
    aim = (local, inv @ angles)
    rest = (Vector((-0.337, -0.331, 1.071)), frame((0.027, -0.527, -0.63), (0.893, -0.17, -0.23)))
    centre, turn = blend(rest, aim, a)
    # Clear the raised thigh on both the outward reach and the recovery.
    lift = 4 * a * (1 - a)
    return centre + Vector((-0.061, -0.019, 0.053)) * lift, turn


def examine_belt(peak):
    goal = finger(peak)
    sequence = [squat(max(HOLD, t)) for t in TIMES]
    chest, hips, looks = [], [], []
    for shift, r, gaze in sequence:
        chest.append((shift, r))
        hips.append((shift, Quaternion(UP, 0.41 * r.z)))
        looks.append(gaze)
    waist = head_and_torso(
        "Chen",
        BASE,
        chest,
        looks,
        Random("East | Chen"),
        "porter",
        "litCoat",
        "vinyl",
        portrait_fit=grin,
        hood=True,
    )
    for s in (-1, 1):
        shoe = Vector((0.073 * s, 0.077 * s, 0))
        trousers(f"Chen | leg {s}", BASE, s, hips, [shoe] * len(chest), laced=True)
        hand = [search(s, t, shift, r, goal) for t, (shift, r, _) in zip(TIMES, sequence, strict=True)]
        gesture(
            f"Chen | cuff {s}",
            BASE,
            s,
            hand,
            "porter",
            waist,
            "litCoat",
            ribbed=True,
            pose="indicate" if s < 0 else "rest",
        )


def relics():
    surface = aftermath()
    buckle = clasp(surface)
    examine_belt(buckle)
    robe(
        "Dan Bai",
        WITNESS,
        BASE,
        "dyer",
        "iceSilk",
        "deepBand",
        attention,
        (0.721, 0.407, 0.317),
        (1.13, 4.71, 8.31, 11.131, 13.7, 16.313, 17.437, 19.13),
        False,
    )
