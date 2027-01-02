"""The knuckle sound belongs to the first fully clenched pose."""

import numpy as np
from prop_contact import bind_exported_pair, moving_meshes
from wrist_checks import check_wrists


def closing(scene, clip, manifest):
    hand = "Chen | sleeve +1 | palm"
    face = "Chen | visage"
    actors, count = moving_meshes(scene, lambda key: key.startswith("Chen"), motion=clip)
    if count != 961:
        raise ValueError("Missing frames in the seven-day retreat")
    grip = np.asarray(manifest["grip"]["weights"])
    full = np.flatnonzero(grip[:, 1] >= 0.99999)
    if not np.array_equal(full, np.arange(270, 307)) or grip[:229].any() or grip[342:].any():
        raise ValueError("Finger rest, knuckle contact or release has moved")
    bind_exported_pair(scene, actors[hand], manifest["grip"], count, ("Curl", "Clench"))
    bind_exported_pair(scene, actors[face], manifest["expression"], count, ("Speak", "Resolve"))
    palm = actors.pop(hand)
    angle = check_wrists(clip, palm, "Chen", forearm="forearm | axis")
    if angle > 25:
        raise ValueError(f"Knuckles turn away from the rising forearm: {angle:.1f} degrees")
    print(f"  Closing hand: peak deflection {angle:.2f} degrees")
    run = []
    for tick in range(count):
        palm.step(tick)
        for name, mesh in actors.items():
            if name.startswith("Chen | sleeve +1"):
                continue
            mesh.step(tick)
            if palm.crosses(mesh):
                raise ValueError(f"Fingers crossed {name} at {tick}/48")
        run.append(palm.points.mean(0))
    if min(p[2] for p in run[540:613]) - run[0][2] < 0.41 or np.linalg.norm(np.diff(run, axis=0), axis=1).max() > .027:
        raise ValueError("The wrist failed to rise smoothly before the fingers closed")
    print(f"  Seven days: {count} poses, fingers close at frame {full[0]} and hold through {full[-1]}")
