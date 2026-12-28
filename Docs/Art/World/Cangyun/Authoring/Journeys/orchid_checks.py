"""Use the exported half ticks for the pull and the moving streams.

The only permitted overlap at the bench is the root in the soil. The
ornament at the tray rim, both wrists and all nine leaves are tested too.
"""

from collections import Counter

import numpy as np
from movement import FPS
from prop_contact import moving_meshes

HZ = 2 * FPS


def transplant(scene, meshes):
    root = meshes["Spirit orchid | exposed root"]
    tray = meshes["Herb bed | rim and carrying tray"]
    bench = scene.objects[tray.name].data
    palm = meshes["Chen | grip on the leaves"]
    foliage = [meshes[f"Spirit orchid | blade {i}"] for i in range(9)]
    sleeves = [mesh for name, mesh in meshes.items() if name.startswith(("Chen | pulling arm", "Chen | free arm"))]
    if len(sleeves) != 7:
        raise ValueError(f"Missing arm or wrist geometry: {len(sleeves)}")
    samples = [root, tray, palm, *foliage, *sleeves]
    plant = [root, *foliage]
    buried, supports, grips = [], [], []
    hold, place = 61 * 2, 155 * 2
    for tick in range(222 * 2 + 1):
        for part in samples:
            part.step(tick)
        for limb in (palm, *sleeves):
            for part in (*plant, tray):
                if limb.crosses(part):
                    raise ValueError(f"{limb.name} crosses {part.name} at {tick}/{HZ}")
        for leaf in foliage:
            if leaf.crosses(tray):
                raise ValueError(f"{leaf.name} crosses either support at {tick}/{HZ}")
        soil = tray.geometry.overlap(root.geometry)
        if soil:
            if any(bench.materials[bench.polygons[i].material_index].name != "earth" for i, _ in soil):
                raise ValueError(f"Root through pottery or tray at {tick}/{HZ}")
            buried.append(tick)
        tip = root.points[np.argmin(root.points[:, 2])]
        supports.append(tip.copy())
        if tick == hold:
            relative = palm.points - root.points[0]
            grips.append(min(root.geometry.find_nearest(q)[3] for q in palm.points))
        if hold <= tick <= place:
            if np.max(np.linalg.norm(palm.points - root.points[0] - relative, axis=1)) > 0.00004:
                raise ValueError(f"The hand slipped over the leaf cluster at {tick}/{HZ}")
            if tick in (144, 222, place):
                grips.append(min(root.geometry.find_nearest(q)[3] for q in palm.points))
        # Measure first at the catch. The two leaves beside the sleeve
        # already yield before the root clears the clay pot.
        if tick in (hold, 141, 204):
            relative_heights = np.array([leaf.points[:, 2].min() - tip[2] for leaf in foliage])
            if tick == hold:
                open_tips = relative_heights
            elif tick == 141:
                at_exit = relative_heights
                if np.count_nonzero(open_tips - at_exit > 0.043) != 2:
                    raise ValueError("The short blades must yield early to the wrist")
            elif (
                min(open_tips - relative_heights) < 0.076
                or min(at_exit - relative_heights) < 0.014
                or np.median(open_tips - relative_heights) < 0.169
            ):
                raise ValueError("A leaf failed to close over the exposed roots")
        if tick in (0, 440) and min(root.geometry.find_nearest(q)[3] for q in palm.points) < 0.043:
            raise ValueError(f"Did not approach or release the orchid at {tick}/{HZ}")
    tips = np.array(supports)
    height = tips[:, 2]
    if not buried or buried != list(range(buried[-1] + 1)) or not hold < buried[-1] < 142:
        raise ValueError("Lost contact with the soil before the pull or re-entered it")
    if (
        height[143] - height[hold] < 0.286
        or np.linalg.norm(tips[place, :2] - tips[hold, :2]) < 0.409
        or np.max(np.ptp(tips[: hold + 1], axis=0)) > 0.0001
        or np.max(np.ptp(tips[place:], axis=0)) > 0.0001
    ):
        raise ValueError("The plant must leave the soil, travel sideways and stay on the tray")
    gap = tray.geometry.ray_cast(tips[-1], (0, 0, -1), 0.01)[-1]
    if gap is None or not 0 <= gap < 0.0007 or max(grips) > 0.00091:
        raise ValueError(f"Loose tray or leaf grip: {gap}, {grips}")
    print(f"Orchid: {len(tips)} ticks, palm {max(grips) * 1000:.3f} mm, tray {gap * 1000:.3f} mm")


def enclosure(meshes, count):
    body = meshes["Chen | cultivation"]
    seat = meshes["Cultivation | steps and cushion"]
    film = meshes["Cocoon | membrane"]
    currents = [meshes[f"Cocoon | {name} current"] for name in ("dragon", "beast")]
    if body.crosses(seat):
        raise ValueError("Seated body penetrates the cushion or the step")
    shoe = body.points[np.argmin(body.points[:, 2])]
    foot = seat.geometry.ray_cast(shoe, (0, 0, -1), 0.01)[-1]
    if foot is None or not 0 <= foot < 0.0005:
        raise ValueError(f"The seated actor floats above the step: {foot}")
    # One consistently oriented closed skin. A gap at either pole or an
    # inverted piece makes a second translucent layer visible in Metal.
    edges = Counter((i, j) for face in film.faces for i, j in zip(face, face[1:] + face[:1]))
    if not edges or any(q != 1 or edges[j, i] != 1 for (i, j), q in edges.items()):
        raise ValueError("Broken cocoon meridian")
    centre = film.points.mean(axis=0)
    for axis in np.eye(3):
        for direction in (axis, -axis):
            _, normal, _, distance = film.geometry.ray_cast(centre, direction, 1.02)
            if distance is None or distance < 0.84 or np.dot(direction, normal) < 0.99:
                raise ValueError("Cocoon normals face inwards or the actor has no clearance")
    for name, item in meshes.items():
        if name.startswith("Chen | cultivation") and film.crosses(item):
            raise ValueError(f"{name} outside membrane")
    angle = []
    for tick in range(222 * 2, count):
        # The two tapered cores were built with 97 sections. Compute their
        # measured endpoints, not the helper's parametric path.
        tips = []
        for current in currents:
            current.step(tick)
            xyz = current.points
            if current.crosses(body) or current.crosses(film):
                raise ValueError(f"Current cuts body or cocoon at {tick}/{HZ}")
            tips.append((xyz[:9].mean(axis=0), xyz[96 * 9 : 97 * 9].mean(axis=0)))
        for i in (0, 1):
            if np.linalg.norm(tips[i][0] - tips[1 - i][1]) > 0.00005:
                raise ValueError(f"Currents separated at {tick}/{HZ}")
        delta = tips[0][0] - centre
        angle.append(np.arctan2(delta[1], delta[0]))
    arc = np.diff(np.unwrap(angle))
    if np.min(arc) <= 0 or np.max(arc) > 0.084 or np.sum(arc) < 6 * np.pi:
        raise ValueError("The two currents reverse, jump or stop")
    print(f"Cocoon: {len(angle)} ticks, {np.sum(arc) / (2 * np.pi):.2f} turns, foot {foot * 1000:.3f} mm")


def bloom(scene):
    names = (
        "Spirit orchid |",
        "Herb bed |",
        "Chen | grip",
        "Chen | pulling",
        "Chen | free",
        "Chen | cultivation",
        "Cultivation | steps",
        "Cocoon |",
    )
    meshes, count = moving_meshes(scene, lambda name: name.startswith(names))
    if count != 20 * HZ + 1:
        raise ValueError("Lost the second action in the garden")
    transplant(scene, meshes)
    enclosure(meshes, count)
