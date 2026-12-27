"""Check the actual transformed shoes, cloth, doors and grounded patients."""

from itertools import combinations
import numpy as np
from prop_contact import moving_meshes
from sect_pupils import PUPILS, label


def identity(scene):
    for i, outfit in enumerate(PUPILS):
        coat = scene.objects[label(i)].data
        dyes = {coat.materials[p.material_index].name for p in coat.polygons}
        if not {outfit.dye, outfit.binding} <= dyes or not coat.color_attributes.active_color:
            raise ValueError(f"Lost robe or pigment on {label(i)}")
        dye = coat.color_attributes.active_color
        hand = {
            v
            for face in coat.polygons
            if coat.materials[face.material_index].name in ("skin", "tanned")
            for v in face.vertices
        }
        if (scene["district"] == "ruins" and not hand) or any(dye.data[v].color[3] != 0 for v in hand):
            raise ValueError(f"The garment dye has reached the hands on {label(i)}")


def liberation(scene):
    from cells import FLOOR, IRON, CENTRE

    identity(scene)
    names = ["Yue Qianchi", "Song Chiyue", *(label(i) for i in range(3))]
    meshes, count = moving_meshes(scene, lambda n: n.startswith(("Inner grate ", *names)))
    doors = [meshes[f"Inner grate {s:+}"] for s in (-1, 1)]
    groups = [[g] for g in doors] + [[m for n, m in meshes.items() if n.startswith(key)] for key in names]
    boots = [[meshes[f"{label(i)} | boot {s}"] for s in (-1, 1)] for i in range(3)]
    if not all(groups):
        raise ValueError("Missing witness at the cell")
    feet = []
    height = []
    open_at = None
    for t in range(count):
        for part in meshes.values():
            part.step(t)
        for left, right in combinations(groups, 2):
            for a in left:
                for b in right:
                    if a.crosses(b):
                        raise ValueError(f"{a.name} intersects {b.name} at {t}/48")
        for i, pair in enumerate(boots):
            hem = meshes[label(i) + " | hem and shoes"]
            for shoe in pair:
                if shoe.crosses(hem):
                    raise ValueError(f"{shoe.name} through hem at {t}/48")
        # Width of the actual gap at the ends of both leaves.
        gap = doors[1].bound[0][1] - doors[0].bound[1][1]
        if t == 0 and gap > 0.12:
            raise ValueError("A wing starts open")
        if open_at is None and gap > 3.57:
            open_at = t
        if open_at is not None and gap < 3.51:
            raise ValueError(f"Barred passage closes at {t}/48")
        feet.append([[b.points.mean(axis=0) for b in pair] for pair in boots])
        height.append([[b.bound[0][2] - FLOOR for b in pair] for pair in boots])
    feet = np.asarray(feet)
    height = np.asarray(height)
    drift = np.linalg.norm(np.diff(feet, axis=0), axis=3).min(axis=2).max()
    if (
        open_at is None
        or drift > 0.002
        or height.min() < 0
        or height.min(axis=2).max() > 0.007
        or height.max(axis=0).min() < 0.041
    ):
        raise ValueError(f"Bad threshold or foot plant: {open_at} {drift} {height.min()}..{height.max()}")
    if not (
        np.ptp(feet[: open_at + 1], axis=0).max() < 0.0001
        and np.max(feet[0, :, :, 0]) < IRON - 1.5
        and np.min(feet[-1, :, :, 0]) > IRON + 0.72
        and np.max(abs(feet[:, :, :, 1] - CENTRE)) < 1.47
    ):
        raise ValueError("All three must start inside and come through after the door opens")
    print(
        f"Cells | {count} poses, two leaves clear at {open_at}/48, six soles, largest support drift {1000 * drift:.3f} mm"
    )


def cliff(scene):
    from rosy_cliff import H
    from sect_checks import attached, jaw, tailoring

    identity(scene)
    tailoring(scene)
    meshes, count = moving_meshes(
        scene, lambda n: n == "Su" or n.startswith(("Wounded |", "Su | arm", "Su | beard", "Su | hem", "Su | boot"))
    )
    su = [m for n, m in meshes.items() if n.startswith("Su")]
    bodies = [[meshes[label(i) + suffix] for suffix in ("", " | visage", " | hem and shoes")] for i in range(3)]
    groups = [[m for n, m in meshes.items() if n.startswith(label(i))] for i in range(3)]
    palms = []
    for i, (coat, head, legs) in enumerate(bodies):
        for side in (-1, 1):
            key = label(i) + f" | resting {side:+}"
            sleeve = meshes[key + " | sleeve"]
            palm = meshes[key + " | hand"]
            raised = side == (-1, 1, -1)[i]
            if (
                coat.motion is None
                or palm.motion is not coat.motion
                or sleeve.motion is not coat.motion
                or not sleeve.crosses(palm)
                or not sleeve.crosses(coat)
                or palm.crosses(coat)
                or palm.crosses(head)
            ):
                raise ValueError(f"Missing or crossing wrist: {key}")
            # The relative contact is invariant on their shared breathing joint.
            if raised:
                gap = min(coat.geometry.find_nearest(p)[3] for p in palm.points)
                if gap > 0.002:
                    raise ValueError(f"{key} floats above the abdomen: {gap}")
            palms.append((palm, raised, sleeve, legs))
    changes = []
    for t in range(count):
        for m in meshes.values():
            m.step(t)
        attached(meshes, t)
        for i, (coat, head, legs) in enumerate(bodies):
            if not (
                0 <= legs.bound[0][2] - H < 0.003 and 0 <= coat.bound[0][2] - H < 0.006 and head.bound[0][2] > H
            ):
                raise ValueError(f"Disciple {i} not resting on the stone at {t}/48")
        for palm, raised, sleeve, legs in palms:
            gap = palm.bound[0][2] - H
            if gap < 0 or (not raised and gap > 0.005) or sleeve.bound[0][2] < H or palm.crosses(legs):
                raise ValueError(f"{palm.name} leaves support at {t}/48: {gap}")
        for left, right in combinations([*groups, su], 2):
            for a in left:
                for b in right:
                    if a.crosses(b):
                        raise ValueError(f"{a.name} crosses {b.name} at {t}/48")
        changes.append([head.points[:, 2].mean() for _, head, _ in bodies])
    breath = np.ptp(changes, axis=0)
    if np.min(breath) < 0.0035 or np.max(breath) > 0.008 or np.max(abs(np.diff(changes, axis=0))) > 0.00043:
        raise ValueError(f"Missing or uneven breathing {breath}")
    print(f"Cliff | {count} supported poses, breathing {np.round(breath * 1000, 2)} mm")
    jaw(scene)
