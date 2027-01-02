"""The weight transfer belongs in the knees and hips, not at the floor.

The lower legs and the shoes share a mesh. Above the welt the stocking
must travel with the calf, so validate the rigid span by rest height as
well as by weight, then check both entire stockings against the skirt.
"""

import numpy as np
from native_performance import METRES
from prop_contact import moving_meshes
from tomb_checks import expect


def planted(native, ground, shoe, side, lift):
    # footwear.cut begins blending away from the foot at 89 mm.
    low = shoe.rest[:, 1] - native.package["bounds"][0][1] < 0.089
    if (not low.any() or not np.all(shoe.bones[low, 0] == native.index["foot_" + side])
            or not np.all(shoe.weighted[low, 0, 3] == 1)):
        raise ValueError(f"Missing or misbound {side} shoe")
    pose = native.skin[:, native.index["foot_" + side], :3]
    reference = native.place(shoe.skin(native.skin[0])[low])
    reference[:, 2] += lift[0]
    contacts = reference[reference[:, 2] <= reference[:, 2].min() + 0.0001]
    for point in contacts:
        hit = ground.ray_cast(point + [0, 0, 0.017], (0, 0, -1), 0.023)[0]
        if hit is None or abs(point[2] - hit.z - 0.002) > 0.00014:
            raise ValueError(f"Unsupported {side} shoe at {point}")
    target = shoe.weighted[low, 0].T
    maximum = 0.0
    for i, transform in enumerate(pose):
        moved = native.place((transform @ target).T)
        moved[:, 2] += lift[i]
        drift = np.linalg.norm(moved - reference, axis=1).max()
        if drift > 0.00014:
            raise ValueError(f"Sliding {side} shoe at {i}/48")
        maximum = max(maximum, drift)
    return maximum


def check_jacket(pieces, name, count):
    jacket = pieces[name + " | chest"]
    legs = pieces[name + " | shoes and trousers"]
    joined = []
    clear = []
    arms = []
    for sign in (-1, 1):
        prefix = f"{name} | sleeve {sign:+} | "
        fingers, skin, sleeve, upper = (
            pieces[prefix + part] for part in ("fingers", "forearm | wrist skin", "forearm", "upper")
        )
        joined.extend(((fingers, skin), (upper, sleeve), (upper, jacket)))
        clear.extend(((fingers, sleeve), (fingers, jacket), (fingers, legs), (sleeve, jacket), (sleeve, legs)))
        arms.append((fingers, skin, sleeve, upper))
    clear.extend((p, q) for p in arms[0] for q in arms[1])
    for tick in range(count):
        for part in pieces.values():
            part.step(tick)
        for a, b in joined:
            expect(a, b, tick, True)
        for a, b in clear:
            expect(a, b, tick)


def check_sway(scene, native, clip):
    slab = "Agency | traced shell and open seam"
    role = "Chen"
    pieces, count = moving_meshes(
        scene, lambda k: k in (slab, role + " | chest", role + " | shoes and trousers")
        or k.startswith(role + " | sleeve "),
        motion=clip,
    )
    if len(native.skin) != 961 or count != len(native.skin):
        raise ValueError("Incomplete forecourt performance")
    floor = pieces.pop(slab).geometry
    check_jacket(pieces, role, count)
    lift = native.level_footing()
    shoes = [native.surface(f"shoe_{s}") for s in "LR"]
    drift = max(planted(native, floor, shoe, s, lift) for s, shoe in zip("LR", shoes, strict=True))
    layers = {n: native.surface(n) for n in ("skirt_0", "sheer_0", "tails_0")}
    low = float("inf")
    for i, pose in enumerate(native.skin):
        legs = [shoe.geometry(shoe.skin(pose)) for shoe in shoes]
        for name, mesh in layers.items():
            points = mesh.skin(pose)
            low = min(low, points[:, 1].min() * METRES + lift[i])
            if low <= 0.002:
                raise ValueError(f"{name} through paving at {i}/48")
            cloth = mesh.geometry(points)
            if any(cloth.overlap(leg) for leg in legs):
                raise ValueError(f"Stocking through {name} at {i}/48")
    print(f"Forecourt | {count} poses, sole drift {drift*1000:.4f} mm, hem {low*1000:.2f} mm")
