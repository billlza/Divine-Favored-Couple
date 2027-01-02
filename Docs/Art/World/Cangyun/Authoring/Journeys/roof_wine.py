"""The observers are on the finished roof, outside the construction site.
The cup remains in the same hand as Ren looks down and drinks from it.
"""

from math import pi, sin

from alley_spear import END, push
from arm_ik import UP
from geometry import Model
from jiange_house import hand_pose, lowered
from mathutils import Euler, Quaternion, Vector
from palm_fit import blend, frame, glove, on_palm
from standing_cast import NECK, close_face, standing
from tide_voices import say
from wine_court import cup

LEVEL = 4.991
REN = Vector((1.362, 9.317, LEVEL + 0.037))
GUEST = Vector((0.902, 11.471, LEVEL + 0.037))
WITNESS = Vector((0.858, 6.917, LEVEL + 0.037))
DRINKER = "Ren Wuchang"
# The contact rim is 0.46 mm in front of the lower lip through the
# measured 27–55 degree pour. Follow the neck instead of a world mark.
IMBIBE = Vector((0, -0.13123, 1.491))


def drink(t):
    return push(t, 6.137, 7.431, 8.931, 10.173)


def ren(t):
    up = drink(t)
    tilt = push(t, 7.31, 8.333, 8.537, 9.311)
    scorn = push(t, 9.317, 10.773, 12.271, 13.513)
    study = push(t, 13.127, 15.317, 17.317, 19.717)
    turn = push(t, 2.47, 4.713, 11.137, 13.431)
    chest = (0.061 + 0.011 * sin(t * 1.317) - 0.117 * up + 0.103 * study, 0.031 * turn, 0.171 * turn)
    gaze = (
        0.237 - 0.273 * up - 0.317 * tilt - 0.217 * scorn + 0.137 * study + 0.011 * sin(t * 2.31),
        -0.071 * turn + 0.073 * up,
        0.037 + 0.591 * turn - 0.513 * up - 0.271 * study,
    )
    return chest, gaze


def porcelain(name, side, palm):
    if side < 0:
        return None
    m = Model(name + " | glazed cup")
    cup(m, Vector())
    return on_palm(palm, m)


def cup_rim():
    palm = glove("Reference", 1, role="porter")
    template = porcelain("Reference", 1, palm)
    rim = max(v[0] for v in template.points)
    edge = [p for p in template.points if p[0] > rim - 0.00001]
    return Vector(max(edge, key=lambda p: p[2]))


def drinker(rim):
    def hands(side, t):
        if side < 0:
            point = hand_pose(side, 0.361, -0.417, 1.161, (0.217, -0.893, -0.417), (0.081, -0.117, 0.971))
            return blend(lowered(side), point, push(t, 9.831, 11.107, 12.37, 13.917))
        chest, gaze = ren(t)
        up = drink(t)
        head = Euler(gaze).to_quaternion()
        theta = 0.473 + 0.491 * push(t, 7.433, 8.313, 8.617, 9.29)
        tilted = head @ Quaternion((1, 0, 0), -theta) @ frame((-1.0, 0.0, 0.0), UP)
        lip = NECK + head @ (IMBIBE - NECK)
        touch = lip - tilted @ rim
        cancel = Euler(chest).to_quaternion().inverted()
        poise = (
            Vector((0.261, -0.317, 1.143 + 0.017 * sin(t * 1.937))),
            cancel @ frame((-0.671, -0.517, 0.0), UP),
        )
        high = (Vector((0.167, -0.37, 1.413)), cancel @ frame((-0.817, -0.327, 0.0), UP))
        lift = push(t, 5.57, 6.55, 9.617, 10.413)
        return blend(blend(poise, high, lift), (touch, tilted), up)

    return hands


def drinking():
    face = close_face(
        END,
        (1.173, 3.17, 5.71, 7.413, 8.77, 10.33, 12.83, 15.713, 18.417),
        skin=(0.491, 0.271, 0.191),
        open_mouth=True,
        words=say((230, (0.31, 0.73, 0.511, 1.0, 0.33, 0.87, 0.117)), (278, (0.731, 0.517, 0.87, 0.137, 0))),
        brows=(
            (0, 0.197),
            (2.13, 0.137),
            (5.41, 0.37),
            (8.47, 0.213),
            (9.53, 0.83),
            (10.93, 1.0),
            (11.37, 0.237),
            (12.83, 0.713),
            (14.53, 0.21),
            (END, 0.137),
        ),
    )
    standing(
        DRINKER,
        REN,
        pi / 2 + 0.173,
        END,
        ren,
        drinker(cup_rim()),
        "deepBand",
        "bronze",
        "porter",
        face,
        prop=lambda s, p: porcelain(DRINKER, s, p),
        outward=1.37,
    )


def spectators():
    for i, base in enumerate((GUEST, WITNESS)):

        def watching(t, first=i == 0):
            listen = push(t, 7.713, 9.31, 12.31, 13.77)
            speak = push(t, 3.1, 4.71, 6.73, 7.71) if first else 0.0
            return (
                (0.073 + 0.013 * sin(2 * t) + 0.067 * speak, 0.031 * speak, 0.147 * speak - 0.19 * listen),
                (
                    0.291 - 0.157 * speak - 0.131 * listen + 0.037 * sin(1.71 * t),
                    0.031 * listen,
                    (-0.51 if first else 0.63) * listen,
                ),
            )

        def hold(s, t, first=i == 0):
            if s < 0:
                return lowered(s)
            wrist = Vector((0.241, -0.347, 1.173 + 0.021 * sin(t * 1.73)))
            turn = Euler(watching(t, first)[0]).to_quaternion().inverted()
            return wrist, turn @ frame((-0.517, -0.731, 0), UP)

        voice = {}
        if not i:
            voice = {
                "open_mouth": True,
                "words": say((71, (0.31, 0.57, 0.17, 0.83, 1.0, 0.073, 0.71, 0.31, 0.821, 0.47, 0))),
                "brows": (
                    (0, 0.1),
                    (3.13, 0.31),
                    (4.71, 0.83),
                    (6.71, -0.217),
                    (8.47, 0.13),
                    (12.3, 0.39),
                    (END, 0.11),
                ),
            }
        face = close_face(
            END, (1.417 + i, 4.11, 6.717, 9.711 + i, 13.17, 16.3, 18.3 + i), skin=(0.58, 0.33, 0.231), **voice
        )
        name = ("Guest", "Onlooker")[i]
        standing(
            name,
            base,
            pi / 2 + (-0.227 if not i else 0.411),
            END,
            watching,
            hold,
            ("frostBrocade", "tideWeave")[i],
            "silver",
            "porter",
            face,
            prop=lambda s, p, n=name: porcelain(n, s, p),
        )
