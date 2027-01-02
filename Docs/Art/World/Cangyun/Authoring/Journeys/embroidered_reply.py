"""A first look, a whispered correction and another unfinished question."""

from math import sin

from garment import smooth
from jiange_house import hand_pose, lowered
from mathutils import Vector
from native_performance import author
from needle_pose import FLOOR
from palm_fit import blend
from quiet_nods import turn
from silver_drape import silver_portrait
from standing_cast import standing
from tide_voices import END, beat, say

LI = Vector((4.108, 13.171, FLOOR))
CHEN = Vector((4.799, 15.771, FLOOR))


def inclination(t):
    lower = beat(t, 3.797, 5.457, 9.731, 12.913)
    answer = beat(t, 6.217, 6.731, 6.917, 7.39)
    again = smooth(15.737, 17.917, t)
    return lower - 0.117 * answer + 0.741 * again


def explain(rest, t):
    dip = inclination(t)
    breath = 0.009 * sin(t * 2.31) + 0.004 * sin(t * 4.713)
    glance = beat(t, 11.571, 12.713, 14.213, 15.731)
    head = -0.053 - 0.313 * dip + 0.047 * glance + breath
    yaw = -0.247 + 0.137 * dip - 0.047 * glance + 0.011 * sin(t * 1.73)
    body = inclination(t - 0.47)
    lean = -0.033 - 0.073 * body + 0.63 * breath
    torso = turn(lean, -0.089 + 0.031 * body, 0.017 * body)
    poses = {
        "offset": Vector(),
        "spine": turn(0.49 * lean, -0.047),
        "chest": torso,
        "neck": turn(0.53 * head + 0.271 * lean, 0.51 * yaw, 0.031 * dip),
        "head": turn(head, yaw, 0.053 * dip - 0.017 * glance),
    }
    for sign, side in ((1, "L"), (-1, "R")):
        delay = t - 0.117 * sign
        withdraw = beat(delay, 4.317, 5.937, 8.73, 12.31) + 0.57 * smooth(16.17, 18.41, delay)
        open_hand = (1 - smooth(3.83, 5.31, delay)) if sign > 0 else 0.0
        poses["shoulder_" + side] = torso
        poses["upperarm_" + side] = turn(
            0.073 + 0.109 * open_hand, -0.051 * sign * withdraw, sign * (0.143 + 0.051 * open_hand)
        )
        poses["forearm_" + side] = turn(
            0.167 + 0.41 * open_hand + 0.173 * withdraw + breath,
            -0.157 * sign * withdraw, sign * (0.157 - 0.073 * withdraw)
        )
        poses["hand_" + side] = turn(
            0.139 + 0.317 * open_hand + 0.117 * withdraw, -0.177 * sign * withdraw, 0.081 * sign
        )
    for j in range(3):
        lag = t - (0.091 + 0.113 * j)
        settle = inclination(lag)
        overshoot = settle - inclination(lag - 0.19)
        poses[f"hair_{j}"] = turn(
            -0.067 - 0.081 * settle - 0.097 * overshoot + 0.011 * sin(lag * 2.17),
            0.013 * sin(lag * 1.91) - 0.031 * overshoot,
            -0.417 + 0.051 * j + 0.033 * settle + 0.017 * sin(lag * 2.1),
        )
    return poses


def puzzled(t):
    study = beat(t, 1.717, 3.13, 4.317, 5.73) + beat(t, 7.41, 9.317, 10.117, 11.537)
    red = beat(t, 13.217, 14.537, 15.417, 16.87)
    nod = beat(t, 11.631, 12.157, 12.243, 12.73)
    guess = beat(t, 15.913, 16.917, 17.713, 19.831)
    lower = study + 0.837 * red
    chest = (
        0.029 + 0.137 * lower + 0.033 * nod + 0.011 * sin(t * 1.971), 0.013 * lower, -0.031 * lower
    )
    head = (0.017 + 0.287 * lower + 0.213 * nod - 0.057 * guess,
            -0.073 * study + 0.077 * guess, -0.049 * lower - 0.037 * guess)
    return chest, head


def weight(t):
    torso, head = puzzled(t)
    return -0.273 - 0.81 * (torso[0] + head[0])


def collar(t):
    # The two temple wisps travel in front of the lapels. The nine
    # longer locks trail behind the nape and ride over the raised collar
    # when he leans in to study the stitching.
    torso, head = puzzled(t)
    return -0.251 - 0.537 * (torso[0] + head[0])


def indicate(side, t):
    rest = lowered(side)
    if side > 0:
        return rest
    palm = hand_pose(side, 0.293, -0.421, 1.219, (0.071, -0.831, -0.413))
    turn_up = hand_pose(side, 0.371, -0.351, 1.237, (0.313, -0.917, 0.371))
    show = beat(t, 2.071, 3.37, 4.731, 6.37) + beat(t, 13.113, 14.713, 17.117, 19.71)
    question = beat(t, 15.317, 16.571, 17.317, 18.817)
    return blend(rest, blend(palm, turn_up, question), show)


def ask_again():
    words = say(
        (19, (0.39, 0.73, 0.21, 0.13, 0.417, 0.91, 0.0)),
        (71, (0.731, 0.39, 0.0, 0.51, 1.0, 0.33, 0.0)),
        (189, (0.37, 0.0, 0.13, 0.47, 0.0)),
        (278, (0.391, 0.0, 0.71, 0.43, 0.33, 0.13, 0.0)),
        (354, (0.61, 0.417, 0.83, 0.0)),
        (389, (0.31, 0.87, 0.31, 0.113, 0.41, 0.73, 0.11, 0.0)),
    )
    brows = ((0, 0.117), (1.37, 0.83), (3.71, -0.51), (5.43, 0.71), (7.57, 0.39),
             (9.71, -0.13), (12.13, -0.39), (13.171, 0.53), (15.17, 0.11), (17.31, 0.97), (END, 0.43))
    face = silver_portrait(END, (1.71, 4.713, 7.73, 10.371, 12.113, 14.331, 16.17, 18.31),
                           wind=True, words=words, brows=brows, smile=True, compensation=weight, support=collar)
    standing("Chen", CHEN, -0.247, END, puzzled, indicate, "inkSatin", "silver", "porter", face, belt="night")
    return author(LI, 0.0, END, explain, name="stitched_turtle")
