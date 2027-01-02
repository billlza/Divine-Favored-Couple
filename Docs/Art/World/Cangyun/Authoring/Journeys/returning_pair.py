"""Return to the Bureau. The two gaits stop at different times. Chen
looks from the streaks on the shell to the single line through the stone.
"""

from math import pi, sin
from random import Random

from arm_ik import GRIP_WRIST, UP
from chen_portrait import portrait
from court_dress import lashes
from jiange_house import eyes
from lin_portrait import SCALE, lin_face
from mathutils import Euler, Quaternion, Vector
from movement import FPS, bind, joint
from palm_fit import frame, roll_wrist
from shaft_hand import shaft_hand
from street_actor import ZERO, fist, gesture, head_and_torso, samples, trousers
from tide_voices import beat
from watchers import spear

END = 20
GROUND = 5.243
CHEN = Vector((3.237, -50.671, GROUND - 0.00251))
LIN = Vector((4.571, -51.297, GROUND - 0.00251 * SCALE))


def advance(start, stride_frames, length, steps):
    # One extra transfer brings the trailing foot alongside the lead.
    # Land on actual film ticks so the interpolated half-frame never
    # moves both feet away from the ground at once.
    finish = start + (steps + 1) * stride_frames
    return start / FPS, finish / FPS, length, steps


STEPS = (
    (advance(12, 10, 3.617, 9), advance(324, 10, 4.293, 11)),
    (advance(22, 9, 3.731, 11), advance(340, 9, 4.227, 13)),
)


def crossing(s, t):
    a, b = STEPS[s]
    def swing(span):
        start, stop, _, count = span
        u = (t - start) / (stop - start)
        return sin(pi * (count + 1) * u) if 0 < u < 1 else 0.0

    return swing(a) + swing(b)


def expression(name, base, neck):
    times = (1.173, 3.71, 5.731, 8.131, 11.917, 13.417, 15.137, 18.367)
    if name == "Lin":
        lin_face(name, base, neck, END, (0.71, 2.13, 4.931, 7.713, 9.73, 12.771, 14.37, 17.31, 19.117))
    else:
        head = portrait(name, base, 1.568)
        head.attach(neck, eyes(times, END))
        lashes(head)


def walker(name, base, *, lin):
    scale = SCALE if lin else 1.0
    kind = int(lin)
    role, coat = ("dyer", "agencyBlue") if lin else ("porter", "litCoat")
    station = joint(name + " | return", base, [(0, ZERO, ZERO), (END, ZERO, ZERO)])
    station.scale = (scale,) * 3
    advances = [(a, b, length / scale, count) for a, b, length, count in STEPS[kind]]
    root, feet = samples(name, base, END, advances)
    posture, gaze, low = [], [], []
    hands = {s: [] for s in (-1, 1)}
    for i, (offset, sway) in enumerate(root):
        t = i / FPS
        shell = beat(t, 3.73, 5.17, 6.713, 7.931)
        mark = beat(t, 7.31, 8.93, 10.171, 11.337)
        doubt = beat(t, 10.37, 11.47, 12.217, 13.713)
        bow = 0.113 * shell + 0.097 * mark
        turn = -0.473 * shell - 0.213 * mark + (0.741 if lin else -0.73) * doubt
        stride = crossing(kind, t)
        posture.append((offset, Euler((0.071 + bow + 0.013 * sin(2.37 * t), sway.y, pi + 0.57 * turn + sway.z))))
        gaze.append((0.081 + 0.19 * shell + 0.223 * mark - 0.077 * doubt,
                     -0.077 * doubt, turn + 0.113 * sin(0.973 * t + 2.3 * kind)))
        low.append((offset, Quaternion(UP, pi + sway.z)))
        for side in (-1, 1):
            if lin and side > 0:
                point = Vector((0.367, -0.237 + 0.017 * stride, 1.183 + 0.021 * stride))
                rotation = Quaternion(UP, -0.671) @ Quaternion((1, 0, 0), 0.267 + 0.051 * stride)
            else:
                point_out = mark if side < 0 and not lin else 0.0
                point = Vector((
                    side * (0.311 + 0.073 * point_out), -0.093 + side * stride * 0.147 - 0.271 * point_out,
                    0.871 + 0.061 * stride * stride + 0.257 * point_out,
                ))
                rotation = frame((0.193, -0.617 - 0.237 * point_out, -0.83 + 0.69 * point_out),
                                 (0.713, 0.197, -0.19))
            hands[side].append((point, rotation))
    body = head_and_torso(name, base, posture, gaze, Random(name + " | return"), role, coat, "vinyl",
                          portrait_fit=expression, hood=True)
    bind(body, station)
    # The street shoes point down local -Y. This return advances up
    # world +Y. Rotate the ankle offsets and knee poles with the hips.
    turns = [pi] * len(low)
    for s in (-1, 1):
        trousers(f"{name} | leg {s:+}", base, s, low, feet[s], laced=True,
                 station=station, turns=turns)
        label = f"{name} | arm {s:+}"
        if lin and s > 0:
            # The same pole comes back from the construction site.
            prop = spear()
            prop.points = [(x, y, z / SCALE) for x, y, z in prop.points]
            palm = shaft_hand(label + " | grip", s, GRIP_WRIST)
            roll_wrist(palm, GRIP_WRIST)
            fist(label, base, s, hands[s], role, body, coat, prop, ribbed=True, palm=palm)
        else:
            gesture(label, base, s, hands[s], role, body, coat, ribbed=True)


def returning():
    walker("Chen", CHEN, lin=False)
    walker("Lin", LIN, lin=True)
