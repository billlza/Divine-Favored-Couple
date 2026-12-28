"""Checks in the coordinate system of the app's decoded performances."""

import numpy as np

from vision_checks import named, origins


def dialogue(doc, participants, pause, finish, *, companion_first=False):
    """No overlapping lip channels during the shift to a second speaker."""
    clip = doc["motion"]
    fps = clip["fps"]
    limits = []
    fields = ("expression", "companionExpression")
    for field, name in zip(fields[::-1] if companion_first else fields, participants, strict=True):
        binding = doc[field]
        if clip["tracks"][binding["track"]]["name"] != name + " | expression":
            raise ValueError("Speech was assigned to the wrong portrait")
        active = np.flatnonzero(np.max(np.asarray(binding["weights"]), axis=1) > 0.005)
        if len(active) < fps or active[0] <= 0 or active[-1] >= finish * fps:
            raise ValueError(f"Incomplete speech performance for {name}")
        limits.append((active[0], active[-1]))
    if not limits[0][1] < pause * fps < limits[1][0]:
        raise ValueError("Speech carried across the pause")


def hearing(doc):
    clip = doc["motion"]
    dialogue(doc, ("Yuyao", "Yuning"), 8, 15)
    tracks = {row["name"]: row for row in clip["tracks"]}
    fixed = tracks["Yuning | knees"], tracks["Yuyao | soles"]
    if any(np.max(np.ptp(s["samples"], axis=0)) > 0.00001 for s in fixed):
        raise ValueError("The listener or recipient of the report slid")
    difference = fixed[1]["pivot"][1] - fixed[0]["pivot"][1]
    if not 0.487 < difference < 0.495:
        raise ValueError("The witness no longer kneels")
    fps = clip["fps"]
    for side in ("+1", "-1"):
        p = origins(tracks[f"Yuning | arm {side} | wrist"])[:, 1]
        if np.max(p[8 * fps : 11 * fps]) - p[-1] < 0.13:
            raise ValueError("The hands do not settle after the answer")
    tremor = np.asarray(tracks["Yuning | chest"]["samples"])[3 * fps : 7 * fps, 3:7]
    if np.max(np.ptp(tremor, axis=0)) < 0.009:
        raise ValueError("Missing tremor during the question")


def heirloom(doc):
    clip = doc["motion"]
    dialogue(doc, ("Visitor", "Tokugawa"), 9.5, 20)
    parts = named(clip, "Ward | shard ", [f"{j:02}" for j in range(11)])
    positions = np.array([origins(parts[name]) for name in sorted(parts)])
    fps = clip["fps"]
    before = round(10.875 * fps)
    after = round(11.625 * fps)
    if (
        np.max(np.ptp(positions[:, : before + 1], axis=1)) > 0.00001
        or np.max(np.ptp(positions[:, after:], axis=1)) > 0.00001
    ):
        raise ValueError("The ward moved outside its impact")
    start, finish = positions[:, before], positions[:, after]
    if np.max(np.abs(start[:, 1] - finish[:, 1])) > 0.0001:
        raise ValueError("Final support under the plate changed")
    travel = finish - start
    if (
        np.min(np.linalg.norm(travel, axis=1)) < 0.12
        or np.min(np.max(positions[:, :, 1], axis=1) - start[:, 1]) < 0.033
    ):
        raise ValueError("A metal fragment failed to separate")
    if np.min(np.sum((start - start.mean(axis=0)) * travel, axis=1)) <= 0.01:
        raise ValueError("A fragment turned back into the central aperture")
