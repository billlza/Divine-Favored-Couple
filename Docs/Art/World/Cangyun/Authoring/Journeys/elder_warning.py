"""The same cat on the raised court. No threat becomes an attack."""

from math import pi, sin
from random import Random

from alert_cat import END, listen
from apology import Z
from geometry import light
from held_answer import gardens, lower
from inspections import examine
from jiange_house import arm_path, hand_pose, lowered, portrait
from movement import clip
from replay_camera import dolly, moves
from silver_drape import silver_portrait
from standing_cast import standing
from tide_voices import beat, say

CAT = (4.413, 13.91, Z)
LIU = (3.517, 15.037, Z - 0.00571)
CHEN = (5.393, 14.831, Z - 0.00571)


def appraise(t):
    look = beat(t, 0.17, 1.73, 4.917, 6.31)
    address = beat(t, 5.173, 6.33, 12.73, 14.317)
    return_look = beat(t, 11.317, 12.413, 15.31, 17.917)
    survey = beat(t, 1.37, 2.417, 2.87, 3.373) + beat(t, 3.413, 4.13, 4.317, 4.973)
    return (
        (0.057 + 0.17*look + 0.117*return_look + 0.011*sin(2.31*t), 0.013*look,
         -0.137*look + 0.213*address - 0.171*return_look),
        (0.187 + 0.223*look + 0.177*survey + 0.249*return_look - 0.193*address,
         0.063*survey - 0.031*address, -0.193 - 0.297*look + 0.437*address - 0.273*return_look),
    )


def dismiss(s, t):
    if s < 0:
        return lowered(s)
    raised = hand_pose(s, 0.217, -0.31, 1.237, (-0.477, -1, 0.41), (-1, 0, 0.71))
    point = hand_pose(s, 0.271, -0.371, 0.997, (0.183, -0.77, -0.831), (-1, 0, 0))
    return arm_path(s, t, ((5.31, lowered(s)), (6.913, raised), (8.73, raised), (10.171, point),
                           (12.37, point), (13.137, raised), (14.17, point), (16.73, lowered(s))))


def elder(name, role, base, neck, h):
    words = say((31, (0.317, 0.71, 0)), (78, (0.317, 0.53, 0.11, 0.87, 0.113, 0.0)),
                (140, (1.0, 0.71, 0.13, 0.217)), (174, (0.57, 0.31, 0.11, 0.671, 0.33, 0.81, 0)),
                (225, (0.31, 0.917, 0.17, 0.67, 1.0, 0.213, 0.37, 0.017)),
                (290, (0.113, 0.731, 0.41, 0.671, 0.237, 0.73, 0.317, 0.137, 0.0)))
    brows = ((0, 0.13), (1.371, 1.0), (3.117, 0.13), (4.31, -0.317), (6.17, 0.71), (8.117, 0.21),
             (10.31, 0.813), (11.31, 0.71), (13.417, -0.137), (15.413, 0.43), (END, 0.13))
    portrait(neck, base, END, (0.417, 2.73, 5.117, 7.337, 9.117, 12.31, 14.13, 17.31, 19.337),
             words, brows, False, name, close=True)


def listen_to_liu(t):
    follow = beat(t, 0.73, 1.71, 4.117, 6.317)
    hear = beat(t, 7.31, 8.713, 11.71, 13.713)
    cat = beat(t, 12.07, 13.13, 16.73, 19.117)
    return (
        (0.057 + 0.059*follow + 0.071*cat + 0.01*sin(2.13*t), 0, -0.071*hear),
        (0.131 + 0.47*follow - 0.19*hear + 0.467*cat, 0.091*hear, -0.431 + 0.631*(follow + cat) - 0.17*hear),
    )


def studies():
    view = ((2.431, 12.113, 11.473), (4.411, 14.731, 10.84), 47.31)
    look = ((4.337, 14.217, 11.41), (3.673, 14.917, 11.31), 27.731)
    words = ((4.297, 14.413, 11.637), (3.617, 15.03, 11.391), 21.731)
    cat = ((4.137, 15.223, 10.413), (4.311, 14.217, 10.29), 28.731)
    point = ((3.937, 13.517, 11.131), (3.817, 14.717, 11.153), 43.31)
    ears = ((3.783, 14.691, 10.413), (4.313, 14.287, 10.361), 21.73)
    for k, lens in (("elder", view), ("look", look), ("ancestor", words),
                    ("tail", cat), ("soft", point), ("scare", ears)):
        examine(k, *lens)
    dolly("elder", moves(
        (0, (0.317, 11.313, 12.271), (4.413, 14.313, 10.737), 41.31),
        (1.731, *view),
        (3.13, (3.817, 13.517, 11.297), (3.713, 14.873, 11.331), 31.117),
        (4.37, *look),
        (5.47, (4.731, 14.473, 11.131), (3.613, 14.927, 11.313), 31.13),
        (6.413, *words),
        (7.413, (4.513, 13.137, 11.641), (4.371, 14.717, 11.13), 47.73),
        (8.731, (4.637, 12.417, 10.673), (4.371, 13.773, 10.131), 31.37),
        (9.713, (3.377, 13.417, 10.337), (4.327, 13.937, 10.197), 37.31),
        (10.713, (3.217, 13.13, 10.973), (4.273, 14.413, 10.531), 51.31),
        (11.77, *point),
        (12.813, (4.317, 13.337, 11.731), (3.731, 14.947, 11.317), 34.713),
        (14.037, (4.017, 13.263, 11.717), (4.337, 14.513, 10.793), 53.31),
        (14.867, (3.096, 14.417, 11.031), (4.441, 14.131, 10.317), 43.71),
        (15.731, *cat),
        (16.871, *ears),
        (18.13, (4.171, 15.17, 10.637), (4.371, 14.137, 10.271), 29.317),
        (END, (2.33, 16.97, 11.777), (4.481, 14.273, 10.681), 47.71),
    ))


def elder_warning(p, rng):
    clip(END, (4.413, 14.31, Z + 1.13), 7.117, still=0)
    court = Random("Cangyun.held_answer")
    lower(p, court)
    gardens(p, court)
    light("Court | reflected warmth", (4.17, 13.713, 11.913), 3.173, color=(1.137, 0.847, 0.713), landmark=True)
    light("Court | cool edge", (4.717, 15.171, 10.917), 1.917, color=(0.417, 0.717, 1.173), landmark=True)
    listen(CAT, -pi + 0.091, 0.317, elder=True)
    standing("Liu", LIU, 1.173, END, appraise, dismiss, "indigo", "gold", "porter", elder, pointing=1)
    silent = silver_portrait(END, (1.171, 3.317, 5.713, 9.13, 11.137, 14.731, 17.37, 19.31), wind=True)
    standing("Chen", CHEN, -1.173, END, listen_to_liu, lambda s, t: lowered(s),
             "inkSatin", "silver", "porter", silent, belt="night")
    studies()
