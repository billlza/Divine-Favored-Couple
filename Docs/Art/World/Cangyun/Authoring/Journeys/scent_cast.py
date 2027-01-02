"""Two readers shield their slips. Wang looks from one to the other,
walks to Zhao and takes two short breaths. Chen closes his hand only
when it becomes clear that Wang has seen the slips.
"""

from functools import partial
from math import pi, sin, tau

from arm_ik import UP
from brief_chart import FLOOR
from chen_portrait import portrait
from court_dress import lashes
from garment import smooth
from geometry import Model
from jiange_house import eyes, hand_pose, lowered
from mathutils import Euler, Vector
from office_cast import stand
from paired_slips import stone
from palm_fit import blend, frame, glove, on_palm
from preparation import kitchen_portrait
from procession import ProcessionPath, procession
from standing_cast import close_face
from street_actor import gesture
from tide_voices import END, beat, say
from trial_cast import walking_arms
from trial_punch import clenching_hand

WANG = "Wang Shouyi"
ZHAO = "Zhao Ying"
XIANG = "Xiang Xiaoyuan"
WALK = ProcessionPath(4.371, 6.331, 9.897, 52, 8, 11)
READERS = (
    (ZHAO, (4.183, 10.763, FLOOR), 0.0, "nightWool"),
    (XIANG, (5.671, 11.331, FLOOR), -0.741, "seaThread"),
)


def marked(name, palm, small):
    # No title on either slip. The question is whether Wang recognises
    # their provenance, not which text the reader has been given.
    m = Model(name + " | jade slip")
    stone(m, "whiteJade" if small else "greenSeed")
    for s in (-1, 1):
        m.box("gold", (s * 0.029, 0, 0.0163), (0.001, 0.214, 0.001))
        for j in range(3):
            m.box("brassThread", (0, s * (0.094 + 0.006 * j), 0.0163), (0.057, 0.001, 0.001))
    for j in range(3):
        y = 0.053 * (j - 1)
        m.hoop("gold", (0, y, 0.0167), 0.018, 0.00071, sides=37)
        line = []
        for k in range(61):
            a = tau * (1 + small) * k / 60
            r = 0.0131 + 0.003 * sin((3 + j) * a)
            line.append((r * sin(a), y + (0.0147 - 0.00017 * k) * sin(a + pi / 2), 0.0167))
        m.cable("celadon", line, 0.00067, sides=5, end_radius=0.00037)
    return on_palm(palm, m)


def pause(t):
    return beat(t, 5.677, 7.921, 12.713, 14.417)


def inspect(t):
    return beat(t, 7.713, 9.173, 11.317, 12.937)


def sniff(t):
    return beat(t, 9.217, 9.57, 9.631, 9.917) + beat(t, 10.07, 10.427, 10.53, 10.87)


def attention(t):
    glance = beat(t, 2.17, 3.713, 4.117, 5.613)
    ask = beat(t, 4.713, 6.31, 7.371, 8.13)
    turn = beat(t, 12.971, 14.717, 17.173, 19.67)
    bend = inspect(t)
    breath = sniff(t)
    tilt = 0.073 * ask + 0.382 * bend + 0.031 * breath
    return (
        (0.033 + tilt + 0.009 * sin(2.13 * t), -0.037 * ask, -0.13 * glance - 0.371 * turn),
        (0.061 + 0.113 * ask + 0.313 * bend + 0.041 * breath - 0.083 * turn,
         -0.037 * bend + 0.093 * turn, -0.44 * glance - 0.871 * turn),
    )


def examine_slips():
    face = close_face(
        END, (0.57, 2.371, 4.317, 7.43, 9.837, 10.971, 12.73, 15.313, 17.67, 19.31),
        skin=(0.497, 0.29, 0.181), smile=True, open_mouth=True,
        words=say((19, (0.317, 0.0, 0.17, 0.0)), (82, (0.61, 0.173, 0.913, 0.381, 0.071, 0.837, 0.111)),
                  (127, (0.73, 0.417, 1.0, 0.137, 0.71, 0.37, 0.91, 0.17, 0.737, 0.073)),
                  (339, (0.17, 0.91, 0.11, 0.313, 0.0))),
        brows=((0, 0.33), (1.71, 0.61), (3.17, 0.31), (4.71, 1.0), (6.73, 0.71), (8.17, 0.07),
               (10.17, 0.217), (11.17, 0.017), (14.47, 0.731), (15.331, 0.97), (END, 0.31)),
    )
    arms = partial(walking_arms, path=WALK, coat="teal", trim="gold")
    procession(WANG, WALK, lambda d: FLOOR, END, attention, face, arms, role="porter", coat="teal",
               edge="gold", belt="inkSatin")


def reader(small):
    name, floor, yaw, coat = READERS[small]

    def posture(t):
        look = beat(t, 1.317 + small, 2.671 + small, 6.13, 7.731)
        step = pause(t)
        hide = beat(t, 11.613 + small, 13.31 + small, 16.37, 18.73)
        return (
            (0.021 + 0.013 * sin(1.713 * t + small) - 0.037 * step, 0.011 * look, -0.113 * hide),
            (0.317 - 0.317 * look - 0.017 * step - 0.313 * hide, -0.073 * look,
             0.217 * look - 0.177 * small * step + 0.713 * hide),
        )

    def support(label, base, waist, times, s):
        if s == -1:
            gesture(label, base, s, [lowered(s)] * len(times), "dyer", waist, coat, ribbed=True)
            return
        palm = glove(label, s)
        slip = marked(name, palm, small)
        flat = frame((-0.413, -1, 0), UP)
        keys = []
        for t in times:
            up = pause(t) * (1 - small)
            hide = beat(t, 11.513 + small, 13.317 + small, 16.717, 19.17)
            point = Vector((0.247 - 0.037 * up + 0.057 * hide,
                            -0.323 - 0.051 * up + 0.071 * hide, 1.157 + 0.081 * up - 0.051 * hide))
            twist = Euler((0.317 * hide, 0.047 * small, 0.17 * small))
            keys.append((point, Euler(posture(t)[0]).to_quaternion().inverted() @ twist.to_quaternion() @ flat))
        gesture(label, base, s, keys, "dyer", waist, coat, ribbed=True, palm=palm, prop=slip)

    stand(name, floor, yaw, END, role="dyer", coat=coat, pose=posture, hood=True,
          portrait=kitchen_portrait(END, small), animate=support)


def hold_back():
    def expression(name, base, neck):
        head = portrait(name, base, 1.568)
        head.attach(neck, eyes((1.73, 3.131, 5.71, 7.13, 9.71, 12.217, 14.331, 17.037, 19.317), END))
        lashes(head)

    def watching(t):
        first = beat(t, 0.31, 1.913, 3.717, 6.713)
        realise = beat(t, 8.317, 10.537, 13.331, 17.311)
        return (
            (0.037 + 0.079 * realise + 0.011 * sin(1.917 * t), 0.031 * realise, 0.247 * first),
            (0.073 + 0.13 * realise - 0.051 * first, -0.051 * realise, 0.913 * first - 0.131 * realise),
        )

    def poised(s, t):
        a = hand_pose(s, 0.277, -0.133, 0.857, (-0.17 * s, -0.39, -1))
        b = hand_pose(s, 0.287, -0.373, 1.037, (-0.17 * s, -0.831, -0.513))
        return blend(a, b, beat(t, 9.513, 11.43, 14.971, 17.713))

    def hesitate(t):
        fingers = smooth(10.5, 11.25, t) - smooth(15.25, 16.0, t)
        fist = smooth(11.25, 12.0, t) - smooth(14.5, 15.25, t)
        return fingers - fist, fist

    def arms(label, base, waist, times, s):
        if s < 0:
            gesture(label, base, s, [lowered(s)] * len(times), "porter", waist, "litCoat", ribbed=True)
        else:
            clenching_hand(label, base, waist, times, s, "litCoat", poised, hesitate)

    stand("Chen", (5.77, 9.617, FLOOR), -2.017, END, role="porter", coat="litCoat", pose=watching,
          portrait=expression, hood=True, animate=arms)


def interrupted():
    reader(0)
    reader(1)
    examine_slips()
    hold_back()
