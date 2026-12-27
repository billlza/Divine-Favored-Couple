"""Zhang Mengchu keeps an even ascent as Yuyao approaches from the bend."""

from math import sin
from random import Random

from arm_ik import free_hand
from council_cast import zhang_portrait
from garment import smooth
from jiange_house import eyes, hand_pose
from palm_fit import glove, sample
from procession import ProcessionPath, procession
from seated_portrait import Portrait, portrait_at

END = 15.75
STILL = 11.25
VISITOR = ProcessionPath(4.846, -24.383, -16.586, 18, 18, 12)
YU = ProcessionPath(2.897, -12.403, -15.269, 133, 8, 12)
PROBE = 3.29166667
MARK = (4.077, -17.233, 10.392)


def steady(t):
    air = smooth(2.012, 3.083, t) * (1 - smooth(3.576, 4.917, t))
    noticed = smooth(6.373, 8.814, t)
    bow = smooth(10.317, 11.377, t) * (1 - smooth(11.701, 13.071, t))
    effort = VISITOR.effort(t)
    stride = VISITOR.swing(t)
    chest = (0.056 * effort + 0.096 * bow + 0.013 * sin(2.41 * t), 0.017 * stride, 0.364 * noticed - 0.117 * stride)
    head = (
        0.103 * effort - 0.219 * air + 0.019 * sin(t * 3.11) + 0.094 * bow,
        0.023 * effort - 0.094 * air,
        0.067 + 0.091 * air + 0.571 * noticed + 0.071 * stride + 0.038 * sin(1.41 * t),
    )
    return chest, head


def search(t):
    study = smooth(7.217, 9.319, t)
    bow = smooth(11.617, 12.161, t) * (1 - smooth(12.217, 12.763, t))
    look = smooth(13.118, 14.616, t)
    step = YU.swing(t)
    return (
        (0.011 + 0.037 * bow + 0.019 * step, 0.013 * sin(t * 2.17), 0.317 * study + 0.141 * look - 0.071 * step),
        (
            0.017 + 0.067 * bow - 0.023 * step,
            0.091 * study + 0.007 * sin(t * 3.117),
            0.229 + 0.413 * study + 0.221 * look + 0.037 * sin(t * 2.119),
        ),
    )


def visitor_head(name, role, base, neck, h):
    head = Portrait(name, role, base, h)
    # Only a brief blink and a glance give his anxiety away.
    timing = eyes((0.681, 2.714, 3.839, 5.327, 10.517, 12.321, 15.32), END)
    zhang_portrait(head, neck, sorted([*timing, (3.167, -0.112), (3.561, -0.093), (7.718, 0.039), (9.113, 0.061)]))


def arms(label, base, torso, times):
    pilgrim = label == "Zhang"
    path = VISITOR if pilgrim else YU
    for s in (-1, 1):
        name = f"{label} | arm {s:+}"
        pigment = "porter" if pilgrim else "mender"
        palm = glove(name, s, role=pigment)
        positions = []
        for t in times:
            beat = path.swing(t) * s
            rest = hand_pose(
                s, 0.351, -0.156 + 0.131 * beat, 0.876 + 0.057 * abs(beat), (-0.179 * s, -0.321 + 0.417 * beat, -1)
            )
            if pilgrim:
                greet = hand_pose(s, 0.141, -0.368, 1.162, (-0.36 * s, -0.236, 0.91), (-s, -0.17, -0.219))
                pose = sample(((0, rest), (9.697, rest), (11.017, greet), (11.764, greet), (13.481, rest)), t)
            elif s > 0:
                offer = hand_pose(s, 0.249, -0.399, 1.17, (0.331, -0.667, 0.197), (-0.413, -0.027, 0.89))
                pose = sample(((0, rest), (11.794, rest), (13.436, offer), (14.79, offer), (END, rest)), t)
            else:
                pose = rest
            positions.append(pose)
        free_hand(
            name,
            base,
            s,
            positions,
            "indigo" if pilgrim else "keeperSilk",
            "linen" if pilgrim else "gold",
            torso,
            role=pigment,
            palm=palm,
            layered=True,
            outward=0.846,
            setback=0.094,
            tied=True,
            phase=0.71 * s + 0.183 * Random(label).random(),
        )


def pair(p):
    procession(
        "Zhang",
        VISITOR,
        p.elevation,
        END,
        steady,
        visitor_head,
        arms,
        role="porter",
        coat="indigo",
        edge="linen",
        belt="deepBand",
    )
    face = portrait_at(0, eyes((1.014, 4.313, 6.117, 9.07, 11.763, 14.883), END))
    procession(
        "Yuyao",
        YU,
        p.elevation,
        END,
        search,
        face,
        arms,
        role="mender",
        coat="keeperSilk",
        edge="gold",
        belt="teal",
        shaped=False,
    )
