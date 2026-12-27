"""The unfinished floor, a search party and the eyes watching them.
The two figures stop after each advance. Both soles keep their own
contacts as the head, shoulder, hand light and spear continue to turn.
"""

from math import pi, sin
from mathutils import Vector, Euler, Quaternion
from arm_ik import UP
from garment import smooth
from geometry import Model
from movement import FPS
from palm_fit import frame
from street_actor import samples, trousers, fist, gesture, head_and_torso

END = 17.25
FLOOR = 0.537
STILL = 10.833333333
PUPPET = Vector((0.137, 27.461, FLOOR))


def lamp():
    m = Model("Chen | inspection lamp")
    m.lathe(
        "ink",
        (0, 0, 0),
        [
            (0.016, -0.154),
            (0.019, -0.13),
            (0.0143, -0.109),
            (0.0144, 0.074),
            (0.017, 0.106),
            (0.034, 0.124),
            (0.038, 0.162),
        ],
        sides=32,
    )
    for j in range(15):
        z = -0.109 + j * 0.013
        m.hoop("iron", (0, 0, z), 0.01437, 0.00071, sides=23)
    m.hoop("silver", (0, 0, 0.163), 0.034, 0.0031, sides=42)
    m.pole("searchLens", (0, 0, 0.161), (0, 0, 0.165), 0.0328, sides=32)
    return m


def spear():
    m = Model("Lin | two metre spear")
    m.pole("ebony", (0, 0, -0.712), (0, 0, 1.042), 0.0144, sides=21)
    for j in range(-11, 11):
        h = j * 0.0146
        m.pole("ink", (0, 0, h), (0, 0, h + 0.0097), 0.01457, sides=20)
    m.lathe("iron", (0, 0, -0.711), [(0.003, 0), (0.017, 0.018), (0.019, 0.041), (0.015, 0.072)])
    for z in (-0.573, 0.417, 0.911, 0.961, 0.995):
        m.hoop("bronze", (0, 0, z), 0.016, 0.0047, sides=19)
    m.lathe("bronze", (0, 0, 0.999), [(0.019, 0), (0.026, 0.01), (0.029, 0.023), (0.021, 0.04)])
    last = None
    for z, w in [(1.038, 0.016), (1.061, 0.038), (1.114, 0.044), (1.194, 0.024), (1.283, 0.0017), (1.288, 0.00027)]:
        row = [
            m.point((x * w, y * w, z))
            for x, y in (
                (1, 0),
                (0.79, 0.15),
                (0.07, 0.226),
                (-0.07, 0.226),
                (-0.79, 0.15),
                (-1, 0),
                (-0.79, -0.15),
                (-0.07, -0.226),
                (0.07, -0.226),
                (0.79, -0.15),
            )
        ]
        if last:
            for k in range(10):
                m.face("silver" if k in (1, 5, 6, 0) else "blade", last[k - 1], last[k], row[k], row[k - 1])
        else:
            m.face("iron", *reversed(row))
        last = row
    m.face("silver", *last)
    return m


def investigator(name, x, y, rng, *, lin):
    role, coat, trim = ("dyer", "indigo", "hemp") if lin else ("porter", "vinyl", "cement")
    base = Vector((x, y, FLOOR))
    advances = (
        [(0.963, 6.086, 4.886, 11), (8.527, 14.313, 5.179, 11)]
        if lin
        else [(0.217, 5.61, 5.519, 12), (8.06, 14.921, 5.713, 13)]
    )
    root, feet = samples(name, base, END, advances)
    posture = []
    looks = []
    tool = []
    empty = []
    for i, (p, sway) in enumerate(root):
        t = i / FPS
        phase = 0.721 if lin else 3.061
        watch = sin(t * 0.859 + phase)
        halt = smooth(5.07, 6.38, t) * (1 - smooth(7.79, 8.69, t))
        alarm = smooth(14.177, 15.227, t)
        turn = 0.087 * watch + (0.196 if lin else -0.228) * halt - 0.253 * alarm
        # Turn at the hips, leaving both shoes on their planted poses.
        posture.append((p, Euler((0.109 + 0.114 * halt - 0.077 * alarm, sway.y, pi + turn + sway.z))))
        looks.append(
            (0.137 + 0.063 * sin(1.751 * t + phase) - 0.279 * alarm, 0.033 * watch, 0.433 * watch + 0.617 * turn)
        )
        ready = 0.5 + 0.5 * sin(t * 1.347 + phase)
        centre = Vector((0.326 + 0.041 * watch, -0.299 - 0.158 * ready, 1.173 + 0.039 * watch + 0.136 * alarm))
        elevation = 0.584 + 0.213 * ready - 0.153 * alarm if lin else 1.91 + 0.317 * ready - 0.118 * alarm
        bearing = -0.314 + 0.23 * watch if lin else 0.537 * watch
        orientation = Quaternion(UP, bearing) @ Quaternion((1, 0, 0), elevation)
        tool.append((centre, orientation))
        signal = smooth(4.7, 5.87, t) * (1 - smooth(7.313, 8.496, t))
        free = Vector(
            (
                -0.271 - 0.103 * signal,
                -0.221 - 0.172 * signal,
                0.927 + 0.11 * ready + 0.391 * signal + 0.116 * alarm,
            )
        )
        empty.append((free, frame((0.161, -0.663, -0.793 + 1.114 * signal), (0.81, 0.13, -0.216))))
    waist = head_and_torso(name, base, posture, looks, rng, role, coat, trim)
    lower = [(p, Quaternion(UP, sway.z)) for p, sway in root]
    for s in (-1, 1):
        trousers(name + f" | leg {s:+}", base, s, lower, feet[s])
    fist(name, base, 1, tool, role, waist, coat, spear() if lin else lamp())
    gesture(name + " | free", base, -1, empty, role, waist, coat)


def search_party(rng):
    investigator("Chen", -2.764, -4.931, rng, lin=False)
    investigator("Lin", 2.647, -5.961, rng, lin=True)
