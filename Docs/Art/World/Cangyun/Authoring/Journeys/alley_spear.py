"""Lingling's spear is a single rigid object, across both grip pivots.
Drive it in the torso frame. The lower body keeps its own planted feet
as she changes line, commits to a thrust, withdraws and sweeps back."""

from math import cos, pi, sin, tanh
from random import Random

from arm_ik import GRIP_WRIST, UP
from garment import smooth
from lin_portrait import SCALE, lin_face
from mathutils import Euler, Quaternion, Vector
from movement import FPS, bind, joint
from palm_fit import roll_wrist
from shaft_hand import shaft_hand
from street_actor import fist, head_and_torso, trousers
from travellers import footfalls
from watchers import FLOOR, spear

END = 20.0
BASE = Vector((8.917, 9.117, FLOOR - 0.00197))
HAND_WIDTH = 0.341
ZERO = (0.0, 0.0, 0.0)


def push(t, a, b, c, d):
    return smooth(a, b, t) * (1 - smooth(c, d, t))


def attacks(t):
    pierce = push(t, 0.913, 1.451, 1.57, 2.31) + push(t, 13.13, 13.653, 13.79, 14.473)
    sweep = push(t, 3.47, 4.31, 4.53, 5.33) + push(t, 15.71, 16.471, 16.71, 17.57)
    high = push(t, 2.37, 3.073, 3.53, 4.21) + push(t, 14.51, 15.39, 15.71, 16.33)
    parry = (
        push(t, 6.11, 6.97, 7.47, 8.83)
        + push(t, 10.33, 10.913, 11.43, 12.37)
        + push(t, 17.831, 18.717, 19.03, 19.831)
    )
    return pierce, sweep, high, parry


def grasp(t):
    jab, arc, raise_, block = attacks(t)
    draw = push(t, 0.173, 0.817, 1.017, 1.413) + push(t, 12.41, 13.09, 13.33, 13.61)
    # The butt travels outside the ribs on both strokes.
    hand = Vector(
        (
            0.273 - 0.079 * jab + 0.059 * arc + 0.017 * block + 0.049 * draw,
            -0.237 + 0.081 * draw - 0.064 * jab - 0.039 * raise_,
            1.151 + 0.117 * jab - 0.037 * arc + 0.067 * block + 0.093 * raise_ + 0.019 * sin(2.37 * t),
        )
    )
    yaw = -1.002 + 0.267 * jab - 0.413 * arc + 0.201 * block + 0.087 * sin(3.13 * t)
    slope = 0.211 - 0.217 * jab - 0.317 * arc + 0.331 * block + 0.631 * raise_ + 0.031 * cos(2.17 * t)
    axis = Vector((sin(yaw) * cos(slope), -cos(yaw) * cos(slope), sin(slope)))
    # Limit extension with the forward arm and carry the other palm by
    # exactly the same amount. The wrist solver never scales a forearm.
    reach = hand + HAND_WIDTH * axis - Vector((-0.197, 0, 1.335))
    distance = reach.length
    if distance > 0.529:
        radius = 0.529 + 0.031 * tanh((distance - 0.529) / 0.031)
        hand += reach * (radius / distance - 1.0)
    return hand, axis


def travel():
    # Build each step on the same level. Adjacent strokes share both feet.
    p = Vector()
    hips = []
    soles = {s: [] for s in (-1, 1)}
    for a, b, step, n in (
        (0.21, 1.53, (0.17, 1.26), 3),
        (2.23, 3.37, (0.813, 0.117), 2),
        (3.47, 4.71, (-0.53, 1.17), 3),
        (5.33, 6.91, (-1.137, -0.63), 3),
        (8.47, 10.13, (0.73, -1.43), 4),
        (11.17, 12.41, (0.63, 0.217), 2),
        (12.53, 13.77, (-0.17, 1.31), 3),
        (14.33, 15.47, (-0.917, -0.217), 2),
        (15.61, 16.97, (0.71, 1.071), 3),
        (17.317, 18.813, (0.61, -1.13), 3),
    ):
        q = p + Vector((*step, 0))
        # Match the imported frame rate exactly at weight transfers. If
        # a landing falls between two keys both shoes can briefly float.
        ticks = round(b * FPS) - round(a * FPS)
        stride, extra = divmod(ticks, n + 1)
        transfers = [stride + (i < extra) for i in range(n)]
        route, feet, _ = footfalls("Lin", p, q, a, b, n, heave=0.013, lift=0.109, lead_frames=transfers)
        for i, (time, delta, turn) in enumerate(route):
            tick = round(time * FPS)
            if len(hips) > tick:
                raise ValueError(f"Footfalls overlap at {time}")
            while len(hips) < tick:
                hips.append((p, 0.0))
                for track in soles.values():
                    track.append(p)
            hips.append((p + Vector(delta), turn[2]))
            for s, track in soles.items():
                track.append(p + Vector(feet[s][i][1]))
        p = q
    while len(hips) <= round(END * FPS):
        hips.append((p, 0.0))
        for track in soles.values():
            track.append(p)
    return hips, soles


def advance():
    actor = joint("Lin | alley", BASE, [(0, ZERO, ZERO), (END, ZERO, ZERO)])
    actor.scale = (SCALE,) * 3
    hip, feet = travel()
    posture = []
    head = []
    low = []
    hands = {s: [] for s in (-1, 1)}
    for tick, (p, step_turn) in enumerate(hip):
        t = tick / FPS
        first, cut, high, block = attacks(t)
        crouch = 0.043 + 0.053 * high + 0.081 * first + 0.027 * cut + 0.049 * block
        point = p - Vector((0, 0, crouch))
        flex = 0.091 + 0.187 * first - 0.097 * high + 0.091 * cut + 0.013 * sin(t * 3.13)
        yaw = 0.411 - 0.123 * first + 0.761 * cut - 0.411 * high - 0.297 * block + 0.031 * sin(t * 1.073)
        posture.append((point, Euler((flex, -0.077 * high + 0.083 * cut, pi + yaw + step_turn))))
        head.append((0.091 - 0.093 * first + 0.071 * cut, -0.041 * block, -0.67 * yaw - 0.183 * block))
        low.append((point, Quaternion(UP, step_turn)))
        hand, axis = grasp(t)
        orient = UP.rotation_difference(axis)
        hands[1].append((hand, orient))
        hands[-1].append((hand + axis * HAND_WIDTH, orient))

    def mask(name, base, neck):
        lin_face(name, base, neck, END, (0.47, 2.17, 5.17, 7.771, 10.137, 12.73, 14.23, 17.49, 19.67))

    body = head_and_torso(
        "Lin",
        BASE,
        posture,
        head,
        Random("Lingling | approach"),
        "dyer",
        "agencyBlue",
        "vinyl",
        portrait_fit=mask,
        hood=True,
    )
    bind(body, actor)
    for s in (-1, 1):
        trousers(f"Lin | leg {s:+}", BASE, s, low, feet[s], laced=True, station=actor)
        weapon = spear() if s > 0 else None
        if weapon is not None:
            weapon.points = [(x, y, z / SCALE) for x, y, z in weapon.points]
        hand = shaft_hand(f"Lin | arm {s:+} | grip", s, GRIP_WRIST)
        roll_wrist(hand, GRIP_WRIST)
        elbow_poles = [Vector((0.27, 0.2, -1.0))] * len(hands[s]) if s > 0 else None
        fist(
            f"Lin | arm {s:+}",
            BASE,
            s,
            hands[s],
            "dyer",
            body,
            "agencyBlue",
            weapon,
            ribbed=True,
            palm=hand,
            poles=elbow_poles,
        )
