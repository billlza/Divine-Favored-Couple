"""Li Buyi and the three later landings, with Wang between the parties."""

from dataclasses import replace
from functools import partial
from math import cos, sin

from arm_ik import free_hand
from court_dress import lashes
from daliang import beard
from disciple_groom import tied_knot
from garment import sculpt, smooth
from jiange_house import eyes, hand_pose, lowered
from kunlun_steps import END, IMPACT, LEAD, MARKS, Arrival, swept
from palm_fit import blend, glove
from procession import pleats, procession
from returning_pair import GROUND
from scent_cast import WANG
from seated_portrait import Portrait, heads
from speaking import act
from standing_cast import close_face, standing
from tide_voices import beat, say

OBSERVER = (2.871, -43.417, GROUND - 0.00543)
STRIKE = IMPACT / 24


def senior(name, role, base, neck, h):
    head = Portrait(name, role, base, h, iris="irisGlaze")
    head.pattern = replace(head.pattern, skin=(0.517, 0.301, 0.21))
    heads.build(head, beard=False, headwear=False)
    tied_knot(head, neck)
    words = say((116, (0.57, 0.731, 0.31, 1., 0.0, 0.31, 0.217)),
                (174, (0.517, 0.113, 0.817, 0.271, 0.311, 0., 0.73, 0.117)),
                (309, (0.217, 0.61, 0.313, 0.0)), (563, (0.31, 0.71, 0.17, 0.0)))
    brows = ((0, 0.19), (3.77, -0.71), (4.91, -0.131), (6.71, 0.417), (8.31, -0.47),
             (11.137, -0.73), (13.173, 0.137), (16.31, -0.41), (22.31, -0.531),
             (25.831, 0.117), (26.391, 0.97), (26.71, -0.413), (END, 0.09))
    face = act(head, neck, END, name, words, brows, astonished=True)
    # Only the parted upper growth. It follows the upper jaw, not the
    # lower lip or the considerably longer beard worn by Daliang.
    beard(base, neck, face, END, name, (), h, chin_hair=False)
    times = eyes((2.71, 3.77, 5.31, 7.713, 9.117, 11.73, 14.317, 16.71,
                  19.117, 20.93, 23.137, 24.717, 25.77, 26.63), END)
    head.attach(neck, times)
    lashes(head)


def react(t, *, path):
    side = -1 if path.slot % 2 else 1
    a = path.compress(t)
    inspect = beat(t, 4.71, 6.117, 8.37, 10.537)
    waiting = beat(t, 10.13, 12.73, 19.71, 22.937)
    block = beat(t, 23.713, 25.113, 26.417, 26.713)
    toss = path.recoil(t)
    lying = smooth(STRIKE, STRIKE + 0.71, t) if not path.slot else 0.0
    stung = smooth(STRIKE + 0.73, STRIKE + 1.61, t) if path.slot else 0.0
    fold = beat(t, STRIKE + 0.13, STRIKE + 0.71, STRIKE + 0.87, STRIKE + 1.33)
    breathe = 0.011 * sin(2.713 * t + path.slot) * (1 - 0.77 * lying)
    follow = side * beat(t, 26.71, 28.117, 32.73, 34.31) if path.slot in (1, 2) else 0.0
    return (
        (0.037 + 0.231 * a + 0.079 * inspect + 0.073 * block - 0.21 * toss + 0.173 * stung
         + 0.13 * fold - 0.051 * lying + breathe,
         0.033 * side * a - 0.073 * side * toss, 0.171 * inspect + 0.071 * waiting + 0.257 * follow),
        (0.071 + 0.217 * a + 0.27 * inspect - 0.137 * block + 0.26 * stung - 0.131 * toss
         + 0.173 * fold + 0.117 * lying,
         0.041 * side * inspect + 0.217 * lying,
         0.613 * inspect + 0.173 * waiting - 0.231 * toss - 0.411 * lying + 0.627 * follow),
    )


def guard(label, base, chest, times):
    side = -1
    name = label + " | arm -1"
    palm = glove(name, side, role="porter")
    poses = []
    for t in times:
        check = beat(t, 5.13, 6.917, 8.213, 10.173)
        defend = beat(t, 23.713, 25.831, 26.517, 27.431)
        recoil = beat(t, 26.517, 26.937, 27.113, 28.47)
        rest = lowered(side)
        show = hand_pose(side, 0.331, -0.341, 1.101, (-0.11, -0.713, -0.31))
        stop = hand_pose(side, 0.237, -0.437, 1.313, (0.31, -0.117, 1))
        away = hand_pose(side, 0.513, -0.217, 1.217, (-0.731, -0.11, 0.113))
        poses.append(blend(blend(blend(rest, show, check), stop, defend), away, recoil))
    free_hand(name, base, side, poses, "inkSatin", "silver", chest, role="porter",
              palm=palm, layered=True, outward=1.131, setback=0.081, tied=True, phase=1.13)


def hem(mesh, weights):
    if weights is not None:
        raise ValueError("Airborne robes hang from the pelvis, without walking pleats")
    pleats(mesh, lift=0.133)
    if mesh.name != LEAD + " | hem and shoes":
        return

    def shape(x, y, z):
        low = smooth(0.891, 0.23, z)
        turn = (x + 0.073 * low * sin(9.73 * z), y * (1 + 0.147 * low), z + 0.053 * low)
        # A hanging skirt becomes a train on the ground. Let the back
        # spread towards both sides, compressing only the trailing cloth.
        limit = (0.92371 - 0.596 + (z - 0.93) * cos(1.377)) / sin(1.377)
        width = max(0, y) / limit
        rear = y / (1 + width ** 6) ** (1/6)
        # Spread along the length of the cloth. A transverse shear
        # proportional to compression can invert the side pleats.
        drape = (x * (1 + 0.239 * low), rear, z)
        return turn, drape

    def weight(i):
        catch = beat(i, 88, 97, 99, 117)
        wind = beat(i, IMPACT - 3, IMPACT + 8, IMPACT + 9, IMPACT + 20)
        return catch + wind, smooth(IMPACT + 9, IMPACT + 20, i)

    sculpt(mesh, shape, weight, 1 + END * 24)


def visitors():
    for j, (name, x, d, landing, coat, edge) in enumerate(MARKS):
        path = Arrival(j)
        if not j:
            portrait = senior
        else:
            portrait = close_face(
                END, tuple(s + 0.117*j for s in (2.73, 3.93, 5.47, 7.173, 9.73, 11.13, 14.31,
                                                17.13, 20.91, 22.713, 25.313, 27.13, 29.71, 32.17)),
                skin=((0.391, 0.221, 0.113), (0.557, 0.33, 0.193), (0.471, 0.31, 0.171))[j - 1],
            )
        a, _ = procession(
            name, path, lambda _: GROUND, END, partial(react, path=path), portrait,
            None if j else guard, role="porter", coat=coat, edge=edge, belt="night",
            drape=hem, free_side=None if j else -1, together=j in (1, 3),
        )
        if not j:
            swept(a)


def caught(t):
    decide = beat(t, 13.131, 15.713, 17.317, 19.731)
    turn = beat(t, 16.47, 18.37, 20.917, 23.31)
    rise = beat(t, 24.71, 25.937, 26.31, 27.13)
    stop = beat(t, 26.417, 27.317, 29.93, 32.971)
    return (
        (0.041 + 0.047 * decide - 0.107 * rise + 0.113 * stop + 0.013 * sin(t * 2.17),
         -0.031 * turn, 0.131 * turn + 0.31 * stop),
        (0.041 + 0.103 * decide - 0.397 * rise + 0.131 * stop,
         -0.043 * decide, -0.117 + 1.13 * turn - 0.317 * stop),
    )


def intervene(s, t):
    indecision = beat(t, 14.13, 15.917, 18.31, 21.73)
    call = beat(t, 26.47, 27.37 + 0.117 * s, 29.73, 32.931)
    wait = hand_pose(s, 0.271, -0.317, 1.071, (-s * 0.731, -0.517, 0.117))
    hold = hand_pose(s, 0.407, -0.391, 1.313, (0.17 * s, -0.113, 1))
    return blend(blend(lowered(s), wait, indecision), hold, call)


def shouyi():
    words = say((369, (0.137, 0.31, 0.0)), (469, (0.17, 0.37, 0.0)),
                (642, (0.41, 0.81, 1, 0.31, 0.713, 0.0)),
                (686, (0.37, 0.737, 0.513, 0.831, 0.113, 0.0)))
    face = close_face(
        END, (1.73, 3.71, 5.317, 8.117, 11.31, 13.137, 15.73, 17.117, 20.17, 23.31, 25.17, 27.91, 30.71, 33.73),
        skin=(0.497, 0.29, 0.181), open_mouth=True, words=words,
        brows=((0, 0.), (4.37, 0.371), (11.73, -0.37), (15.713, -0.71), (18.37, -0.13),
               (20.17, -0.57), (24.117, 0.137), (26.371, 0.931), (28.17, -0.73), (END, -0.17)),
    )
    standing(WANG, OBSERVER, 0.313, END, caught, intervene, "teal", "gold", "porter", face, belt="inkSatin")
