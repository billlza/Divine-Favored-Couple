"""Validate the two explanatory performances in the exported game coordinates.

The outer manifest verifier already checks the number and shape of the
samples. These checks relate separately drawn objects on the shared clock.
"""

from math import isclose

import numpy as np


def frame_distance(view, points):
    """Return signed-perspective distances to the centre at 16:10.
    Points behind the lens have no valid projection. 1 is the frame edge.
    """
    axis = view[:, 3:6] - view[:, :3]
    axis /= np.linalg.norm(axis, axis=1, keepdims=True)
    right = np.cross(axis, [0, 1, 0])
    right /= np.linalg.norm(right, axis=1, keepdims=True)
    lift = np.cross(right, axis)
    delta = points - view[:, :3]
    depth = np.sum(delta * axis, axis=1)
    scale = depth * np.tan(np.radians(view[:, 6]) * 0.5)
    offset = np.maximum(abs(np.sum(delta * right, axis=1)) / 1.6, abs(np.sum(delta * lift, axis=1)))
    return np.divide(offset, scale, out=np.full_like(depth, np.inf), where=depth > 0.1)


def origins(track):
    return np.asarray(track["samples"])[:, :3] + np.asarray(track["pivot"])


def named(clip, prefix, expected):
    group = {v["name"][len(prefix) :]: v for v in clip["tracks"] if v["name"].startswith(prefix)}
    if group.keys() != set(expected):
        raise ValueError(f"{prefix}: expected {sorted(expected)}, got {sorted(group)}")
    return group


def intervals(tracks):
    result = []
    for track in tracks:
        if "appearance" not in track:
            raise ValueError(f"Missing visibility interval on {track['name']}")
        result.append(track["appearance"])
    return np.asarray(result)


def check_edge(clip):
    fps = clip["fps"]
    blade = origins(named(clip, "Abyss | ", ("recoil",))["recoil"])
    if np.ptp(blade[: 9 * fps, 1]) < 0.26 or np.max(np.ptp(blade[9 * fps :], axis=0)) > 0.0001:
        raise ValueError("The recoil must settle before the second view")
    ghosts = named(clip, "Backwash | turn ", [f"{i:02}" for i in range(9)])
    waves = [ghosts[name] for name in sorted(ghosts)]
    timing = intervals(waves)
    if np.min(np.diff(timing[:, 0])) < 0.075 or timing[-1, 3] > 9:
        raise ValueError("The strokes of the backlash must be staggered")
    for track, (_, start, end, _) in zip(waves, timing, strict=True):
        height = origins(track)[:, 1] - blade[:, 1]
        if not (height[round(start * fps)] < -0.5 and height[round(end * fps)] > 0.11):
            raise ValueError(f"{track['name']}: did not travel up the blade")
    roots = named(clip, "Roots | light ", list("0123"))
    lights = [roots[k] for k in sorted(roots)]
    timing = intervals(lights)
    if timing[0, 0] < 9 or (timing[1:, 0] <= timing[:-1, 1]).any() or (timing[:, 2:] != 18).any():
        raise ValueError("All four roots must remain visible after appearing in turn")
    points = np.array([origins(track) for track in lights])
    if (points[:, -1, 1] - points[:, 0, 1] < 0.27).any():
        raise ValueError("A light failed to rise from its setting")
    # The western socket nearest the visitor represents the missing water root.
    bearings = np.pi + np.arange(-4, 0) * np.pi * 0.4
    expected = [4.81, -22.271] + 1.341 * np.column_stack((np.cos(bearings), -np.sin(bearings)))
    if not np.allclose(points[:, -1][:, [0, 2]], expected, atol=0.001, rtol=0):
        raise ValueError("The western setting must stay empty")


def check_flow(clip):
    fps = clip["fps"]
    dragon = named(clip, "Golden dragon | ", ("coil", "turn", "breath", "whisker 1", "whisker -1"))
    coils = origins(dragon["coil"])
    if np.max(np.ptp(coils[: 7 * fps + 1], axis=0)) > 0.0001 or np.ptp(coils[:, 1]) < 0.2:
        raise ValueError("The spirit must lift only after the order has been read")
    pulses = named(
        clip,
        "Pulse | ",
        [f"{part} {i}.{j}" for part in ("draw", "release") for i in range(5) for j in range(2)],
    )
    veins = named(clip, "Meridian | ", [f"{part} {i}" for part in ("draw", "release") for i in range(5)])
    bases = np.array([v["pivot"] for v in veins.values()])
    if not np.allclose(bases, bases[0], atol=0.0001, rtol=0):
        raise ValueError("Displaced meridian")
    centre = bases[0]
    for i in range(5):
        previous_end = 0
        for j in range(2):
            draw, release = (pulses[f"{p} {i}.{j}"] for p in ("draw", "release"))
            incoming, outgoing = intervals((draw, release))
            if incoming[0] < max(7, previous_end) or not isclose(incoming[3], outgoing[0], abs_tol=0.0001):
                raise ValueError("Cold and warm pulses must share their instant of contact")
            previous_end = outgoing[0]
            contact = round(incoming[3] * fps)
            start = origins(draw)
            end = origins(release)
            if not np.allclose([start[contact], end[contact]], centre, atol=0.00015, rtol=0):
                raise ValueError(f"Pulse {i}.{j} missed the pearl")
            if start[0, 1] > centre[1] - 1 or np.linalg.norm(end[-1] - centre) < 1.1:
                raise ValueError(f"Incomplete circulation along channel {i}")
