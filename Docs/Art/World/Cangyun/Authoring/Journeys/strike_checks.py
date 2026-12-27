"""Linchuan. Measure the actual exported blade and keratin ridge at 48 Hz."""

import numpy as np

from prop_contact import moving_meshes, wrist_pigments

# Blender coordinates of the world-space Metal light (x, -z, y).
IMPACT = np.array([-4.969, 5.019, 8.241])


def effects(scene):
    sparks = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("Steel | grain ")]
    if len(sparks) != 16 or len({s.parent for s in sparks}) != 16:
        raise ValueError("Missing an independently moving filing")
    scene.frame_set(scene.frame_start)
    releases = []
    try:
        for spark in sparks:
            joint = spark.parent
            start, _, _, end = joint["chapter_appearance"]
            distance = np.linalg.norm(np.array(joint.matrix_world.translation) - IMPACT)
            if distance > 0.001 or not 4.875 <= start < end < 5.65:
                raise ValueError(f"{spark.name} emitted at {distance} m / {start} s")
            releases.append(start)
    finally:
        scene.frame_set(scene["chapter_still"])
    if min(releases) != 4.875:
        raise ValueError("Filings start out of sync with impact")
    windows = [scene.objects[f"Invocation | wheel {i}"].parent["chapter_appearance"][:] for i in range(4)]
    starts = [w[0] for w in windows]
    if starts != sorted(set(starts)) or starts[0] < 9 or windows[-1][1] > 12.25:
        raise ValueError(f"Missing or out of order invocation: {windows}")


def seated(scene):
    """Several centimetres of air can read as contact when seen from above."""
    from mathutils.bvhtree import BVHTree

    gaps = []
    for seat in (-1, 1):
        mesh = scene.objects[f"Hunter at rest {seat}"].data
        materials = [m.name for m in mesh.materials]
        points = [tuple(v.co) for v in mesh.vertices]
        for side in (-1, 1):
            leg = []
            hand = []
            for p in mesh.polygons:
                if p.center.x * side <= 0:
                    continue
                key = materials[p.material_index]
                if key == "tanned":
                    hand.append(p.vertices[:])
                elif key == "tailoredWool" and p.center.z < 0.601 and p.center.y < -0.232:
                    leg.append(p.vertices[:])
            if not hand or not leg:
                raise ValueError("Missing a palm or knee")
            surface = BVHTree.FromPolygons(points, leg)
            if surface.overlap(BVHTree.FromPolygons(points, hand)):
                raise ValueError(f"Hand crosses knee {seat}/{side}")
            gaps.append(min(surface.find_nearest(points[v])[3] for v in {k for face in hand for k in face}))
    if max(gaps) > 0.0025:
        raise ValueError(f"One of the four palms floats above the knee: {gaps}")
    print(f"Linchuan | four palms, largest gap {max(gaps) * 1000:.3f} mm")


def bindings(meshes, ticks):
    """The upper arm follows the shoulder. The cuff follows the elbow,
    with the hand on a third track. All three need physical attachment.
    """
    arms = [
        [meshes[f"Liang | binding {k:+} | {role}"] for role in ("shoulder", "cuff", "wrist bone", "palm")]
        for k in (-1, 1)
    ]
    jacket = meshes["Liang"]
    beard = meshes["Liang | grey whiskers"]
    for tick in range(ticks):
        jacket.step(tick)
        beard.step(tick)
        for arm in arms:
            for part in arm:
                part.step(tick)
            shoulder, cuff, wrist, hand = arm
            if not (shoulder.crosses(jacket) and shoulder.crosses(cuff) and wrist.crosses(hand)):
                raise ValueError(f"{hand.name}: broken shoulder, elbow or wrist at {tick}/48")
            if cuff.crosses(hand) or hand.crosses(beard) or cuff.crosses(jacket):
                raise ValueError(f"{hand.name}: cut through the clothing or beard at {tick}/48")
        if arms[0][-1].crosses(arms[1][-1]):
            raise ValueError(f"Hands overlap at {tick}/48")
    print(f"Linchuan | both sleeve chains stay joined across {ticks} poses")


def deflection(scene):
    wrist_pigments(scene, "Liang | binding")
    effects(scene)
    seated(scene)
    names = {"Linchuan | sword", "Linchuan | scabbard"}
    meshes, ticks = moving_meshes(
        scene,
        lambda name: (
            name in names
            or name == "Liang"
            or name.startswith(("Chen |", "Night crow |", "Liang | binding", "Liang | grey whiskers"))
        ),
    )
    bindings(meshes, ticks)
    blade = meshes["Linchuan | sword"]
    case = meshes["Linchuan | scabbard"]
    hand = meshes["Chen | grip"]
    talon = meshes["Night crow | hook"]
    fighter = [m for key, m in meshes.items() if key in names or key.startswith("Chen |")]
    crow = [m for key, m in meshes.items() if key.startswith("Night crow |")]
    grip = min(blade.geometry.find_nearest(v)[3] for v in hand.points)
    if grip > 0.001 or blade.motion is None or hand.motion is not blade.motion or blade.crosses(hand):
        raise ValueError(f"The hand does not hold the sword: {grip}")
    if ticks != 841 or len(crow) != 7 or talon.bound[0][2] < IMPACT[2] + 7.0:
        raise ValueError("Incomplete dive")
    gaps = []
    for i in range(ticks):
        for m in (*fighter, *crow):
            m.step(i)
        for part in fighter:
            for prop in (blade, case):
                if part is prop or (part is hand and prop is blade):
                    continue
                # The two retaining straps terminate inside the jacket.
                if prop is case and part.name == "Chen | chest":
                    continue
                if prop.crosses(part):
                    raise ValueError(f"{prop.name} crosses {part.name} at {i}/48")
            for wing in crow:
                if wing.crosses(part):
                    raise ValueError(f"{part.name} crosses {wing.name} at {i}/48")
        if 234 <= i <= 246:
            hit = min((blade.geometry.find_nearest(v)[3], k) for k, v in enumerate(talon.points))
            if i == 234 and np.linalg.norm(talon.points[hit[1]] - IMPACT) > 0.045:
                raise ValueError("The flash is no longer at the clash")
            gaps.append(hit[0])
        if i in (226, 254) and blade.geometry.find_nearest(talon.points[0])[3] < 0.18:
            raise ValueError("The hook sticks to the blade outside the parry")
    if len(gaps) != 13 or max(gaps) > 0.002:
        raise ValueError(f"The hook does not meet the blade: {gaps}")
    print(
        f"Linchuan | {ticks} poses, grip {grip * 1000:.3f} mm, {len(gaps)} contacts, largest gap {max(gaps) * 1000:.3f} mm"
    )
