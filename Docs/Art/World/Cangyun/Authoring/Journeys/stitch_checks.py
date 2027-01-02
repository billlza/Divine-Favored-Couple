"""Verify the packed seated silk and moving needle in Blender world metres.
Contact is measured on each distal phalanx, never on a proxy palm or joint.
"""

import numpy as np
from embroidery_desk import DESK
from mathutils.bvhtree import BVHTree
from needle_pose import AXIS, DRAW, ENTRY, FIXED, HOME, ORIGIN, TAIL, TURN, stage
from needlework import NEEDLE, SWATCH, THREAD
from prop_contact import cloth_poses, moving_meshes
from seated_checks import check_surface, fitted_seat
from seated_fitting import sewing_fit


def fingertip_faces(actor, arms):
    for hand in ("L", "R"):
        for digit in ("thumb", "index"):
            joint = actor.index[f"{digit}_2_{hand}"]
            share = ((arms.bones == joint) * actor.weights[arms.indices]).sum(axis=1)
            yield hand, arms.faces[np.any(share[arms.faces] > 0.5, axis=1)]


def pinch(world, tips, centre, needle, cloth):
    gaps = []
    for hand, indices in tips:
        tree = BVHTree.FromPolygons(world, indices, all_triangles=True)
        at, obj = (stage(FIXED), cloth) if hand == "L" else (centre, needle)
        point, _, _, offset = tree.find_nearest(at)
        if offset is None or not 0.00041 < offset < 0.00056:
            raise ValueError(f"Lost {hand} grip at {at}: {offset}")
        gap = obj.geometry.find_nearest(point)[-1]
        if gap is None or not 0.00002 < gap < (0.00061 if hand == "L" else 0.00021):
            raise ValueError(f"Finger to {obj.name} gap {gap} at {at}")
        gaps.append(gap)
    return gaps


def thread_path(thread, needle, cloth, centre, tick):
    fixed = np.asarray(stage(ENTRY))
    eye = np.asarray(stage(centre - TAIL * AXIS))
    if (
        np.linalg.norm(thread.points[:8].mean(0) - fixed) > 0.00001
        or np.linalg.norm(thread.points[-8:].mean(0) - eye) > 0.00001
    ):
        raise ValueError(f"Detached thread at {tick}")
    if thread.crosses(needle) or needle.crosses(cloth):
        raise ValueError(f"Needle snagged at {tick}")
    # Exactly the anchored end can pierce the fold. Beyond that, the loose
    # thread must stay clear, including at the turn of the wrist.
    for face, _ in thread.geometry.overlap(cloth.geometry):
        hit = thread.points[thread.faces[face]].mean(0)
        if np.linalg.norm(fixed - hit) > 0.0022:
            raise ValueError(f"Loose thread in silk at {tick}")


def verify_sewing(scene, actor, doc):
    groups, pad, count = fitted_seat(scene, actor, doc, ORIGIN, sewing_fit)
    selection = {THREAD, NEEDLE, SWATCH, DESK, "Mending | amber at the elbow"}
    meshes, n = moving_meshes(scene, lambda name: name in selection)
    if selection != meshes.keys():
        raise ValueError("Incomplete sewing table")
    thread, needle, cloth = (meshes[key] for key in (THREAD, NEEDLE, SWATCH))
    weights = cloth_poses(scene, thread, n)
    if n != 961 or n != len(actor.skin) or needle.motion is None:
        raise ValueError("Incomplete needlework")
    tips = list(fingertip_faces(actor, groups["Forearms_0"]))
    results = []
    for tick, pose in enumerate(actor.skin):
        thread.step(tick)
        needle.step(tick)
        lift, loop = map(float, weights[tick])
        centre = HOME + lift * DRAW + loop * TURN
        thread_path(thread, needle, cloth, centre, tick)
        if any(obj.crosses(meshes[DESK]) for obj in (thread, needle, cloth)):
            raise ValueError(f"Needlework inside the table at {tick}")
        hem, shoe, hands = check_surface(groups, actor, pose, tick, pad, props=meshes.values(), sewing=True)
        gaps = pinch(actor.place(hands), tips, stage(centre), needle, cloth)
        results.append((hem, shoe, *gaps))
    results = np.asarray(results) * 1000
    print(
        f"  sewing: {count} corrections at {n} samples; hem, foot and four fingertips "
        f"{results.min(0)} to {results.max(0)} mm"
    )
