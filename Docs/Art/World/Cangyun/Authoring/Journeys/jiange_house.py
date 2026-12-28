"""Su Qinian's costume and silhouette through the departure, return, cliff and sword tomb."""

from dataclasses import dataclass, replace
from random import Random
from math import sin, cos, tau, pi

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from arm_ik import free_hand
from company import attendant
from felines import rigid
from geometry import Model
from fine_hair import strand
from movement import FPS, joint
from palm_fit import frame, glove, sample
from seated_portrait import Portrait, heads
from speaking import act, beats
from garment import smooth

ORIGIN = (0, 0, 0)
COAT = "sectSilk"
ACCENT = "silver"
ELDERS = (
    ("porter", "deepBand", "bronze", "brocade"),
    ("mender", "seaThread", "silver", "linen"),
    ("porter", "moonFlax", "jade", "linen"),
    ("porter", "sandFlax", "deepBand", "brocade"),
)


@dataclass(frozen=True)
class Bearing:
    displacement: tuple = ORIGIN
    yaw: float = 0.0
    chest: tuple = ORIGIN
    head: tuple = ORIGIN
    roll: tuple = (0.0, 0.0)


def hairpiece(base, neck, label):
    """Open silver crown over the combed whorl, with a fitted jade pin."""
    m = Model(f"{label} | crown")
    d = 0.011
    m.cushion("hair", (0, d, 1.682), (0.058, 0.053, 0.061), sides=24, loops=16)
    for i in range(33):
        a = i * tau / 33
        curls = []
        for j in range(13):
            t = j / 12
            u = a + 1.883 * t
            r = 0.057 * sin(0.37 + 2.69 * t)
            curls.append((r * cos(u), d + 0.943 * r * sin(u), 1.636 + 0.11 * t))
        m.cable("hair", curls, 0.0031, sides=5, end_radius=0.0013)
    for j in range(2):
        m.hoop("silver", (0, d, 1.675 + j * 0.009), 0.0597, 0.0037, sides=42)
    for i in range(9):
        a = i * tau / 9
        raised = 0.017 * cos(3 * a)

        def point(u, z):
            return (0.061 * cos(u), d + 0.061 * sin(u), z)

        arc = []
        for j in range(15):
            v = j / 14
            arc.append(point(a + tau * v / 9, 1.683 + (0.057 + raised) * sin(pi * v)))
        m.cable("silver", arc, 0.0024, sides=6)
        m.cushion("jade", point(a, 1.679), (0.0058, 0.0058, 0.0058), sides=9)
        m.cable("bronze", [point(a - 0.134, 1.699), point(a, 1.711), point(a + 0.134, 1.699)], 0.0013)
    m.pole("silver", (-0.107, d, 1.693), (0.102, d, 1.703), 0.0039, 0.0021, sides=14)
    m.cushion("jade", (-0.097, d, 1.694), (0.013, 0.009, 0.0081), sides=14)
    rigid(m, base, 0, 1, neck)


def whiskers(base, neck, face, words, end, label, *, dyes=("inkHair", "tawnyHair")):
    """Roots start at the cheek surface. The chin follows the displacement
    of the lower jaw. Neither the brow nor the upper lip travels with it.
    """
    data = face.data
    surface = BVHTree.FromPolygons([tuple(v.co) for v in data.vertices], [p.vertices[:] for p in data.polygons])
    rng = Random("Jiange.whiskers")
    chin = Model(f"{label} | beard")
    moustache = Model(f"{label} | moustache")
    for i in range(577):
        lower = i < 349
        s = -1 if i % 2 == 0 else 1
        u = rng.uniform(0.011, 1.0)
        x = (0.026 if lower else 0.029) * u * s
        h = 1.568 - (
            rng.uniform(0.088, 0.103) - 0.0041 * u * u
            if lower
            else 0.0563 + 0.0079 * u + rng.uniform(-0.002, 0.0026)
        )
        hit = surface.ray_cast((x, -0.263, h), (0, 1, 0), 0.218)[0]
        if hit is None:
            raise ValueError("Missing beard root")
        path = []
        length = rng.uniform(0.697, 1.103)
        bend = rng.uniform(-0.004, 0.004)
        lean = rng.uniform(-0.008, 0.009)
        for j in range(10):
            t = j / 9
            if lower:
                delta = Vector(
                    (
                        s * (0.0027 * sin(pi * t) - 0.017 * u * t * t) + bend * sin(6.1 * t) * t + lean * t,
                        -0.033 * t - 0.0137 * sin(2.631 * t) + bend * t,
                        -(0.109 - 0.051 * u * u) * t * length,
                    )
                )
            else:
                delta = Vector(
                    (
                        s * 0.029 * t * length + lean * t,
                        -0.013 * sin(pi * t) + 0.019 * u * t + bend * t,
                        (-0.008 - 0.031 * u) * t * t * length + 0.71 * lean * t,
                    )
                )
            path.append(
                hit
                + Vector((0.00087 * sin(7 * t + u), 0.0031 - 0.00074 * sin(t * 2.171 + i), 0.00047 * cos(i)))
                + delta
            )
        target = chin if lower else moustache
        strand(
            target,
            path,
            rng.uniform(0.00031, 0.000633),
            rng.uniform(0.000071, 0.000169),
            pigment=dyes[0] if rng.random() < 0.861 else dyes[1],
            density=rng.uniform(0.732, 0.921),
        )
    rigid(moustache, base, 0, 1, neck)
    hinge = neck
    if words:
        poses = []
        for tick in range(1 + round(end * FPS)):
            a, b = beats(words, tick)
            poses.append((tick / FPS, (0, 0.00241 * a, -0.0112 * a + 0.00047 * b), (0.039 * a, 0, 0)))
        hinge = joint(f"{label} | jaw", base + Vector((0, -0.127, 1.478)), poses, parent=neck)
    rigid(chin, base, 0, 1, hinge)


def eyes(blinks, end):
    curve = [(0, 0)]
    for t in blinks:
        curve.extend(((t - 0.104, 0), (t, 1), (t + 0.179, 0)))
    curve.append((end, 0))
    return curve


def portrait(neck, base, end, blinks, words, brows, upset, label, *, close=False):
    head = Portrait(label, "porter", base, 1.568, iris="irisGlaze" if close else "eyeStone")
    head.pattern = replace(head.pattern, skin=(0.483, 0.273, 0.172), hair=(0.027, 0.022, 0.021))
    heads.build(head, beard=False, headwear=False)
    face = next(m for m in head.pieces if m.name == f"{label} | visage")
    if upset:
        # Colour only the lateral rim at the outer corner, keeping the
        # sclera and the lower lid's waterline clear.
        tint = face.data.color_attributes.active_color
        if tint.domain != "POINT":
            raise ValueError("Missing facial pigments")
        for vertex, sample_colour in zip(face.data.vertices, tint.data, strict=True):
            x, y, z = vertex.co
            weight = smooth(-0.066, -0.1, y) * np.exp(
                -(((abs(x) - 0.047) / 0.0091) ** 2) - ((z - 1.567) / 0.0067) ** 2
            )
            c = sample_colour.color
            sample_colour.color = (
                c[0] + 0.113 * weight,
                c[1] * (1 - 0.403 * weight),
                c[2] * (1 - 0.381 * weight),
                c[3],
            )
    if words:
        act(head, neck, end, label, words, brows)
    head.attach(neck, eyes(blinks, end))
    if close:
        from court_dress import lashes

        lashes(head)
    hairpiece(base, neck, label)
    whiskers(base, neck, face, words, end, label)


def master(
    base,
    end,
    body,
    arms,
    *,
    blinks,
    words=(),
    brows=(),
    upset=False,
    grounded=True,
    label="Su",
    elbow_bias=1.093,
    twist=None,
    prop=None,
    close=False,
):
    """Each pose is in the actor's own -Y forward frame. A parent moves
    both feet, both robe sections and the arms during a landing or flight.
    """
    base = Vector(base)
    timeline = [(i / FPS, body(i / FPS)) for i in range(1 + round(end * FPS))]
    carrier = joint(f"{label} | stance", base, [(t, v.displacement, (*v.roll, v.yaw)) for t, v in timeline])
    shoulders = joint(
        f"{label} | torso",
        base + Vector((0, 0, 0.983)),
        [(t, ORIGIN, v.chest) for t, v in timeline],
        parent=carrier,
    )
    gaze = joint(
        f"{label} | neck",
        base + Vector((0, -0.011, 1.447)),
        [(t, ORIGIN, v.head) for t, v in timeline],
        parent=shoulders,
    )

    def likeness(name, role, origin, neck, height):
        portrait(neck, base, end, blinks, words, brows, upset, label, close=close)

    pieces = attendant(
        label,
        base,
        0,
        Random("Su Qinian"),
        height=1.69,
        role="porter",
        coat=COAT,
        belt="deepBand",
        trim=ACCENT,
        brocade=True,
        ranked=True,
        portrait=likeness,
        neck=gaze,
        waist=shoulders,
        hem=carrier,
        feet={s: carrier for s in (-1, 1)},
        separate_arms=True,
        together=False,
    )
    if grounded:
        for s in (-1, 1):
            boot = next(obj for obj in pieces if obj.name == f"{label} | boot {s}")
            boot["sole_marks"] = (0.107 * s, -0.052 + 0.046 * s, 0.006, 0.133 * s)
    for s in (-1, 1):
        name = f"{label} | arm {s:+}"
        palm = glove(name, s, role="porter")
        targets = [arms(s, t, palm) for t, _ in timeline]
        free_hand(
            name,
            base,
            s,
            targets,
            COAT,
            ACCENT,
            shoulders,
            role="porter",
            palm=palm,
            held=prop(s, palm) if prop else None,
            setback=0.084,
            layered=True,
            outward=elbow_bias,
            twist=twist,
            phase=0.717 * s + 1.174,
        )
    return carrier


def hand_pose(s, x, y, z, aim, inside=None):
    direction = frame(aim, inside or (-s, -0.136, -0.461))
    return Vector((s * x, y, z)), direction


def lowered(s):
    return hand_pose(s, 0.342, -0.164, 0.864, (0.151 * s, -0.283, -1))


def arm_path(side, t, keys):
    return sample([(0, lowered(side)), *keys], t)


def elder(index, xyz, yaw, rng, *, root=None, turn=None, look=True, close=True, likeness=None):
    """Keep the same four robes, sashes and age cues at every encounter."""
    role, coat, trim, tint = ELDERS[index]
    name = f"Elder {index}"
    waist = None
    neck = None
    if turn is not None:
        waist = joint(
            name + " | torso",
            Vector(xyz) + Vector((0, 0, 0.983)),
            [(t, ORIGIN, angle) for t, angle in turn],
            parent=root,
        )
        if look:
            neck = joint(
                name + " | gaze",
                Vector(xyz) + Vector((0, -0.011, 1.427)),
                [(t, ORIGIN, (angle[0] * 0.733, 0, angle[2] * 0.641)) for t, angle in turn],
                parent=waist,
            )
    objects = attendant(
        name,
        xyz,
        yaw,
        rng,
        role=role,
        coat=coat,
        trim=trim,
        tint=tint,
        portrait=likeness,
        ranked=True,
        height=1.69,
        together=index in (1, 3),
        weapon=index == 2,
        waist=waist,
        neck=neck,
        brocade=bool(waist and close),
        hem=root if waist else None,
        feet={s: root for s in (-1, 1)} if root and waist else None,
    )
    if root and not waist:
        from movement import bind

        for o in objects:
            bind(o, root)
    return objects
