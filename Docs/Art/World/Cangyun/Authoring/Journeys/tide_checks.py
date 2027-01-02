"""Footfall and lane occupancy for the two spiders, in world metres."""

import numpy as np
from mathutils import Vector
from prop_contact import moving_meshes
from tide_city import HUNTERS, STREET
from tide_spider import JOINTS, LIFT, PERIOD, STRIDE, joints, step


def pads(hunter, pieces):
    for side, k in JOINTS:
        lower = pieces[hunter.limb(side, k) + " | lower | armour"]
        if lower.motion is None:
            raise ValueError(f"Static ankle on {lower.name}")
        foot = joints(side, k, hunter.offset / 24)[-1] + Vector(hunter.base)
        lower.step(0)
        ring = np.flatnonzero(np.abs(np.linalg.norm(lower.points - foot, axis=1) - 0.023) < 0.00003)
        if len(ring) < 24:
            raise ValueError(f"Missing foot pad on {lower.name}")
        yield side, k, lower, ring


def verify_tide(scene, clip):
    def match(name):
        return name == "Tide | service road" or any(name.startswith(h.label) for h in HUNTERS)

    meshes, count = moving_meshes(scene, match, motion=clip)
    road = meshes["Tide | service road"]
    if count != 961 or len(meshes) != 35:
        raise ValueError("Incomplete crossing")
    for hunter in HUNTERS:
        legs = list(pads(hunter, meshes))
        armour = meshes[hunter.label + " | plated shell"]
        track = []
        gaps = []
        planted = []
        for tick in range(count):
            armour.step(tick)
            sample = []
            at_rest = []
            for side, k, lower, ring in legs:
                lower.step(tick)
                # Compute from the reopened mesh. No joint or animated
                # proxy can substitute for the lowest point of the toe.
                toe = lower.points[ring].mean(0)
                bottom = lower.points[lower.points[:, 2].argmin()]
                ground = road.geometry.ray_cast(bottom + [0, 0, 0.1], (0, 0, -1), 0.44)[0]
                if ground is None or abs(ground.z - STREET) > 0.0001:
                    raise ValueError(f"No clear asphalt under {lower.name} at {tick}/48")
                gap = bottom[2] - ground.z
                t = tick / 48 + hunter.offset / 24
                _, height = step(side, k, t)
                if gap <= 0.0001 or (height < 1.0e-8 and gap > 0.002):
                    raise ValueError(f"Bad contact on {lower.name} at {tick}/48: {gap}")
                if tick % 2 == 0:
                    target = np.asarray(joints(side, k, t)[-1]) + hunter.base
                    if np.linalg.norm(toe - target) > 0.00002:
                        raise ValueError(f"Lost ankle hinge at {tick}/48")
                gaps.append(gap)
                sample.append(toe)
                at_rest.append(height < 1.0e-8)
            track.append(sample)
            planted.append(at_rest)
        path = np.asarray(track)
        stance = np.asarray(planted)
        slip = np.linalg.norm(np.diff(path, axis=0), axis=-1)[stance[1:] & stance[:-1]]
        travel = path[0, :, 1] - path[-1, :, 1]
        if (
            min(stance.sum(1)) < 4
            or slip.max() > 0.00019
            or not np.allclose(travel, 20 / PERIOD * STRIDE, rtol=0, atol=0.00002)
            or np.max(abs(path[:, :, 0] - hunter.base[0])) > 2.0
            or np.min(np.ptp(path[:, :, 2], axis=0)) < LIFT - 0.003
        ):
            raise ValueError(f"{hunter.label}: slipping, incomplete or crossed path")
        print(
            f"  {hunter.label}: {count} samples x 8 feet; {travel.mean():.3f} m, "
            f"slip <= {slip.max() * 1000:.3f} mm, lowest gap {min(gaps) * 1000:.3f} mm"
        )
