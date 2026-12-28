"""Contacts measured on the reopened lake, not just the authoring points."""

from math import atan2, cos, remainder, sin, tau

import numpy as np
from action_contact import at, local, playback, surface
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from prop_contact import cloth_poses, moving_meshes


def grasp_angles(points, hand, n, k, offset):
    # Two revolved rings identify the *actual* centreline of each shaft.
    start = Vector(points[:n].mean(axis=0))
    end = Vector(points[n * k : n * (k + 1)].mean(axis=0))
    axis = (end - start).normalized()
    x = axis.orthogonal().normalized()
    y = axis.cross(x)
    result = []
    for h in (-0.031, -0.01, 0.011, 0.032):
        centre = start + axis * (offset + h)
        hits = 0
        for i in range(72):
            a = tau * i / 72
            distance = hand.ray_cast(centre, cos(a) * x + sin(a) * y, 0.034)[-1]
            if distance is not None:
                hits += 1
        result.append(5 * hits)
    if min(result) < 180:
        raise ValueError(f"Fingers spread away from the shaft: {result}")
    return result


def intact(hand, faces):
    # Ignore polygons sharing a topological seam but reject contacts
    # between different fingers or a folded fingertip inside a palm.
    for a, b in hand.overlap(hand):
        if a < b and set(faces[a]).isdisjoint(faces[b]):
            raise ValueError(f"Intersecting finger faces {a}, {b}")


def check_chain(scene):
    indexed = [o for o in scene.objects if "link_count" in o]
    rises = [o for o in scene.objects if o.name.startswith("Seal | ascent ")]
    if len(indexed) != 12 or len(rises) != 12:
        raise ValueError("Every terrestrial branch needs a chain and a light")
    centre = np.array(scene["chapter_focus"])
    angles = []
    for i in range(12):
        name = f"Terrestrial branch {i:02}"
        links = scene.objects[name + " | links"]
        keeper = scene.objects[f"Watcher {i:02}"]
        fist = scene.objects[keeper.name + " | fist"]
        ledge = scene.objects[name + " | ledge"]
        hand = at(fist, local(fist))
        points = at(links, local(links))
        floor = surface(ledge, at(ledge, local(ledge)))
        metal = surface(links, points)
        skin = surface(fist, hand)
        grasp_angles(points, skin, 12, 5, 0.123)
        intact(skin, [p.vertices[:] for p in fist.data.polygons])
        gap = min(metal.find_nearest(p)[3] for p in hand)
        if gap > 0.001 or metal.overlap(skin):
            raise ValueError(f"Chain {i} does not sit inside the grip: {gap * 1000:.2f} mm")
        if points[:, 2].min() > centre[2] - 1.7 or links["link_count"] < 120:
            raise ValueError(f"Chain {i} does not reach under water")
        base = np.asarray(keeper.matrix_world)
        for s in (-1, 1):
            test = base @ (0.107 * s, -0.052 + 0.046 * s, 0.091, 1)
            hit, _, _, d = floor.ray_cast(test[:3], (0, 0, -1), 0.14)
            if hit is None or abs(d - 0.091) > 0.001:
                raise ValueError(f"Missing cliff under foot {s} of watcher {i}")
        delta = base[:3, 3] - centre
        angles.append(atan2(delta[0], delta[1]))

    if max(abs(remainder(a - i * tau / 12, tau)) for i, a in enumerate(angles)) > 0.002:
        raise ValueError("Uneven terrestrial branches")
    print(f"Lake: {len(indexed)} fitted grips, {sum(o['link_count'] for o in indexed)} links")


def check_draw(scene):
    meshes, count = moving_meshes(scene, lambda name: name.startswith("Duan Feng"))
    blade, case = (meshes["Duan Feng | " + key] for key in ("sword", "case"))
    for prop, label in ((blade, "sword"), (case, "sheath")):
        hand = meshes[f"Duan Feng | {label} | fingers"]
        if prop.motion is None or prop.motion is not hand.motion:
            raise ValueError(f"Detached hand on {label}")
        size = (24, 1, 0.154) if label == "sword" else (32, 3, 0.087)
        grasp_angles(prop.points, hand.geometry, *size)
        intact(hand.geometry, hand.faces)
        if min(prop.geometry.find_nearest(p)[3] for p in hand.points) > 0.001:
            raise ValueError(f"Floating {label}")

    # Sample the engine's own poses at 24 Hz and halfway through each
    # interpolation. Test against the outer sleeve too, after the draw.
    travel = []
    for i in range(count):
        for item in meshes.values():
            item.step(i)
        for prop in (blade, case):
            for part in meshes.values():
                if prop is not part and prop.crosses(part):
                    raise ValueError(f"{prop.name} crosses {part.name} at {i}/48")
        travel.append(np.linalg.norm(blade.points.mean(axis=0) - case.points.mean(axis=0)))
    if np.ptp(travel) < 0.75:
        raise ValueError("The blade never leaves its sheath")
    print(f"Lake: {count} clear sword and sheath poses, {np.ptp(travel):.3f} m change in separation")


def check_ornament(scene, hem, weights):
    """Inspect the fitted panels below the sash. A static pendant can
    disappear inside the skirt even though both boots are clear of it."""
    mesh = scene.objects[hem.name].data
    cloth, braid = [], []
    for face in mesh.polygons:
        material = mesh.materials[face.material_index].name
        if material in ("silver", "sandFlax", "warmred", "celadon"):
            braid.append(list(face.vertices))
        elif max(mesh.vertices[j].co.z for j in face.vertices) < 0.94:
            cloth.append(list(face.vertices))
    if not cloth or not braid:
        raise ValueError(f"Unbound garment or clasp: {hem.name}")
    for tick in np.unique(weights, axis=0, return_index=True)[1]:
        hem.step(tick)
        ornament = BVHTree.FromPolygons(hem.points, braid)
        panels = BVHTree.FromPolygons(hem.points, cloth)
        if ornament.overlap(panels):
            raise ValueError(f"Clasp passes inside the robe: {hem.name} at {tick}/48")


def check_duel(scene):
    meshes, count = moving_meshes(scene, lambda n: n.startswith(("Xu An", "Elder")))
    blade = meshes["Xu An | sword"]
    hand = meshes["Xu An | arm -1 | fingers"]
    if hand.motion is None or blade.motion is not hand.motion:
        raise ValueError("Xu An has lost the sword")
    grasp_angles(blade.points, hand.geometry, 24, 1, 0.154)
    intact(hand.geometry, hand.faces)
    elder = meshes["Elder | visage"]
    # The stroke is checked on the chest. The two separately skinned hems
    # must be tested with their real keys, including the delayed rebound.
    trails = []
    for name in ("Xu An", "Elder"):
        hem = meshes[name + " | hem and shoes"]
        weights = cloth_poses(scene, hem, count)
        check_ornament(scene, hem, weights)
        boots = [meshes[f"{name} | boot {side}"] for side in (-1, 1)]
        trails.append((hem, boots, weights))
    if np.max(np.abs(trails[0][2] - trails[1][2])) < 0.61:
        raise ValueError("The two garments share a single sweep")
    distance = []
    for i in range(12 * 48, count):
        for item in meshes.values():
            item.step(i)
        for part in meshes.values():
            if part is not blade and part.crosses(blade):
                raise ValueError(f"Xu An's sword crosses {part.name} at {i}/48")
        for hem, boots, _ in trails:
            for boot in boots:
                if hem.crosses(boot):
                    raise ValueError(f"{hem.name} catches {boot.name} at {i}/48")
        if trails[0][0].crosses(trails[1][0]):
            raise ValueError(f"The hems tangle at {i}/48")
        tip = blade.points[-10:].mean(axis=0)
        distance.append(np.linalg.norm(tip - elder.points.mean(axis=0)))

    def separation(a, b):
        return distance[(a - 12) * 48 : (b - 12) * 48]

    for a in (15, 16):
        if min(separation(a, a + 1)) > 0.8:
            raise ValueError(f"Missing exchange during second {a}")
    # At the last follow-through all fighting motion must stop. Test
    # independently in world space. A constant scalar distance alone
    # would also admit an entire travelling pair of fighters.
    stop = 17 * 48 + 4
    for item in (blade, meshes["Xu An"], meshes["Elder"]):
        item.step(stop)
        resting = item.points
        for tick in range(stop + 1, count):
            item.step(tick)
            if np.max(np.linalg.norm(item.points - resting, axis=1)) > 0.001:
                raise ValueError(f"{item.name} drifts after checking the stroke at {tick}/48")
    for hem, _, _ in trails:
        hem.step(stop)
        moving = hem.points
        hem.step(432 * 2)
        if np.max(np.linalg.norm(hem.points - moving, axis=1)) < 0.043:
            raise ValueError(f"{hem.name} stops with the torso")
        hem.step(441 * 2)
        resting = hem.points
        for tick in range(441 * 2 + 1, count):
            hem.step(tick)
            if np.max(np.linalg.norm(hem.points - resting, axis=1)) > 0.0007:
                raise ValueError(f"{hem.name} does not settle at {tick}/48")
    for name in ("Elder | visage", "Xu An | visage"):
        item = meshes[name]
        item.step(stop)
        before = item.points
        item.step(18 * 48)
        if np.max(np.linalg.norm(item.points - before, axis=1)) < 0.035:
            raise ValueError(f"{item.name} never turns to the lake")
        resting = item.points
        for tick in range(18 * 48 + 1, count):
            item.step(tick)
            if np.max(np.linalg.norm(item.points - resting, axis=1)) > 0.001:
                raise ValueError(f"{item.name} turns again after settling")
    if np.ptp(separation(18, 20)) > 0.001:
        raise ValueError("The exchange must stop above the vortex")
    print(f"Lake: two unbroken advances, nearest tip to head centre {min(distance):.3f} m")


def lake(scene):
    with playback(scene):
        check_chain(scene)
        check_draw(scene)
        check_duel(scene)
