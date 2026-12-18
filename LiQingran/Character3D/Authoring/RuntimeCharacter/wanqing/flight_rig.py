"""The worn robe opening into a stride, and the arms that lift from the wash basin."""

import bpy
import numpy as np
from lib.paths import require
from mathutils import Vector

from .drapery import SLEEVE_ROWS, tube_grid
from .loom import smooth

SKIRT = "Flight overskirt"
COLUMNS = 80
SHOULDER = (.161, -.067, 1.318)


def sleeve_controls(rig, side, elbow):
    """An independent shoulder and elbow, at rest in the rinse pose.

    The forearm used for the chopsticks has its own four-second action. Neither
    that clip nor the movement of the breathing chest may shift a planted palm.
    """
    previous = bpy.context.view_layer.objects.active
    bpy.context.view_layer.objects.active = rig
    try:
        require(bpy.ops.object.mode_set(mode="EDIT") == {"FINISHED"}, "Cannot fit wash controls")
        joints = rig.data.edit_bones
        shoulder = Vector(SHOULDER)
        if side == "R":
            shoulder.x *= -1
        parent = joints["root"]
        for name, centre in (("Reach_", shoulder), ("Brace_", Vector(elbow))):
            require(name + side not in joints, "Duplicate wash control")
            joint = joints.new(name + side)
            joint.parent = parent
            joint.head = centre
            joint.tail = centre + Vector((0, 0, .08))
            parent = joint
    finally:
        if rig.mode == "EDIT":
            require(bpy.ops.object.mode_set(mode="OBJECT") == {"FINISHED"}, "Cannot finish wash controls")
        bpy.context.view_layer.objects.active = previous
    bpy.context.view_layer.update()


def bind(part, rig, weights):
    """Match a patched surface and the underlying yarn through each bend."""
    count = len(part.data.vertices)
    require(part.parent is None and np.shape(list(weights.values())) == (len(weights), count),
            f"Missing joint samples on {part.name}")
    require(np.allclose(sum(weights.values()), 1) and all(np.min(w) >= 0 for w in weights.values()),
            f"Invalid weights on {part.name}")
    part.parent = rig
    for bone, share in weights.items():
        require(bone in rig.data.bones, f"Unknown joint {bone}")
        group = part.vertex_groups.new(name=bone)
        for i in np.flatnonzero(share):
            group.add([int(i)], float(share[i]), "REPLACE")
    part.modifiers.new("Flight", "ARMATURE").object = rig


def sleeve(part, rig, side, rows):
    t = rows / (SLEEVE_ROWS - 1)
    cap = 1 - smooth(.07, .29, t)
    lower = smooth(.39, .64, t)
    bind(part, rig, {"chest": cap, "Reach_" + side: 1 - cap - lower, "Brace_" + side: lower})


def overskirt(collection, rig, hemp, edge):
    """A close waist, worn bands at the hem and alternating box pleats over the moving knees."""
    angle = np.linspace(0., 2 * np.pi, COLUMNS, endpoint=False)
    t = np.linspace(0., 1., 45)[:, None]
    gather = smooth(.04, .32, t)
    phase = 12 * angle + .75 * np.sin(3 * angle + 3.3 * t) + 1.7 * t
    fold = (.003 + .012 * t) * (np.sin(phase) + .31 * np.sin(2 * phase + .7))
    x = -(.132 + .041 * gather + .101 * t + fold) * np.sin(angle)
    y = -.036 + .056 * t - (.114 + .055 * gather + .134 * t + fold) * np.cos(angle)
    z = 1.147 - 1.017 * t + t ** 3 * (.022 * np.sin(3 * angle) + .032 * np.cos(angle))
    bands = np.zeros(len(t) - 1, dtype=int)
    bands[[2, -2]] = 1
    cloth = tube_grid(SKIRT, collection, np.stack((x, y, z), axis=2), [hemp, edge], bands)
    # Blend the centre pleat across the legs. A shin carries the lower
    # return while the upper course stays sewn to the waist.
    left = smooth(-.133, .133, x)
    knee = smooth(.09, .54, t)
    cuff = smooth(.54, .99, t)
    weight = {"root": np.broadcast_to(1 - knee, x.shape).ravel()}
    for i, side in enumerate((left, 1 - left)):
        weight[f"skirt_{i}"] = ((knee - cuff) * side).ravel()
        weight[f"skirt_{i + 2}"] = (cuff * side).ravel()
    bind(cloth, rig, weight)
