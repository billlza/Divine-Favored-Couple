"""Continuous lengthwise grain on elliptical laths, round stakes and hollow cut reeds."""

import math

import numpy as np
from landscape import mesh_object, vertex_tint
from pingxi_wicker import SPAN, TINT, UV

SIDES = 8
ANGLE = np.arange(SIDES) * (math.tau / SIDES)
CIRCLE = np.column_stack((np.cos(ANGLE), np.sin(ANGLE)))


def rings(path, first, second):
    """The cross product of the two radius vectors points along the stem."""
    path = np.asarray(path)
    return (path[:, None, :] + np.cos(ANGLE)[:, None] * np.broadcast_to(first, path.shape)[:, None, :]
            + np.sin(ANGLE)[:, None] * np.broadcast_to(second, path.shape)[:, None, :])


class Stems:
    """Keep a separate, capped mesh island for each length. Only the UVs split at the seam."""

    def __init__(self, seed):
        self.vertices = []
        self.faces = []
        self.smooth = []
        self.charts = []
        self.dyes = []
        self.rng = np.random.default_rng(seed)

    def add(self, sections, colour, *, cut=False):
        n = len(sections)
        if n < (4 if cut else 2) or sections.shape != (n, SIDES, 3) or not np.isfinite(sections).all():
            raise ValueError("Missing or invalid cross section in the wickerwork")
        # Each circumference covers exactly one repeat. Use a common arc scale at
        # every ring so the veins follow the taper instead of drifting at the seam.
        perimeter = np.linalg.norm(np.roll(sections, -1, axis=1) - sections, axis=2).mean(axis=0)
        step = np.linalg.norm(np.diff(sections, axis=0), axis=2).mean(axis=1)
        if perimeter.min() <= 0 or step.min() <= 0:
            raise ValueError("Collapsed wicker cross section")
        offset = self.rng.random(2) * SPAN[:2]
        u = SPAN[0] * np.r_[0., np.cumsum(perimeter)] / perimeter.sum()
        v = np.r_[0., np.cumsum(step)]
        chart = np.stack(np.meshgrid(u, v), axis=-1) + offset
        self.charts.append(np.stack((chart[:-1, :-1], chart[:-1, 1:], chart[1:, 1:], chart[1:, :-1]), axis=2).reshape(-1, 2))

        ids = np.arange(n * SIDES).reshape(n, SIDES) + len(self.vertices)
        self.vertices.extend(sections.reshape(-1, 3))
        self.dyes.append(np.broadcast_to(colour, sections.shape).reshape(-1, 3))
        edge = np.roll(ids, -1, axis=1)
        walls = np.stack((ids[:-1], edge[:-1], edge[1:], ids[1:]), axis=2)
        self.faces.extend(walls.reshape(-1, 4).tolist())
        soft = np.ones((n - 1, SIDES), dtype=bool)
        if cut:
            # The penultimate span is the cut annulus between outer skin and pith.
            soft[-2] = False
        self.smooth.extend(soft.ravel())
        for row, order in ((0, slice(None, None, -1)), (-1, slice(None))):
            self.faces.append(ids[row, order].tolist())
            self.smooth.append(False)
            radius = np.linalg.norm(sections[row] - sections[row].mean(axis=0), axis=1).mean()
            self.charts.append(CIRCLE[order] * radius + offset)

    def emit(self, label, collection, material, role):
        obj = mesh_object(label, self.vertices, self.faces, collection, material, role)
        obj.data.polygons.foreach_set("use_smooth", np.asarray(self.smooth, dtype=bool))
        obj.data.uv_layers.new(name=UV).uv.foreach_set("vector", np.concatenate(self.charts).astype(np.float32).ravel())
        vertex_tint(obj, np.concatenate(self.dyes), TINT)
        return obj


def wrap_cords(target, material, winding, label, role):
    """Continue the grain through the seam of two turns of three-ply cord."""
    sides = winding.sides
    plies = 6
    rings = np.asarray(winding.vertices).reshape(plies, -1, sides, 3)
    faces = np.asarray(winding.faces).reshape(plies, -1, sides, 4)
    if faces.shape[:3] != rings.shape[:3]:
        raise ValueError(f"Open length in {label}")
    centres = rings.mean(axis=2)
    steps = np.linalg.norm(np.roll(centres, -1, axis=1) - centres, axis=2)
    if np.min(steps) <= 0:
        raise ValueError(f"Degenerate section in {label}")
    distance = np.cumsum(np.column_stack((np.zeros(plies), steps)), axis=1)
    fraction = distance / distance[:, -1:]
    periods = np.maximum(1., np.rint(distance[:, -1:] / SPAN[1]))

    # Parallel transport can meet a different corner of the first section.
    # Spread the residual turn over the whole ply, keeping the seam periodic.
    match = faces[:, -1, 0, 3] % sides
    turn = (match + sides // 2) % sides - sides // 2
    u = np.arange(sides + 1) / sides + (fraction * turn[:, None] / sides)[:, :, None]
    v = (fraction * periods)[:, :, None]
    chart = np.stack(np.broadcast_arrays(u * SPAN[0], v * SPAN[1]), axis=-1)
    loops = np.stack((chart[:, :-1, :-1], chart[:, :-1, 1:], chart[:, 1:, 1:], chart[:, 1:, :-1]), axis=3)
    obj = mesh_object(label, winding.vertices, winding.faces, target, material, role)
    obj.data.polygons.foreach_set("use_smooth", np.ones(len(winding.faces), dtype=bool))
    obj.data.uv_layers.new(name=UV).uv.foreach_set("vector", loops.astype(np.float32).ravel())
    shades = np.array([.97, .65, 1.18, .78, 1.04, .66])[:, None, None, None] * (.146, .091, .053)
    vertex_tint(obj, np.broadcast_to(shades, rings.shape).reshape(-1, 3), TINT)
