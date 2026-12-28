"""Reopen the actual transport and measure the exit, not the gait inputs."""

from itertools import pairwise

import numpy as np
from prop_contact import moving_meshes

HZ = 48
STILL = 8 * HZ


def plants(shoe, ticks, deck, ground, required):
    rows = []
    for tick in range(6 * HZ + 33, ticks):
        shoe.step(tick)
        point = shoe.points[shoe.points[:, 2].argmin()]
        rows.append((point[0], point[1], point[2]))
    path = np.array(rows)
    high, low = path[0], path[-1]
    if not 0 <= high[2] - deck < 0.0006 or not 0 <= low[2] - ground < 0.0006:
        raise ValueError(f"{shoe.name} is not supported on entry and exit")
    clearance = path[:, 2] - ground
    if clearance.min() < -0.00002:
        raise ValueError(f"Buried foot at {shoe.name}")
    touching = np.flatnonzero(clearance < 0.00067)
    if not len(touching):
        raise ValueError(f"No heel strike at {shoe.name}")
    supports = np.split(touching, np.flatnonzero(np.diff(touching) > 1) + 1)
    if len(supports) != required or min(map(len, supports)) < 12:
        raise ValueError(f"{shoe.name}: expected {required} plants including the first one, got {len(supports)}")
    centres = []
    for run in supports:
        if np.max(np.ptp(path[run, :2], axis=0)) > 0.00013:
            raise ValueError(f"{shoe.name}: sliding during support")
        centres.append(path[run[0], 1])
    if np.min(np.diff(centres)) < 0.373:
        raise ValueError(f"{shoe.name}: duplicated or reversed step")
    for tick in range(6 * HZ + 33, STILL + 1):
        shoe.step(tick)
        if np.max(np.abs(shoe.points[:, 2].min() - deck)) > 0.00065:
            raise ValueError(f"Passenger left before opening at {tick}/{HZ}")
    return low, 6 * HZ + 33 + touching[0]


def track_cameras(scene, parts, tracks):
    """Read the two recorded takes in DCC coordinates. Inspect both eyes
    at the intermission, never trace a fictitious cut between the two.
    """
    from book import BASIS
    from mathutils.bvhtree import BVHTree
    from movement import controller
    from replay_camera import takes
    from summit_cottage import FRONT

    pivots = {k["name"]: np.asarray(k["pivot"]) for k in tracks}
    ticks = 20 * HZ + 1
    flight, entrance = takes(scene)
    frames = 0
    for reel, start, end in ((flight, 0, STILL), (entrance, STILL, ticks - 1)):
        eyes = np.asarray(reel["samples"])[:, :3] @ BASIS
        if 2 * (len(eyes) - 1) != end - start:
            raise ValueError(f"Bad duration for {reel['note']}")
        crossings = []
        for a, b in pairwise(eyes):
            if a[1] <= FRONT < b[1] or b[1] <= FRONT < a[1]:
                crossing = a + (b - a) * ((FRONT - a[1]) / (b[1] - a[1]))
                crossings.append(crossing[0])
        if reel is entrance:
            if len(crossings) != 1 or not 2.617 < crossings[0] < 5.421 or eyes[0, 1] >= FRONT:
                raise ValueError(f"Camera did not follow Chen inside: {crossings}")
        elif crossings:
            raise ValueError("Camera entered the hut during flight")

        dense = np.empty((end - start + 1, 3))
        dense[::2] = eyes
        dense[1::2] = (eyes[1:] + eyes[:-1]) * 0.5
        # Every prop in the flight is rigid. Move the lens into each
        # part's local frame instead of rebuilding its BVH 962 times.
        for solid in parts.values():
            if solid.targets is not None:
                raise ValueError(f"Expected rigid motion on {solid.name}")
            world = dense @ BASIS.T
            if solid.motion is None:
                path = world
                travel = np.linalg.norm(np.diff(path, axis=0), axis=1)
            else:
                joint = controller(scene.objects[solid.name])
                pivot = pivots[joint]
                r, t = (v[start : end + 1] for v in solid.motion)
                path = np.einsum("ij,ijk->ik", world - t, r)
                # Runtime: linear motion relative to the hub plus a
                # constant angular velocity on each short SLERP arc.
                # Their summed speeds bound the local path length.
                radius = np.linalg.norm(path - pivot, axis=1)
                rel = world - (r @ pivot + t)
                travel = np.linalg.norm(np.diff(rel, axis=0), axis=1)
                trace = np.einsum("ijk,ijk->i", r[:-1], r[1:])
                angle = np.arccos(np.clip((trace - 1) * 0.5, -1.0, 1.0))
                travel += angle * np.maximum(radius[:-1], radius[1:])
            # Each endpoint covers the nearest half of an interval.
            buffer = 0.121 + 0.5 * np.maximum(np.r_[travel, 0.0], np.r_[0.0, travel])
            lo, hi = solid.rest.min(axis=0), solid.rest.max(axis=0)
            outside = np.maximum(lo - path, path - hi).max(axis=1)
            near = np.flatnonzero(outside <= buffer)
            if len(near):
                mesh = BVHTree.FromPolygons(solid.rest, solid.faces)
                for i in near:
                    if mesh.find_nearest(path[i], buffer[i])[0] is not None:
                        raise ValueError(f"Lens intersects {solid.name} at {start + i}/{HZ}")
        frames += len(dense)
    print(f"Summit: {frames} lens samples clear, one passage through the entrance")


def landing(scene):
    labels = ("Lin |", "Chen |", "Transport |", "Hut |", "Summit | granite saddle", "Lift rotor |", "Tail rotor |")
    from movement import rig

    motion = rig(scene)
    parts, ticks = moving_meshes(scene, lambda key: key.startswith(labels), motion=motion)
    if ticks != 20 * HZ + 1:
        raise ValueError("Flight and landing need one clock")
    track_cameras(scene, parts, motion["tracks"])
    hull = parts["Transport | fuselage"]
    skids = parts["Transport | skids"]
    door = parts["Transport | sliding hatch"]
    hut = parts["Hut | post and tie"]
    hill = parts["Summit | granite saddle and plateau"]
    people = [[item for key, item in parts.items() if key.startswith(name + " |")] for name in ("Lin", "Chen")]
    if hull.motion is None or hull.motion is not skids.motion or door.motion is None or door.motion is hull.motion:
        raise ValueError("Skids and sliding door are incorrectly attached")
    # Read back the floor and the horizontal load surface.
    for item in (door, hull, skids):
        item.step(STILL)
    base = skids.points.mean(axis=0)
    hit = hill.geometry.ray_cast(base + [0, 0, 0.5], (0, 0, -1), 1.1)[0]
    if hit is None:
        raise ValueError("Skids over empty space")
    level = hit.z
    near = skids.points[:, 2].min()
    if not 0 <= near - level < 0.00086:
        raise ValueError(f"Skid gap {near - level}")
    deck = hull.geometry.ray_cast((4.46, -3.12, level + 1.43), (0, 0, -1), 1.5)[0]
    if deck is None or not 0.18 < deck.z - level < 0.21:
        raise ValueError("Cannot stand inside the cabin")
    for label, count, inside in (("Lin", 12, False), ("Chen", None, True)):
        feet = []
        for side in (-1, 1):
            shoe = parts[f"{label} | leg {side} | shoe"]
            required = count if count is not None else (14 if side < 0 else 15)
            final, first = plants(shoe, ticks, deck.z, level, required)
            feet.append(first)
            if (8.97 < final[1] < 19.18) != inside:
                raise ValueError(f"{shoe.name}: missed the entrance")
            if hill.geometry.ray_cast(final, (0, 0, -1), 0.0007)[0] is None:
                raise ValueError(f"{shoe.name}: ends over empty space")
        if not 20 <= feet[0] - feet[1] <= 32:
            raise ValueError(f"{label} did not leave the deck one foot at a time: {feet}")

    run = []
    for tick in range(ticks):
        skids.step(tick)
        hull.step(tick)
        door.step(tick)
        run.append((skids.points[:, 2].min() - level, door.points[:, 0].mean() - hull.points[0, 0]))
    alt, hatch = np.array(run).T
    if alt[0] < 10 or np.min(alt) < 0 or np.ptp(alt[320:]) > 0.00003:
        raise ValueError("Lost flare or landing hold")
    if abs(hatch[STILL] - hatch[319] - 2.171) > 0.001 or np.ptp(hatch[STILL:]) > 0.0001:
        raise ValueError("Door moved while passengers were walking")
    # From the hover to clearing the boarding rails. Before the hover
    # the passengers and the parked door retain fixed relative poses.
    for tick in range(300, ticks):
        if tick <= 495:
            for part in (hull, skids, door):
                part.step(tick)
        for family in people:
            for item in family:
                item.step(tick)
                if tick <= 495 and any(item.crosses(prop) for prop in (hull, door, skids)):
                    raise ValueError(f"{item.name} caught the airframe at {tick}/{HZ}")
                if item.crosses(hut):
                    raise ValueError(f"{item.name} caught the doorway at {tick}/{HZ}")
        for first in people[0]:
            for second in people[1]:
                if first.crosses(second):
                    raise ValueError(f"{first.name} hits {second.name} at {tick}/{HZ}")
    print(f"Summit: {ticks} aircraft poses, skid {(near - level) * 1000:.3f} mm, 53 stationary foot contacts")
