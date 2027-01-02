"""Two bites above the same narrow counter. A bundle is already in
Wang's hand. Chen takes a single strip from the edge of the paper tray.
"""

from math import pi, sin
from random import Random

import bpy
from chen_portrait import MOUTH, portrait
from court_dress import lashes
from felines import rigid
from fingertip_grip import fingertip
from garment import smooth
from geometry import Model
from jiange_house import eyes, hand_pose, lowered
from mathutils import Euler, Vector
from movement import FPS, joint
from office_cast import stand
from palm_fit import frame, glove, sample
from speaking import act
from standing_cast import NECK, close_face, standing
from street_actor import gesture
from tide_voices import END, beat, say

Z = 0.171
X, Y = 4.27, 5.731
WANG = Vector((X, Y - 0.671, Z - 0.00571))
CHEN = Vector((X, Y + 0.671, Z - 0.00297))
TIMES = tuple(k / FPS for k in range(1 + round(END * FPS)))
CHEN_NECK = Vector((0, -0.011, 1.458))
SHOUYI = "Wang Shouyi"
BITES = {SHOUYI: 5.25, "Chen": 13.875}
TAKE = 10.75


def fry(m, origin, length, radius, seed):
    """Blistered strip with browned ends, softened edges and salt grains."""
    rng = Random(seed)
    prev = []
    for j in range(14):
        u = j / 13
        station = origin + Vector((length * (0.5 - u), 0.00033 * sin(4.1 * u + seed), 0.00019 * sin(7.1 * u)))
        r = radius * (rng.uniform(0.953, 1.0) if j not in (0, 13) else 0.79)
        ring = []
        for v, w in ((-1, -0.71), (-0.71, -1), (0.71, -1), (1, -0.71),
                     (1, 0.71), (0.71, 1), (-0.71, 1), (-1, 0.71)):
            p = m.point(station + Vector((0, r * v, r * w)))
            value = rng.uniform(0.83, 1.0) * (0.637 if j in (0, 13) else 1)
            m.paint[p] = (0.931 * value, 0.471 * value ** 2, 0.083 * value ** 3, 0.81)
            ring.append(p)
        if prev:
            m.band("saltFry", ring + ring[:1], prev + prev[:1], smooth=True)
        else:
            m.face("saltFry", *ring)
        prev = ring
    m.face("saltFry", *reversed(prev))
    for j in range(7):
        x0 = rng.uniform(-0.43, 0.43)
        y0 = rng.uniform(-0.67, 0.67)
        m.box("incisor", origin + Vector((length * x0, radius * y0, radius)),
              (0.00063, 0.00059, 0.00057), 1.173 * j)


def serving(name, side):
    """Lay the strips across the fingertips, projecting out of the pinch."""
    bundle = name == SHOUYI
    count = 4 if bundle else 1
    across, along = (0.068, 0.1169) if bundle else (0.063, 0.1176)
    m = Model(name + " | supper")
    for j in range(count):
        r = 0.00237 if bundle else 0.00331
        length = 0.057 + 0.0043 * j if bundle else 0.073
        y = across + (j - (count - 1) * 0.5) * 0.00537
        fry(m, Vector((0.051 + 0.001 * (j % 2), y, along)), length, r, 17 + 13 * j)
    m.points = [(y, 0.022 - z, -side * x) for x, y, z in m.points]
    if side < 0:
        m.faces = [tuple(reversed(f)) for f in m.faces]
    low = Vector(min(p[k] for p in m.points) for k in range(3))
    high = Vector(max(p[k] for p in m.points) for k in range(3))
    return m, 0.5 * (low + high), high.z - low.z


def supper_pose(name, t):
    chen = name == "Chen"
    bite = BITES[name]
    follow = beat(t, 1.13, 2.931, 4.117, 6.17)
    consider = beat(t, 6.713, 8.131, 10.417, 11.917)
    turn = beat(t, 15.13, 16.71, 17.917, 19.717)
    lower = beat(t, bite - 2.13, bite - 0.813, bite - 0.53, bite + 0.37)
    eat = beat(t, bite - 0.731, bite - 0.18, bite + 0.217, bite + 0.917)
    shoulder = smooth(TAKE + 0.37, TAKE + 0.917, t) if chen else 1.0
    return (
        (shoulder * (0.041 + 0.073 * eat + 0.011 * sin(2.17 * t)), 0.0, 0.037 * turn),
        (0.017 + 0.23 * lower + 0.03 * eat + 0.087 * follow - 0.043 * turn,
         0.091 * consider * (1 if chen else -1), (0.17 if chen else -0.29) * consider + 0.19 * turn),
    )


def chewing(name):
    bite = BITES[name]
    return tuple((bite + tick / FPS, 0.17, opening) for tick, opening in (
        (-8, 0.13), (-4, 0.73), (0, 1), (3, 1), (6, 1), (9, 0.23),
        (14, 0.0), (18, 0.217), (23, 0.017), (28, 0.31), (33, 0.0),
    ))


def lift(name, side, centre, length, t):
    chen = name == "Chen"
    bite = BITES[name]
    reach = hand_pose(side, 0.149, -0.451, 1.113, (0, -1, 0), (-1, 0, 0))
    over = hand_pose(side, 0.243, -0.407, 1.243, (0, -0.71, 0.43), (0, -0.47, -0.813))
    curl = hand_pose(side, 0.167, -0.371, 1.347, (-0.317 * side, -0.431, 0.81),
                     (-0.841 * side, -0.433, -0.61))
    neck = CHEN_NECK if chen else NECK
    turn = Euler(supper_pose(name, t)[1]).to_quaternion()
    mouth = Vector((0, -0.153, 1.48861 + (MOUTH.height if chen else 0)))
    direction = frame((-0.377 * side, 0, 0.919), (-0.919 * side, 0, -0.377))
    q = turn @ direction
    target = neck + turn @ (mouth - neck) - q @ (centre - Vector((0, 0, side * length / 2)))
    up = (target, q)
    high = hand_pose(side, 0.281, -0.267, 1.137, (-0.71 * side, -0.83, 0.337), (-side, 0.77, -0.471))
    raised = reach[0] + Vector((0, 0, 0.093)), reach[1]
    keys = [(0, high), (bite - 2.831, high)] if not chen else [
        (0, lowered(side)), (8.417, lowered(side)),
        (9.31, hand_pose(side, 0.271, -0.317, 1.137, (0, -1, 0.11))),
        (10.11, raised), (TAKE, reach), (TAKE + 0.497, raised),
    ]
    return sample([*keys, (bite - 1.461, over), (bite - 0.713, curl), (bite - 0.123, up),
                   (bite + 0.271, up), (bite + 0.813, curl), (bite + 1.437, over),
                   (bite + 2.731, lowered(side)), (END, lowered(side))], t)


class Portion:
    """Keep one real strip in both the tray and wrist frames at pickup."""

    def __init__(self, name, side):
        self.name, self.side = name, side
        self.label = f"{name} | {'sleeve' if name == 'Chen' else 'arm'} {side:+}"
        self.palm = fingertip(self.label, side)
        self.item, self.centre, self.length = serving(name, side)
        self.keys = [lift(name, side, self.centre, self.length, t) for t in TIMES]

    def serve(self, base):
        wrist = bpy.context.scene.objects[self.label + " | wrist"]
        p, q = self.keys[0]
        self.item.points = [tuple(p + q @ Vector(u)) for u in self.item.points]
        # Use the wrist centre for both tracks. Two different pivots
        # interpolate the same arc as two different chords at half ticks.
        pivot = base + p
        bite = BITES[self.name]
        travel = []
        previous = None
        for i, t in enumerate(TIMES):
            w, r = self.keys[i]
            # While Chen's fingertips are still approaching, the food
            # rests on the counter. Undo just the wrist, in its own frame.
            seat, orientation = self.keys[round(TAKE * FPS)] if self.name == "Chen" and t < TAKE else (w, r)
            amount = smooth(bite - 0.031, bite + 0.273, t)
            delta = Vector((0, 0, -self.side * (self.length + 0.047) * amount))
            offset = q @ r.inverted() @ (seat + orientation @ delta - w)
            relative = q @ r.inverted() @ orientation @ q.inverted()
            angles = relative.to_euler("XYZ", previous) if previous is not None else relative.to_euler("XYZ")
            travel.append((t, offset, angles))
            previous = angles
        channel = joint(self.name + " | bite", pivot, travel, parent=wrist,
                        appearance=(0, 0, bite + 0.207, bite + 0.277))
        rigid(self.item, base, 0, 1, channel)


def debate():
    wang = Portion(SHOUYI, 1)
    face = close_face(
        END, (0.817, 2.371, 3.73, 5.67, 8.71, 10.31, 12.71, 15.917, 18.71),
        skin=(0.497, 0.29, 0.181), open_mouth=True,
        words=say((23, (0.173, 0.73, 1.0, 0.317, 0.731, 0.117, 0.71, 0.137, 0.917, 0.33, 0.81, 0.317, 0)),
                  (166, (0.717, 0.13, 0.91, 0.237, 0.87, 0.137, 0.377, 0.71, 0.19, 0.73, 0.317)),
                  (248, (0.137, 0.79, 0.317, 0.537, 0.093, 0.917, 0.31, 0.717, 0.0))) + chewing(SHOUYI),
        brows=((0, 0.31), (1.731, 0.813), (4.31, 0.113), (6.37, 0.413), (8.73, 0.91),
               (10.31, 0.217), (11.91, 1), (14.31, 0.217), (17.37, 0.437), (END, 0.31)),
    )

    def hands(s, t):
        if s == 1:
            return wang.keys[round(t * FPS)]
        return sample(((0, lowered(s)), (7.17, lowered(s)),
                       (9.71, hand_pose(s, 0.293, -0.311, 1.273, (0.13, -0.71, 0.33))),
                       (11.131, hand_pose(s, 0.231, -0.271, 1.37, (0.23, -0.73, 0.61))),
                       (13.71, lowered(s))), t)

    def fitting(label, s, role):
        return wang.palm if s == 1 else glove(label, s, role=role)

    standing(SHOUYI, WANG, pi, END, lambda t: supper_pose(SHOUYI, t), hands, "teal", "gold", "porter", face,
             belt="inkSatin", hand_fit=fitting)
    wang.serve(WANG)

    def answer(name, base, neck):
        head = portrait(name, base, 1.568)
        phrases = chewing(name) + say(
            (373, (0.317, 0.717, 0.191, 1.0, 0.137, 0.917, 0.31, 0.631, 0.11)),
            (434, (0.813, 0.171, 1.0, 0.317, 0.73, 0.0)),
        )
        brow = ((0, 0.31), (3.13, 0.87), (7.31, 0.13), (10.17, 0.417), (13.17, 0.13),
                (14.37, 0.07), (16.17, 0.83), (18.713, 1), (END, 0.317))
        act(head, neck, END, name, phrases, brow, astonished=True, mouth=MOUTH)
        head.attach(neck, eyes((0.37, 2.131, 4.31, 7.17, 9.31, 11.73, 14.317, 17.37, 19.31), END))
        lashes(head)

    chen = Portion("Chen", -1)

    def arms(label, base, waist, times, s):
        if s < 0:
            gesture(label, base, s, chen.keys, "porter", waist, "litCoat", ribbed=True, palm=chen.palm)
            chen.serve(base)
        else:
            gesture(label, base, s, [lowered(s)] * len(times), "porter", waist, "litCoat", ribbed=True)

    stand("Chen", (CHEN.x, CHEN.y, Z), 0.0, END, role="porter", coat="litCoat",
          pose=lambda t: supper_pose("Chen", t), portrait=answer, animate=arms, hood=True)
