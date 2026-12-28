"""Carry eight individually animated beads from the shallow grooves of
a pill tray into a spoon. All positions are metres in the actor's frame.
The same curves drive the props and the two inverse-kinematic wrists.
"""

from math import pi, sin

from mathutils import Euler, Vector

from arm_ik import free_hand
from bedside import BEARING, START, VISITS, lean, state
from felines import rigid
from garment import smooth
from geometry import Model
from movement import FPS, joint
from palm_fit import frame, glove, on_palm, sample
from procession import HIPS
from reclining import lip

UP = Vector((0, 0, 1))
TURN = Euler((0, 0, BEARING)).to_quaternion()
RADIUS = 0.0057
HEIGHT = 1.131
TRAY = Vector((0.241, -0.361, HEIGHT))
TRAY_REACH = 0.153
ALONG = 0.081
INSET = 0.0037
SHIFT = 0.151


def groove(visit):
    return TRAY + Vector((-0.061, (visit.index - 3.5) * 0.031, 0))


def tray(palm):
    m = Model("Dan Bai | tray")
    m.box("celadon", (0, 0, 0.004), (0.269, 0.146, 0.008))
    m.box("jade", (0, 0, 0.009), (0.261, 0.141, 0.002))
    for k in (-1, 1):
        m.box("gold", (0.128 * k, 0, 0.013), (0.0017, 0.141, 0.0013))
        m.box("jade", (0.131 * k, 0, 0.013), (0.007, 0.147, 0.013))
        m.box("gold", (0, 0.071 * k, 0.008), (0.264, 0.0013, 0.0027))
    m.box("jade", (0, -0.071, 0.016), (0.253, 0.006, 0.017))
    for j in range(9):
        x = 0.031 * (j - 4)
        m.box("celadon", (x, 0.031, 0.013), (0.0027, 0.081, 0.006))
        m.box("gold", (x, 0.031, 0.016), (0.0011, 0.083, 0.00071))
        if j == 8:
            break
        v = x + 0.0155
        key = "brassThread" if j < 4 else "silver"
        m.hoop(key, (v, 0.061, 0.0103), 0.0091, 0.00073, sides=21)
        for y in (-0.051, -0.037):
            m.cushion(key, (v, y, 0.012), (0.0043, 0.0043, 0.0031), sides=9, loops=6)
        m.box("ebony", (v, 0.047, 0.013), (0.023, 0.0027, 0.006))
    on_palm(palm, m, along=TRAY_REACH, offset=INSET)
    # Locate the upper face from the box geometry after fitting. Only
    # the pivot changes if the finger pads undergo another sculpt.
    z = min(q[0] for q in m.points) + 0.010 + RADIUS + 0.00023
    return m, Vector((z, -TRAY_REACH, INSET))


def spoon(palm):
    m = Model("Dan Bai | spoon")
    m.pole("elm", (0.063, 0, 0.009), (-0.137, 0, 0.008), 0.0071, 0.0047, sides=15)
    for i in range(4):
        x = 0.043 - 0.009 * i
        m.pole("gold", (x, 0, 0.009), (x + 0.0037, 0, 0.009), 0.0077, sides=17)
    m.cushion("celadon", (0.061, 0, 0.009), (0.011, 0.009, 0.009), sides=17, loops=9)
    m.lathe(
        "ceramic",
        (-SHIFT, 0, 0.001),
        [
            (0.0007, 0),
            (0.009, 0.001),
            (0.017, 0.006),
            (0.018, 0.009),
            (0.0177, 0.0103),
            (0.0151, 0.0103),
            (0.013, 0.008),
            (0.008, 0.0041),
            (0.003, 0.003),
            (0.0007, 0.003),
        ],
        sides=33,
    )
    m.hoop("gold", (-SHIFT, 0, 0.011), 0.017, 0.00079, sides=36)
    on_palm(palm, m, along=ALONG, offset=0)
    seat = min(q[0] for q in m.points) + 0.004 + RADIUS + 0.00037
    return m, Vector((seat, -ALONG - SHIFT, 0))


def carrying(i):
    ease = sin(i / FPS * 2.47) * 0.003
    settle = smooth(452, 479, i)
    return TRAY + UP * (ease - 0.093 * settle), frame((0, -1, 0), UP)


def mouth(v, tick):
    centre = START + state(tick)[0]
    return TURN.inverted() @ (lip(v.bed, tick) - centre)


def bowl(i):
    ready = Vector((-0.173, -0.409, 1.213))
    neutral = frame((0.37, -1.0, -0.061), UP)
    for visit in VISITS:
        t = visit.tick
        d = i - t
        if d > 18:
            continue
        if d < -34:
            break
        well = groove(visit) + carrying(i)[0] - TRAY
        collect = well - Vector((0.033, 0, 0.0091))
        sideways = frame((1, 0, -0.031), UP)
        aim = mouth(visit, t) if d < -13 or d > 11 else mouth(visit, i)
        tilt = frame((0.147, -1.0, -0.117), UP)
        tip = frame((0.161, -1.0, -0.627), UP)
        low = aim + UP * 0.033 - tip @ Vector((0.009, -0.033, 0))
        keys = [
            (t - 28, (ready, neutral)),
            (t - 20, (collect, sideways)),
            (t - 15, (collect, sideways)),
            (t - 10, (Vector((-0.017, -0.483, 1.271)), frame((0.711, -0.57, 0.017), UP))),
            (t - 5, (low + Vector((-0.007, 0.017, 0.027)), tilt)),
            (t - 2, (low, tip)),
            (t + 2, (low, tip)),
            (t + 8, (Vector((-0.131, -0.541, 1.21)), neutral)),
            (t + 17, (ready, neutral)),
        ]
        if d <= 17 and d >= -28:
            return sample(keys, i)
    return ready, neutral


def bead(v, i, centre):
    waiting = groove(v) + carrying(i)[0] - TRAY
    tick = i - v.tick
    if tick < -20:
        return waiting
    if tick >= 0:
        return mouth(v, i)
    if tick < -16:
        u = smooth(-20, -16, tick)
        # Lift over the rim and settle into the spoon, including at the
        # linear midpoints between the authored samples.
        return waiting.lerp(centre, u) + UP * (0.011 * sin(pi * (tick + 20) / 4))
    if tick <= -6:
        return centre
    if tick <= -2:
        rot = bowl(i)[1]
        return centre + rot @ Vector((0.009 * smooth(-6, -4, tick), -0.033 * smooth(-6, -2, tick), 0))
    return mouth(v, i) + UP * 0.0247


def dose(v, centres):
    points = []
    for i, p in enumerate(centres):
        # Once hidden, the joint stays in the lip frame of this patient.
        if i >= v.tick:
            pos = lip(v.bed, i)
        else:
            pos = START + state(i)[0] + TURN @ bead(v, i, p)
        points.append(pos)
    label = f"Remedy | {'second' if v.secondary else 'first'} {v.bed + 1}"
    motion = joint(
        label,
        points[0],
        [(i / FPS, q - points[0], (0, 0, 0)) for i, q in enumerate(points)],
        appearance=(0, 0, v.tick / FPS, (v.tick + 2) / FPS),
    )
    m = Model(label + " | bead")
    key = "jade" if v.secondary else "vermillion"
    m.cushion(key, (0, 0, 0), (RADIUS,) * 3, loops=12, sides=22)
    m.hoop("silver" if v.secondary else "gold", (0, 0, 0), RADIUS * 0.99, 0.00027, sides=23)
    rigid(m, points[0], 0, 1, motion)


def wrists(label, base, chest, times):
    for side in (-1, 1):
        name = f"{label} | arm {side:+}"
        palm = glove(name, side, gesture="rest" if side < 0 else "clap")
        tool, offset = spoon(palm) if side < 0 else tray(palm)
        targets = []
        centres = []
        for i, t in enumerate(times):
            p, q = bowl(i) if side < 0 else carrying(i)
            centres.append(p)
            upright = Euler(lean(t)[0]).to_quaternion().inverted()
            targets.append((HIPS + upright @ (p - q @ offset - HIPS), upright @ q))
        if side < 0:
            for v in VISITS:
                dose(v, centres)
        free_hand(
            name,
            base,
            side,
            targets,
            "iceSilk",
            "deepBand",
            chest,
            role="dyer",
            palm=palm,
            held=tool,
            tied=True,
            layered=True,
            outward=1.281,
            setback=0.107 if side > 0 else 0.078,
            phase=0.933 + side,
        )
