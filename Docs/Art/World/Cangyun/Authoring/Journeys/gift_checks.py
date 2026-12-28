"""Validate the same two grips, the lip rolls and the landing after export."""

import numpy as np
from book import BASIS
from chen_portrait import MOUTH
from company import fittings
from council_checks import sample_vertices
from movement import FPS
from porcelain import END, GIVE, GROUND, LIP, PELLET, SEAT, TAKE, TITLE, reading
from prop_contact import moving_meshes, seat, shape_poses
from speaking import lip_rims
from tomb_checks import expect, gap


def sightline(bottle, parts, geometry, i, core, sample):
    eye = np.array(sample[:3]) @ BASIS
    aim = np.array(sample[3:6]) @ BASIS - eye
    ray = core - eye
    distance = np.linalg.norm(ray)
    ray /= distance
    if ray @ aim < np.cos(np.radians(sample[6] * 0.42)) * np.linalg.norm(aim):
        raise ValueError(f"Pellet outside the central view at {i}/48")
    hit = bottle.geometry.ray_cast(eye, ray, distance)
    if hit[0] is None:
        raise ValueError(f"Missed bottle at {i}/48")
    for part in parts.values():
        if part is bottle:
            continue
        if part not in geometry:
            part.step(i)
        if np.any(part.bound[0] > np.maximum(core, eye)) or np.any(part.bound[1] < np.minimum(core, eye)):
            continue
        if part.geometry.ray_cast(eye, ray, hit[3])[0] is not None:
            raise ValueError(f"{part.name} occludes the pellet at {i}/48")
    return hit[2]


def verify_gift(scene, clip, take):
    left = "Chen | left | "
    right = "Chen | right | "
    wrist = "forearm | wrist skin"
    tray = "Wang | arm -1 | "
    boots = [
        name
        for key, shoe in (("Chen | leg", " | shoe"), ("Wang | boot", ""), ("Su | boot", ""))
        for name in (key + " 1" + shoe, key + " -1" + shoe)
    ]
    parts, count = moving_meshes(
        scene, lambda x: x in {TITLE, "Pass | flagstone"} or x.startswith(("Chen |", "Su", "Wang")), motion=clip
    )
    if count != 1 + round(FPS * END) * 2:
        raise ValueError("Truncated landing")
    ground = parts["Pass | flagstone"]
    bottle = parts[TITLE]
    lower = parts[tray + "palm"]
    upper = parts["Chen | neck grip"]
    chin = parts["Chen | thought | palm"]
    face = parts["Chen | visage"]
    weights = shape_poses(scene, face, count, ("Speak", "Smile"))
    # His earlier thoughts must not animate as spoken words.
    if (
        np.any(weights[: 14 * 48, 0])
        or max(weights[14 * 48 : 17 * 48, 0]) < 0.99
        or len(lip_rims(scene.objects[face.name].data, 1.568, MOUTH)) != 152
    ):
        raise ValueError("Unexpected speech timing or loss of lip loops")

    separate = [(lower, bottle), (upper, bottle), (chin, face), (lower, upper)]
    attached = []

    def clear(a, *keys):
        separate.extend((a, parts[k]) for k in keys)

    clear(
        bottle,
        tray + "cuff",
        tray + "wrist bone",
        "Wang",
        "Chen | chest",
        right + "forearm",
        right + wrist,
        face.name,
    )
    clear(upper, tray + "wrist bone", tray + "cuff", "Chen | chest", face.name, left + "forearm", "Wang")
    clear(lower, right + "forearm", right + wrist, "Wang")
    clear(chin, "Chen | chest", left + "forearm")
    clear(face, right + "forearm", left + "forearm")
    clear(parts["Chen | chest"], right + "forearm", left + "forearm")
    clear(parts[right + "forearm"], left + "forearm")
    clear(parts["Wang | arm +1 | cuff"], tray + "cuff")
    for name in ("Su", "Wang"):
        for s in (-1, 1):
            key = f"{name} | arm {s:+} | "
            cuff, palm, arm = [parts[key + role] for role in ("cuff", "palm", "shoulder")]
            clear(palm, cuff.name, name, name + " | hem and shoes")
            clear(cuff, name, name + " | hem and shoes")
            attached.extend(((palm, parts[key + "wrist bone"]), (cuff, arm), (arm, parts[name])))
    for arm, hand in ((left, chin), (right, upper)):
        attached.extend(
            (
                (hand, parts[arm + wrist]),
                (parts[arm + "forearm"], parts[arm + "upper"]),
                (parts[arm + "upper"], parts["Chen | chest"]),
            )
        )
    geometry = {p for pair in separate + attached for p in pair}
    soles = [parts[key] for key in boots]
    pellet = sample_vertices(scene.objects[TITLE], "rosePellet")
    glaze = sample_vertices(scene.objects[TITLE], "lakeGlaze")
    contacts = {"support": [], "grip": [], "chin": []}
    # The workshop hand extends behind the joint. Those samples must
    # never emerge through the forearm skin as either wrist flexes.
    cut = fittings("porter")["hand"][:, 2] < -0.017
    if not cut.any():
        raise ValueError("Missing wrist reference")
    path = []
    saved = scene.objects[TITLE].data
    first = len(clip["tracks"][0]["samples"]) - len(take["samples"])
    if take["note"] != "returned_gift.porcelain" or first != 228:
        raise ValueError("Missing exchange lens")
    for i in range(count):
        t = i / (2 * FPS)
        for obj in (*geometry, *soles):
            obj.step(i)
        for a, b in separate:
            expect(a, b, i)
        for a, b in attached:
            expect(a, b, i, True)
        for palm, arm in ((chin, left), (upper, right)):
            skin = parts[arm + wrist]
            for point in palm.points[cut]:
                hit, normal, _, _ = skin.geometry.find_nearest(point)
                if hit is None or np.dot(point - np.asarray(hit), normal) >= 0:
                    raise ValueError(f"Open wrist cut on {palm.name} at {i}/48")
        for sole in soles:
            if sole.name.startswith("Su") and t < 1.792:
                if sole.points[:, 2].min() < GROUND:
                    raise ValueError(f"Visitor landed below ground at {i}/48")
            else:
                seat(sole.points, ground, sole.name)
        if t <= TAKE or t >= GIVE:
            contacts["support"].append(gap(lower, bottle))
        if TAKE <= t <= GIVE:
            contacts["grip"].append(gap(upper, bottle))
        if 6.71 <= t <= 8.07:
            contacts["chin"].append(gap(chin, face))
        lip = bottle.points[glaze]
        pill = bottle.points[pellet]
        # The engine blends the neighbouring rotations at the halfway
        # point, not the continuous easing curve sampled at half a tick.
        tick, half = divmod(i, 2)
        orientation = reading(tick / FPS)
        if half:
            orientation = (orientation + reading((tick + 1) / FPS)).normalized()
        vertical = np.asarray(orientation.to_matrix())[:, 2]
        if np.linalg.norm(vertical - BASIS.T @ bottle.motion[0][i, :, 1]) > 0.00001:
            raise ValueError(f"Changed bottle tilt at {i}/48")
        ends = lip @ vertical
        if (
            abs(np.ptp(ends) - LIP) > 0.00003
            or abs((pill @ vertical).max() - ends.min() - SEAT - 2 * PELLET - 0.0001) > 0.00003
        ):
            raise ValueError(f"Contents or lip moved independently at {i}/48")
        path.append(pill.mean(axis=0))
        if i % 2 == 0 and 315 <= i // 2 <= 334:
            sample = take["samples"][i // 2 - first]
            index = sightline(bottle, parts, geometry, i, path[-1], sample)
            if saved.materials[saved.polygons[index].material_index].name != "rosePellet":
                raise ValueError(f"Glaze covers the medicine at {i}/48")

    for name, row in contacts.items():
        if not 0.00002 < min(row) <= max(row) < 0.0013:
            raise ValueError(f"Bad {name} contact: {min(row)} … {max(row)}")
        print(f"{name}: {len(row)} holds, {1000 * min(row):.3f} to {1000 * max(row):.3f} mm", flush=True)
    # Both reach towards one another. End the visit with the same bottle
    # in the original hand and the same orientation, not a second copy.
    if (
        np.linalg.norm(path[0] - path[-1]) > 0.00003
        or np.linalg.norm(path[13 * 48] - path[0]) < 0.47
        or np.linalg.norm(np.diff(path, axis=0), axis=1).max() > 0.018
    ):
        raise ValueError("Discontinuous bottle return")
