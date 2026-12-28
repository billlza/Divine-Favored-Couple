"""The first visit ends with both feet planted. The return visit
uses exactly the same seated cut before Yuyao lifts from the cushion.
"""

from functools import partial

from mathutils import Euler, Vector

from arm_ik import free_hand
from court_dress import mistress
from jiange_house import eyes, hand_pose
from movement import FPS, joint
from offering import finery
from palm_fit import blend, glove
from phoenix_exit import COAT, EDGE, FLOOR, X, Y, lap, lift, transfer
from procession import SIDES, SOLED, ZERO, leg_pair, pleats, procession
from quiet_portrait import lids as close_lids
from quiet_portrait import temples


class Seated:
    def __init__(self, x=X, y=Y):
        self.x = x
        self.first = self.last = y

    steps = 0
    rest = None

    @staticmethod
    def runs():
        return ()

    def gait(self, label, elevation, end, *, prelude):
        if prelude is None or prelude(0) != prelude(end):
            raise ValueError("A seated visit requires stationary foot and seat contacts")
        a = Vector((self.x, self.first, elevation(self.first) - SOLED + 0.00042))
        times = [i / FPS for i in range(1 + round(end * FPS))]
        hips = [(t, prelude(t)[0], ZERO) for t in times]
        feet = {s: [(t, ZERO, Euler(ZERO)) for t in times] for s in SIDES}
        root = joint(label + " | seat", a, [hips[0], hips[-1]])
        boots = {s: joint(f"{label} | sole {s:+}", a, [feet[s][0], feet[s][-1]]) for s in SIDES}
        leg_pair(label, a, hips, feet, end, prelude=prelude)
        return a, root, boots, [(0.0, 0.0) for _ in times]


def skirt(hem, walk):
    if any(left or right for left, right in walk):
        raise ValueError("A travelling hem needs the release and stride keys")
    pleats(hem, lift=0.031)
    for v in hem.data.vertices:
        v.co = lap(*v.co)[0]
    hem.data.update()


def attend(s, amount):
    rest = hand_pose(s, 0.343, -0.235, 1.091, (-0.23 * s, -0.64, -0.651))
    high = hand_pose(s, 0.317, -0.41, 1.218, (-0.21 * s, -0.714, 0.097), (-0.371 * s, -0.12, 0.631))
    return blend(rest, high, amount)


def sleeves(movement):
    def make(name, base, chest, times):
        for s in SIDES:
            label = f"{name} | arm {s:+}"
            free_hand(
                label,
                base,
                s,
                [movement(s, t) for t in times],
                COAT,
                EDGE,
                chest,
                role="mender",
                palm=glove(label, s, role="mender"),
                tied=True,
                layered=True,
                phase=1.71 + 0.891 * s,
                outward=1.171,
                setback=0.091 if s > 0 else 0.089,
            )

    return make


def witness(hold, blinks, end):
    return [
        (0, 1),
        (hold, 1),
        (hold + 0.137, 0.37),
        (hold + 0.251, 0.031),
        (hold + 0.39, 0),
        *eyes(blinks, end)[1:],
    ]


def recover(end, mood, lids, words, arches, movement, *, path=None, seated=None):
    if (path is None) != (seated is None):
        raise ValueError("A rising pose must drive both the path and the garment")
    face = mistress(
        lids, end, lambda t: mood(t)[1], words=words, brows=arches, hair_fit=temples, lash_fit=close_lids
    )
    return procession(
        "Yuyao",
        Seated() if path is None else path,
        lambda _d: FLOOR,
        end,
        mood,
        face,
        sleeves(movement),
        role="mender",
        coat=COAT,
        edge=EDGE,
        belt="teal",
        adornments=finery,
        prelude=(lambda _: lift(0)) if path is None else partial(lift, curve=seated),
        drape=skirt if path is None else partial(transfer, path=path, curve=seated),
    )
