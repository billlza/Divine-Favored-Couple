"""Tie the playing pose's neck, collar, piping and turned armholes to the same yoke."""

import numpy as np
from lib.paths import require
from mathutils.bvhtree import BVHTree

from .binding import positions
from .loom import smooth
from .sleeve_fit import COLUMNS, TURN

LAYERS = ("Tailored shirt", "Tailored robe", "Lapel shirt", "Lapel robe")
BODY = "Qingran complexion"
NOTCH = -25
CAP_ROWS = 20


def tie(collection, rig):
    """Let the neckline turn with the neck. Below the neck joint the shoulder seam
    is carried by the chest. Leave the jaw and the authored expression channels intact.
    """
    neck = rig.data.bones["neck"].head_local.z
    head = rig.data.bones["head"].head_local.z
    require(.06 < head - neck < .105, "Unrecognised neck length")
    seams = tuple(TURN + "sleeve_" + side for side in "LR")
    for name in (BODY, *LAYERS, *seams):
        obj = collection.objects[name]
        x, y, z = positions(obj).T
        t = (z - neck) / (head - neck)
        # Keep all facial weights above the top of the collar. The projecting
        # chin sits in front of the neck and keeps its existing head influence.
        at = np.flatnonzero((t < .91) & ~((z > head - .025) & (y < -.048))) if name == BODY else np.arange(len(x))
        blend = smooth(0., .5, t[at])
        skull = blend * smooth(.18, .87, t[at])
        for group in obj.vertex_groups:
            group.remove(at.tolist())
        for joint, weights in (("chest", 1 - blend), ("neck", blend - skull), ("head", skull)):
            if not np.any(weights > 0.):
                continue
            group = obj.vertex_groups.get(joint) or obj.vertex_groups.new(name=joint)
            rigid = at[weights == 1.]
            if len(rigid):
                group.add(rigid.tolist(), 1., "REPLACE")
            for i in np.flatnonzero((weights > 0.) & (weights < 1.)):
                group.add([int(at[i])], float(weights[i]), "REPLACE")


def shoulder(grid, cap, sign):
    """Keep the exact first rings of the sewn travelling sleeve. Add ease over the deltoid."""
    require(cap.shape == (CAP_ROWS, COLUMNS, 3), "Missing shoulder pattern")
    row = np.arange(len(grid))
    join = smooth(4, CAP_ROWS, row[:CAP_ROWS])[:, None, None]
    grid[:CAP_ROWS] = cap + (grid[:CAP_ROWS] - cap) * join
    grid[:, :, 0] += sign * .026 * (smooth(1, 9, row) * smooth(28, 12, row))[:, None]


def relax(grid):
    """Smooth longitudinal tension and the bias cut, preserving the set-in edge and elbow."""
    rows = np.arange(2, 36)
    freedom = (smooth(2, 7, rows) * smooth(36, 24, rows))[:, None, None]
    for _ in range(23):
        part = grid[rows]
        bias = np.roll(part, 1, axis=1) + np.roll(part, -1, axis=1) - 2 * part
        along = grid[rows - 1] + grid[rows + 1] - 2 * part
        grid[rows] += .224 * freedom * (along + .56 * bias)


def verify(stage, graph):
    """Each of the 64 turned strips has to enter the robe. The skin must never be exposed."""
    body = BVHTree.FromObject(stage.objects[BODY], graph)
    layers = {name: BVHTree.FromObject(stage.objects[name], graph) for name in LAYERS}
    frame = stage.frame_current
    for name, layer in layers.items():
        require(not body.overlap(layer), f"Skin through {name} at {frame}")
    for side in "LR":
        seam = stage.objects[TURN + "sleeve_" + side]
        trim = BVHTree.FromObject(seam, graph)
        sleeve = stage.objects["Falling outer sleeve " + side]
        cloth = BVHTree.FromObject(sleeve, graph)
        require(not body.overlap(cloth) and not body.overlap(trim), f"Exposed shoulder {side} at {frame}")
        for name, layer in layers.items():
            require(not cloth.overlap(layer), f"Outer sleeve {side} crosses {name} at {frame}")
        require(not trim.overlap(layers["Tailored shirt"]), f"Turned edge {side} through the shirt at {frame}")
        joined = {i % COLUMNS for i, _ in trim.overlap(layers["Tailored robe"])}
        require(len(joined) == COLUMNS, f"Detached armhole {side} at {frame}")
        lip = positions(seam.evaluated_get(graph))[:COLUMNS]
        edge = positions(sleeve.evaluated_get(graph))[:COLUMNS]
        require(np.allclose(np.roll(lip, NOTCH, axis=0), edge, atol=1.e-6, rtol=0), f"Open armhole {side} at {frame}")
