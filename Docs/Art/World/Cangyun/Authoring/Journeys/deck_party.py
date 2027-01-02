"""The old acquaintance, the man who received the pillar, and the deck party.

Deck coordinates are shared with sky_barge. The low grey eddy moves with
Ren rather than with the passenger, the sun or the camera.
"""

from dataclasses import replace
from math import cos, sin

import bpy
from arm_ik import free_hand
from chen_portrait import portrait
from company import gaze_at
from court_dress import lashes, lip_colour, neckline, waist_clasp
from garment import smooth
from geometry import Model
from jasmine import jasmine
from jiange_house import eyes, hand_pose, lowered
from mathutils import Euler, Vector
from movement import FPS, bind, joint
from office_cast import stand
from palm_fit import blend, glove
from procession import SIDES, SOLED, ProcessionPath, leg_pair, pleats, procession
from seated_portrait import Portrait, heads
from speaking import act
from standing_cast import ZERO, close_face, standing
from tide_voices import beat, say

CUT = 18
END = 38
DECK = 3.41
CHEN = (-3.607, -2.37, DECK)
LI = (-4.831, -2.511, DECK)
REN = (-4.797, 0.113, DECK)
LEADER = (-3.607, 0.061, DECK - SOLED + 0.00051)
ROUTE = ProcessionPath(-4.479, 5.957, 2.84, 312, 8, 11)
THROW = 31.25
CLOUD = Vector(REN) + Vector((0, 0, 2.071))
WANG = "Wang Debiao"
REN_NAME = "Ren Xiaozhao"


def flight(t):
    # The open hand directs a short upward impulse. The passenger clears
    # the gunwale on the way up. End the visible path below the cloud bank.
    u = max(0, min(3.5, t - THROW))
    return (-2.47 * u, 0.411 * u, 6.61 * u - 4.905 * u * u)


def recoil(t):
    return beat(t, THROW, THROW + 0.39, THROW + 0.69, THROW + 1.93)


def roll_eyes(t):
    return beat(t, 7.831, 8.047, 8.271, 8.717)


def dismissive(name, role, base, neck, height):
    head = Portrait(name, role, base, height, iris="irisGlaze")
    head.pattern = replace(head.pattern, skin=(0.677, 0.407, 0.293), hair=(0.039, 0.019, 0.013))
    heads.build(head, beard=False, headwear=False)
    lip_colour(head)
    jasmine(head, neck, formal=False)
    phrases = say((213, (0.31, 0.71, 1., 0.0)), (241, (0.61, 0.33, 0.137, 0.73, 0.41, 0.217, 0.913, 0.0)))
    brows = ((0, 0.0), (3.113, 0.137), (6.31, -0.471), (8.11, 0.691), (8.93, -0.731),
             (11.713, -0.51), (13.937, 0.173), (21.131, -0.317), (29.31, 0.317),
             (31.73, 0.913), (END, 0.11))
    act(head, neck, END, name, phrases, brows, astonished=True)
    # The two anatomical spheres share the transverse hinge cut for
    # their lids. Spin the globes independently of the eyelid ribbons.
    globes = [p for p in head.pieces if "Hazel eye" in p.name]
    hinges = [Vector(p["blink_pivot"]) for p in head.pieces if "blink_pivot" in p]
    if len(globes) != 2 or len(hinges) != 4 or any((p - hinges[0]).length > 0.0001 for p in hinges):
        raise ValueError("Missing or displaced eye pivot")
    gaze = joint(name + " | upglance", Vector(base) + hinges[0],
                 [(i / FPS, ZERO, (-0.277 * roll_eyes(i / FPS), 0, 0))
                  for i in range(1 + END * FPS)], parent=neck)
    for globe in globes:
        head.pieces.remove(globe)
        bind(globe, gaze)
    blinks = (1.337, 3.917, 6.717, 8.813, 11.31, 13.137, 16.17, 19.731,
              22.13, 25.37, 28.117, 30.773, 31.431, 32.31)
    head.attach(neck, eyes(blinks, END))
    lashes(head)


def retort(t):
    lift = beat(t, 7.13, 8.131, 9.73, 12.13)
    back = beat(t, 13.71, 16.17, 19.73, 23.417)
    watch = beat(t, 23.91, 24.831, 30.17, 31.171)
    shock = recoil(t)
    inhale = 0.014 * sin(2.17 * t)
    return (
        (0.017 + inhale - 0.061 * lift - 0.219 * shock, 0.041 * watch,
         0.17 * lift - 0.37 * back + 0.297 * watch),
        (-0.047 - 0.131 * lift - 0.081 * shock, 0.033 * lift - 0.11 * shock,
         -0.139 * lift - 0.713 * back + 0.53 * watch),
    )


def away(s, t):
    answer = beat(t, 7.91, 8.81, 11.33, 13.13) if s > 0 else 0
    wrist = hand_pose(s, 0.331, -0.273, 1.137, (0.271, -0.571, -0.61))
    startled = hand_pose(s, 0.519, -0.241, 1.341, (0.271 * s, -0.411, 0.77))
    return blend(blend(lowered(s), wrist, answer), startled, recoil(t))


class Carried:
    """The two shoes leave the deck together. The legs then fold by
    different amounts. The carrier adds the common trajectory only once.
    """

    def gait(self, label, elevation, end, *, prelude=None):
        if prelude or label != REN_NAME or end != END:
            raise ValueError("A single departure on the barge")
        a = Vector((*REN[:2], elevation(REN[1]) - SOLED + 0.00051))
        knees, feet = [], {s: [] for s in SIDES}
        yaw = gaze_at(*REN[:2], CHEN)
        for i in range(end * FPS + 1):
            t = i / FPS
            start = beat(t, THROW - 0.33, THROW - 0.09, THROW, THROW + 0.217)
            drop = recoil(t)
            turn = yaw + 0.17 * drop - 0.31 * smooth(THROW + 0.913, THROW + 2.31, t)
            knees.append((t, (0, 0, -0.039 * start - 0.013 * drop),
                          (0.037 * start, -0.011 * drop, turn)))
            for s in SIDES:
                fold = beat(t, THROW + 0.011, THROW + 0.337 + 0.057 * s, THROW + 0.63, THROW + 1.613)
                # Bend both knees inside the back pleats. The ankle
                # offsets are in facing space, even as the hips turn.
                back = Vector((s * 0.013, 0.071, 0.069 - s * 0.023))
                offset = Euler((0, 0, turn)).to_matrix() @ (back * fold)
                feet[s].append((t, offset, Euler((0, 0, turn + s * 0.071))))
        hips = joint(label + " | stride", a, knees)
        soles = {s: joint(f"{label} | sole {s:+}", a, feet[s]) for s in SIDES}
        leg_pair(label, a, knees, feet, end)
        return a, hips, soles, None


def open_arms(label, base, chest, times):
    for side in SIDES:
        arm = f"{label} | arm {side:+}"
        palm = glove(arm, side, role="dyer")
        free_hand(arm, base, side, [away(side, t) for t in times], "tideWeave", "silver", chest,
                  role="dyer", palm=palm, layered=True, outward=1.281, setback=0.078, tied=True,
                  phase=0.933 + side)


def lifting(hem, weights):
    if weights is not None:
        raise ValueError("Flight must follow the pelvis rather than a walking cycle")
    pleats(hem, lift=0.109)


def fittings(body, skirt, coat, edging):
    neckline(body, coat, edging)
    waist_clasp(skirt, edging)


def acquaintance():
    # The close-up volume is an axis-aligned enclosure. Parent it to
    # the translation alone, outside the bodily recoil and eye rolls.
    carrier = joint(REN_NAME + " | over the rail", REN,
                    [(i / FPS, flight(i / FPS), ZERO) for i in range(1 + END * FPS)])
    halo = Model("Omen | a coil above the hair")
    halo.box("greyOmen", CLOUD, (0.883, 0.883, 0.471))
    bind(halo.build(), carrier)
    procession(REN_NAME, Carried(), lambda _: DECK, END, retort, dismissive, open_arms,
               role="dyer", coat="tideWeave", edge="silver", belt="inkSatin", drape=lifting,
               adornments=fittings)
    links = [p for p in bpy.context.scene.objects
             if p.name.startswith(REN_NAME + " | ") and "chapter_pivot" in p
             and p.parent is None and p != carrier]
    if len(links) != 7:
        raise ValueError("Missing a pelvis, leg segment or foot on the flight rig")
    for part in links:
        bind(part, carrier)


def receive(t):
    surprise = beat(t, 13.31, 14.437, 15.73, 17.137)
    respect = beat(t, 18.517, 20.13, 20.917, 22.13)
    about = beat(t, 25.31, 26.17, 29.31, 31.713)
    order = beat(t, 32.17, 33.37, 35.137, 37.417)
    swing = ROUTE.swing(t)
    return (
        (0.021 + 0.241 * respect + 0.043 * order + 0.017 * sin(t * 2.31),
         -0.017 * swing, 0.073 * swing + 0.061 * respect - 0.23 * order),
        (-0.047 * surprise + 0.111 * respect + 0.057 * order, 0.021 * about,
         0.137 + 0.27 * about - 0.37 * order),
    )


def beneficiary():
    words = say((444, (0.571, 0.391, 0.0, 0.217, 0.317, 0.137, 0.751, 0.0)),
                (509, (0.137, 0.411, 0.31, 0.0)), (793, (0.371, 0.913, 0.21, 1.0, 0.531, 0.0)),
                (837, (0.131, 0.71, 0.213, 0.77, 0.31, 0.0)))
    listen = close_face(
        END, (2.91, 5.71, 8.373, 11.317, 13.71, 15.31, 17.13, 18.37, 20.917, 23.31,
              25.717, 28.113, 30.731, 32.417, 34.131, 36.171),
        skin=(0.497, 0.29, 0.181), words=words, open_mouth=True,
        brows=((0, 0.), (11.537, 0.117), (14.173, 0.731), (18.117, 0.311), (20.31, -0.31),
               (23.917, 0.071), (31.417, -0.731), (34.31, -0.617), (END, 0.17)),
    )
    procession(WANG, ROUTE, lambda _: DECK, END, receive, listen, None, role="porter",
               coat="brocade", edge="gold", belt="deepBand", adornments=fittings)


def decide(t):
    greet = beat(t, 16.713, 18.31, 21.13, 22.937)
    question = beat(t, 22.13, 23.913, 28.117, 30.137)
    cast = beat(t, 30.71, THROW, 31.413, 32.83)
    breath = 0.013 * sin(t * 1.71)
    return (
        (0.039 + breath + 0.137 * question + 0.109 * cast, 0.037 * cast,
         -0.317 * greet + 0.317 * question - 0.31 * cast),
        (-0.113 * cast - 0.071 * question, 0.019 * cos(1.731*t),
         -0.47 * greet + 0.173 * question - 0.21 * cast),
    )


def release(s, t):
    ask = beat(t, 22.917, 24.131, 26.17, 27.831)
    hold = hand_pose(s, 0.241, -0.343, 1.23, (0.191 * s, -0.313, 0.753))
    ready = blend(lowered(s), hold, ask)
    if s > 0:
        return ready
    backward = hand_pose(s, 0.217, -0.227, 1.071, (-0.11, -0.47, -0.713))
    push = hand_pose(s, 0.307, -0.491, 1.417, (0.13, -0.217, 1))
    gather = beat(t, 29.47, 30.417, 30.773, THROW)
    impulse = beat(t, 30.713, THROW, 31.391, 32.917)
    return blend(blend(ready, backward, gather), push, impulse)


def leader():
    watch = close_face(END, (1.317, 3.713, 6.137, 8.71, 11.317, 14.117, 16.31, 19.731,
                            21.917, 23.317, 26.113, 29.31, 31.713, 34.113, 36.713),
                       skin=(0.497, 0.29, 0.181))
    standing("Wang Shouyi", LEADER, -0.853, END, decide, release, "teal", "gold",
             "porter", watch, belt="inkSatin", adornments=fittings)


def recognise(t):
    surprise = beat(t, 1.31, 1.973, 4.117, 6.11)
    cloud = beat(t, 3.713, 5.337, 7.391, 9.13)
    leader = beat(t, 15.71, 17.53, 24.77, 26.17)
    no = beat(t, 27.71, 28.137, 29.11, 29.73)
    leave = beat(t, 31.19, 31.77, 32.313, 33.917)
    return (
        (0.017 - 0.071 * surprise + 0.013 * sin(1.913 * t), -0.031 * no, -0.137 * leader + 0.11 * leave),
        (0.071 - 0.137 * cloud - 0.117 * leave, 0.037 * surprise, -0.133 * leader
         + 0.317 * leave + 0.137 * no * sin((t - 27.71) * 7.91)),
    )


def familiar_face(name, base, neck):
    head = portrait(name, base, 1.568, parted=True)
    head.attach(neck, eyes((0.937, 2.831, 6.17, 8.313, 11.137, 13.137, 16.71, 19.31, 21.713,
                            23.391, 25.731, 27.817, 29.377, 32.47, 35.171, 37.137), END))
    lashes(head)


def companions():
    stand("Chen", CHEN, gaze_at(*CHEN[:2], REN), END, role="porter", coat="nightWool", pose=recognise,
          portrait=familiar_face, hood=True, trim="inkSatin", hands=lambda s, t: lowered(s))
    acquaintance()
    leader()
    beneficiary()


def settle_deck(seconds):
    """Keep the guest and both hosts after the escort leaves the rail."""
    def listen(after):
        def response(t):
            nod = beat(t, after, after + 0.831, after + 1.217, after + 2.13)
            watch = smooth(after, after + 0.93, t)
            follow = smooth(after + 1.37, seconds, t)
            return (
                (0.021 + 0.017 * sin(2.717 * t) + 0.119 * nod, -0.017 * nod,
                 -0.123 + 0.24 * watch + 0.091 * follow),
                (-0.037 + 0.137 * nod, 0.021 * watch,
                 -0.413 + 0.317 * watch + 0.591 * follow),
            )
        return response

    def hands(side, _):
        return lowered(side)

    for name, point, angle, coat, skin, delay, timing in (
        ("Wang Shouyi", LEADER, 0.283, "teal", (0.497, 0.29, 0.181), 0.33, (0.417, 3.131)),
        (WANG, (ROUTE.x, ROUTE.last, LEADER[2]), 0.19, "brocade", (0.497, 0.29, 0.181),
         0.837, (0.931, 2.873, 4.721)),
    ):
        watch = close_face(seconds, timing, skin=skin)
        standing(name, point, angle, seconds, listen(delay), hands, coat, "gold", "porter", watch,
                 belt="inkSatin" if name == "Wang Shouyi" else "deepBand", adornments=fittings)

    def glance(t):
        returning = beat(t, 0.73, 1.93, 3.11, 4.831)
        return (
            (0.017 * sin(t * 2.137), -0.019, -0.137 * returning),
            (0.081 * returning, 0.037 * returning, -0.231 * returning + 0.163 * sin(0.913 * t)),
        )

    def travel_face(name, base, neck):
        head = portrait(name, base, 1.568, parted=True)
        head.attach(neck, eyes((0.837, 3.113), seconds))
        lashes(head)

    stand("Chen", CHEN, 2.217, seconds, role="porter", coat="nightWool", pose=glance,
          portrait=travel_face, hood=True, trim="inkSatin", hands=hands)
