"""Ground contact on the return and clearance past the two sets of legs."""

import numpy as np
from prop_contact import moving_meshes
from returning_pair import GROUND


def return_walk(scene, clip):
    apron = "Agency | traced shell and open seam"
    surfaces, count = moving_meshes(
        scene, lambda n: n.startswith(("Chen | ", "Lin | ")) or n == apron, motion=clip
    )
    if count != 961:
        raise ValueError("Incomplete return to the Agency")
    # Runtime sole marks point down -Z on this stretch of the street.
    # Check them against the measured displacement, not the camera.
    marks = clip["soles"]
    if len(marks) != 4:
        raise ValueError("Missing soles in the return")
    for mark in marks:
        track = clip["tracks"][mark["track"]]
        path = np.asarray(track["samples"])[:, [0, 2]]
        heading = path[-1] - path[0]
        forward = np.asarray(mark["forward"])
        projected = np.dot(forward, heading)
        if not projected > 0.97 * np.linalg.norm(heading) * np.linalg.norm(forward):
            raise ValueError(f"{track['name']}: shoes opposed to the return")
    weapon = surfaces.pop("Lin | two metre spear")
    ground = surfaces.pop(apron)
    palm = surfaces["Lin | arm +1 | grip"]
    if weapon.motion is None or palm.motion is not weapon.motion:
        raise ValueError("Unbound spear on the return")
    gap = min(weapon.geometry.find_nearest(v)[3] for v in palm.points)
    if not 0.0001 < gap < 0.0009:
        raise ValueError(f"Hand does not wrap around the pole: {gap}")
    names = ("Chen", "Lin")
    feet = [[surfaces[f"{owner} | leg {s:+} | shoe"] for s in (-1, 1)] for owner in names]
    samples = []
    for tick in range(count):
        weapon.step(tick)
        if weapon.bound[0][2] <= GROUND or weapon.crosses(ground):
            raise ValueError(f"Ground contact on the spear at {tick}/48")
        for name, mesh in surfaces.items():
            mesh.step(tick)
            if weapon.crosses(mesh):
                raise ValueError(f"Pole crosses {name} at {tick}/48")
        row = []
        for pair in feet:
            shoes = []
            for shoe in pair:
                low = shoe.points[shoe.points[:, 2].argmin()]
                if shoe.crosses(ground):
                    raise ValueError(f"{shoe.name}: shoe inside the concrete at {tick}/48")
                shoes.append((*shoe.points.mean(0)[:2], low[2] - GROUND))
            row.append(shoes)
        samples.append(row)
    readings = np.asarray(samples)
    for i, owner in enumerate(names):
        xy, h = readings[:, i, :, :2], readings[:, i, :, 2]
        down = h < 0.0006
        if h.min() < 0.00015 or np.max(h.min(1)) > 0.00061 or np.min(h.max(0)) < 0.044:
            raise ValueError(f"{owner}: unsupported gait or a frozen foot")
        speed = np.linalg.norm(np.diff(xy, axis=0), axis=-1)
        drift = speed[down[1:] & down[:-1]].max()
        advance = xy[-1, :, 1] - xy[0, :, 1]
        if drift > 0.0003 or not (7.89 < advance.min() and advance.max() < 8.01):
            raise ValueError(f"{owner}: slipping sole or wrong travel {drift}, {advance}")
        if np.ptp(xy[6 * 48:13 * 48, :, 1], axis=0).max() > 0.0001:
            raise ValueError(f"{owner}: moving during the inspection")
        print(f"  {owner}: {advance.mean():.3f} m, grounded drift {drift * 1000:.3f} mm")
    print(f"  return: {count} poses, spear clearance in the grip {gap * 1000:.3f} mm")
