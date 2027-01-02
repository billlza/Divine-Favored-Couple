"""Yaochi, the presentation. Characters share the posture and face rigs
of the dungeon and the earlier encounter on the mountain.
"""

from dataclasses import replace
from math import pi, sin
from random import Random

from mathutils import Quaternion, Vector

from arm_ik import carried, free_hand, UP
from bronze_stove import GRIP_FRAME, GRIP_HEIGHT, GRIP_OFFSET, burner, cover, pill, raise_lid, support
from company import attendant
from danyun import skin
from felines import rigid
from garment import smooth
from jasmine import jasmine
from jiange_house import eyes, hand_pose
from movement import FPS, joint
from palm_fit import glove, sample
from procession import ProcessionPath, procession, ZERO, NECK, SIDES, SOLED, shoes
from seated_portrait import heads, Portrait
from court_dress import mistress, lip_colour, neckline, waist_clasp, lashes

H = 13.51
HEEL = H - SOLED + 0.00042
END = 19.75
STILL = 17.5
BEARER = ProcessionPath(3.923, -6.541, 10.131, 6, 32, 9, rest=(18, 183))
MARK = (4.26, 6.319, 14.43)
TIMES = tuple(i / FPS for i in range(round(END * FPS) + 1))
MASTER = Vector((BEARER.x, BEARER.last + 0.932, HEEL))
HELD = Vector((0, -0.421, 1.112))
TURN = Quaternion(UP, pi)
BOWL = Vector((BEARER.x, BEARER.last, HEEL)) + TURN @ HELD


def finery(body, skirt, coat, edge):
    neckline(body, coat, edge)
    waist_clasp(skirt, edge)


def walk(t):
    effort = BEARER.effort(t)
    swing = BEARER.swing(t)
    weary = smooth(2.073, 3.817, t) * (1 - smooth(6.136, 7.331, t))
    present = smooth(11.761, 13.614, t)
    lift = smooth(14.617, 15.411, t)
    watch = smooth(16.212, 17.371, t)
    breath = 0.009 * sin(t * 2.881)
    chest = (0.039 * effort + 0.046 * weary + (1 - present) * breath, 0.013 * swing, -0.067 * swing)
    head = (
        0.127 + 0.174 * weary + 0.137 * present - 0.094 * lift - 0.253 * watch + breath,
        0.029 * sin(1.711 * t),
        0.097 * swing + 0.217 * weary + 0.113 * present - 0.207 * watch,
    )
    return chest, head


def restored(name, role, origin, neck, h, *, timing=None, expression=None):
    head = Portrait(name, role, origin, h, iris="irisGlaze")
    head.pattern = replace(head.pattern, skin=(0.547, 0.311, 0.209), hair=(0.021, 0.018, 0.017))
    heads.build(head, beard=False, headwear=False)
    lip_colour(head)
    skin(next(obj for obj in head.pieces if obj.name == name + " | visage"), h)
    jasmine(head, neck, formal=True)
    if timing is None:
        timing = eyes((0.51, 2.18, 4.283, 7.689, 10.913, 13.741, 16.12, 18.817), END)
    if expression is not None:
        expression(head, neck)
    head.attach(neck, timing)
    lashes(head)


def counterbalance(t):
    """A modest counter-roll from the wrists stabilises the entire assembly."""
    stride = BEARER.swing(t)
    lean = walk(t)[0][0]
    press = smooth(11.117, 13.459, t)
    bob = BEARER.effort(t) * sin(t * FPS * pi / 9) ** 2
    p = HELD + Vector((0.007 * stride, 0.044 * (1 - press), -0.072 * (1 - press) - 0.011 * bob))
    q = Quaternion((1, 0, 0), -lean) @ Quaternion((0, 1, 0), -0.016 * stride)
    return p, q


def secure(m, base, path, chest):
    move = carried(m.name + " placement", base, path, parent=chest)
    p, r = path[0]
    m.points = [tuple(p + r @ Vector(v)) for v in m.points]
    rigid(m, base, 0, 1, move)
    return move


def cradle(label, base, chest, times):
    vessel = [counterbalance(t) for t in times]
    assembly = secure(burner(), base, vessel, chest)
    medicine = pill()
    p, r = vessel[0]
    medicine.points = [tuple(p + r @ Vector(v)) for v in medicine.points]
    rigid(medicine, base, 0, 1, assembly)
    # The cover rides with the furnace until the moment of contact.
    # The examiner stands on the opposite side, facing the alchemist.
    poses = []
    for (offset, rotation), t in zip(vessel, times, strict=True):
        delta, q = raise_lid(t)
        poses.append((offset + TURN @ delta, rotation @ TURN @ q))
    secure(cover(), base, poses, chest)
    for s in SIDES:
        name = f"{label} | arm {s:+}"
        palm = glove(name, s)
        pad, grasp = support(palm, s)
        motion = [(p + r @ pad, r @ grasp) for p, r in vessel]
        free_hand(
            name,
            base,
            s,
            motion,
            "iceSilk",
            "teal",
            chest,
            palm=palm,
            layered=True,
            tied=True,
            outward=1.314,
            setback=0.087,
            phase=0.849 * s,
        )


def take_lid(t):
    shift, rotation = raise_lid(t)
    grip = BOWL - MASTER + shift + rotation @ (UP * GRIP_HEIGHT + GRIP_OFFSET)
    yaw = rotation @ GRIP_FRAME
    hover = (grip + UP * 0.126, yaw)
    grasp = grip, yaw
    wait = hand_pose(1, 0.297, -0.207, 0.936, (-0.179, -0.554, -0.846))
    reach = hand_pose(1, 0.236, -0.317, 1.322, (-0.566, -0.821, 0.121), (-0.273, 0.017, -0.939))
    return sample(((0, wait), (12.171, wait), (13.177, reach), (13.891, hover), (14.361, grasp)), t)


def breathe(t):
    interest = smooth(10.73, 13.676, t)
    pause = smooth(14.74, 15.93, t)
    inhale = smooth(15.941, 16.83, t) * (1 - smooth(17.101, 18.119, t))
    confirm = smooth(18.013, 18.456, t) * (1 - smooth(18.492, 19.267, t))
    rise = smooth(16.617, 17.743, t)
    return (
        0.047
        + 0.221 * interest
        + 0.156 * pause
        + 0.081 * confirm
        - 0.217 * inhale
        - 0.393 * rise
        + 0.009 * sin(2.443 * t),
        0.031 * interest - 0.069 * inhale,
        -0.063 + 0.053 * interest + 0.077 * inhale - 0.237 * rise,
    )


def examiner():
    label = "Yuyao"
    centre = MASTER
    neck = joint(label + " | neck", centre + NECK, [(t, ZERO, breathe(t)) for t in TIMES])
    station = joint(label + " | stance", centre, [(0, ZERO, ZERO), (END, ZERO, ZERO)])
    blink = eyes((0.517, 3.337, 7.913, 10.814, 12.13, 14.617, 18.481), END)
    blink.extend([(15.89, 0.081), (16.387, 0.719), (16.877, 0.781), (17.513, -0.027), (17.927, 0.017)])
    objects = attendant(
        label,
        centre,
        0,
        Random(label),
        role="mender",
        height=1.69,
        coat="keeperSilk",
        trim="gold",
        belt="teal",
        neck=neck,
        waist=station,
        hem=station,
        feet={s: station for s in SIDES},
        boot_cut=shoes,
        portrait=mistress(sorted(blink), END, breathe),
        separate_arms=True,
        together=False,
        brocade=True,
        adornments=finery,
    )
    for s in SIDES:
        boot = next(o for o in objects if o.name == f"{label} | boot {s}")
        boot["sole_marks"] = (s * 0.107, -0.037, SOLED, 0.0)
        name = f"{label} | arm {s:+}"
        if s > 0:
            motion = [take_lid(t) for t in TIMES]
            palm = glove(name, s, role="mender", gesture="grip")
        else:
            rest = hand_pose(s, 0.344, -0.164, 0.914, (0.119, -0.411, -1))
            invite = hand_pose(s, 0.313, -0.364, 1.131, (-0.231, -0.947, 0.267), (0.173, 0.081, 0.811))
            observe = hand_pose(s, 0.253, -0.267, 1.284, (0.11, -0.121, 0.841), (0.241, 0.693, 0.031))
            motion = [
                sample(
                    (
                        (0, rest),
                        (8.79, rest),
                        (10.117, invite),
                        (11.146, invite),
                        (12.831, rest),
                        (15.163, rest),
                        (16.366, observe),
                        (17.81, observe),
                        (19.614, rest),
                    ),
                    t,
                )
                for t in TIMES
            ]
            palm = glove(name, s, role="mender")
        free_hand(
            name,
            centre,
            s,
            motion,
            "keeperSilk",
            "gold",
            station,
            role="mender",
            palm=palm,
            layered=True,
            tied=True,
            outward=3.933 if s > 0 else 1.117,
            setback=0.091 if s > 0 else 0.089,
            phase=1.17 * s,
        )


def present(p):
    procession(
        "Danyun",
        BEARER,
        p.elevation,
        END,
        walk,
        restored,
        cradle,
        role="dyer",
        coat="iceSilk",
        edge="teal",
        belt="pearlGlaze",
        lift=0.004,
        adornments=finery,
    )
    examiner()
    escort(p)


# Each escort keeps her own cadence, side and destination. The central
# passage opens all the way to the examiner; no dancer fades at the door.
GUIDES = (
    ("Sandalwood", ProcessionPath(5.213, -2.181, 14.94, 0, 34, 9, rest=(18, 185)), "mender", "tideWeave", "teal"),
    ("Magnolia", ProcessionPath(2.587, -3.87, 12.889, 5, 34, 9, rest=(18, 186)), "dyer", "keeperSilk", "gold"),
    ("Wisteria", ProcessionPath(6.462, -4.75, 12.664, 2, 36, 9, rest=(18, 184)), "dyer", "deepBand", "tideWeave"),
)


def escort(p):
    for rank, (label, path, role, coat, edge) in enumerate(GUIDES):
        turn = 1 if path.x > BEARER.x else -1

        # The leading woman sees the others settle, then looks back.
        def pose(t):
            glance = smooth(11.713 + rank * 0.423, 14.761 + rank * 0.414, t)
            incline = smooth(14.414, 15.479, t) * (1 - smooth(15.981, 17.446, t))
            step = path.swing(t)
            chest = (0.04 * path.effort(t) + 0.121 * incline, 0.016 * step, 0.427 * turn * glance - 0.067 * step)
            look = (
                0.031 + 0.113 * incline,
                0.027 * sin(t * 2.6 + rank),
                turn * (0.11 + 0.869 * glance) + 0.071 * step,
            )
            return chest, look

        procession(
            label,
            path,
            p.elevation,
            END,
            pose,
            None,
            None,
            role=role,
            coat=coat,
            edge=edge,
            belt="teal",
            shaped=False,
            lift=0.013,
            adornments=finery,
        )
