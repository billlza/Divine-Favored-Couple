"""Walk down from the low load floor onto the grass, one planted foot at a time."""

from math import pi, sin, sqrt

from chen_portrait import portrait
from court_dress import lashes
from garment import smooth
from jiange_house import eyes, hand_pose
from lin_portrait import SCALE, lin_face
from mathutils import Euler, Quaternion, Vector
from movement import bind, joint
from street_actor import HIP, gesture, head_and_torso, trousers
from summit_airframe import DECK, END, FPS, PARKED, TIMES, UP, ZERO
from travellers import footfalls

STEP_OUT = 0.617


def threshold(name, distance, scale, t0, t1, steps):
    """Keep each heel on the deck until its sole clears the sill.
    The trailing foot remains there while the leading foot descends.
    Positions below are relative to the scaled actor's initial mark.
    """
    length = distance / scale
    first, next_step = 17, 15
    root, plants, _ = footfalls(
        name, ZERO, (0, length, 0), t0, t1, steps, heave=0.011, lift=0.094, lead_frames=(first, next_step)
    )
    hips, shoes = [], {-1: [], 1: []}
    start = round(t0 * FPS)
    interval = length / steps
    for i in range(len(TIMES)):
        tick = min(len(root) - 1, max(0, i - start))
        _, origin, angles = root[tick]
        pos = Vector(origin)
        turn = Quaternion(UP, pi + angles[2])
        height = 0
        for s, arc in shoes.items():
            p = Vector(plants[s][tick][1])
            # Release into a swing only after the ball of the foot has
            # lifted. Lock its horizontal position again at heel strike.
            nearest = interval * round(p.y / interval)
            p.y = nearest + smooth(0.003, 0.019, p.z) * (p.y - nearest)
            # Time the descent to heel strike. At half phase the front
            # foot is still above the sill. The trailing foot travels
            # nearly twice as far before reaching its own first plant.
            phase = tick / first if s > 0 else (tick - first) / next_step
            fall = DECK * smooth(0.547 if s > 0 else 0.281, 0.983, phase) / scale
            p.z -= fall
            arc.append(p)
            height -= fall * 0.5
        pos.z += height + 0.034
        # Lower the pelvis while the two heels are on different floors.
        # Preserve segment lengths instead of stretching the planted leg.
        for s in shoes:
            joint_pos = pos + HIP + turn @ Vector((s * 0.096, 0, 0))
            ankle = shoes[s][-1] + Vector((-s * 0.131, -0.031, 0.102))
            span2 = (joint_pos.xy - ankle.xy).length_squared
            limit = sqrt(0.824**2 - span2)
            pos.z -= max(0, joint_pos.z - ankle.z - limit)
        hips.append((pos, turn, angles[0], angles[1]))
    return hips, shoes


def passenger(parent, rng, *, lin):
    x, stop = (0.421, 7.131) if lin else (-0.337, 11.717)
    scale = SCALE if lin else 1.0
    name = "Lin" if lin else "Chen"
    coat = "agencyBlue" if lin else "nightWool"
    base = PARKED + Vector((x, STEP_OUT, DECK - 0.003 * scale + 0.00031))
    station = joint(name + " | cabin mark", base, [(t, ZERO, ZERO) for t in (0, END)], parent=parent)
    station.scale = (scale,) * 3
    start, finish, steps = (8.047, 16.917, 23) if lin else (8.613, 19.574, 28)
    hips, shoes = threshold(name, stop - base.y, scale, start, finish, steps)
    body, looks, wrists = [], [], {-1: [], 1: []}
    for i, t in enumerate(TIMES):
        pos, _, pitch, lean = hips[i]
        swing = shoes[1][i].y - shoes[-1][i].y
        off = smooth(start - 0.171, start + 0.33, t) * (1 - smooth(start + 0.511, start + 1.12, t))
        door = smooth(14.117, 15.981, t)
        after = smooth(16.331, 17.931, t)
        yaw = pi + 0.11 * swing + (0.67 if lin else -0.317) * after
        body.append((pos, Euler((pitch + 0.093 * off, lean, yaw))))
        look = 0.061 + 0.474 * off - 0.192 * door + 0.151 * after
        scan = 0.11 * sin(t * 1.87) + 0.431 * door - (1.34 if lin else 1.21) * after
        looks.append((look, -0.037 * sin(t * 1.63), scan))
        for s, path in wrists.items():
            tangle = 0.041 * sin(1.41 * t + s)
            reach = smooth(start + 0.867, start + 1.763, t)
            push = (0.227 + 0.223 * reach) * swing * s
            ahead = -0.083 + push
            flex = 0.567 - 0.031 * off - 0.027 * max(0, -push)
            lateral = 0.269 + 0.027 * reach + 0.019 * off
            drop = sqrt(flex * flex - ahead * ahead - (lateral - 0.197) ** 2)
            path.append(hand_pose(s, lateral, ahead, 1.335 - drop, (0.057 * s, 1.97 * push - 0.23 + tangle, -1)))
    for side in (-1, 1):
        trousers(
            f"{name} | leg {side}",
            base,
            side,
            [(loc, q) for loc, q, _, _ in hips],
            shoes[side],
            station=station,
            laced=True,
            turns=[pi] * len(TIMES),
        )

    def fit(label, mark, neck):
        blinks = (2.141, 6.427, 9.371, 11.841, 16.197, 18.714) if lin else (3.71, 7.437, 9.731, 13.31, 17.631)
        if lin:
            lin_face(label, mark, neck, END, blinks)
        else:
            head = portrait(label, mark, 1.568)
            head.attach(neck, eyes(blinks, END))
            lashes(head)

    role = "dyer" if lin else "porter"
    waist = head_and_torso(name, base, body, looks, rng, role, coat, "fibre" if lin else "vinyl", portrait_fit=fit)
    bind(waist, station)
    for side, moves in wrists.items():
        # Direct the elbow mostly back. The wider tool-carrying pole
        # used for the briefing gives an exaggerated flare while walking.
        poles = [Vector((side * 0.28, 1.0, -0.31)) for _ in TIMES]
        gesture(name + f" | arm {side:+}", base, side, moves, role, waist, coat, ribbed=True, poles=poles)


def passengers(parent, rng):
    passenger(parent, rng, lin=True)
    passenger(parent, rng, lin=False)
