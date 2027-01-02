"""Physical contacts and separate reactions on the black-cat rig."""

import numpy as np
from clearance import frames
from prop_contact import moving_meshes


def listening(scene, clip, base, *, elder):
    parts, count = moving_meshes(scene, lambda name: name.startswith("Baji | "), motion=clip)
    tracks = {row["name"]: row for row in clip["tracks"]}
    trunk = parts["Baji | four paws"]
    if count != 961 or trunk.motion is not None:
        raise ValueError("Unstable contact reference")
    # Use body coordinates: the two encounters have different headings.
    local = np.asarray([p.co for p in scene.objects[trunk.name].data.vertices])
    heights = []
    for a in (-1, 1):
        for b in (-1, 1):
            select = (local[:, 0]*a > 0) & (local[:, 1]*b > 0)
            heights.append(trunk.points[select, 2].min() - base)
    if min(heights) < .0001 or max(heights) > .00091:
        raise ValueError(f"Baji: four paw gaps {heights}")

    def trace(name, point):
        r, shift = frames(tracks[name])
        return r @ np.array(point) + shift

    gap = 0.
    for j in range(6):
        name = f"Baji | tail {j}"
        pt = tracks[name]["pivot"]
        now = trace(name, pt)
        previous = trace(f"Baji | tail {j-1}", pt) if j else pt
        gap = max(gap, float(np.linalg.norm(now - previous, axis=1).max()))
    if gap > .00017:
        raise ValueError(f"Baji: disconnected tail {gap}")
    tip = parts["Baji | tail fur 5"]
    r, shift = tip.motion
    positions = r @ tip.rest.mean(0) + shift
    if np.ptp(positions, axis=0).max() < .13 or positions[:, 1].min() <= base:
        raise ValueError("Baji: tail through floor or no reaction")
    if elder and np.ptp(positions[8*48:], axis=0).max() > .00001:
        raise ValueError("Baji: tail did not stop in front of the elder")

    # Convert to head space. A turn of the whole animal cannot count
    # towards the ear, jaw or eyelid articulation.
    head, _ = frames(tracks["Baji | look"])
    if np.ptp(head.reshape(count, 9), axis=0).max() < .53:
        raise ValueError("Baji: missed the change of gaze")
    for child, lower, upper in (
        ("twitch -1", .51, .73), ("twitch +1", .51, .73),
        ("lids +1 hinge", .73, .83), ("lids -1 hinge", .61, .73),
        ("answer", 0 if elder else .57, .003 if elder else .73),
    ):
        relative = head.transpose(0, 2, 1) @ frames(tracks["Baji | " + child])[0]
        deviation = relative @ relative[0].T
        swing = np.arccos(np.clip((deviation.trace(axis1=1, axis2=2) - 1)*.5, -1, 1))
        if not lower <= swing.max() < upper:
            raise ValueError(f"Baji: lost {child} movement ({swing.max():.4f})")
    print(f"  Baji: {count} samples, paws {min(heights)*1000:.3f}–{max(heights)*1000:.3f} mm, "
          f"tail error {gap*1000:.3f} mm")
