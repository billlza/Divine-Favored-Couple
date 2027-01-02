"""Articulated trouser legs and jacket sleeves for the modern chapters.
Footfalls are shared with the robed cast. Solve the exposed knees rather
than hiding a rigid lower body inside the hem.
"""

from math import atan2
from mathutils import Euler, Vector, Quaternion
from arm_ik import UP, FORWARD, GRIP_WRIST, elbow, carried, wrist_surface
from palm_fit import roll_wrist
from civilian import laced_shoe, shoe, tube, cut, head_study
from company import hand
from felines import rigid
from geometry import Model
from movement import FPS, joint
from travellers import footfalls

ZERO = (0, 0, 0)
HIP = Vector((0, 0, 0.883))


def samples(name, base, end, steps, *, staggered=False):
    """A list of non-overlapping advances along +Y, with settled holds."""
    foot = {s: [] for s in (-1, 1)}
    hip = []
    last = Vector(base)
    for index, (delay, stop, length, count) in enumerate(steps):
        halt = staggered and index == len(steps)-1
        target = last + Vector((0, length, 0))
        root, contacts, _ = footfalls(name, last, target, delay, stop, count, heave=0.009, lift=0.067, gather=not halt)
        offset = last - Vector(base)
        for i, (t, translation, angles) in enumerate(root):
            tick = round(t * FPS)
            if len(hip) > tick:
                raise ValueError(f"Overlapping gait on {name}")
            while len(hip) < tick:
                hip.append((offset, Euler(ZERO)))
                for s in foot:
                    foot[s].append(offset)
            hip.append((offset + Vector(translation), Euler(angles)))
            for s in foot:
                foot[s].append(offset + Vector(contacts[s][i][1]))
        last = target
    while len(hip) < round(end * FPS) + 1:
        mark = last - Vector(base)
        hip.append((hip[-1][0] if staggered and hip else mark, Euler(ZERO)))
        for s in foot:
            foot[s].append(foot[s][-1] if staggered and foot[s] else mark)
    return hip, foot


def link(name, base, parent, start, end, key, sections, *, ribbed=False, transport=False):
    """Fixed length bone between measures in the same parent space."""
    bind = end[0] - start[0]
    # A high kick can swing opposite the rest direction. In that case
    # transport the existing frame along the arc instead of twisting about
    # the undefined axis between two antiparallel vectors.
    line = []
    rotation = Quaternion()
    previous = bind
    for a, b in zip(start, end, strict=True):
        direction = b - a
        if transport:
            rotation = (previous.rotation_difference(direction) @ rotation).normalized()
            previous = direction
        else:
            rotation = bind.rotation_difference(direction)
        line.append((a, rotation))
    if max(abs((b - a).length - bind.length) for a, b in zip(start, end, strict=True)) > 0.0001:
        raise ValueError(f"{name} stretches")
    bone = carried(name + " | axis", base, line, parent=parent)
    m = Model(name)
    tube(m, key, [(start[0] + bind * u, r) for u, r in sections], sides=21)
    if ribbed:
        # Stop the sleeve at the knitted band. Keep the exposed wrist
        # on the forearm joint so it cannot emerge through the sleeve.
        tube(
            m,
            "tailoredWool",
            [(start[0] + bind * u, r) for u, r in ((0.651, 0.052), (0.683, 0.048), (0.741, 0.042), (0.761, 0.041))],
            sides=27,
        )
        for j in range(6):
            u = 0.681 + j * 0.0146
            m.pole(key, start[0] + bind * u, start[0] + bind * (u + 0.0041), 0.0487 - 0.0013 * j, sides=27)
        skin = Model(name + " | wrist skin")
        wrist_surface(skin, "tanned", start[0] + bind * 0.739, bind.normalized(), end[0])
        rigid(skin, base, 0, 1, bone)
    rigid(m, base, 0, 1, bone)


def trousers(name, base, side, poses, strides, *, laced=False, station=None, turns=None, fabric="vinyl"):
    shoe_centre = Vector((side * 0.131, 0.031, 0.102))
    # A curved walk rotates a foot only during its own swing. Rotate its
    # offset about the same origin as the sole before solving the knee.
    angles = [0.0] * len(strides) if turns is None else turns
    landings = list(zip(strides, angles, strict=True))
    heels = [loc + Quaternion(UP, yaw) @ shoe_centre for loc, yaw in landings]
    hips = [p + HIP + q @ Vector((side * 0.096, 0, 0)) for p, q in poses]
    knees = [
        elbow(h, a, Quaternion(UP, yaw) @ Vector((side * 0.139, -1, 0)), 0.422, 0.408)
        for h, a, yaw in zip(hips, heels, angles, strict=True)
    ]
    link(
        name + " | thigh",
        base,
        station,
        hips,
        knees,
        fabric,
        [
            (-0.052, 0.088),
            (0.13, 0.104),
            (0.51, 0.093),
            (0.83, 0.085),
            (0.964, 0.082),
            (1.063, 0.074),
            (1.144, 0.034),
        ],
    )
    link(
        name + " | shin",
        base,
        station,
        knees,
        heels,
        fabric,
        [
            (-0.124, 0.039),
            (-0.029, 0.077),
            (0.11, 0.083),
            (0.35, 0.082),
            (0.617, 0.072),
            (0.899, 0.061),
            (1, 0.067),
        ],
    )
    toe = Model(name + " | shoe")
    marker = (laced_shoe if laced else shoe)(toe, shoe_centre, side)
    rig = joint(name + " | sole", base, [(i / FPS, p, (0, 0, yaw)) for i, (p, yaw) in enumerate(landings)], parent=station)
    rigid(toe, base, 0, 1, rig)["sole_marks"] = marker


def arm_pole(side):
    return Vector((side * 0.683, 0.24, -1))


def jacket_arm(name, base, side, targets, parent, coat, *, poles=None, ribbed=False):
    """Two overlapping tubes retain a cloth fold at the elbow joint."""
    shoulder = Vector((side * 0.197, 0, 1.335))
    if poles is None:
        poles = [arm_pole(side)] * len(targets)
    path = [elbow(shoulder, p, pole) for p, pole in zip(targets, poles, strict=True)]
    link(
        name + " | upper",
        base,
        parent,
        [shoulder] * len(path),
        path,
        coat,
        [
            (-0.189, 0.035),
            (-0.059, 0.083),
            (0.319, 0.089),
            (0.571, 0.083),
            (0.92, 0.071),
            (1.116, 0.063),
            (1.195, 0.031),
        ],
    )
    link(
        name + " | forearm",
        base,
        parent,
        path,
        targets,
        coat,
        [
            (-0.147, 0.038),
            (-0.03, 0.068),
            (0.156, 0.077),
            (0.241, 0.071),
            (0.296, 0.075),
            (0.379, 0.068),
            (0.567, 0.064),
            (0.607, 0.066),
            (0.624, 0.061),
            (0.643, 0.064),
            (0.677, 0.048),
        ]
        if ribbed
        else [(-0.144, 0.039), (-0.033, 0.068), (0.207, 0.076), (0.584, 0.061), (0.913, 0.053), (0.983, 0.051)],
        ribbed=ribbed,
    )


def radial_grip(pivot, orientation, side, pole):
    """Roll the hand around the shaft so the elbow lies beyond the heel of
    the palm. Refit the bend as the wrist rolls. Keep the beam axis fixed.
    """
    shoulder = Vector((side * 0.197, 0, 1.335))
    angle = atan2(GRIP_WRIST.y, GRIP_WRIST.x)
    wrist = pivot
    for _ in range(4):
        bend = elbow(shoulder, wrist, pole)
        inward = orientation.inverted() @ (bend - pivot)
        fitted = orientation @ Quaternion(UP, atan2(inward.y, inward.x) - angle)
        wrist = pivot + fitted @ GRIP_WRIST
    return pivot, fitted


def fist(name, base, side, axis, role, parent, coat, tool, *, poles=None, ribbed=False, palm=None):
    """The grip, blade and cuff share a wrist frame."""
    if poles is None:
        poles = [arm_pole(side)] * len(axis)
    axis = [radial_grip(p, q, side, pole) for (p, q), pole in zip(axis, poles, strict=True)]
    if palm is None:
        palm = Model(name + " | grip")
        hand(palm, role, GRIP_WRIST, FORWARD, UP, side, gesture="brace")
        if ribbed:
            roll_wrist(palm, GRIP_WRIST)
    pivot, pose = axis[0]
    held = carried(name + " | hold", base, axis, parent=parent)
    # A separately mounted tool can be set down or released. Only
    # permanently attached items share the entire animation track.
    for m in ((palm, tool) if tool is not None else (palm,)):
        m.points = [tuple(pivot + pose @ Vector(v)) for v in m.points]
        rigid(m, base, 0, 1, held)
    jacket_arm(name, base, side, [p + q @ GRIP_WRIST for p, q in axis], parent, coat, poles=poles, ribbed=ribbed)


def gesture(name, base, side, wrist, role, parent, coat, *, ribbed=False, poles=None, pose="rest", palm=None,
            prop=None):
    targets = [p for p, _ in wrist]
    if palm is None:
        palm = Model(name + " | fingers")
        hand(palm, role, Vector(), FORWARD, UP, side, gesture=pose)
        if ribbed:
            roll_wrist(palm, Vector())
    hinge = carried(name + " | wrist", base, wrist, parent=parent)
    for mesh in ((palm, prop) if prop is not None else (palm,)):
        mesh.points = [tuple(targets[0] + wrist[0][1] @ Vector(v)) for v in mesh.points]
        rigid(mesh, base, 0, 1, hinge)
    jacket_arm(name, base, side, targets, parent, coat, ribbed=ribbed, poles=poles)


def head_and_torso(name, base, posture, looks, rng, role, coat, trim, *, portrait_fit=None, hood=True, tailored=False):
    waist = joint(name + " | waist", base + HIP, [(i / FPS, p, angle) for i, (p, angle) in enumerate(posture)])
    m = Model(name + " | chest")
    cut(m, role, coat, trim, 0, eased=True, hood=hood, neck_tube=portrait_fit is None, tailored=tailored)
    rigid(m, base, 0, 1, waist)
    gaze = joint(
        name + " | looking",
        base + Vector((0, -0.011, 1.458)),
        [(i / FPS, ZERO, a) for i, a in enumerate(looks)],
        parent=waist,
    )
    if portrait_fit:
        portrait_fit(name, base, gaze)
        return waist
    head = Model(name + " | hair")
    portrait = Model(name + " | face")
    head_study(head, portrait, role, rng, 0)
    rigid(head, base, 0, 1, gaze)
    rigid(portrait, base, 0, 1, gaze)
    return waist
