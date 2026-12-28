"""A level hold with two independent arms and a single palm strike."""

from math import cos, sin
from random import Random

from arm_ik import carried
from chen_portrait import portrait
from clasp import fold
from company import fittings, gaze_at
from court_dress import lashes
from disciple_groom import tied_knot
from felines import rigid
from garment import smooth
from geometry import Model
from jiange_house import eyes
from mathutils import Euler, Quaternion, Vector
from movement import bind, joint
from palm_fit import frame, glove, tuck_tail
from seated_portrait import Portrait, heads
from speaking import act
from standing_cast import standing
from star_marks import CHEN, CLOCK, END, PLATE, UP, WANG, YAW, ZERO, centre, rise
from street_actor import HIP, head_and_torso, jacket_arm, trousers

COAT = "litCoat"
CONTACT = 15.75


def posture(t):
    watch = smooth(2.681, 5.11, t) - smooth(9.731, 11.67, t)
    read = smooth(6.131, 7.881, t) - smooth(9.731, 10.41, t)
    face = smooth(12.39, 14.113, t)
    frown = smooth(10.437, 11.471, t) - smooth(12.71, 14.413, t)
    chest = Euler((0.071 + 0.009 * sin(2.47 * t) - 0.113 * watch + 0.071 * frown, 0.033 * read, 0.133 * face))
    gaze = (
        0.31 - 0.17 * rise(t) - 0.611 * watch + 0.091 * frown - 0.21 * face,
        0.057 * read - 0.073 * frown,
        0.033 + 0.277 * read + 0.241 * face,
    )
    return chest, gaze


def lift_arm(base, root, s, waist):
    palm = glove(f"Chen | tray {s:+}", s, role="porter", gesture="clap")
    tuck_tail(palm, Vector())
    turn = frame((-0.513 * s, -1, 0.161), (0.283 * s, 0.0, 1.0))
    h = max((turn @ Vector(p)).z for p in palm.points)
    reference = Vector((0.217 * s, 0.087, -h - 0.00063))
    wrist = []
    for t in CLOCK:
        local = root.inverted() @ (centre(t) - base)
        chest = posture(t)[0].to_quaternion().inverted()
        point = HIP + chest @ (local + reference - Vector((0, 0, 0.039)) - HIP)
        wrist.append((point, chest @ turn))
    hold = carried(palm.name + " | axis", base, wrist, parent=waist)
    p, q = wrist[0]
    palm.points = [tuple(p + q @ Vector(k)) for k in palm.points]
    rigid(palm, base, 0, 1, hold)
    jacket_arm(
        f"Chen | tray {s:+}",
        base,
        s,
        [p for p, _ in wrist],
        waist,
        COAT,
        ribbed=True,
        poles=[Vector((s * 0.857, 0.379, -0.971))] * len(CLOCK),
    )


def holder():
    def likeness(name, origin, gaze):
        head = portrait(name, origin, 1.568)
        head.attach(gaze, eyes((0.443, 2.771, 5.17, 7.77, 11.31, 12.791, 15.81, 17.37, 19.23), END))
        lashes(head)

    root = Quaternion(UP, YAW)
    parent = joint("Chen | pivot", CHEN, [(t, ZERO, (0.0, 0.0, YAW)) for t in (0.0, END)])
    bodies, looks = zip(*(posture(t) for t in CLOCK), strict=True)
    offset = Vector((0, 0, 0.039))
    waist = head_and_torso(
        "Chen",
        CHEN,
        [(offset, b) for b in bodies],
        looks,
        Random("Chen"),
        "porter",
        COAT,
        "vinyl",
        portrait_fit=likeness,
    )
    bind(waist, parent)
    for s in (-1, 1):
        hips = [(offset, Quaternion(UP, 0.133 * b.z)) for b in bodies]
        trousers(
            f"Chen | leg {s}", CHEN, s, hips, [Vector()] * len(CLOCK), laced=True, station=parent, fabric=COAT
        )
        lift_arm(CHEN, root, s, waist)


def strike_hand(name, s, role):
    """Keep the measured rolls at contact. The lower forearm of the
    workshop scan is already present in the articulated sleeve."""
    spec = fittings(role)
    wrist = Vector()
    angle = 0.441 if s < 0 else 0.323
    direction = Vector((-s * cos(angle), -sin(angle), 0.071)).normalized()
    m = Model(name + " | palm")
    points = fold(spec, s, angle, wrist)
    for pt, station in zip(points, spec["hand"][:, 2], strict=True):
        v = Vector(pt)
        aft = 0.022 - float(station)
        if aft > 0:
            v = (v + aft * direction) * (1 - 0.791 * smooth(0.0, 0.039, aft)) - direction * (
                aft / (1.0 + aft / 0.0091)
            )
        m.point(v)
    for ring in spec["fingers"]:
        m.smooth.append(len(m.faces))
        m.face("tanned", *(ring if s > 0 else ring[::-1]))
    return m


def strike(s, t):
    # The closing hand travels farther. The receiving palm comes up first.
    support = s > 0
    pivot = Vector((0.109, -0.355048, 1.177) if support else (-0.085, -0.324, 1.17))
    draw = smooth(13.841, 14.871, t) - smooth(17.771, 19.741, t)
    separation = 1.0 - smooth(14.737 if support else 15.33, CONTACT, t) + smooth(16.021, 17.377, t)
    start = Vector((s * 0.403, -0.201, 0.911))
    away = Vector((0.039, -0.034, -0.011) if support else (-0.163, 0.137, 0.029))
    recoil = smooth(CONTACT, 15.877, t) - smooth(15.877, 16.317, t)
    shared = Vector((0.033, -0.019, -0.017)) * recoil
    point = start.lerp(pivot + away * separation, draw) + shared
    turn = Euler((0.63 * (1.0 - draw), -s * 0.497 * (1.0 - draw), s * 0.49 * (1.0 - draw))).to_quaternion()
    return point, turn


def witness():
    def pose(t):
        raise_head = smooth(3.13, 5.17, t) - smooth(10.77, 12.831, t)
        study = smooth(5.1, 7.73, t) - smooth(8.337, 10.913, t)
        narrow = smooth(13.113, 14.317, t) - smooth(15.1, 15.897, t)
        realise = smooth(15.29, 15.77, t) - smooth(16.113, 16.891, t)
        attention = smooth(17.271, 19.571, t)
        return (
            (
                0.013 * sin(2.61 * t) - 0.047 * raise_head + 0.057 * narrow - 0.061 * realise,
                0.039 * study - 0.023 * realise,
                -0.061 * study + 0.067 * narrow,
            ),
            (
                0.17 - 0.117 * rise(t) - 0.61 * raise_head + 0.027 * narrow - 0.171 * realise - 0.091 * attention,
                -0.123 * narrow + 0.051 * study - 0.079 * attention,
                -0.391 * study + 0.079 * realise,
            ),
        )

    def face(label, role, base, neck, height):
        from dataclasses import replace

        head = Portrait(label, role, base, height, iris="irisGlaze")
        head.pattern = replace(head.pattern, skin=(0.497, 0.29, 0.181))
        heads.build(head, beard=False, headwear=False)
        tied_knot(head, neck)
        brows = (
            (0.0, 0.071),
            (3.17, 0.37),
            (5.13, 0.837),
            (9.3, 0.637),
            (13.67, 0.07),
            (14.91, 0.12),
            (15.57, 0.99),
            (17.21, 0.571),
            (18.4, 0.83),
            (END, 0.39),
        )
        words = (
            (13.723, 0.217, 0.191),
            (14.1, 0.17, 0.071),
            (15.07, 0.371, 0.0),
            (15.917, 0.211, 0.61),
            (16.17, 0.171, 0.37),
            (16.459, 0.157, 0.87),
            (16.71, 0.191, 0.43),
            (17.125, 0.181, 1.0),
            (17.491, 0.231, 0.61),
            (17.917, 0.18, 0.31),
            (18.13, 0.19, 0.77),
            (18.71, 0.443, 0.043),
        )
        lids = eyes((1.331, 4.163, 7.971, 10.67, 12.11), END)[:-1]
        lids.extend(
            (
                (13.131, 0.0),
                (13.913, 0.419),
                (14.83, 0.513),
                (15.17, 0.417),
                (15.63, 0.131),
                (15.871, 0.0),
                (17.43, 0.0),
                (17.533, 1.0),
                (17.777, 0.0),
                (END, 0.0),
            )
        )
        act(head, neck, END, label, words, brows, smile=True, astonished=True)
        head.attach(neck, lids)
        lashes(head)

    standing(
        "Wang",
        WANG,
        gaze_at(*WANG.xy, PLATE),
        END,
        pose,
        strike,
        "teal",
        "gold",
        "porter",
        face,
        hand_fit=strike_hand,
    )
