"""After the trial. Some turn away early, some keep watching the water."""

from functools import partial
from math import cos, sin

from mathutils import Vector

from garment import smooth
from inspections import examine
from jade_players import moment
from jiange_house import hand_pose, lowered
from movement import clip
from palm_fit import blend
from procession import ProcessionPath, procession
from replay_camera import dolly, moves
from soul_lamp import PAIR
from standing_cast import close_face, standing
from summer_bank import LEVEL, summer_bank
from taiji import revolving, sign
from trial_cast import walking_arms

END = 18.5
LEAD = ProcessionPath(6.117, 12.931, 6.617, 166, 14, 10)
LATE = ProcessionPath(7.513, 12.431, 6.917, 213, 12, 9)
WATCH = Vector((3.47, 12.73, LEVEL))


def withdraw(path, t):
    side = -1 if path is LATE else 1
    start = path.start / 24
    leave = smooth(start - 1.417, start + 0.31, t)
    check = moment(t, start + 1.73, start + 2.73, start + 3.17, start + 4.317)
    hesitate = moment(t, 3.31, 4.917, start - 0.93, start + 0.313)
    effort = path.effort(t)
    swing = path.swing(t)
    # A look over the nearer shoulder, then two separate forward
    # transfers. The second visitor looks back during the descent.
    glance = side * ((1.0 - leave) * 0.931 + 0.33 * check)
    return (
        (0.017 + 0.031 * hesitate + 0.071 * effort, 0.013 * swing, 0.51 * glance - 0.093 * swing),
        (
            0.091 * hesitate + 0.073 * effort + 0.013 * sin(2.71 * t),
            0.07 * check,
            0.91 * glance + 0.037 * swing,
        ),
    )


def stay(t):
    turn = moment(t, 3.11, 5.13, 7.17, 9.37)
    watch = moment(t, 8.27, 10.931, 13.73, 15.17)
    return (
        (0.027 + 0.047 * turn + 0.013 * sin(2.11 * t), -0.031 * watch, -0.093 * turn - 0.47 * watch),
        (
            0.147 + 0.117 * turn - 0.137 * watch,
            -0.041 * turn,
            -0.073 - 0.371 * turn - 0.713 * watch + 0.037 * cos(2.17 * t),
        ),
    )


def show(s, t):
    rest = lowered(s)
    if s > 0:
        return rest
    point = hand_pose(s, 0.29, -0.511, 1.293, (0.071, -0.937, -0.217))
    return blend(rest, point, moment(t, 2.17, 3.73, 5.47, 7.31))


def witnesses(p):
    for name, path, coat, edge, skin, shift in (
        ("Pilgrim", LEAD, "inkSatin", "linen", (0.49, 0.26, 0.17), 0.0),
        ("Fellow", LATE, "brocade", "deepBand", (0.573, 0.317, 0.237), 0.63),
    ):
        face = close_face(
            END,
            tuple(a + shift for a in (0.71, 2.77, 4.37, 6.17, 8.71, 11.71, 13.13, 15.31, 17.317)),
            skin=skin,
        )
        arms = partial(walking_arms, path=path, coat=coat, trim=edge)
        procession(
            name,
            path,
            p.elevation,
            END,
            partial(withdraw, path),
            face,
            arms,
            role="porter",
            coat=coat,
            edge=edge,
            belt="teal",
            shaped=path is LEAD,
        )
    face = close_face(
        END, (0.31, 3.137, 4.971, 5.617, 8.317, 10.71, 13.131, 16.31), skin=(0.491, 0.263, 0.183)
    )
    standing("Watcher", WATCH, 2.617, END, stay, show, "indigo", "bronze", "porter", face, pointing=-1)


def witnesses_view():
    circle = ((5.13, 15.117, 3.513), PAIR, 43.71)
    water = ((7.131, 15.173, 2.613), (6.33, 17.173, 0.847), 47.317)
    early = ((5.711, 10.131, 3.171), (6.171, 12.271, 2.873), 39.317)
    late = ((7.17, 7.931, 3.271), (7.517, 11.71, 2.873), 41.73)
    witness = ((4.617, 14.131, 3.213), (3.531, 12.817, 2.97), 23.131)
    for note, pose in (
        ("vanish", circle),
        ("quiet", water),
        ("earlier", early),
        ("follow", late),
        ("watch", witness),
    ):
        examine(note, *pose)
    dolly(
        "vanish",
        moves(
            (0, (5.71, 14.117, 3.973), (6.717, 17.131, 1.171), 51.131),
            (1.731, *circle),
            (3.0, (4.171, 14.317, 3.217), (3.51, 12.817, 3.0), 31.13),
            (4.231, (4.871, 15.137, 3.117), (6.83, 17.31, 0.951), 43.13),
            (5.171, (5.117, 15.137, 2.617), (6.831, 17.31, 0.871), 33.13),
            (6.31, (4.413, 13.431, 3.273), (6.117, 12.917, 2.981), 31.31),
            (7.917, (5.17, 10.93, 3.171), (6.117, 12.117, 2.917), 37.71),
            (9.31, (5.371, 8.731, 3.117), (6.117, 10.517, 2.873), 43.17),
            (10.617, (6.713, 7.97, 2.671), (7.51, 10.43, 2.731), 49.73),
            (11.713, (7.31, 7.317, 1.973), (7.47, 9.213, 1.731), 31.47),
            (13.371, (6.371, 5.071, 2.13), (6.731, 6.831, 2.131), 53.317),
            (14.971, (4.471, 7.131, 2.813), (6.317, 6.83, 2.93), 41.713),
            (16.73, (3.913, 10.917, 3.317), (3.47, 12.717, 2.871), 37.71),
            (18.5, (3.117, 13.913, 4.31), (5.93, 17.731, 1.17), 51.11),
            turn=True,
        ),
    )


def parting_bank(p, rng):
    clip(END, (5.17, 11.731, 2.713), 10.317, still=0)
    summer_bank(p)
    witnesses(p)
    sign(PAIR, 0.991, revolving(END, start=20.0), appearance=(0.0, 0.0, 3.731, 5.317))
    witnesses_view()
