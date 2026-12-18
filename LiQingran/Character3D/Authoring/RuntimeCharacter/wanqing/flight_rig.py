"""The worn robe opening into a stride, and the arms that lift from the wash basin."""

import bmesh
import bpy
import numpy as np
from lib.paths import require
from mathutils import Vector

from . import folds
from .drapery import SLEEVE_ROWS, tube_grid
from .loom import smooth

SKIRT = "Flight overskirt"
KNEEL = "Kneeling folds"
COLUMNS = 80
SHOULDER = (.161, -.067, 1.318)


def sleeve_controls(rig, side, pose):
    """An independent shoulder and elbow, at rest in the rinse pose.

    The forearm used for the chopsticks has its own four-second action. Neither
    that clip nor the movement of the breathing chest may shift a planted palm.
    """
    shoulder = Vector(SHOULDER)
    if side == "R":
        shoulder.x *= -1
    upper, lower, wrist = "Reach_" + side, "Brace_" + side, "Wrist_" + side
    knuckles = pose.wrist + .076 * pose.axes[1]
    controls(rig, ((upper, "root", shoulder), (lower, upper, Vector(pose.elbow)),
                   ("Drape_" + side, lower, Vector(pose.elbow)),
                   (wrist, lower, Vector(pose.wrist)), ("Knuckles_" + side, wrist, Vector(knuckles)),
                   ("Thumb_" + side, wrist, Vector(pose.targets[0, 0]))))


def controls(rig, marks):
    """Build unscaled pivots. The moving overlay and the baked pose
    have identical rest matrices even after USD stores half-precision scale.
    """
    previous = bpy.context.view_layer.objects.active
    bpy.context.view_layer.objects.active = rig
    try:
        require(bpy.ops.object.mode_set(mode="EDIT") == {"FINISHED"}, "Cannot fit wash controls")
        joints = rig.data.edit_bones
        for name, parent, centre in marks:
            require(name not in joints, "Duplicate control " + name)
            joint = joints.new(name)
            joint.parent = joints[parent]
            joint.head = centre
            joint.tail = centre + Vector((0, 0, .08))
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


def hand(part, rig, side, rest):
    """Uncurl the grasp without changing the silhouette of the wash pose.

    Use the subdivided rest hand. In the bent pose a fingertip can be
    closer to the opposing thumb than to its own knuckle. The fully
    weighted distal areas carry the nail plates rigidly.
    """
    across, along, depth = rest.T
    wrist = smooth(-.023, .016, along)
    thumb = smooth(.017, .033, -across) * smooth(.004, .016, depth) * smooth(.019, .052, along)
    thumb *= smooth(.104, .082, along)
    fingers = smooth(.057, .087, along) * (1 - thumb)
    bind(part, rig, {"Brace_" + side: 1 - wrist, "Wrist_" + side: wrist * (1 - thumb - fingers),
                     "Thumb_" + side: wrist * thumb, "Knuckles_" + side: wrist * fingers})


def sleeve(part, rig, side, rows):
    t = rows / (SLEEVE_ROWS - 1)
    cap, upper, lower, drape = folds.hanging_sleeve(t)
    bind(part, rig, {"chest": cap, "Reach_" + side: upper, "Brace_" + side: lower, "Drape_" + side: drape})


def separate_stocking(shoe, collection):
    """Split the stocking at its first straight course above the boot.

    The running skirt can lift above the calf. The closed, floor-length
    garment covers the stocking when both knees fold. Keep the shoe and
    ankle skinned in both poses, without drawing a knee through the cloth.
    """
    original = len(shoe.data.polygons)
    stocking = shoe.copy()
    stocking.data = shoe.data.copy()
    stocking.name = "Flight stocking_" + shoe.name[-1]
    collection.objects.link(stocking)
    seams = []
    for obj in (shoe, stocking):
        mesh = bmesh.new()
        try:
            mesh.from_mesh(obj.data)
            remove = [face for face in mesh.faces if (face.calc_center_median().z > .23) == (obj == shoe)]
            bmesh.ops.delete(mesh, geom=remove, context="FACES")
            seam = {tuple(v.co) for v in mesh.verts if v.is_boundary and .20 < v.co.z < .225}
            seams.append(seam)
            mesh.to_mesh(obj.data)
            obj.data.update()
        finally:
            mesh.free()
    require(len(seams[0]) == 48 and seams[0] == seams[1], f"Open ankle seam on {shoe.name}")
    require(original == len(shoe.data.polygons) + len(stocking.data.polygons), f"Lost stocking on {shoe.name}")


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

    # The waist, lap and lower return articulate independently. The
    # opposite side is gathered under the same continuous length of hemp.
    hip = Vector((0, .006, .95))
    controls(rig, (("Kneel_lap", "root", hip), ("Kneel_hem", "root", hip),
                   ("Fan_L", "Kneel_hem", hip), ("Fan_R", "Kneel_hem", hip)))
    rings, influence = folds.kneeling_hem(COLUMNS)
    courses = np.zeros(len(rings) - 1, dtype=int)
    courses[[2, -2]] = 1
    folded = tube_grid(KNEEL, collection, rings, [hemp, edge], courses)
    centre, left, right = folds.skirt_returns(rings, influence[..., 2])
    bind(folded, rig, {"root": influence[..., 0].ravel(), "Kneel_lap": influence[..., 1].ravel(),
                       "Kneel_hem": centre.ravel(), "Fan_L": left.ravel(), "Fan_R": right.ravel()})
