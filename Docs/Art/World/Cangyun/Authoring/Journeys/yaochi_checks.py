"""Two visits to the same prisoner. Inspect the posed Blender mesh and
the complete pairs of half-ticks between the exported keys.
"""

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from prop_contact import moving_meshes, wrist_pigments
from danyun import FLOOR


def anchors(scene):
    """For a moving lock, put its root back in scalp space at every tick.
    Locks bound directly to the head need only their shared rest frame."""
    cap = "Danyun | Combed hair"
    paths = {
        f"Danyun | {region} {s:+}": (steps, 2)
        for region, steps in (("fallen hairs", 14), ("temple", 15))
        for s in (-1, 1)
    }
    paths["Danyun | loose tail"] = (21, 5)
    meshes, n = moving_meshes(scene, lambda label: label == cap or label in paths)
    head = meshes[cap]
    surface = BVHTree.FromPolygons(head.rest, head.faces)
    r, t = head.motion
    depths = []
    for label, (steps, sides) in paths.items():
        piece = meshes[label]
        roots = piece.rest.reshape(-1, steps, sides, 3)[:, 0, :, :].mean(axis=1)
        if len(roots) < 100:
            raise ValueError(f"Missing roots on {label}")
        q, v = piece.motion
        static = np.array_equal(q, r) and np.array_equal(v, t)
        if static == ("temple" in label):
            raise ValueError(f"Unexpected lock binding on {label}")
        for i in [0] if static else range(n):
            pts = (roots @ q[i].T + v[i] - t[i]) @ r[i]
            for p in pts:
                hit, normal, _, distance = surface.find_nearest(p)
                depth = (Vector(p) - hit).dot(normal)
                if not -0.006 < depth < 0.00001 or distance > 0.006:
                    raise ValueError(f"Loose or buried root {label} at {i}/48: {depth}")
                depths.append(depth)
    print(f"Danyun | {len(depths):,} roots and poses, {min(depths) * 1000:.3f}..{max(depths) * 1000:.3f} mm")


def person(scene, label):
    wrist_pigments(scene, label + " | arm")
    subjects = [label, label + " | hem and shoes", label + " | visage"]
    names = [
        [f"{label} | arm {s:+} | " + key for key in ("palm", "cuff", "shoulder", "wrist bone")] for s in (-1, 1)
    ]
    wanted = set(subjects + names[0] + names[1])
    ms, n = moving_meshes(scene, wanted.__contains__)
    coat, hem, face = [ms[key] for key in subjects]
    arms = [[ms[key] for key in side] for side in names]
    positions = []
    clap = []
    for i in range(n):
        for mesh in ms.values():
            mesh.step(i)
            if mesh.bound[0][2] < FLOOR - 0.001:
                raise ValueError(f"{mesh.name} crosses the stone floor at {i}/48")
        for palm, cuff, upper, base in arms:
            for a, b in (
                (palm, cuff),
                (palm, coat),
                (palm, hem),
                (palm, face),
                (cuff, hem),
                (cuff, coat),
                (upper, face),
            ):
                if a.crosses(b):
                    raise ValueError(f"{a.name} crosses {b.name} at {i}/48")
            for a, b in ((palm, base), (base, cuff), (cuff, upper), (upper, coat)):
                if not a.crosses(b):
                    raise ValueError(f"{a.name} separated from {b.name} at {i}/48")
        for a, b in zip(*arms, strict=True):
            if a.crosses(b):
                raise ValueError(f"{a.name} hits {b.name} at {i}/48")
        if label == "Yuyao":
            gap = np.linalg.norm(arms[0][0].points - arms[1][0].points, axis=1).min()
            if gap < 0.001:
                clap.append((i, gap))
        positions.append([face.points.mean(axis=0), coat.points.mean(axis=0)])
    return np.asarray(positions), clap


def prison(scene):
    anchors(scene)
    captive, _ = person(scene, "Danyun")
    keeper, hits = person(scene, "Yuyao")
    if len(captive) != 661 or len(keeper) != len(captive):
        raise ValueError("Truncated confrontation")
    reaction = captive[126:139]
    face, coat = np.ptp(reaction[:, :, 0], axis=0)
    lift = captive[198, 0, 2] - captive[120, 0, 2]
    if not (0.039 < face < 0.058 and 0.015 < coat < 0.035 and 0.058 < lift < 0.091):
        raise ValueError(f"Missing recoil and lift: {face}, {coat}, {lift}")
    if [tick for tick, _ in hits] != [466, 498] or any(gap < 0.00019 for _, gap in hits):
        raise ValueError(f"Expected two separated claps, got {hits}")
    print(f"Cell | {len(captive)} poses, lift {lift * 1000:.1f} mm, contacts {[i for i, _ in hits]}")


def trial(scene):
    """The saucer is one fitted prop, not a particle effect in screen
    space. Validate attachment on the joint and movement at every half tick."""
    anchors(scene)
    labels = ("Danyun | glazed saucer", "Danyun | arm +1 | palm", "Danyun | arm -1 | palm", "Danyun | visage")
    records, frames = moving_meshes(scene, labels.__contains__)
    tray, hand, other, face = [records[key] for key in labels]
    if any(not np.array_equal(a, b) for a, b in zip(tray.motion, hand.motion, strict=True)):
        raise ValueError("Detached saucer track")
    if tray.crosses(hand):
        raise ValueError("Fingers pierce the porcelain")
    distance = min(tray.geometry.find_nearest(point)[-1] for point in hand.points)
    if not 0.0001 < distance < 0.001:
        raise ValueError(f"Saucer does not rest on the fingers: {distance}")
    lift = []
    tilt = []
    for i in range(frames):
        for m in (tray, other, face):
            m.step(i)
        if tray.crosses(other) or tray.crosses(face):
            raise ValueError(f"Saucer crosses the face or free hand at {i}/48")
        bottom = tray.points[:56].mean(axis=0)
        lip = tray.points[280:336].mean(axis=0)
        lift.append(bottom[2])
        axis = lip - bottom
        tilt.append(axis[2] / np.linalg.norm(axis))
    delta = np.max(lift) - lift[0]
    if frames != 565 or not 0.194 < delta < 0.261 or abs(lift[-1] - lift[0]) > 0.01 or min(tilt) < 0.981:
        raise ValueError(f"Dropped or tipped saucer: {frames} poses, travel {delta}, normal {min(tilt)}")
    person(scene, "Danyun")
    print(f"Furnace | {frames} poses, palm gap {distance * 1000:.3f} mm, lift {delta * 100:.2f} cm")


def ingredient(scene):
    """The same prisoner sees food instead of the expected herbs."""
    from prop_contact import offered_packet

    anchors(scene)
    offered_packet(scene,"Yuyao | herb substitute","Yuyao | arm +1 | palm",
        ("Yuyao | arm -1 | palm","Yuyao | visage","Yuyao | arm -1 | cuff",
         "Danyun | arm +1 | palm","Danyun | arm -1 | palm","Danyun | visage"))
