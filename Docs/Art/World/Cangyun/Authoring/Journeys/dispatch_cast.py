"""A voice slip above the city. Flight, banking and the robe all use
the same physical path. The robe settles later than the rider's shoulders.
"""

from math import atan2, cos, pi, sin, tau

from brief_chart import FLOOR
from chen_portrait import MOUTH, portrait
from court_dress import lashes
from garment import sculpt, smooth
from geometry import Model
from jiange_house import arm_path, eyes, hand_pose, lowered
from mathutils import Vector
from movement import FPS, joint
from office_cast import stand
from paired_slips import stone
from palm_fit import on_palm
from procession import shoes
from speaking import act
from standing_cast import close_face, standing
from sword_rider import sword
from tide_voices import END, beat, say

DECK = FLOOR + 23.603
CHEN = Vector((3.571, -3.471, DECK))
RIDER = "Wang Shouyi"
BLADE = "Courier | flying sword"
SLIP = "Courier | voice slip"


def route(t):
    u = t - 10
    return Vector((8.713 + 0.051 * u * u + 0.677 * sin(0.637 * u),
                   1.071 * u + 0.037 * u ** 3,
                   DECK + 2.558 + 0.051 * u * u + 0.211 * sin(0.891 * u)))


def bank(t):
    u = t - 10
    dx = 0.102 * u + 0.677 * 0.637 * cos(0.637 * u)
    dy = 1.071 + 0.111 * u * u
    dz = 0.102 * u + 0.211 * 0.891 * cos(0.891 * u)
    tilt = 0.071 * sin(0.887 * u) + 0.053 * sin(1.031 * u)
    return (-atan2(dz, dy), tilt, pi - atan2(dx, dy))


def wake(tick):
    # Soft side gusts continue during the slower part of the pass.
    left = beat(tick, -5, 27, 37, 87) + 0.63 * beat(tick, 143, 169, 175, 211)
    right = 0.81 * beat(tick, 87, 111, 117, 143) + 0.47 * beat(tick, 211, 223, 227, 240)
    left += 0.43 * beat(tick, 240, 269, 277, 303) + 0.79 * beat(tick, 347, 381, 389, 417)
    right += 0.59 * beat(tick, 303, 321, 328, 347) + beat(tick, 417, 457, 479, 507)
    return left, right


def silk(hem, count):
    def catch(x, y, z):
        a = atan2(y, x)
        u = smooth(0.87, 0.091, z)
        free = smooth(-0.213, 0.17, y)
        drag = (0.053 + 0.191 * free) * u

        def fold(side):
            whorl = sin(6.0 * a + 4.717 * z * side) * u * u
            return (x * (1 + 0.173 * u + 0.011 * whorl) + side * 0.46 * drag,
                    y + drag * (1.0 + 0.079 * whorl), z + drag * (0.41 + 0.051 * whorl))

        return fold(-1), fold(1)

    sculpt(hem, catch, wake, count)


def voice(side, palm):
    if side < 0:
        return None
    m = Model(SLIP)
    stone(m, "whiteJade")
    for s in (-1, 1):
        m.box("gold", (s * 0.031, 0, 0.0165), (0.0017, 0.207, 0.0013))
        for i in range(3):
            y = s * (0.083 + 0.01 * i)
            m.box("brassThread", (0, y, 0.0163), (0.053, 0.003, 0.0013))
    for y in (-0.047, 0, 0.047):
        path = []
        for i in range(63):
            u = i / 62
            radius = 0.019 * (1 - 0.91 * u)
            path.append((radius * sin(tau * 2 * u), y + radius * cos(tau * 2 * u), 0.017))
        m.cable("silverline", path, 0.0013, sides=6, end_radius=0.00067)
        m.hoop("gold", (0, y, 0.017), 0.021, 0.00087, sides=25)
    # A thin channel is incised on the reverse as well. It is the side
    # that faces the observer while the raised hand turns toward the mouth.
    for s in (-1, 1):
        m.box("gold", (s * 0.027, 0, -0.0003), (0.0013, 0.207, 0.00073))
        m.box("gold", (0, 0.103 * s, -0.0003), (0.053, 0.0013, 0.00073))
        line = []
        for i in range(91):
            t = i / 90
            line.append((0.0163 * s * sin(4 * pi * t), 0.19 * (t - 0.5), -0.00037))
        m.cable("brassThread", line, 0.00091, sides=6, end_radius=0.00031)
    m.hoop("jade", (0, 0, -0.001), 0.019, 0.00137, sides=29)
    return on_palm(palm, m)


def signal(side, t):
    if side < 0:
        return hand_pose(side, 0.493 + 0.091 * sin(0.817 * t), 0.123, 1.077 + 0.083 * cos(0.871 * t),
                         (-0.417, 0.471, -0.613))
    low = hand_pose(side, 0.297, -0.277, 1.137, (-0.317, -1, 0.031), (0.0, 0.0, 1))
    read = hand_pose(side, 0.191, -0.341, 1.313, (-0.591, -0.913, 0.413), (-0.31, 0.417, 1.0))
    send = hand_pose(side, 0.187, -0.291, 1.421, (-0.617, -0.571, 0.617), (-0.713, 0.731, 0.231))
    return arm_path(side, t, [(4.17, low), (6.917, read), (8.13, send), (9.917, send),
                              (10.713, read), (11.473, read), (12.713, send), (14.137, send), (16.713, low)])


def scanning(t):
    study = beat(t, 4.131, 6.731, 7.13, 8.713) + beat(t, 9.737, 10.771, 11.31, 12.713)
    search = beat(t, 13.171, 14.917, 16.317, 19.317)
    return (
        (0.131 - 0.069 * study + 0.043 * cos(t * 0.97), -0.47 * bank(t)[1], 0.117 * study),
        (0.071 + 0.411 * study - 0.117 * search, -0.037 * study, 0.381 * study - 0.537 * search),
    )


def riding_boot(leg, x, side):
    # A flat welt runs from heel to toe, resting on the bevel-free part
    # of the blade. Join the raised ankle to the shin inside the coat.
    shoes(leg, x, side)
    leg.pole("ink", (x, 0.013, 0.101), (x * 0.87, 0.003, 0.393), 0.039, 0.061, sides=17)


def transmission():
    origin = route(0)
    path = [(i / FPS, route(i / FPS) - origin, bank(i / FPS)) for i in range(1 + round(END * FPS))]
    transport = joint("Courier | bank", origin, path)
    sword(transport, origin=origin, label=BLADE)
    face = close_face(
        END, (0.513, 1.873, 4.131, 6.271, 7.831, 10.31, 12.173, 14.317, 17.731, 19.319),
        skin=(0.497, 0.29, 0.181), open_mouth=True,
        words=say((171, (0.37, 0.173, 0.771, 0.317, 1.0, 0.13, 0.791, 0.337, 0.73, 0.0)),
                  (282, (0.713, 0.113, 0.713, 0.317, 0.917, 0.113, 0.671, 0.11, 0.0))),
        brows=((0, 0.113), (4.31, 0.417), (6.91, 0.813), (7.63, 0.197), (8.97, 0.93),
               (10.31, 0.113), (12.73, 0.73), (14.73, 1.0), (17.731, 0.137), (END, 0.53)),
    )
    standing(RIDER, origin, 0, END, scanning, signal, "teal", "gold", "porter", face,
             prop=voice, belt="inkSatin", suspension=transport, drape=silk, boot_cut=riding_boot)


def reflection():
    def head(name, base, neck):
        actor = portrait(name, base, 1.568)
        words = say((13, (0.713, 0.071, 1.0, 0.317, 0.071, 0.83, 0.31, 0.0, 0.0)))
        brows = ((0, 0.31), (1.13, 0.83), (2.37, 0.37), (4.71, 0.071), (8.371, 0.19), (END, 0.071))
        act(actor, neck, END, name, words, brows, smile=True, astonished=True, mouth=MOUTH)
        actor.attach(neck, eyes((0.83, 2.617, 5.131, 7.371, 8.917, 11.171, 14.313, 17.671), END))
        lashes(actor)

    def posture(t):
        smile = beat(t, 0.217, 1.117, 2.71, 4.137)
        distant = smooth(2.137, 4.317, t)
        shake = 0.19 * sin(6.31 * t) * smile
        return (
            (0.031 + 0.031 * smile + 0.013 * sin(1.93 * t), -0.017 * shake, 0.13 * distant),
            (0.131 * smile - 0.131 * distant, 0.071 * smile, shake + 0.29 * distant),
        )

    stand("Chen", CHEN, 1.31, END, role="porter", coat="litCoat", pose=posture,
          portrait=head, hands=lambda s, t: lowered(s), hood=True)
