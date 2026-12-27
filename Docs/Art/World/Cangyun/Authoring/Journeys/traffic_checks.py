"""Measure the saved Blender traffic. No modelling constants or authoring
functions are imported here. X/Y/Z are east, along the road, and up."""

import numpy as np
from math import tau

from clearance import inside


def mesh(obj):
    data = obj.data
    points = np.empty((len(data.vertices), 3), dtype="f")
    data.vertices.foreach_get("co", points.ravel())
    mat = np.asarray(obj.matrix_world)
    return points @ mat[:3, :3].T + mat[:3, 3]


def boxes(scene, spans):
    """Check a continuous swept box against every static triangle. A roof
    above a lane is allowed even if the building spans both sides."""
    for obj in scene.objects:
        if obj.type != "MESH" or obj.parent or obj.hide_render:
            continue
        pts = mesh(obj)
        faces = None
        for name, low, high in spans:
            if np.any(pts.max(0) < low) or np.any(pts.min(0) > high):
                continue
            if faces is None:
                obj.data.calc_loop_triangles()
                faces = np.empty((len(obj.data.loop_triangles), 3), dtype=np.int32)
                obj.data.loop_triangles.foreach_get("vertices", faces.ravel())
            left = faces
            for i in (2, 0, 1):
                q = pts[left, i]
                left = left[np.any(q > low[i], axis=1) & np.any(q < high[i], axis=1)]
                if not len(left):
                    break
            if not len(left):
                continue
            planes = np.column_stack((np.vstack((np.eye(3), -np.eye(3))), np.r_[-low, high]))
            for face in left:
                if inside(list(pts[face]), planes):
                    raise ValueError(f"{obj.name} over {name} near {pts[face].mean(0).round(3)}")


def traffic(scene):
    from action_contact import playback

    shells = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("Saloon ") and " | " not in o.name]
    blades = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("Swift steel")]
    if len(shells) != 14 or len(blades) != 9 or scene.frame_end != 241:
        raise ValueError("Missing road or sky traffic")
    axles = [scene.objects[f"{o.name} | axle {i}"] for o in shells for i in (0, 1)]
    tyres = [scene.objects[o.name + " | hubs"] for o in axles]
    lanes = sorted(set(o.parent for o in shells), key=lambda o: o.name)
    skies = sorted(set(o.parent for o in blades), key=lambda o: o.name)
    if len(lanes) != 2 or len(skies) != 3:
        raise ValueError("Incomplete traffic rig")
    radii = []
    for axle, tyre in zip(axles, tyres, strict=True):
        if tyre.parent != axle:
            raise ValueError("Tyre not attached to rolling axle")
        delta = mesh(tyre) - np.asarray(axle.matrix_world.translation)
        radii.append(np.linalg.norm(delta[:, 1:], axis=1).max())
    spans = []
    traces = []
    # Measure the linear velocity and spin independently of the clip builder.
    with playback(scene):
        for tick in range(1, scene.frame_end + 1):
            scene.frame_set(tick)
            traces.append([np.asarray(o.matrix_world) for o in axles])
        paths = np.array(traces)
        rotations = paths[1:, :, :3, :3] @ paths[:-1, :, :3, :3].transpose(0, 1, 3, 2)
        roll = np.arctan2(rotations[:, :, 2, 1], rotations[:, :, 1, 1])
        travel = np.diff(paths[:, :, 1, 3], axis=0)
        slip = np.abs(roll * np.asarray(radii) + travel)
        if (
            np.max(slip) > 0.00011
            or np.min(abs(travel)) < 0.33
            or np.max(abs(paths[:, :, 2, 3] - radii - 0.217)) > 0.00004
            or np.max(abs(np.abs(roll.sum(0)) - 40 * tau)) > 0.0001
        ):
            raise ValueError(f"Axle slip or ground clearance: peak error {slip.max():.7f} m")
        for group in lanes + skies:
            fleet = [o for o in shells + blades if o.parent == group]
            scene.frame_set(1)
            start = {o: mesh(o) for o in fleet}
            scene.frame_set(scene.frame_end)
            end = {o: mesh(o) for o in fleet}
            for o, points in end.items():
                # Each departing vehicle or sword is replaced by one with
                # the same shape, orientation and materials at the seam.
                if abs(points[:, 1].mean()) > 78:
                    continue
                same = [
                    u
                    for u, entry in start.items()
                    if entry.shape == points.shape
                    and np.max(abs(entry - points)) < 0.00006
                    and list(o.data.materials) == list(u.data.materials)
                ]
                if len(same) != 1:
                    raise ValueError(f"{o.name}: visible jump on wrap")
            travel_pts = np.vstack(list(start.values()) + list(end.values()))
            a, b = travel_pts.min(0), travel_pts.max(0)
            # Appendage sweep measured on the wheels, including mirrors
            # and the bank of the three flying swords between key poses.
            if group in lanes:
                a[2] = 0.222
            else:
                a -= [0.913, 0, 1.271]
                b += [0.913, 0, 1.271]
            spans.append((group.name, a, b))
    boxes(scene, spans)
    print(
        f"Avenue | {paths.shape[0]} frames, {len(axles)} axles, {slip.size} rolling checks, "
        f"peak slip {slip.max() * 1000:.4f} mm, {len(spans)} corridors",
        flush=True,
    )
