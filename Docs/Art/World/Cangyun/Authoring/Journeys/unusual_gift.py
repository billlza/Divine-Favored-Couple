"""Chapter 304. Danyun sees what Yuyao has brought to the cell.
No cauldron test or powder is introduced before the later visit.
"""

from math import sin

from court_dress import mistress
from danyun import FLOOR, captive
from garment import smooth
from geometry import Model, light
from inspections import examine
from jiange_house import arm_path, eyes, hand_pose, lowered
from lotus_heights import medicinal
from mathutils import Euler
from movement import clip
from palm_fit import sample
from provisions import caddy, offered
from replay_camera import dolly, moves
from standing_cast import standing
from stonework import boulder
from undercroft import corridor
from yaochi_brazier import bench, jars

END = 13.75
MARK = (0.491, 22.373, FLOOR - 0.0065)
WORDS = (
    (7.125, 0.236, 0.17),
    (7.449, 0.287, 0.51),
    (7.973, 0.351, 0.864),
    (8.493, 0.321, 0.482),
    (9.019, 0.331, 0.281),
    (9.457, 0.346, 0.836),
    (9.917, 0.281, 0.369),
    (10.33, 0.411, 0.611),
    (10.797, 0.267, 1),
    (11.21, 0.243, 0.36),
    (11.581, 0.328, 0.763),
    (12.042, 0.317, 0),
    (12.433, 0.322, 0.731),
    (12.893, 0.23, 0.187),
)
BROWS = (
    (0, 0.1),
    (2.216, 0.15),
    (4.661, 0.271),
    (5.736, 0.786),
    (6.61, 0.216),
    (7.146, 1.17),
    (8.643, -0.229),
    (10.51, 0.617),
    (12.31, 0.19),
    (END, 0.87),
)


def doubt(t):
    check = smooth(1.417, 4.03, t)
    refuse = smooth(5.221, 6.811, t)
    counter = smooth(7.043, 8.063, t) * (1 - smooth(10.794, 11.613, t))
    lower = smooth(11.17, 12.63, t)
    chest = (
        0.076
        + 0.144 * check
        - 0.21 * refuse
        + 0.086 * counter
        + 0.011 * sin(t * 2.941),
        0.014 * sin(t * 1.31),
        0.337 - 0.046 * check + 0.158 * refuse,
    )
    eyes = (
        -0.081 + 0.123 * check - 0.181 * refuse + 0.102 * lower + 0.013 * sin(3.04 * t),
        0.021 - 0.103 * refuse + 0.121 * lower,
        0.493 - 0.117 * check + 0.079 * refuse + 0.077 * sin(9 * t) * counter,
    )
    return Euler(chest), Euler(eyes)


def rebut(s, t, palm):
    rest = hand_pose(
        s, 0.271, -0.273, 1.161, (-0.437 * s, -0.821, -0.177), (-0.15 * s, 0.11, -1)
    )
    raise_hand = hand_pose(
        s, 0.243, -0.434, 1.19, (0.581, -0.641, 0.173), (-0.111, 0.143, 0.951)
    )
    fold = hand_pose(s, 0.27, -0.269, 1.254, (-0.634 * s, -0.577, 0.414))
    if s < 0:
        return sample(
            [(0, rest), (6.117, rest), (7.105, fold), (10.773, fold), (12.141, rest)], t
        )
    return sample(
        [
            (0, rest),
            (4.46, rest),
            (5.381, fold),
            (6.791, fold),
            (8.647, raise_hand),
            (10.831, raise_hand),
            (12.131, fold),
            (END, rest),
        ],
        t,
    )


def insist(t):
    present = smooth(1.34, 3.82, t) * (1 - smooth(10.37, 12.33, t))
    reaction = smooth(7.141, 8.221, t)
    neck = (
        0.197 + 0.234 * present - 0.161 * reaction + 0.011 * sin(t * 2.81),
        0.097 * reaction,
        -0.023 - 0.111 * present + 0.141 * reaction,
    )
    return (
        0.091 * present + 0.011 * sin(t * 3.391),
        0.017 * reaction,
        0.04 * present,
    ), neck


def hands(s, t):
    if s < 0:
        maintain = hand_pose(s, 0.182, -0.337, 1.113, (0.681, -0.711, 0.093))
        return arm_path(
            s,
            t,
            [
                (2.317, lowered(s)),
                (4.361, maintain),
                (6.711, maintain),
                (8.617, lowered(s)),
            ],
        )
    waiting = hand_pose(s, 0.21, -0.304, 1.019, (-0.111, -1, 0.017), (0, 0, 1))
    offer = hand_pose(s, 0.153, -0.47, 1.118, (-0.096, -1, -0.071), (0.097, -0.041, 1))
    lift = hand_pose(s, 0.18, -0.391, 1.237, (-0.13, -1, 0.114), (0, 0, 1))
    return sample(
        [
            (0, waiting),
            (1.11, waiting),
            (3.42, lift),
            (4.73, offer),
            (7.241, offer),
            (8.616, lift),
            (10.831, lift),
            (12.877, waiting),
        ],
        t,
    )


def shelf(rng):
    m = Model("The usual remedies")
    for j, y in enumerate((-12.42, -2.53, 7.644)):
        x = (-1 if j == 2 else 1) * 2.771
        bench(m, x, y, FLOOR, 0.994, 2.362, 0.817, rng)
        for side in (-1, 1):
            for row in range(3):
                caddy(m, (x + 0.269 * side, y - 0.799 + 0.32 * row, FLOOR + 0.817), rng)
        jars(m, x + 0.229, y + 0.358, FLOOR + 0.817, 0.149, True)
        for i in range(11):
            size = rng.uniform(0.03, 0.137)
            boulder(
                m,
                "cinnabar" if i % 4 == 1 else "moss",
                (
                    x + rng.uniform(-0.31, 0.169),
                    y + rng.uniform(0.61, 0.914),
                    FLOOR + 0.886,
                ),
                (size, size * 1.33, size * 0.87),
                rng,
            )
        medicinal(m, (x - 0.227, y + 0.371, FLOOR + 0.838), 0.482, rng, close=j == 1)
    m.build()
    light(
        "The shelf opposite the grate",
        (1.713, -2.43, 3.177),
        2.191,
        color=(1, 0.646, 0.361),
    )
    light(
        "Bounce from the rush mat",
        (-1.227, 22.176, 2.673),
        1.493,
        color=(1, 0.794, 0.564),
        landmark=True,
    )


def lenses():
    examine("stores", (1.551, -2.121, 2.763), (2.643, -2.366, 2.226), 38.127)
    examine("parcel", (-0.646, 21.981, 2.781), (0.063, 22.676, 2.392), 26.631)
    examine("doubt", (-0.481, 22.493, 2.573), (-1.236, 23.726, 2.416), 21.123)
    dolly(
        "parcel",
        moves(
            (0, (-0.73, 20.117, 2.93), (-0.416, 23.046, 2.352), 37),
            (2.273, (-0.837, 21.767, 2.631), (0.38, 22.476, 2.777), 31.137),
            (3.581, (-0.86, 22.143, 2.831), (0.013, 22.591, 2.637), 26.671),
            (5.132, (-0.796, 22.197, 2.682), (0.014, 22.654, 2.401), 22.276),
            (6.817, (-0.724, 22.344, 2.417), (-1.243, 23.731, 2.436), 24.163),
            (8.906, (-0.11, 22.312, 2.513), (-1.197, 23.619, 2.303), 33.427),
            (10.771, (-0.45, 22.731, 2.417), (-1.234, 23.754, 2.411), 24.536),
            (12.417, (-0.77, 22.639, 2.377), (-1.239, 23.751, 2.386), 22.17),
            (END, (-0.441, 22.511, 2.513), (-1.26, 23.711, 2.447), 20.657),
            turn=True,
        ),
    )


def strange_ingredient(p, rng):
    corridor(p, first=False)
    shelf(rng)
    clip(END, (-0.673, 22.843, 2.412), 11.377, still=5.25)
    captive(
        END,
        doubt,
        rebut,
        eyes((2.216, 5.411, 6.831, 9.737, 12.267), END),
        words=WORDS,
        brows=BROWS,
    )
    portrait = mistress(
        eyes((1.231, 3.813, 7.711, 11.349), END), END, lambda t: insist(t)[1]
    )

    def carry(s, palm):
        if s == 1:
            return offered("Yuyao | herb substitute", palm, flavour=0)

    standing(
        "Yuyao",
        MARK,
        -2.275,
        END,
        insist,
        hands,
        "keeperSilk",
        "gold",
        "mender",
        portrait,
        prop=carry,
        belt="teal",
        support=1,
    )
    lenses()
