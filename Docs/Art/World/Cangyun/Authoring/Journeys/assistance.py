"""The two attendants catch Qingran outside the Lingxi gate."""

from math import pi, sin
import numpy as np
from mathutils import Vector, Quaternion
from arm_ik import UP, FORWARD, free_hand
from company import attendant, hand
from garment import smooth
from geometry import Model
from movement import FPS, joint, bind, gather
from native_contact import NativeSkin
from native_performance import native_take, METRES
from recovery import DURATION, FACING, ORIGIN, heroine

YAW = pi - FACING
TURN = Quaternion(UP, YAW)
ZERO = Vector((0, 0, 0))
BEGIN = 1.247
RELEASE = 3.521


def seated_weight(t):
    return smooth(0.54, 1.31, t) * (1 - smooth(1.679, 3.396, t))


def point_in_line(point):
    # The attendants face native -Z, the ordinary models look down -Y.
    x, h, z = point
    return Vector((-x, z, h)) * METRES


def wrist_point(native, surface, pivot, palm, side, label, i):
    """Ray fit fingers to the outside of the posed sleeve at the elbow.
    Include the measured thickness of the palm before the reach is solved.
    """
    pose = native.skin[i * 2]
    elbow = native.world[i * 2, native.index["forearm_" + label], :3, 3]
    # As the weight comes off her hands one attendant straightens the
    # crease on the upper sleeve before ushering the visitor on.
    slide = 0.0
    if side == 1:
        t = i / FPS
        slide = 0.084 * smooth(3.21, 3.816, t) - 0.149 * smooth(3.816, 4.58, t)
    target = point_in_line(elbow) + Vector((0, -0.014, 0.036 + slide))
    cloth = surface.skin(pose)[:, [0, 2, 1]] * np.array((-METRES, METRES, METRES))
    tree = surface.geometry(cloth)
    target.x = -side * 0.851
    direction = Vector((side, 0, 0))
    first = 1.0
    for vertex in palm.points:
        hit = tree.ray_cast(target + Vector(vertex), direction, 1.0)[3]
        if hit is not None:
            first = min(first, hit)
    if first > 0.83:
        raise ValueError(f"{label} no sleeve within reach at t={i / FPS:.4f}")
    target.x += side * (first - 0.0046)
    return target - pivot


def guide(native, rng, side, label, coat):
    name = "Lingxi " + label
    support = name + " | catch"
    basis = Vector((-side * 1.049, -0.091, 0))
    xyz = ORIGIN + TURN @ basis
    frame_count = round(FPS * DURATION) + 1
    palm = Model(support + " | palm")
    hand(palm, "dyer", ZERO, FORWARD, UP, side, gesture="rest")
    turn_in = Quaternion(UP, 1.411 * side)
    palm.points = [tuple(turn_in @ Vector(p)) for p in palm.points]
    surface = native.surface("sleeve_" + label)
    targets = []
    spare = []
    body = []
    hems = []
    glance = []
    for i in range(frame_count):
        t = i / FPS
        weight = seated_weight(t)
        drop = 0.292 * weight
        let_go = 4.54 if side == 1 else RELEASE
        rescue = smooth(0.676, BEGIN, t) * (1 - smooth(let_go, let_go + 1.056, t))
        position = Vector((0, 0, -drop))
        body.append((t, position, ZERO))
        hems.append((t, 1 - drop / 1.018))
        glance.append((t, ZERO, (0.071 + 0.331 * weight, 0.097 * side, side * (0.367 + 0.241 * rescue))))
        point = Vector((side * 0.227, -0.117, 0.917))
        if rescue > 0:
            elbow = wrist_point(native, surface, basis, palm, side, label, i)
            point = point.lerp(elbow - position, rescue)
            # Withdraw sideways before lowering the hands past the loose sleeve.
            point.x -= side * 0.116 * sin(pi * rescue)
        hand_turn = Quaternion((0, 1, 0), side * 1.019 * (1 - rescue))
        targets.append((point, hand_turn))
        # The free hand lifts in concern and returns more slowly.
        left = smooth(0.798, 1.66, t) * (1 - smooth(3.517, 5.21, t))
        point = Vector(
            (-side * (0.326 - 0.171 * left), -0.147 - 0.136 * left, 0.861 + 0.157 * left + 0.012 * sin(4 * t))
        )
        spare.append((point, Quaternion((1, 0, 0), 0.927 - 0.834 * left)))
    waist = joint(name + " | crouch", xyz, body)
    lower = gather(name + " | skirt", xyz, hems)
    foot = joint(name + " | support", xyz, [(0, ZERO, ZERO), (DURATION, ZERO, ZERO)])
    neck = joint(name + " | neck", xyz + UP * 1.418, glance, parent=waist)
    turn = joint(name + " | arm frame", xyz, [(0, ZERO, (0, 0, YAW)), (DURATION, ZERO, (0, 0, YAW))], parent=waist)
    from seated_portrait import portrait_at

    capture = portrait_at(
        YAW,
        [
            (0, 0),
            (1.031 + 0.16 * side, 0),
            (1.131 + 0.16 * side, 1),
            (1.232 + 0.16 * side, 0),
            (3.49 + 0.41 * side, 0),
            (3.599 + 0.41 * side, 1),
            (3.721 + 0.41 * side, 0),
            (5.461 + 0.14 * side, 0),
            (5.573 + 0.14 * side, 1),
            (5.677 + 0.14 * side, 0),
        ],
    )
    for obj in attendant(
        name,
        xyz,
        YAW,
        rng,
        role="dyer",
        coat=coat,
        trim="silkHem",
        neck=neck,
        waist=waist,
        feet={1: foot, -1: foot},
        hem=lower,
        height=1.69,
        brocade=True,
        portrait=capture,
        together=False,
        separate_arms=True,
    ):
        if obj.parent is None:
            bind(obj, waist)
    free_hand(support, xyz, side, targets, coat, "silkHem", turn, palm=palm, tied=True)
    free_hand(name + " | shield", xyz, -side, spare, coat, "silkHem", turn, phase=3.641)


def support_pair(scene, rng):
    heroine()
    native = NativeSkin(native_take(scene))
    for side, label, coat in ((1, "R", "moonFlax"), (-1, "L", "peacockCloth")):
        guide(native, rng, side, label, coat)
    return native
