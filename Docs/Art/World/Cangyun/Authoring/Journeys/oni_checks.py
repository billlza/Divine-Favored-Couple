"""Reconstruct contacts from exported half-frame poses, between keys too.
The apparition and the rooftop body have different physical outcomes.
"""

import numpy as np
from mathutils import Quaternion, Vector
from oni_rig import MOUNTAIN, ROOF
from prop_contact import moving_meshes


def disjoint(i, a, b):
    if a.crosses(b):
        raise ValueError(f"At half frame {i} {a.name} penetrates {b.name}")


def strike(i, hand, cut, plate, axis):
    """Find the first relief under the leading knuckles. An intersection
    would by itself be a false indication of a good contact.
    """
    hand.step(i)
    cut.step(i)
    plate.step(i)
    disjoint(i, hand, plate)
    disjoint(i, hand, cut)
    travel = hand.points @ np.asarray(axis)
    leading = hand.points[travel > travel.max() - 0.031]
    gaps = []
    for point in leading:
        hit = cut.geometry.ray_cast(point, axis, 0.213)
        if hit[-1] is not None:
            gaps.append(hit[-1])
    return min(gaps, default=np.inf)


def check_visitor(scene, clip):
    avatar = scene["district"] == "ember_arm"
    person = MOUNTAIN if avatar else ROOF
    touch = 788  # 16 + 10/24 seconds at 48 Hz
    axis = Quaternion((0.0, 0.0, 1.0), person.yaw) @ Vector((0.0, 1.0, 0.0))
    key = "Warden | arm 1 | palm"

    def wanted(name):
        return name.startswith(("Oni | leg", "Oni | claw", "Oni | plated")) or name in {
            "Oni | crossed cuts",
            "Oni | echoes",
            "Oni | breastplate",
            key,
        }

    meshes, n = moving_meshes(scene, wanted, motion=clip)
    tracks = clip["tracks"]
    if avatar:
        if "Oni | echoes" in meshes or "regrowth" not in clip:
            raise ValueError("Mountain apparition has wrong damage")
    elif (
        key in meshes
        or "Oni | echoes" not in meshes
        or "Oni | crossed cuts" in meshes
        or "regrowth" in clip
        or any("appearance" in t for t in tracks if t["name"].startswith("Oni | "))
    ):
        raise ValueError("The surviving rooftop body must not break up")
    legs = [meshes[f"Oni | leg {s}"] for s in (-1, 1)]
    for leg in legs:
        if not 0.0015 < leg.bound[0][2] - person.mark.z < 0.0025:
            raise ValueError(f"Floating sole at {leg.name}")
    hands = []
    for s in (-1, 1):
        palm = meshes[f"Oni | plated palm {s}"]
        wrist = meshes[f"Oni | plated lower {s}"]
        tips = [meshes[f"Oni | claw {s} {k}.2"] for k in range(4)]
        thumb = [meshes[f"Oni | claw {s} 4.{k}"] for k in range(2)]
        hands.append((palm, wrist, tips, thumb))
    contact = []
    for i in range(n):
        if avatar and touch - 13 <= i <= touch + 18:
            d = strike(i, meshes[key], meshes["Oni | crossed cuts"], meshes["Oni | breastplate"], axis)
            if d < 0.002:
                contact.append((i, d))
        for palm, wrist, tips, thumb in hands:
            for part in (palm, wrist, *tips, *thumb):
                part.step(i)
                for leg in legs:
                    disjoint(i, part, leg)
            for finger in tips:
                disjoint(i, finger, palm)
                for phalanx in thumb:
                    disjoint(i, finger, phalanx)
    if avatar:
        if len(contact) != 1 or contact[0][0] != touch or not 0.0001 < contact[0][1] < 0.001:
            raise ValueError(f"Expected one strike at {touch}, got {contact}")
        print(f"Single punch at half-frame {touch}, relief clearance {1000 * contact[0][1]:.3f} mm")
    print(f"{scene['district']}: {n} articulated fist and knee poses, {len(legs)} boots")
