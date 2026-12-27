"""A question left hanging after the storm, chapter 311."""

from dataclasses import replace
from math import exp, sin

from afterglow import cascade
from company import gaze_at
from court_dress import lashes, lip_colour
from craft import hall, stone_lamp
from forest_landing import pine_stand
from garden import blades, fringe, tree, valley
from garment import smooth
from geometry import Model, light
from herbalists import valley_floor
from inspections import examine
from jiange_house import arm_path, eyes, hand_pose, lowered
from mathutils import Vector
from mountains import watershed, wooded_peak
from movement import FPS, bind, clip, joint
from peach_storm import petals
from piper import crown
from reed_grove import bamboo
from replay_camera import dolly, moves
from seated_portrait import Portrait, heads
from standing_cast import close_face, standing
from stonework import boulder
from waterside import beds, wet_edge

H = 9.376
END = 13
TAO = Vector((3.991, 15.513, H - 0.006))
QIONG = Vector((4.317, 12.73, H - 0.006))
WORDS = (
    (1.691, 0.31, 0.131),
    (2.081, 0.31, 0.629),
    (2.451, 0.216, 0.944),
    (2.717, 0.187, 0.21),
    (3.041, 0.317, 0.617),
    (3.417, 0.314, 0.33),
    (3.961, 0.25, 0.871),
    (4.446, 0.291, 0.513),
    (4.813, 0.241, 0.783),
    (5.247, 0.277, 0.117),
    (5.646, 0.314, 0.919),
    (6.137, 0.331, 0.171),
    (6.611, 0.371, 1),
    (7.127, 0.234, 0.213),
    (7.442, 0.271, 0.419),
    (7.847, 0.317, 0.941),
    (8.131, 0.184, 0.171),
    (8.721, 0.431, 0),
    (9.194, 0.359, 0.89),
    (9.491, 0.341, 0.191),
    (9.873, 0.293, 0.57),
    (10.271, 0.241, 0.833),
    (10.612, 0.271, 0.361),
    (10.918, 0.251, 0.717),
)
ARCH = (
    (0, 0.371),
    (0.943, 0.18),
    (1.437, -0.271),
    (3.91, 0.083),
    (5.173, -0.39),
    (6.797, 0.381),
    (7.631, 0.176),
    (8.213, -0.23),
    (9.183, 0.151),
    (10.497, 0.473),
    (11.631, -0.137),
    (END, 0.21),
)


def calm(t):
    # Shorter, weaker tail of the same crosswind, without repeating the strike.
    return (
        0.47
        * exp(-0.326 * max(t, 0))
        * (0.671 + 0.211 * sin(3.391 * t) + 0.094 * sin(6.811 * t))
    )


def flautist(name, role, base, neck, height):
    head = Portrait(name, role, base, height, iris="irisGlaze")
    head.pattern = replace(head.pattern, skin=(0.733, 0.468, 0.344))
    heads.build(head, beard=False, headwear=False)
    lip_colour(head)
    crown(head, neck, [i / FPS for i in range(1 + round(END * FPS))], wind=calm)
    brows = next(m for m in head.pieces if m.name.endswith(" | Eyebrows"))
    head.pieces.remove(brows)
    hinges = []
    for i in range(1 + round(END * FPS)):
        t = i / FPS
        recall = smooth(9.437, 10.114, t) * (1 - 0.8 * smooth(10.657, 11.613, t))
        hinges.append(
            (t, (0, -0.00064 * recall, 0.0041 * recall), (0, 0.021 * recall, 0))
        )
    bind(brows, joint("Qionghua | remembers", base, hinges, parent=neck))
    head.attach(neck, eyes((0.631, 3.787, 6.019, 8.673, 11.114), END))
    lashes(head)


def question(t):
    lose_smile = smooth(0.144, 1.796, t)
    compare = smooth(3.412, 4.771, t) * (1 - smooth(5.314, 6.49, t))
    ask = smooth(7.417, 9.931, t)
    breathe = 0.013 * sin(2.631 * t)
    return (
        (
            0.019 + 0.076 * ask + breathe,
            0.041 * compare,
            -0.13 + 0.117 * lose_smile - 0.061 * compare,
        ),
        (
            -0.077 + 0.111 * lose_smile - 0.083 * ask + breathe,
            -0.071 + 0.101 * lose_smile - 0.133 * compare,
            -0.176 + 0.11 * lose_smile - 0.427 * compare - 0.043 * ask,
        ),
    )


def recall(t):
    listen = smooth(1.262, 2.61, t)
    remember = smooth(9.171, 10.317, t)
    recollect = smooth(10.536, 12.413, t)
    return (
        (
            0.073 - 0.056 * listen - 0.066 * remember + 0.013 * sin(t * 2.16),
            -0.023 * listen,
            0.117 - 0.073 * listen + 0.063 * remember,
        ),
        (
            0.01
            + 0.041 * listen
            - 0.091 * remember
            + 0.161 * recollect
            + 0.016 * sin(t * 2.74),
            0.084 - 0.117 * listen + 0.053 * recollect,
            0.081 - 0.178 * listen + 0.267 * remember + 0.461 * recollect,
        ),
    )


def reason(s, t):
    show = hand_pose(
        s, 0.293, -0.408, 1.183, (-0.231 * s, -0.77, 0.348), (-0.63 * s, 0.319, 0.714)
    )
    ask = hand_pose(
        s, 0.191, -0.451, 1.189, (-0.101, -0.773, 0.191), (0.143, 0.147, 0.741)
    )
    if s < 0:
        return arm_path(
            s,
            t,
            [(2.361, lowered(s)), (3.873, show), (4.83, show), (6.716, lowered(s))],
        )
    return arm_path(
        s,
        t,
        [
            (3.671, lowered(s)),
            (4.833, show),
            (5.741, show),
            (7.432, lowered(s)),
            (8.313, lowered(s)),
            (9.69, ask),
            (10.913, ask),
            (12.716, lowered(s)),
        ],
    )


def listen(s, t):
    fold = hand_pose(
        s, 0.121, -0.298, 1.096, (-0.723 * s, -0.703, 0.34), (-0.793 * s, 0.17, 0.291)
    )
    collect = hand_pose(s, 0.071, -0.244, 1.176, (-0.821 * s, -0.414, 0.43))
    if s == 1:
        return arm_path(
            s,
            t,
            [
                (0.376, lowered(s)),
                (1.347, fold),
                (8.371, fold),
                (10.267, collect),
                (12.112, fold),
            ],
        )
    return arm_path(
        s, t, [(1.144, lowered(s)), (3.133, fold), (8.671, fold), (11.641, lowered(s))]
    )


def bank(p, rng):
    watershed(rng, base=-4.7, radii=(71, 153, 262), heights=(52, 94, 137))
    m = Model("Lingxi | the quiet bank")
    valley(m, p, -61, 67, rng, width=68, rise=9.34, apron=11.31)
    for i, (x, y, z) in enumerate(m.points):
        cut = smooth(7.337, 11.581, x) * (1 - smooth(20.73, 25.379, x))
        m.points[i] = (x, y, z - 6.591 * cut)
    valley_floor(m, p, -43, 42, rng, apron=4.13, marks=(TAO, QIONG))
    m.panel("pond", (15.617, 2, 8.819), (17.28, 97, 0.141), spacing=0.861)
    for s in (-1, 1):
        for j in range(8):
            x = rng.uniform(34.031, 47.461) * s
            y = -61 + j * 15.941
            height = rng.uniform(16, 34)
            wooded_peak(
                m,
                (x, y, 7.24 + height * 0.87),
                (12.48, 12.14, height),
                height * 0.34,
                rng,
                6,
                resolution=23,
            )
        pine_stand(m, (-10.36, 38 * s, 7.137), 7.8, rng, 9)
    wet_edge(m, rng)
    beds(m, (-4.746, 1.331, H), rng, rows=6)
    for i in range(18):
        x = rng.uniform(-10.741, -7.397)
        y = rng.uniform(-13.417, 28.831)
        bamboo(
            m,
            (x, y, p.elevation(y) - 0.539),
            rng.uniform(3.042, 8.913),
            rng,
            fine=False,
        )
    for j in range(51):
        x = rng.choice((8.697, 21.331)) + rng.uniform(-0.873, 0.873)
        y = rng.uniform(-42, 44)
        h = rng.uniform(0.231, 1.32)
        boulder(
            m,
            rng.choice(("shale", "rock", "moss")),
            (x, y, 8.463),
            (h * 1.411, h * 0.864, h * 0.87),
            rng,
        )
        blades(m, (x - 0.731, y + 0.547, 8.799), h * 0.63, rng)
    for y in (-31, -4, 0.287, 25.91, 31):
        x = -rng.uniform(6.671, 7.99)
        tree(
            m,
            (x, y, p.elevation(y) - 0.436),
            rng.uniform(3.86, 6.83),
            rng,
            species="peach",
            full=False,
        )
    for i in range(3):
        y = 5.413 + i * 8.918
        tree(
            m, (6.681, y, H - 0.57), 4.836 + i * 0.74, rng, species="peach", full=False
        )
    for x, y in ((-3.34, -17.319), (5.421, -8.641), (-3.63, 17.491), (4.073, 22.163)):
        stone_lamp(m, x, y, p.elevation(y) - 0.071, 0.973)
    for i in range(3):
        hall(m, (-13.9 - i * 3.41, 30.34 - i * 15.14, H - 0.676), 10.791, 7.441, 5.413)
    hall(m, (1.467, 48.135, H + 0.391), 16.317, 10.471, 7.316, gate=True)
    cascade(m, (16.871, 46.74, 16.2), 4.131, 7.426, rng)
    fringe(m, p, -41, 36, rng, left=0.341, right=1.134, density=7.931, scale=0.613)
    petals(m, ((-7.3, 8.077), (-3.137, 29.221), (H + 0.51, H + 5.287)), 254, rng)
    m.build()
    light(
        "Lingxi | reflected river light",
        (2.773, 14.281, H + 1.91),
        1.511,
        color=(0.84, 0.936, 1),
    )


def studies():
    examine("valley", (-0.317, -16.737, 10.447), (-5.013, -5.971, 11.624), 43.197)
    examine("choice", (3.31, 14.071, 10.916), (3.961, 15.422, 10.802), 22.671)
    examine("silence", (3.436, 14.071, 10.993), (4.311, 12.817, 10.891), 21.171)
    dolly(
        "choice",
        moves(
            (0, (-0.133, 13.719, 10.891), (4.137, 14.371, 10.731), 35.617),
            (1.938, (2.653, 13.863, 10.979), (3.963, 15.331, 10.87), 26.113),
            (3.851, (2.931, 14.023, 10.743), (3.987, 15.419, 10.891), 23.763),
            (5.941, (1.437, 14.271, 10.787), (4.037, 14.736, 10.614), 35.457),
            (7.781, (2.134, 13.613, 10.899), (3.981, 15.381, 10.77), 28.741),
            (9.876, (2.741, 14.441, 10.839), (4.257, 12.817, 10.901), 24.317),
            (11.49, (3.716, 14.073, 10.897), (4.241, 12.819, 10.883), 21.717),
            (END, (3.039, 14.741, 11.014), (4.22, 12.853, 10.886), 27.31),
            turn=True,
        ),
    )


def lost_disciple(p, rng):
    bank(p, rng)
    clip(END, (3.946, 14.413, 10.65), 18, still=1.125)
    standing(
        "Taoist",
        TAO,
        gaze_at(*TAO[:2], QIONG),
        END,
        question,
        reason,
        "moonFlax",
        "deepBand",
        "porter",
        close_face(
            END,
            (1.243, 4.357, 7.163, 11.701),
            skin=(0.571, 0.341, 0.241),
            words=WORDS,
            brows=ARCH,
            open_mouth=True,
        ),
    )
    standing(
        "Qionghua",
        QIONG,
        gaze_at(*QIONG[:2], TAO),
        END,
        recall,
        listen,
        "iceSilk",
        "deepBand",
        "dyer",
        flautist,
        belt="keeperSilk",
    )
    studies()
