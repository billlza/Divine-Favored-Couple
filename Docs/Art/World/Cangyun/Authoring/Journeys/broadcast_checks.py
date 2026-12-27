"""Validate the camera as a rigid instrument, including intermediate poses."""

import numpy as np
from prop_contact import moving_meshes


def monitor(scene):
    meshes, ticks = moving_meshes(scene, lambda n: n.startswith(("Broadcast |", "Li Qingyang |")))
    glass = meshes["Broadcast | live monitor"]
    bezel = meshes["Broadcast | handset"]
    pole = meshes["Broadcast | telescopic staff"]
    grip = meshes["Li Qingyang | grip"]
    if ticks != 613 or pole.motion is None or pole.motion is not grip.motion or glass.motion is not bezel.motion:
        raise ValueError("The shaft and camera need their own rigid joints")
    gap = min(pole.geometry.find_nearest(p)[3] for p in grip.points)
    if gap > 0.001 or pole.crosses(grip):
        raise ValueError(f"Invalid grip gap {gap}")
    shoulders = []
    for prefix, hand in (("Li Qingyang", "grip"), ("Li Qingyang | free", "fingers")):
        shoulders.append(
            tuple(meshes[prefix + " | " + part] for part in ("upper", "forearm", "forearm | wrist skin", hand))
        )
    top = meshes["Li Qingyang | chest"]
    legs = [part for name, part in meshes.items() if name.endswith("thigh")]
    eyes = [part for name, part in meshes.items() if "Hazel eye" in name]
    if len(eyes) != 2 or len(legs) != 2:
        raise ValueError("Host is missing paired features")
    hand = shoulders[1][-1]
    pairs = [
        (p, q)
        for p in (pole, bezel)
        for q in (*legs, top, *(item for side in shoulders for item in side))
        if q is not grip
    ]
    # Avoid any reliance on the rendered scene's frustum or culling.
    selected = {p for pair in pairs for p in pair}.union(eyes, [glass, grip])
    sight = []
    show = []
    from kiln_vault import THROAT, FLOOR

    arch = np.array([0.31, THROAT, FLOOR + 1.571])
    for i in range(ticks):
        for part in selected:
            part.step(i)
        for a, b in pairs:
            if a.crosses(b):
                raise ValueError(f"{a.name} intersects {b.name} at {i}/48")
        for upper, sleeve, skin, palm in shoulders:
            if not (sleeve.crosses(skin) and palm.crosses(skin) and sleeve.crosses(upper) and upper.crosses(top)):
                raise ValueError(f"{palm.name} loses an attachment at {i}/48")
            if sleeve.crosses(palm) or palm.crosses(top) or any(palm.crosses(leg) for leg in legs):
                raise ValueError(f"{palm.name} clips the clothes at {i}/48")
        if not bezel.crosses(pole):
            raise ValueError(f"Disconnected clamp at {i}/48")
        a, b, c, d = glass.points
        centre = glass.points.mean(0)
        right = (b - a) / 0.144
        up = (d - a) / 0.081
        axis = np.cross(right, up)
        sensor = centre + 0.045 * up + 0.00097 * axis
        spot = np.mean([eye.points.mean(0) for eye in eyes], axis=0)
        delta = spot - sensor
        depth = delta @ axis
        if depth < 0.81 or depth > 1.85:
            raise ValueError(f"Selfie camera looking away at {i}/48")
        point = np.array((delta @ right, delta @ up)) / depth
        sight.append(point)
        if 6.78 <= i / 48 <= 7.5:
            # The kiln has to appear on the same side as his extended arm.
            def projection(pt):
                v = pt - sensor
                return (v @ right) / (v @ axis)

            show.append((projection(arch) - point[0], projection(hand.points.mean(0)) - point[0]))
    sight = np.array(sight)
    show = np.array(show)
    print(
        f"Broadcast | {ticks} poses, grip gap {gap * 1000:.3f} mm, sight {sight.min(0)}..{sight.max(0)}, pointing {show.min(0)}..{show.max(0)}"
    )
    if np.amax(np.abs(sight)) > 0.227 or np.min(show) < 0.061:
        raise ValueError("Host out of frame or pointing to the wrong side")
