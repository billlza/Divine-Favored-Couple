"""The four beds. No cut, reset or copied patient replaces either round."""

from math import cos, sin

from mathutils import Vector

from bedside import CENTRE, COUNT, END, START, VISITS, Bedside, dressing, lean, state
from chen_portrait import portrait
from civilian import person
from company import gaze_at
from court_dress import lashes
from dispense import wrists
from garment import smooth
from herb_house import herb_house
from inspections import examine
from jiange_house import eyes
from medicine_chests import Z, table
from movement import FPS, clip, joint
from procession import procession
from recovery_beds import sleeper
from replay_camera import dolly, moves
from standing_cast import close_face

CHEN = Vector((6.173, 28.013, Z - 0.00297))


def witness(name, role, base, yaw):
    if role != "porter":
        raise ValueError("Unexpected observer")
    pivot = base + Vector((0, 0, 1.446))
    keys = []
    for i in range(COUNT):
        position = START + state(i)[0]
        look = gaze_at(*base.xy, position)
        pitch = 0.157 + 0.079 * cos(0.071 * i) - 0.137 * smooth(443, 475, i)
        keys.append((i / FPS, (0, 0, 0), (pitch, 0.021 * sin(0.131 * i), look)))
    neck = joint(name + " | looking", pivot, keys)
    head = portrait(name, base, 1.568)
    head.attach(neck, eyes((1.31, 3.713, 7.71, 9.441, 11.91, 14.17, 16.73, 18.417), END))
    lashes(head)


def attendants(rng):
    # Explanation begins as she straightens at the first bed.
    reply = (
        (18.971, 0.17, 0.31),
        (19.171, 0.131, 0),
        (19.413, 0.19, 0.53),
        (19.671, 0.173, 1.0),
        (19.843, 0.137, 0.77),
    )
    brows = (
        (0, 0.21),
        (3.0, -0.13),
        (9.141, 0.19),
        (11.41, -0.17),
        (17.11, 0.33),
        (19.117, 0.87),
        (END, 0.31),
    )
    face = close_face(
        END,
        (0.671, 2.173, 4.717, 7.71, 10.411, 12.771, 15.131, 16.91, 18.671),
        skin=(0.721, 0.407, 0.317),
        words=reply,
        brows=brows,
        open_mouth=True,
    )
    procession(
        "Dan Bai",
        Bedside(),
        lambda _: Z,
        END,
        lean,
        face,
        wrists,
        role="dyer",
        coat="iceSilk",
        edge="deepBand",
        belt="deepBand",
        drape=dressing,
    )
    person(
        "Chen",
        CHEN,
        gaze_at(*CHEN.xy, (4.17, 30.937)),
        rng,
        coat="litCoat",
        eased=True,
        pose="at_rest",
        hood=True,
        standing_fit=witness,
    )


def lens():
    first, second, third, last = [v.y for v in VISITS[:4]]
    examine("first", (4.841, first - 0.713, 11.017), (4.639, first, 10.453), 27.113)
    examine("last", (4.613, last - 0.877, 11.137), (4.471, last, 10.513), 41.113)
    examine("returning", (4.827, last - 0.437, 11.173), (4.437, last + 0.213, 10.543), 27.13)
    examine("explain", (5.137, first - 0.813, 10.97), (4.191, first + 0.093, 10.819), 23.137)
    dolly(
        "first",
        moves(
            (0, (3.137, 27.471, 11.617), (4.641, 30.317, 10.437), 52.731),
            (1.33, (4.833, first - 0.733, 10.911), (4.677, first, 10.431), 22.171),
            (1.797, (4.91, first - 0.831, 10.993), (4.593, first, 10.477), 28.137),
            (2.913, (5.531, first - 0.171, 11.431), (4.17, first + 0.77, 10.531), 47.171),
            (3.917, (5.431, second - 0.371, 10.917), (4.571, second, 10.51), 33.17),
            (4.47, (5.417, second - 0.271, 10.99), (4.531, second, 10.431), 32.117),
            (5.991, (5.717, third - 0.417, 11.73), (4.427, third + 0.071, 10.471), 42.117),
            (6.47, (5.339, third - 0.517, 11.337), (4.53, third, 10.431), 31.173),
            (7.113, (5.437, third - 0.31, 11.437), (4.51, third, 10.53), 33.117),
            (8.017, (5.717, last - 0.913, 11.313), (4.271, last - 0.13, 10.613), 38.73),
            (9.113, (4.93, last - 0.781, 10.907), (4.691, last, 10.45), 24.17),
            (9.673, (4.847, last - 0.773, 10.927), (4.637, last, 10.451), 26.11),
            (10.337, (4.847, last - 0.527, 11.033), (4.41, last + 0.243, 10.537), 18.17),
            (11.079, (4.811, last - 0.671, 10.877), (4.693, last, 10.413), 17.137),
            (11.73, (4.937, last - 0.817, 11.137), (4.593, last, 10.571), 29.37),
            (12.613, (5.731, third - 0.371, 11.31), (4.131, third + 0.413, 10.817), 31.31),
            (13.541, (5.713, third - 0.797, 11.211), (4.571, third, 10.531), 32.117),
            (14.131, (5.817, third - 0.713, 11.313), (4.271, third, 10.513), 37.137),
            (15.47, (5.773, second - 0.417, 11.437), (4.173, second + 0.13, 10.391), 46.13),
            (16.171, (5.471, second - 0.731, 10.913), (4.643, second, 10.431), 26.713),
            (16.71, (5.33, second - 0.731, 10.937), (4.641, second, 10.431), 29.11),
            (17.83, (5.173, first - 0.273, 11.373), (4.211, first + 0.531, 10.717), 34.11),
            (18.73, (4.951, first - 0.731, 10.871), (4.69, first, 10.417), 24.317),
            (19.451, (5.131, first - 0.819, 10.947), (4.197, first + 0.071, 10.817), 21.17),
            (END, (5.271, first - 0.91, 11.013), (4.173, first + 0.093, 10.833), 24.37),
            turn=True,
        ),
    )


def four_patients(p, rng):
    clip(END, (4.513, CENTRE, 10.431), 6.713, still=0)
    herb_house(p)
    table(opened=True)
    for bed in range(4):
        sleeper(bed)
    attendants(rng)
    lens()
