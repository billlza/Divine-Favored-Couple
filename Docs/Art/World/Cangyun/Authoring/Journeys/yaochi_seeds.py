"""The seven from Yaochi. One lifted hand, one seed and one travelling
support per woman. The presenter speaks before the mistaken volley.
The attendants are still following when she first feels the drain.
"""

from dataclasses import dataclass
from math import pi, sin, tau
from random import Random

import bpy
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree

from arm_ik import free_hand
from company import attendant
from felines import rigid
from garment import smooth
from geometry import Model
from jade_players import moment
from jiange_house import hand_pose
from movement import FPS, joint
from offering import finery
from palm_fit import frame, glove, on_palm, sample
from standing_cast import HIPS, NECK, close_face

FLOOR = 15.17
END = 36.0
PAUSE = 18.0
STILL = 21.5
ZERO = (0.0, 0.0, 0.0)
TIMES = tuple(i / FPS for i in range(1 + int(FPS * END)))
LEAD = "Qingzhu"
INDEX = "Yaochi"
MOVE = 3.371
TASTE = 25.75


@dataclass(frozen=True)
class Guest:
    order: int
    x: float
    y: float
    lift: float
    yaw: float
    coat: str
    trim: str
    delay: float

    @property
    def name(self):
        return f"{INDEX} {self.order}" if self.order else LEAD

    @property
    def base(self):
        return Vector((self.x, self.y, FLOOR + self.lift))

    @property
    def taste(self):
        return TASTE + self.delay

    @property
    def role(self):
        return "mender" if self.order in (0, 3, 5) else "dyer"

    def retreat(self, t):
        return smooth(4.31 + self.order * 0.171, 8.13 + self.order * 0.093, t)

    def drain(self, t):
        return smooth(self.taste + 0.417, self.taste + 5.91, t)

    def travel(self, t):
        back = self.retreat(t)
        drop = smooth(self.taste + 1.731, self.taste + 6.91, t)
        shock = moment(t, self.taste + 0.13, self.taste + 0.37, self.taste + 0.93, self.taste + 2.131)
        offset = sin(t * 1.13 + self.order * 1.713) * 0.031
        shift = Vector(
            (
                -0.093 * sin(pi * back),
                MOVE * back + 0.113 * shock,
                (0.617 * sin(pi * back) + offset + 0.11 * shock) * (1.0 - drop) - drop * (self.lift - 0.157),
            )
        )
        # Lower the feet, then tip. Both shoes still clear the paving
        # throughout this airborne recoil. No foot shadows on the stone.
        roll = 0.031 * sin(self.order + t * 0.773)
        tilt = 0.071 * sin(2 * pi * back) - 0.17 * shock + (0.117 if not self.order else 0.413) * self.drain(t)
        return t, shift, (tilt, roll, self.yaw + 0.031 * sin(t * 0.713 + self.order))

    def reaction(self, t):
        speak = moment(t, 0.13, 1.13, 3.731, 4.71)
        puzzle = moment(t, 2.417, 3.73, 5.13, 6.771)
        watch = moment(t, 7.137, 9.131, 11.731, 14.113)
        display = moment(t, 20.317, 22.171, 24.217, 25.413)
        swallow = moment(t, self.taste - 0.473, self.taste + 0.113, self.taste + 0.39, self.taste + 1.17)
        drain = self.drain(t)
        breath = 0.013 * sin(1.771 * t + self.order * 2.17)
        focus = 0.047 * speak + 0.137 * puzzle - 0.171 * watch
        body = (
            0.031 + breath + 0.091 * display - 0.083 * swallow + 0.317 * drain,
            -0.049 * drain,
            0.187 * speak - 0.171 * watch,
        )
        gaze = (
            0.071 + focus + 0.39 * display - 0.273 * swallow + 0.271 * drain + breath,
            0.047 * focus + 0.071 * drain,
            0.39 * speak - 0.17 * puzzle - 0.131 * display + 0.091 * sin(1.31 * t + self.order),
        )
        return body, gaze


GROUP = (
    Guest(0, 6.417, 12.417, 1.131, -0.271, "keeperSilk", "gold", 0.0),
    Guest(1, 4.93, 13.813, 1.573, -0.113, "tideWeave", "silver", 0.671),
    Guest(2, 7.971, 13.971, 1.717, -0.421, "frostBrocade", "teal", 0.751),
    Guest(3, 3.537, 15.213, 1.413, 0.171, "frostBrocade", "gold", 0.871),
    Guest(4, 9.437, 15.171, 1.437, -0.571, "tideWeave", "silver", 0.81),
    Guest(5, 5.317, 16.237, 2.31, -0.131, "tideWeave", "gold", 0.937),
    Guest(6, 7.47, 16.331, 2.27, -0.337, "keeperSilk", "silver", 0.991),
)


def leader():
    words = (
        (0.913, 0.19, 0.713),
        (1.117, 0.19, 0.331),
        (1.337, 0.213, 0.95),
        (1.617, 0.21, 0.317),
        (1.847, 0.157, 0.77),
        (2.173, 0.221, 0.17),
        (2.373, 0.19, 0.931),
        (2.614, 0.171, 0.471),
        (3.117, 0.217, 1.0),
        (3.337, 0.19, 0.217),
        (3.571, 0.211, 0.57),
        (3.821, 0.217, 0.0),
        (TASTE, 0.317, 1.0),
        (26.917, 0.249, 0.83),
        (27.317, 0.189, 0.61),
        (28.13, 0.37, 0.93),
    )
    blinks = (
        0.43,
        2.917,
        4.713,
        6.131,
        8.713,
        11.417,
        13.31,
        16.37,
        18.713,
        21.71,
        23.317,
        25.831,
        26.71,
        27.517,
        28.73,
        29.531,
        31.47,
    )
    brow = (
        (0.0, 0.0),
        (0.87, 0.19),
        (1.93, -0.37),
        (3.13, 0.23),
        (5.31, -0.071),
        (9.73, 0.53),
        (15.317, 0.17),
        (20.0, -0.13),
        (23.37, 0.071),
        (26.0, 0.131),
        (26.671, 0.83),
        (28.39, -0.93),
        (31.31, -0.19),
        (END, -0.13),
    )
    return close_face(
        END, blinks, skin=(0.571, 0.301, 0.193), words=words, brows=brow, formal=True, open_mouth=True
    )


def seed(palm, label):
    m = Model(label + " | green seed")
    m.cushion("greenSeed", (0.0, 0.0, 0.0061), (0.00713, 0.00537, 0.0061), loops=13, sides=23)
    m.cable(
        "jadeLine",
        [(-0.0041, 0, 0.0107), (-0.0011, -0.0006, 0.0121), (0.0027, 0.00031, 0.0117)],
        0.00037,
        sides=5,
    )
    edge = -min(y for x, y, z in palm.points)
    on_palm(palm, m, along=edge - 0.004, offset=-0.0031)
    low = Vector(tuple(min(p[k] for p in m.points) for k in range(3)))
    top = Vector(tuple(max(p[k] for p in m.points) for k in range(3)))
    return m, (low + top) * 0.5


def reach(g, contact, t):
    tip = g.taste
    study = hand_pose(-1, 0.231, -0.37, 1.113, (0.347, -0.813, 0.273), (0.171, 0.341, 1.0))
    aside = hand_pose(-1, 0.317, -0.191, 0.931, (0.157, -0.931, -0.317), (0.491, 0.07, 1.0))
    display = hand_pose(-1, 0.139, -0.413, 1.241, (0.413, -0.871, 0.391), (0.093, 0.473, 1.0))
    bend = hand_pose(-1, 0.163, -0.411, 1.341, (0.73, 0.217, 0.713), (-0.373, 0.313, 0.873))
    q = frame((0.617, 0.633, 0.47), (-0.31, -0.217, 1.0))
    # The lead releases from the very tips, leaving room for the
    # lower lip to roll and the jaw to drop as the seed comes in.
    distance = 0.16171 if not g.order else 0.14931
    local_mouth = Vector((0.0, -distance, 1.49871 if not g.order else 1.5061))
    head = Euler(g.reaction(t)[1]).to_quaternion()
    centre = NECK + head @ (local_mouth - NECK)
    up = (centre - q @ contact, q)
    relax = hand_pose(-1, 0.331, -0.173, 0.857, (0.031, -0.153, -1.0))
    return sample(
        (
            (0.0, aside),
            (4.117, aside),
            (6.417, study),
            (8.17, study),
            (11.31, aside),
            (20.71, aside),
            (22.41, study),
            (tip - 1.717, display),
            (tip - 1.17, display),
            (tip - 0.51, bend),
            (tip - 0.09, up),
            (tip + 0.157, up),
            (tip + 0.601, bend),
            (tip + 1.137, study),
            (tip + 2.31, display),
            (tip + 5.11, relax),
            (END, relax),
        ),
        t,
    )


def bearer(g, chest):
    label = g.name + " | arm -1"
    palm = glove(label, -1, role=g.role)
    item, contact = seed(palm, g.name)
    keys = [reach(g, contact, t) for t in TIMES]
    free_hand(
        label,
        g.base,
        -1,
        keys,
        g.coat,
        g.trim,
        chest,
        role=g.role,
        palm=palm,
        layered=True,
        setback=0.091,
        outward=0.913,
        phase=0.07 + g.order * 1.131,
        tied=True,
        turnback=0.037,
    )
    wrist = bpy.context.scene.objects[label + " | wrist"]
    w, q = keys[0]
    item.points = [tuple(w + q @ Vector(p)) for p in item.points]
    centre = g.base + w + q @ contact
    # The last millimetres belong to the seed, not the fingers. Animate
    # the hand until the seed reaches the lip, then release and withdraw.
    swallow = []
    for t in TIMES:
        age = smooth(g.taste - 0.111, g.taste + 0.073, t)
        direction = Euler(g.reaction(t)[1]).to_quaternion() @ Vector(
            (0, 0.043 if not g.order else (0.0177 if g.role == "mender" else 0.0193), 0)
        )
        delta = q @ keys[round(t * FPS)][1].inverted() @ direction
        swallow.append((t, age * delta, ZERO))
    bead = joint(
        g.name + " | swallow",
        centre,
        swallow,
        parent=wrist,
        appearance=(0.0, 0.0, g.taste - 0.01, g.taste + 0.097),
    )
    rigid(item, g.base, 0, 1, bead)


def vines(g, coat, chest):
    # Follow each fold of the fitted chest. The visible root length
    # grows from the collar downward, then out into small branches.
    faces = [poly.vertices[:] for poly in coat.data.polygons]
    tree = BVHTree.FromPolygons([v.co for v in coat.data.vertices], faces)
    root = Model(g.name + " | green fibres")
    rng = Random(g.name + " / shoots")

    def point(x, z):
        p = tree.ray_cast((x, -0.241, z), (0, 1, 0), 0.39)[0]
        if p is None:
            raise ValueError(f"{g.name}: missing fabric at {x:.4f}, {z:.4f}")
        return Vector((x, p.y - 0.00271, z))

    def thread(points, radius, begin, end):
        n = len(root.points)
        root.cable("seedFibre", points, radius, end_radius=0.00041, sides=5)
        for j in range(len(root.points) - n):
            w = min(1.0, (j // 5) / (len(points) - 1))
            root.chart[n + j] = (begin + w * (end - begin), 1.0 - g.taste)

    for i in range(11):
        side = -1 if i % 2 else 1
        span = rng.uniform(0.037, 0.13)
        drop = rng.uniform(0.193, 0.291)
        phi = rng.uniform(0.0, tau)
        points = []
        for j in range(51):
            u = j / 50
            x = side * (0.007 + span * u**0.77 + 0.0071 * sin(phi + 13 * u) + 0.0031 * sin(phi - 27 * u))
            z = 1.393 - drop * u
            points.append(point(x, z))
        thread(points, 0.0021, 0.013, 0.913)
        for j in (9, 20, 31, 37):
            p = points[j]
            branch = [p]
            for k in range(1, 11):
                v = k / 10.0
                branch.append(point(p.x + side * 0.017 * v + 0.002 * sin(5 * v), p.z - 0.037 * v))
            thread(branch, 0.00117, j / 53, j / 53 + 0.273)
    rigid(root, g.base, 0, 1, chest)


def woman(g):
    base = g.base
    rests = [g.reaction(t) for t in TIMES]
    body = joint(g.name + " | flight", base, [g.travel(t) for t in TIMES])
    if g.order == 0:
        chest = joint(
            g.name + " | waist", base + HIPS, [(t, ZERO, a) for t, (a, _) in zip(TIMES, rests)], parent=body
        )
    else:
        chest = body
    neck = joint(
        g.name + " | neck", base + NECK, [(t, ZERO, a) for t, (_, a) in zip(TIMES, rests)], parent=chest
    )
    outfit = attendant(
        g.name,
        base,
        0.0,
        Random(g.name),
        role=g.role,
        coat=g.coat,
        trim=g.trim,
        belt="teal" if g.order % 2 == 0 else "deepBand",
        height=1.69,
        neck=neck,
        waist=chest,
        hem=body,
        feet={side: body for side in (-1, 1)},
        together=False,
        portrait=leader() if not g.order else None,
        free_side=-1,
        adornments=finery,
        ranked=True,
        brocade=True,
    )
    bearer(g, chest)
    vines(g, next(piece for piece in outfit if piece.name == g.name), chest)
