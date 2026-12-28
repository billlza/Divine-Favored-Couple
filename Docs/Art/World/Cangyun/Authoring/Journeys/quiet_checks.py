"""Measure the two posed bodies, including Mei's closing mouth, at half frames."""

import numpy as np
from book import BASIS
from hanging_sleeve import hanging_sleeve
from prop_contact import moving_meshes, shape_poses
from quiet_swim import verify_pond


def nods(native):
    # Project the actual line of sight down the world vertical. Count
    # distinct minima inside the bow, excluding the first downward sweep.
    down = native.skin[:, native.index["head"], 1, 2]
    span = down[88:158]
    top = np.flatnonzero((span[1:-1] > span[:-2]) & (span[1:-1] >= span[2:])) + 89
    if len(top) != 2 or not (103 <= top[0] <= 111 and 132 <= top[1] <= 140):
        raise ValueError(f"Missing two small nods: {top}")
    if not (0.19 < down[92] < 0.31 and down[0] < 0.04 and down[-1] < 0.04):
        raise ValueError("The nods need a lowered head and a return")
    heights = down[top] - down[121]
    if not (0.066 < heights[1] < heights[0] < 0.16):
        raise ValueError(f"Unresolved second nod: {heights}")


def grounded(parts, native):
    boards = parts["Veranda | raised landing"].geometry
    raise_by = native.level_footing()
    for side, suffix in ((-1, "L"), (1, "R")):
        boot = parts[f"Mei | boot {side}"]
        shoe = native.surface("shoe_" + suffix)
        origin = native.place(shoe.skin(native.skin[0]))
        origin[:, 2] += raise_by[0]
        for i, pose in enumerate(native.skin):
            boot.step(i)
            points = native.place(shoe.skin(pose))
            points[:, 2] += raise_by[i]
            if (
                np.max(np.abs(points - origin)) > 0.00013
                or np.max(np.abs(boot.points - boot.rest @ BASIS)) > 0.00013
            ):
                raise ValueError(f"Sliding step at {i}/48")
        for sole in (points, boot.points):
            low = sole[sole[:, 2].argmin()]
            hit = boards.ray_cast(low + [0, 0, 0.02], (0, 0, -1), 0.022)[0]
            if hit is None or not 0 <= low[2] - hit.z < 0.00062:
                raise ValueError(f"Unsupported foot at {low}, board {hit}")


def check_reply(scene, native):
    parts, n = moving_meshes(scene, lambda k: k.startswith("Mei") or k == "Veranda | raised landing")
    if n != 481 or len(native.skin) != n:
        raise ValueError("Both performances must share the same 10 seconds")
    nods(native)
    verify_pond(scene)
    grounded(parts, native)
    face = parts["Mei | visage"]
    tongue = parts["Mei | tongue"]
    weights = shape_poses(scene, face, n, ("Speak", "Resolve"))
    if weights[:250].max() < 0.979 or np.max(weights[256:]) > 0.0001:
        raise ValueError("The reply is missing or continues under the hand")
    layers = [
        native.surface(name)
        for name in ("Forearms", "sleeve_R", "sleeve_L", "robe_0", "skirt_0", "sheer_0", "Qingran complexion")
    ]
    cast = [p for name, p in parts.items() if name.startswith("Mei")]
    gaps = []
    # Filter in bind space. The padded ends of the cuff are not fingertips.
    hand, sleeve = layers[:2]
    corner = sleeve.rest[:, 1].argmin()
    drop = []
    fingers = (hand.rest[:, 0] > 0.399) & (hand.rest[:, 1] < 0.92)
    for i, pose in enumerate(native.skin):
        for other in cast:
            other.step(i)
        lower, upper = (np.asarray([m.bound[j] for m in cast]) for j in range(2))
        for layer in layers:
            points = layer.skin(pose)
            if layer is sleeve:
                points = hanging_sleeve(native, i, points)
                if 256 <= i <= 348:
                    drop.append(native.world[i, native.index["hand_R"], 1, 3] - points[corner, 1])
                if layer.geometry(points).overlap(hand.geometry(hand.skin(pose))):
                    raise ValueError(f"Sleeve through her arm at {i}/48")
            xyz = native.place(points)
            possible = ((xyz.max(0) >= lower) & (xyz.min(0) <= upper)).all(axis=1)
            if not possible.any():
                continue
            tree = layer.geometry(xyz)
            for j in np.flatnonzero(possible):
                if tree.overlap(cast[j].geometry):
                    raise ValueError(f"Qingran touches {cast[j].name} at {i}/48")
        if 256 <= i <= 348:
            # The tongue retreats with the opened mouth. Its centre tracks
            # the lips in the absence of speech, including the recoil.
            target = tongue.points.mean(0)
            q = native.place(hand.skin(pose))[fingers]
            pads = q[(abs(q[:, 0] - target[0]) < 0.021) & (abs(q[:, 2] - target[2] - 0.006) < 0.008)]
            if not len(pads):
                raise ValueError(f"No finger pad over the mouth at {i}/48")
            distance = min(face.geometry.find_nearest(p)[3] for p in pads)
            if not 0.0001 < distance < 0.0013:
                raise ValueError(f"Lost the lip at {i}/48: {distance * 1000:.3f} mm")
            gaps.append(distance)
    if min(drop) < 0.124 or max(drop) > 0.256:
        raise ValueError(f"Sleeve lifted above wrist or pulled past hem {min(drop)}..{max(drop)}")
    print(f"Cuff hangs {min(drop) * 1000:.2f}..{max(drop) * 1000:.2f} mm below the wrist")
    print(
        f"Waterfront: two nods, {n} poses, {len(gaps)} holds, "
        f"lip clearance {min(gaps) * 1000:.3f}..{max(gaps) * 1000:.3f} mm"
    )
