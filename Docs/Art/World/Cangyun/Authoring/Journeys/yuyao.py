"""Across the bars, two short claps before the call down the passage."""

from math import sin
from random import Random
from mathutils import Vector
from arm_ik import free_hand
from company import attendant
from danyun import PROTEST, FLOOR, HIPS, NECK, ZERO
from garment import smooth
from movement import FPS, joint
from palm_fit import glove, frame, blend
from seated_portrait import portrait_at

FIRST = 233 / 24
SECOND = 249 / 24
MARK = Vector((0.948, 20.871, FLOOR))
CLASP = 0.00031
BOUTS = ((FIRST, 0.235, 0.279), (SECOND, 0.245, 0.518))


def positions(s, palm, times):
    # Project the skinned hand onto its actual palm normal. At the two
    # contacts the mirrored finger pads coincide to sub-millimetre precision.
    angle = frame((0.287 * s, -0.483, 1), (-s, 0, -0.1))
    touch = CLASP - min(s * (angle @ Vector(v)).x for v in palm.points)
    rest = Vector((s * 0.238, -0.249, 0.923)), frame((-s * 0.341, -0.573, -1), (-s, 0.141, 0.033))
    signals = []
    for t in times:
        beat = sum(
            smooth(start - lead, start, t) * (1 - smooth(start, start + out, t)) for start, lead, out in BOUTS
        )
        show = smooth(8.419 + 0.119 * s, 9.412, t) * (1 - smooth(10.911 + 0.077 * s, 12.119 + 0.19 * s, t))
        width = touch + (1 - beat) * (0.174 + 0.023 * sin(t * 3.1 + s))
        presignal = Vector(
            (s * width, -0.417 + 0.031 * beat, 1.197 + 0.021 * beat - 0.034 * smooth(FIRST, SECOND, t))
        )
        signals.append(blend(rest, (presignal, angle), show))
    return signals


def witness():
    times = [i / FPS for i in range(1 + round(PROTEST * FPS))]
    base = joint("Yuyao | station", MARK, [(t, ZERO, (0, 0, -2.483)) for t in (0, PROTEST)])
    chest = []
    gaze = []
    for t in times:
        look = smooth(10.619, 11.916, t)
        answer = smooth(7.971, 8.697, t) * (1 - smooth(9.227, 9.863, t))
        call = smooth(11.444, 11.917, t) * (1 - smooth(12.217, 12.987, t))
        chest.append((t, ZERO, (0.021 + 0.016 * sin(2.19 * t) - 0.094 * answer, -0.053 * look, 0.531 * look)))
        gaze.append(
            (
                t,
                ZERO,
                (
                    0.141 - 0.191 * look - 0.036 * answer + 0.081 * call + 0.013 * sin(3.17 * t),
                    0.114 * answer,
                    0.017 + 0.94 * look,
                ),
            )
        )
    torso = joint("Yuyao | chest", MARK + HIPS, chest, parent=base)
    neck = joint("Yuyao | neck", MARK + NECK, gaze, parent=torso)
    face = portrait_at(
        0,
        (
            (0, 0.013),
            (2.419, 0.036),
            (2.543, 1),
            (2.671, 0.014),
            (8.1, 0.038),
            (8.214, 1),
            (8.373, 0.031),
            (10.39, 0.037),
            (10.528, 0.94),
            (10.688, 0.037),
            (PROTEST, 0.031),
        ),
    )
    attendant(
        "Yuyao",
        MARK,
        0,
        Random("Yaochi.keeper"),
        height=1.69,
        role="mender",
        coat="keeperSilk",
        trim="gold",
        belt="teal",
        ranked=True,
        together=False,
        waist=torso,
        neck=neck,
        portrait=face,
        hem=base,
        feet={s: base for s in (-1, 1)},
        separate_arms=True,
        brocade=True,
    )
    for s in (-1, 1):
        label = f"Yuyao | arm {s:+}"
        palm = glove(label, s, role="mender", gesture="clap")
        free_hand(
            label,
            MARK,
            s,
            positions(s, palm, times),
            "keeperSilk",
            "gold",
            torso,
            palm=palm,
            tied=True,
            outward=1.433,
            setback=0.078,
            phase=0.95 + s,
        )
