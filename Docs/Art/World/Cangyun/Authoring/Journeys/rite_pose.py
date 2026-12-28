"""The seal, unsnapping eyes and two palms supporting a single blade."""

from math import pi, sin
from random import Random

import bpy
from arm_ik import carried, free_hand
from company import attendant
from daliang import portrait
from felines import rigid
from garment import sculpt, smooth
from gratitude import (
    NECK,
    PIVOT,
    Gesture,
    ankle_at,
    footwear,
    reach_stone,
    robe,
    turned_boot,
)
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree
from movement import joint
from palm_fit import blend, frame, glove, sample
from rite_marks import (
    BASE,
    CLOCK,
    COAT,
    DESCENT,
    END,
    FOLD,
    KNEES,
    RACK,
    RAISE,
    SEAL,
    TRIM,
    WAKE,
    YAW,
)
from rite_sword import blade, cradle, stand

ZERO = Vector()
# The swept hair meets the stone before the bare forehead. Preserve
# the margins above both the hair and the bridge of the nose.
HEAD_PITCH = 1.733


def bearing(t):
    # Foot placement uses the same load transfer as the earlier bows.
    # Retiming the transfer leaves each foot still on its own support.
    u = max(0.0, t - DESCENT) * 1.073
    a, b, c, d = FOLD
    return Gesture(u, smooth(DESCENT, KNEES, t), smooth(a, b, t) - smooth(c, d, t), 0.0)


def offering(t, pose):
    lift = smooth(RAISE, 11.697, t)
    top = RACK + Vector((0.0, -0.037, 0.346)) * lift
    upright = top.lerp(Vector((0.0, -0.573, 0.939)), pose.kneel)
    low = Vector((0.0, -0.914, 0.249))
    support = upright.lerp(low, pose.fold)
    # During the first part of the descent the trunk leans toward
    # the sword. Pass the point forward, clear of the beard.
    support.y -= 0.239 * sin(pi * pose.fold) + 0.053 * sin(pi * pose.kneel)
    support.z += 0.031 * sin(pi * pose.kneel)
    return support, Euler((0.057 * lift, -0.013 * lift + 0.017 * pose.fold, -0.031 * lift)).to_quaternion()


def sign(palm, side):
    # Mirror the two middle fingers about the median plane. Locate the
    # touching edge on the actual flexed hand, not an imagined palm width.
    q = frame((-0.173 * side, -0.387, 1.0), (-side, 0.07, 0.047))
    inside = min(side * (q @ Vector(v)).x for v in palm.points)
    return Vector((side * (0.00051 - inside), -0.347, 1.244)), q


def seals(name, palm, side, poses, deep, body, steel, blade_poses):
    pad, roll = cradle(steel, palm, side)
    seal = sign(palm, side)
    rest = Vector((side * 0.331, -0.231, 1.13)), frame((-side * 0.157, -0.713, 0.314), (-side, 0.17, 0.17))
    raised = Vector((side * 0.193, -0.361, 1.227)), frame((-side * 0.231, -0.711, 0.719), (-side, 0.013, 0.217))
    loose = Vector((side * 0.227, -0.203, 1.169)), frame((side * 0.117, -0.97, -0.03), (-side, 0.233, 0.611))
    pocket = Vector((side * 0.273, -0.231, 0.936)), roll
    path = [
        (0.0, rest),
        (0.931, raised),
        (SEAL[0], seal),
        (SEAL[1], seal),
        (4.671, raised),
        (7.13, loose),
        (8.947, loose),
        (9.637, pocket),
    ]
    keys = []
    for t, pose, (steel_p, steel_q) in zip(CLOCK, poses, blade_poses, strict=True):
        turn = pose.rotation(deep).to_quaternion().inverted()
        grasp = PIVOT + turn @ (steel_p + steel_q @ pad - PIVOT - pose.settle)
        at = (grasp, turn @ steel_q @ roll)
        if t < 9.637:
            at = sample(path, t)
        elif t < RAISE:
            at = blend(pocket, at, smooth(9.637, RAISE - 0.161, t))
        keys.append(at)
    free_hand(
        name,
        BASE,
        side,
        keys,
        COAT,
        TRIM,
        body,
        palm=palm,
        tied=True,
        layered=True,
        outward=1.179,
        setback=0.091,
        turnback=0.047,
        role="porter",
    )


def lap(x, y, z):
    # The kneeling obi takes up the central panel, drawing the fold
    # between the knees away from the lowered chin and beard.
    upright, full = robe(x, y, z)
    u, d, h = full
    tuck = 0.077 * smooth(0.113, 0.031, abs(u)) * smooth(-0.111, -0.277, d) * smooth(0.197, 0.091, h)
    return upright, (u, d + tuck, h)


def neckband(body, hem, coat, trim):
    body.cushion("tanned", (0.0, -0.013, 1.449), (0.043, 0.047, 0.081), loops=17, sides=27)
    body.lathe(trim, (0.0, -0.003, 1.399), [(0.089, 0.0), (0.073, 0.021), (0.067, 0.036)], sides=29, oval=0.913)


def supplicant():
    poses = [bearing(t) for t in CLOCK]
    root = joint("Daliang | station", BASE, [(t, ZERO, (0.0, 0.0, YAW)) for t in (0.0, END)])

    def fixed(label, at, parent):
        return joint("Daliang | " + label, BASE + at, [(t, ZERO, ZERO) for t in (0.0, END)], parent=parent)

    silk = fixed("silk", ZERO, root)
    feet = {s: fixed(f"toe {s}", ankle_at(s), root) for s in (-1, 1)}
    body = fixed("trunk", PIVOT, root)
    neck = fixed("neck", NECK, body)

    def face(label, role, base, collar, height):
        portrait(
            base,
            collar,
            END,
            [
                (0.0, 0),
                (0.731, 0),
                (1.031, 1),
                (WAKE[0], 1),
                (WAKE[1], 0),
                (11.17, 0),
                (11.31, 1),
                (11.47, 0),
                (14.13, 0),
                (15.117, 1),
                (18.437, 1),
                (19.173, 0),
                (END, 0),
            ],
        )
        deep = reach_stone(bpy.context.scene.objects, label, pitch=HEAD_PITCH)
        for i, (t, p) in enumerate(zip(CLOCK, poses, strict=True)):
            watch = smooth(8.441, 8.79, t) - smooth(9.117, 9.917, t)
            nod = 0.193 * smooth(0.41, 1.473, t) * (1.0 - smooth(7.717, 8.817, t))
            pitch = 0.049 + 0.117 * p.kneel + nod - 0.21 * watch + 0.009 * sin(2.137 * t)
            body.location = base + PIVOT + p.settle
            body.rotation_euler = p.rotation(deep)
            neck.rotation_euler = (
                (1.0 - p.fold) * pitch + (HEAD_PITCH - deep) * p.fold,
                0.017 * watch,
                0.047 * watch,
            )
            body.keyframe_insert("location", frame=i + 1)
            body.keyframe_insert("rotation_euler", frame=i + 1)
            neck.keyframe_insert("rotation_euler", frame=i + 1)
        sword = blade()
        steel = BVHTree.FromPolygons(sword.points, sword.faces)
        rigid(stand(steel), base, 0.0, 1.0, root)
        lifts = [offering(t, p) for t, p in zip(CLOCK, poses, strict=True)]
        grip = carried("Rite | offering", base, lifts, parent=root)
        sword.points = [tuple(RACK + Vector(v)) for v in sword.points]
        rigid(sword, base, 0.0, 1.0, grip)
        for s in (-1, 1):
            name = f"Daliang | arm {s}"
            palm = glove(name, s, role="porter", gesture="clap")
            seals(name, palm, s, poses, deep, body, steel, lifts)

    parts = attendant(
        "Daliang",
        BASE,
        0.0,
        Random("One offering"),
        coat=COAT,
        trim=TRIM,
        belt="ebony",
        together=False,
        role="porter",
        height=1.69,
        waist=body,
        hem=silk,
        feet=feet,
        boot_cut=turned_boot,
        neck=neck,
        portrait=face,
        plain=True,
        brocade=True,
        separate_arms=True,
        adornments=neckband,
    )
    cloth = next(p for p in parts if p.parent == silk)
    sculpt(cloth, lap, lambda i: poses[i].weights, len(poses))
    for side, foot in feet.items():
        footwear(next(p for p in parts if p.parent == foot), foot, side, poses)
