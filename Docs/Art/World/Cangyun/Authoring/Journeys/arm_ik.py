"""Two fixed-length arm links between an authored shoulder and a posed grip.

Sample the cover and the limb at the same rate as the reversible chapter
timelines. Fingers and the object they hold always share one rigid transform.
"""

from math import sqrt, sin, cos, tau
from mathutils import Vector, Quaternion

from company import hand
from felines import rigid
from geometry import Model
from movement import FPS, joint
from tailoring import sleeve

UP = Vector((0, 0, 1))
FORWARD = Vector((0, -1, 0))
# Same flexed fit as company.support_hand, expressed about the centre of
# the shaft. The handedness reverses across the long axis of the shaft.
GRIP_WRIST = Vector((-0.052, 0.051, 0))


def elbow(shoulder, target, pole, upper=0.302, forearm=0.289):
    """Choose the point on the elbow circle nearest the preferred bend."""
    limb = target - shoulder
    length = limb.length
    if not abs(upper - forearm) < length < upper + forearm:
        raise ValueError(f"Out of reach: arm span {length:.5f} m")
    axis = limb / length
    slide = (upper**2 + length**2 - forearm**2) / (2 * length)
    direction = pole - axis * pole.dot(axis)
    if direction.length < 0.0001:
        raise ValueError("Indeterminate elbow side")
    return shoulder + slide * axis + sqrt(upper**2 - slide**2) * direction.normalized()


def carried(name, base, samples, *, parent=None):
    """Translate the pivot and rotate about it, starting at the first sample."""
    pivot, initial = samples[0]
    inverse = initial.inverted()
    keys = []
    angles = None
    for i, (offset, rotation) in enumerate(samples):
        delta = rotation @ inverse
        angles = delta.to_euler("XYZ", angles) if angles is not None else delta.to_euler()
        keys.append((i / FPS, offset - pivot, angles))
    return joint(name, base + pivot, keys, parent=parent)


def wrist_surface(arm, pigment, cuff, axis, centre):
    """A single tapered surface with a rounded end beneath the moving palm."""
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    last = None
    for along, r in (
        (-(centre - cuff).length - 0.024, 0.0321),
        (-0.034, 0.0271),
        (-0.017, 0.025),
        (-0.005, 0.0246),
        (0.001, 0.0239),
        (0.005, 0.0227),
        (0.009, 0.0194),
        (0.013, 0.011),
        (0.014, 0.004),
    ):
        row = [
            arm.point(centre + axis * along + r * (u * cos(tau * i / 28) + v * sin(tau * i / 28)))
            for i in range(28)
        ]
        if last:
            arm.smooth.extend(range(len(arm.faces), len(arm.faces) + len(row)))
            arm.join(pigment, last, row)
        else:
            arm.face(pigment, *reversed(row))
        last = row
    arm.face(pigment, *last)


def sleeve_pair(
    name,
    base,
    side,
    positions,
    coat,
    edge,
    phase,
    *,
    parent=None,
    tied=False,
    outward=0.717,
    setback=0.0,
    wrist=None,
    layered=False,
    twist=None,
    turnback=0.,
):
    """A hanging elbow fold that covers both links, with piping at the cuff."""
    shoulder = Vector((side * 0.179, 0, 1.325))
    arms = []
    folds = []
    for tick,point in enumerate(positions):
        bias = outward(side, tick / FPS) if callable(outward) else outward
        pole = Vector((side * bias, 0.17, -1.24))
        bend = elbow(shoulder, point, pole)
        if not arms:
            upper = bend - shoulder
            forearm = point - bend
        arms.append((shoulder, upper.rotation_difference(bend - shoulder)))
        forward = point - bend
        rotation = forearm.rotation_difference(forward)
        if twist is not None:
            rotation = Quaternion(forward.normalized(), twist(side, len(folds) / FPS)) @ rotation
        folds.append((bend, rotation))
    top = carried(name + " | upper", base, arms, parent=parent)
    lower = carried(name + " | lower", base, folds, parent=parent)
    m = Model(name + " | shoulder")
    end = Model(name + " | cuff")
    bend = folds[0][0]
    if not 0 <= setback < 0.132:
        raise ValueError("Cuff setback must leave room for the elbow")
    if not 0 <= turnback <= setback or (turnback and not layered):
        raise ValueError("A turnback needs a layered sleeve with a gathered wrist")
    cuff = positions[0]
    if setback:
        axis = (cuff - bend).normalized()
        cuff = cuff - axis * setback
        # Keep the turning palm clear of the binding. The forearm stays
        # attached to the elbow as the wrist flexes over the fingers.
        arm = Model(name + " | wrist bone")
        if wrist not in ("tanned", "skin"):
            raise ValueError("Missing hand pigment at the exposed wrist")
        wrist_surface(arm, wrist, cuff, axis, positions[0])
        rigid(arm, base, 0, 1, lower)
    sleeve(m, end, coat, edge, shoulder, bend, cuff, side, phase, Vector((side, 0, 0)),
           tied=tied, layered=layered, turnback=turnback)
    return rigid(m, base, 0, 1, top), rigid(end, base, 0, 1, lower)


def grip(name, base, side, samples, prop, role="porter", *, coat="indigo", edge="teal", phase=0.754,
         parent=None, tied=False, palm=None):
    pivot, frame = samples[0]
    pose = carried(name + " | grip", base, samples, parent=parent)
    m = palm
    if m is None:
        m = Model(name + " | fingers")
        hand(m, role, GRIP_WRIST, FORWARD, UP, side, gesture="brace")
    # Build the hand against its shaft in a common canonical frame.
    for mesh in (m, prop):
        mesh.points = [tuple(pivot + frame @ Vector(point)) for point in mesh.points]
        rigid(mesh, base, 0, 1, pose)
    wrists = [point + rotation @ GRIP_WRIST for point, rotation in samples]
    sleeve_pair(name, base, side, wrists, coat, edge, phase, parent=parent, tied=tied,
                setback=0.072 if tied else 0, wrist="tanned" if role == "porter" else "skin", layered=tied)


def free_hand(
    name,
    base,
    side,
    targets,
    coat,
    edge,
    parent,
    *,
    role="dyer",
    phase=1.67,
    gesture="rest",
    palm=None,
    held=None,
    tied=False,
    outward=0.717,
    setback=0.0,
    layered=False,
    twist=None,
    turnback=0.,
):
    """A free wrist driven by a separate arm joint, sharing the sleeve end."""
    if palm is None:
        palm = Model(name + " | palm")
        hand(palm, role, Vector((0, 0, 0)), FORWARD, UP, side, gesture=gesture)
    # The hand may have come from another fitting. Read the actual mesh
    # pigment before the hand gets transformed into its first pose.
    wrist = None
    if setback:
        skin = {"tanned", "skin"}.intersection(palm.keys)
        if len(skin) != 1:
            raise ValueError(f"Ambiguous wrist pigment for {name}")
        wrist = skin.pop()
    motion = carried(name + " | wrist", base, targets, parent=parent)
    point, orientation = targets[0]
    for piece in [palm] if held is None else [palm, held]:
        piece.points = [tuple(point + orientation @ Vector(v)) for v in piece.points]
        rigid(piece, base, 0, 1, motion)
    positions = [p for p, _ in targets]
    return sleeve_pair(
        name,
        base,
        side,
        positions,
        coat,
        edge,
        phase,
        parent=parent,
        tied=tied,
        outward=outward,
        setback=setback,
        wrist=wrist,
        layered=layered,
        twist=twist,
        turnback=turnback,
    )
