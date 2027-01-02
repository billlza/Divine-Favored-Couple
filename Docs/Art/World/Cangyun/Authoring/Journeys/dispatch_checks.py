"""Check the moving contacts before relying on the tracked inspection views."""

import numpy as np
from book import BASIS
from dispatch_cast import BLADE, RIDER, SLIP
from procession import SECTIONS
from prop_contact import bind_exported_pair, moving_meshes


def transmission(scene, clip, manifest):
    actors, count = moving_meshes(
        scene, lambda key: key in (BLADE, SLIP) or key.startswith(RIDER + " | "), motion=clip
    )
    sword, slip = actors.pop(BLADE), actors.pop(SLIP)
    palm = actors[RIDER + " | arm +1 | palm"]
    boots = [actors[RIDER + " | boot " + s] for s in ("-1", "1")]
    if count != 961 or sword.motion is None or palm.motion is None or palm.motion is not slip.motion:
        raise ValueError("Unbound rider or voice slip")
    bind_exported_pair(scene, actors[RIDER + " | hem and shoes"], manifest["cloth"], count, ("Gather", "Settle"))
    bind_exported_pair(scene, actors[RIDER + " | visage"], manifest["expression"], count, ("Speak", "Resolve"))
    grip = min(slip.geometry.find_nearest(p)[3] for p in palm.points)
    if not 0.0001 < grip < 0.0009:
        raise ValueError(f"Voice slip not seated in the palm: {grip}")

    # Track the same contact points through both banks. Checking only the
    # closest surface at each frame would let the boots slide down the blade.
    contact = []
    for boot in boots:
        distances = [sword.geometry.find_nearest(p)[3] for p in boot.points]
        ids = np.flatnonzero(np.asarray(distances) < 0.00123)
        if len(ids) != SECTIONS or np.ptp(boot.points[ids, 1]) < 0.24:
            raise ValueError(f"{boot.name}: incomplete heel-to-toe support ({len(ids)})")
        contact.append(ids)
    rotation, shift = sword.motion
    support = np.vstack([boot.rest[ids] for boot, ids in zip(boots, contact, strict=True)])
    path = []
    clearance = []
    for tick in range(count):
        sword.step(tick)
        slip.step(tick)
        for name, mesh in actors.items():
            mesh.step(tick)
            if slip.crosses(mesh) or sword.crosses(mesh):
                raise ValueError(f"{name} crossed a carried prop at {tick}/48")
        path.append(sword.points.mean(0))
        sole = np.vstack([boot.points[ids] for boot, ids in zip(boots, contact, strict=True)])
        local = (sole @ BASIS.T - shift[tick]) @ rotation[tick]
        if np.linalg.norm(local - support, axis=1).max() > 0.00012:
            raise ValueError(f"Sole slipped along the blade at {tick}/48")
        clearance.append([sword.geometry.find_nearest(v)[3] for v in sole])
    heights = np.asarray(clearance)
    travel = np.asarray(path)
    if (heights.min() < 0.0002 or heights.max() > 0.00123 or np.ptp(heights, axis=0).max() > 0.0001
            or np.min(np.diff(travel[:, 1])) < 0.013 or np.ptp(travel[:, 1]) < 94
            or travel[:, 2].min() < 30):
        raise ValueError(f"Flight or contact interrupted: {heights.min()}, {heights.max()}")
    print(f"  City flight: {count} poses, slip {grip * 1000:.3f} mm, "
          f"blade clearance {heights.min() * 1000:.3f}–{heights.max() * 1000:.3f} mm")
