"""Linchuan. The blade clears its case before the run. Measure the
talon against the actual cutting edge, including intermediate poses.
"""

from math import pi, sin
import bpy
from mathutils import Euler, Vector, Quaternion

from arm_ik import UP
from duelist import scabbard
from felines import rigid
from garment import smooth
from movement import FPS
from palm_fit import frame, sample
from siege import hand_sword
from street_actor import arm_pole, fist, gesture, head_and_torso, samples, trousers

END = 17.5
HIT = 4.875
RELEASE = 5.125
BASE = 6.158
START = Vector((-4.681, -0.31, BASE))
HAND = Vector((0.351, -0.012, 0.996))
CASE = Quaternion((1, 0, 0), -2.517)
AXIS = CASE @ UP
DRAW = 1.292
PULL = 0.761
ZERO = (0, 0, 0)


def black_steel():
    sword = hand_sword("Linchuan", ZERO, profile=(0.837, 0.79, 0.613))
    # Compact guard and pommel are fitted to a coat sleeve, quite
    # distinct from the broad crossguard worn with a silk robe.
    for i, (x, y, h) in enumerate(sword.points):
        if 0.064 < h < 0.184 and x * x + y * y > 0.0016:
            x, y = x * 0.448, y * 0.448
        if h < -0.081:
            h = -0.081 + 0.411 * (h + 0.081)
        sword.points[i] = (x, y, h)
    for j, k in enumerate(sword.keys):
        sword.keys[j] = {"blade": "blackSteel", "edge": "slateGlass", "jade": "ink", "gold": "iron"}.get(k, k)
    return sword


def belt(waist):
    case = scabbard()
    case.name = "Linchuan | scabbard"
    case.points = [
        tuple(HAND + CASE @ Vector((x * 2.789, y * 2.789, 0.207 + (z + 0.087) * 0.733))) for x, y, z in case.points
    ]
    for i, k in enumerate(case.keys):
        case.keys[i] = {"teal": "ink", "gold": "iron", "jade": "bronze"}.get(k, k)
    case.pole("vinyl", (0.147, 0.102, 1.047), HAND + AXIS * 0.254 - Vector((0.041, 0, 0)), 0.019, 0.014)
    case.pole("vinyl", (0.141, 0.036, 1.07), HAND + AXIS * 0.225 - Vector((0.036, 0, 0)), 0.02, 0.014)
    rigid(case, START, 0, 1, waist)


def sword_axis(t):
    if t <= DRAW:
        return HAND - AXIS * (PULL * smooth(0.311, DRAW, t)), CASE

    def mark(p, tilt, side=0):
        return Vector(p), Quaternion(UP, side) @ Quaternion((1, 0, 0), tilt)

    return sample(
        [
            (DRAW, (HAND - AXIS * PULL, CASE)),
            (1.546, mark((0.443, -0.353, 1.449), -3.364, 0.273)),
            (1.989, mark((0.369, -0.219, 1.181), 2.217, 0.273)),
            (3.589, mark((0.404, -0.338, 1.106), 1.781, 0.519)),
            (4.218, mark((0.399, -0.327, 1.091), 1.483, 0.691)),
            (4.538, mark((0.431, -0.271, 1.128), 1.341, 0.623)),
            (HIT, mark((0.278, -0.49, 1.382), 0.073, 0.21)),
            (RELEASE, mark((0.281, -0.458, 1.299), 0.167, 0.201)),
            (5.529, mark((0.296, -0.469, 1.49), 0.41, 0.034)),
            (6.117, mark((0.383, -0.323, 1.291), 1.316, 0.47)),
            (7.791, mark((0.391, -0.373, 1.128), 1.947, 0.271)),
            (10.47, mark((0.371, -0.393, 1.108), 1.877, 0.304)),
            (13.275, mark((0.321, -0.359, 1.315), 0.917, 0.438)),
            (END, mark((0.371, -0.421, 1.191), 1.15, 0.367)),
        ],
        t,
    )


def counter(rng):
    name = "Chen"
    root, feet = samples(name, START, END, [(1.836, 4.334, 4.933, 10)])
    posture = []
    guides = []
    looks = []
    blade = []
    empty = []
    for i, (delta, sway) in enumerate(root):
        t = i / FPS
        launch = smooth(1.451, 2.267, t) * (1 - smooth(4.061, 4.58, t))
        brace = smooth(4.397, 4.738, t) * (1 - smooth(5.162, 5.574, t))
        watch = smooth(7.31, 9.141, t)
        back = smooth(13.737, 15.136, t)
        pitch = 0.069 + 0.23 * launch - 0.201 * brace - 0.128 * back
        turn = (
            0.071 * sway.z
            + 0.294 * smooth(0.29, 1.181, t) * (1 - smooth(1.55, 1.914, t))
            + 0.216 * launch
            + 0.168 * watch
        )
        posture.append((delta, Euler((pitch, sway.y, pi + turn))))
        attention = 0.449 + 0.136 * sin(t * 2.576) - 0.376 * watch
        looks.append((-attention - 0.17 * launch, 0.039 * sin(t * 1.817), -0.133 + 0.287 * watch))
        blade.append(sword_axis(t))
        free_elbow = smooth(0.167, 0.612, t) * (1 - smooth(1.437, 1.881, t))
        return_cut = smooth(5.323, 5.672, t) * (1 - smooth(6.691, 7.481, t))
        guides.append(arm_pole(1).lerp(Vector((2.314, -0.116, -0.161)), free_elbow + return_cut))
        signal = smooth(3.887, 4.732, t) * (1 - smooth(5.29, 6.163, t))
        pos = Vector(
            (
                -0.328 - 0.111 * signal,
                -0.199 + launch * 0.121 + 0.091 * signal,
                0.957 + 0.096 * launch + 0.346 * signal,
            )
        )
        empty.append((pos, frame((-0.42, -0.477, -0.891 + 0.817 * signal), (0.23, 1, -0.783))))
    waist = head_and_torso(name, START, posture, looks, rng, "porter", "charcoal", "silver")
    lower = [(p, Quaternion(UP, s.z)) for p, s in root]
    for s in (-1, 1):
        trousers(name + f" | leg {s:+}", START, s, lower, feet[s])
    fist(name, START, 1, blade, "porter", waist, "charcoal", black_steel(), poles=guides)
    gesture(name + " | free", START, -1, empty, "porter", waist, "charcoal")
    belt(waist)
    return bpy.context.scene.objects["Linchuan | sword"]
