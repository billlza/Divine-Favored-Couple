"""Check both retained states and the actual animated hand against the crumpled wrapper and cord."""

from contextlib import contextmanager
from functools import cache
from itertools import combinations

import bpy
import numpy as np
from lib.paths import require
from mathutils import Vector
from wanqing import contacts
from wanqing_charm import STITCHES, cloth
from wanqing_ink import PLACEMENT
from wanqing_reach import LAST, MARKS, pose
from wanqing_threshold import BOX, GIFT, LETTER, SACHET


@contextmanager
def reviewing(stage):
    window = bpy.context.window
    old = window.scene
    current = stage.frame_current
    try:
        window.scene = stage
        bpy.context.view_layer.update()
        yield bpy.context.evaluated_depsgraph_get()
    finally:
        stage.frame_set(current)
        window.scene = old


def cord(root, graph, *, opened):
    """Individual twists are continuous. A pair of parallel loops must not cut through each other."""
    plies = [obj for obj in root.children_recursive if obj.type == "MESH" and " ply " in obj.name]
    require(plies, f"Missing cord on {root.name}")
    strands = {}
    for obj in plies:
        contacts.skin(obj, graph)
        strands[obj.name] = contacts.evaluated_surface(obj, graph)
    groups = (("Binding cord", 6), ("Wish loop", 6), ("Button knot", 3)) if opened else (("Binding", 6), ("Package bow", 6))
    for group, count in groups:
        pieces = [surface for name, surface in strands.items() if name.startswith(group + " ply ")]
        require(len(pieces) == count, f"Missing {group} strands")
        for a, b in combinations(pieces, 2):
            require(not a.tree.overlap(b.tree), f"Overlapping {group} plies")
    return strands


def unopened(stage, graph):
    @cache
    def surface(name):
        return contacts.evaluated_surface(stage.objects[name], graph)

    label = surface("Pasted paper seal")
    ink = surface("Parcel recipient")
    crate = surface("Parcel on sill")
    contacts.skin(stage.objects["Parcel on sill"], graph)
    require(.133 < np.ptp(crate.points[:, 0]) < .164 and .043 < np.ptp(crate.points[:, 2]) < .058, "Parcel scale changed")
    require(len(ink.points) > 500 and .00008 < ink.points[:, 2].min() - label.points[:, 2].max() < .00025,
            "No lettering, or a detached delivery label")
    plies = cord(stage.objects["Wrapped"], graph, opened=False)
    floor = min(rope.points[:, 2].min() for rope in plies.values())
    require(0 <= floor < .00015, "Parcel hovering or buried")
    for name, rope in plies.items():
        require(not rope.tree.overlap(label.tree) and not rope.tree.overlap(ink.tree),
                f"{name} obscures the delivery note")
        require(not rope.tree.overlap(crate.tree), f"{name} cuts through the carton")
    print(f"Checked {len(plies)} package plies. Parcel support height {1000 * floor:.3f} mm")


def assembled(stage, graph):
    obj = stage.objects
    for name in ("Creased unwrapped paper", "Sewn charm", "Hand stitches", "Knot centre"):
        contacts.skin(obj[name], graph)
    parts = {name: contacts.evaluated_surface(obj[name], graph) for name in
             ("Creased unwrapped paper", "Sewn charm", "Hand stitches", "Knot centre")}
    parts.update(cord(obj["Opened"], graph, opened=True))
    silk = parts["Sewn charm"]
    paper = parts["Creased unwrapped paper"]
    gap = paper.gap(silk.points)
    require(.00002 < gap < .00028 and .0 < paper.points[:, 2].min() < .00012, "The pouch or the wrapper is floating")
    hits = parts["Hand stitches"].tree.overlap(silk.tree)
    require(len(parts["Hand stitches"].points) == 7 * 7 * STITCHES * 2 and {i // 84 for i, _ in hits} == set(range(STITCHES * 2)),
            "A running stitch came loose")
    for other in obj["Keepsake"].children_recursive:
        if other.type == "MESH" and not other.name.startswith("Contact falloff") and other.name not in parts:
            parts[other.name] = contacts.evaluated_surface(other, graph)
    for name, part in parts.items():
        if part is not paper:
            require(not part.tree.overlap(paper.tree), f"Paper crossing on {name}")
        if part is not silk and name != "Hand stitches":
            require(not part.tree.overlap(silk.tree), f"{name} cuts into the pouch")
    tassel = [part for name, part in parts.items() if name.startswith("Loose tassel")]
    require(len(tassel) == 21 and not any(a.tree.overlap(b.tree) for a, b in combinations(tassel, 2)),
            "Overlapping or missing threads in the tassel")
    print(f"All {STITCHES * 2} stitches attached. Paper clearance {1000 * gap:.3f} mm")
    return parts


def trajectory(stage, graph, gift):
    hand = stage.objects["Reaching"]
    name = "Chen's right hand"
    contacts.hand(stage, graph, name)
    parts = tuple(o for o in hand.children if o.type == "MESH")
    require(len(parts) == 7, "Incomplete reach")
    eye = stage.objects["CharmEye"].matrix_world.translation
    article = stage.objects["Keepsake"]
    centres = [article.matrix_world @ cloth(t, 0) for _, _, t, _, _ in PLACEMENT]
    nearest = []
    for frame in range(1, LAST + 1):
        stage.frame_set(frame)
        p, rotation = pose(frame)
        require((hand.location - p).length < 1e-6 and abs(hand.rotation_quaternion.dot(rotation)) > .999999,
                f"Changed wrist key at {frame}")
        moving = {o.name: contacts.evaluated_surface(o, graph) for o in parts}
        palm = moving[name]
        require(not palm.tree.overlap(moving["Ribbed cuff"].tree), f"Wrist through cuff at {frame}")
        for label, part in moving.items():
            require(part.points[:, 2].min() > 0, f"Below the floor at {frame} on {label}")
            for key, fixed in gift.items():
                require(not part.tree.overlap(fixed.tree), f"{label} intersects {key} at {frame}")
            for centre in centres:
                ray = centre - eye
                require(part.tree.ray_cast(eye, ray.normalized(), ray.length)[0] is None,
                        f"{label} hides the inscription at {frame}")
        loops = [v.points for k, v in gift.items() if k.startswith("Wish loop")]
        point = min(np.concatenate(loops), key=lambda q: palm.tree.find_nearest(q)[3])
        finger = palm.tree.find_nearest(point)
        closest = finger[3]
        nearest.append(closest)
        if MARKS[2][0] <= frame <= MARKS[2][1]:
            nails = [moving[f"{name} nail {j}"].tree.find_nearest(Vector(point))[3] for j in range(5)]
            require(np.argmin(nails) == 1 and .00013 < closest < .00059, f"Index misses the cord at {frame}")
    require(min(nearest) > .00013 and min(nearest[0], nearest[-1]) > .1, "Incomplete approach or withdrawal")
    print(f"Checked {LAST} reach frames. Closest fingertip {1000 * min(nearest):.3f} mm")


def delivery():
    for title, camera, shown, hidden in ((LETTER, "Door", BOX, GIFT), (SACHET, "Charm", GIFT, BOX)):
        stage = bpy.data.scenes[title]
        layers = stage.view_layers[0].layer_collection.children
        require(stage.camera.name == camera and not layers[shown].exclude and layers[hidden].exclude,
                f"Invalid review state for {title}")
        with reviewing(stage) as graph:
            if title == LETTER:
                unopened(stage, graph)
            else:
                trajectory(stage, graph, assembled(stage, graph))
