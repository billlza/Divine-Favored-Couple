"""Eyebrows and eyelashes as hair curves grown from the head's own landmarks."""
import math
from dataclasses import dataclass

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from . import ict, strands
from .ease import smoothstep
from .paths import require

L = ict.LANDMARKS_68
UP = np.array([0.0, 0.0, 1.0])
BACK = Vector((0.0, 1.0, 0.0))


@dataclass(frozen=True)
class BrowStyle:
    """A soft, thin, nearly straight brow, low on its ridge: in both paintings the fringe all but hides it. Metres at life size."""
    start: float = 0.0035                        # inner end, outward of the innermost brow landmark
    stop: float = -0.0035                        # tail, outward of the outermost brow landmark
    drops: tuple = (0.0045, 0.0075, 0.0045)      # centre line below the top of the ridge: inner end, arch, tail
    arch: float = 0.60                           # where the arch sits along the brow
    thickness: float = 1.00
    count: int = 600


class SkinSurface:
    """Closest point and outward normal on the posed skin."""

    def __init__(self, model, points):
        triangles = ict.skin_triangles(model)
        self.tree = BVHTree.FromPolygons([Vector(p) for p in points], [tuple(int(i) for i in t) for t in triangles], all_triangles=True)

    def project(self, queries):
        locations, normals = np.empty((len(queries), 3)), np.empty((len(queries), 3))
        for row, query in enumerate(queries):
            location, normal, _, _ = self.tree.find_nearest(Vector(query))
            require(location is not None, "Skin projection found nothing")
            locations[row], normals[row] = location, normal
        return locations, normals

    def from_front(self, x, z):
        """First skin point met by rays travelling back into the face at ``x``, ``z``."""
        locations = np.empty((len(x), 3))
        for row, (across, height) in enumerate(zip(x, z)):
            location, _, _, _ = self.tree.ray_cast(Vector((across, -1.0, height)), BACK)
            require(location is not None, "A ray from the front missed the face")
            locations[row] = location
        return locations


def _resample(points, count):
    """Evenly spaced samples along a polyline, and the unit tangent at each."""
    segment = np.linalg.norm(np.diff(points, axis=0), axis=1)
    arc = np.concatenate([[0.0], np.cumsum(segment)])
    at = np.linspace(0.0, arc[-1], count)
    samples = np.stack([np.interp(at, arc, points[:, axis]) for axis in range(3)], axis=1)
    tangent = np.gradient(samples, axis=0)
    return samples, tangent / np.linalg.norm(tangent, axis=1, keepdims=True)


def _brow_line(points, surface, scale, side, style):
    """Centre line of one brow on the skin, inner end first.

    The brow landmarks mark the top of the ridge the brow grows on, and move with it when the face frowns or is
    surprised; the hair lies a few millimetres below them.
    """
    sign = 1.0 if side == "L" else -1.0
    ridge = points[[L[index] for index in (range(22, 27) if side == "L" else range(21, 16, -1))]]
    across = sign * ridge[:, 0]
    require(bool((np.diff(across) > 0.0).all()), f"The {side} brow landmarks do not run outward")
    top = np.polynomial.Polynomial.fit(across, ridge[:, 2], 3)
    along = np.linspace(0.0, 1.0, 48)
    outward = np.linspace(across[0] + style.start * scale, across[-1] + style.stop * scale, len(along))
    first, most, last = style.drops
    drop = np.where(
        along < style.arch,
        first + (most - first) * smoothstep(along, 0.0, style.arch),
        most + (last - most) * smoothstep(along, style.arch, 1.0),
    )
    return surface.from_front(sign * outward, top(outward) - drop * scale)


def brows(points, surface, scale, rng, style=BrowStyle()):
    """Strands of both brows. Returns (S, P, 3) positions and (P,) radii."""
    result = []
    count = style.count
    for side in ("L", "R"):
        line, tangent = _resample(_brow_line(points, surface, scale, side, style), 64)
        line, normal = surface.project(line)
        across = np.cross(normal, tangent)
        across *= np.sign(across[:, 2:3])
        across /= np.linalg.norm(across, axis=1, keepdims=True)

        u = rng.uniform(0.0, 1.0, count * 3)
        half = style.thickness * scale * 0.001 * (1.9 + 1.3 * smoothstep(u, 0.0, 0.14)) * (1.0 - 0.80 * smoothstep(u, 0.52, 1.0))
        keep = rng.uniform(0.0, half.max(), len(u)) < half
        u, half = u[keep][:count], half[keep][:count]
        v = rng.uniform(-1.0, 1.0, len(u))
        v = np.sign(v) * np.abs(v) ** 1.25
        at = u * (len(line) - 1)
        low = np.floor(at).astype(int).clip(0, len(line) - 2)
        frac = (at - low)[:, None]

        def along(values):
            return values[low] * (1.0 - frac) + values[low + 1] * frac

        roots, normals = surface.project(along(line) + (v * half)[:, None] * along(across))
        t_dir, a_dir = along(tangent), along(across)
        # Hairs stand up at the inner end, lie along the brow in the middle and meet in a ridge at the tail.
        angle = np.radians(
            (38.0 - 150.0 * u) * (1.0 - smoothstep(u, 0.05, 0.20))
            + (20.0 - 30.0 * v) * smoothstep(u, 0.05, 0.20) * (1.0 - smoothstep(u, 0.70, 0.95))
            + (-10.0 - 6.0 * v) * smoothstep(u, 0.70, 0.95)
            + rng.normal(0.0, 9.0, len(u))
        )
        heading = np.cos(angle)[:, None] * t_dir + np.sin(angle)[:, None] * a_dir
        heading -= (heading * normals).sum(axis=1, keepdims=True) * normals
        heading /= np.linalg.norm(heading, axis=1, keepdims=True)
        lengths = scale * 0.001 * (6.6 - 2.4 * smoothstep(u, 0.6, 1.0)) * rng.uniform(0.75, 1.2, len(u))

        def bend(t, start, normals=normals):
            tilt = math.radians(26.0) * (1.0 - t) ** 1.5 - math.radians(5.0) * t
            return math.cos(tilt) * start + math.sin(tilt) * normals

        result.append(strands.polyline(roots + 0.00008 * normals, heading, lengths, bend, points=7))
    return np.concatenate(result), strands.taper(0.000032 * scale, 0.000010 * scale, 7)


def _lash_lines(model, points, side):
    """Root polylines of the upper and lower lid margins of ``points``, each from the inner corner out: on each lid, the
    mean of the roots of its lash cards (``ict.lash_rows``)."""
    upper, lower = ict.lash_rows(model, side)
    return points[upper].mean(axis=0), points[lower].mean(axis=0)


def lashes(model, points, scale, rng, upper_count=500, lower_count=60):
    """Strands of the lash rows: ``{"upper": (positions, radii), "lower": (positions, radii)}``."""
    rows = {"upper": [], "lower": []}
    for side, sign in (("L", 1.0), ("R", -1.0)):
        upper, lower = _lash_lines(model, points, side)
        for line, count, row in ((upper, upper_count, "upper"), (lower, lower_count, "lower")):
            samples, _ = _resample(line, 200)
            s = np.sort(rng.uniform(0.05 if row == "upper" else 0.18, 0.97, count))
            roots = samples[(s * 199).astype(int)].copy()
            fan = np.radians(-18.0 + 66.0 * s + rng.normal(0.0, 5.0, count)) * sign
            horizontal = np.stack([np.sin(fan), -np.cos(fan), np.zeros(count)], axis=1)
            if row == "upper":
                # Three staggered rows, a fraction of a millimetre apart along the lid margin's depth.
                roots[:, 1] -= scale * 0.0004 * rng.integers(0, 3, count)
                # Short, fine and dense, so that from the front they read as one soft dark line along the lid, as in
                # both paintings; longest about three fifths of the way out and still long at the outer corner.
                lengths = (scale * 0.001 * (3.8 + 2.8 * np.sin(np.pi * np.clip(s * 0.62 + 0.12, 0, 1)) ** 1.3)
                           * rng.uniform(0.8, 1.1, count))
                first, last, clump = np.radians(-8.0), np.radians(40.0), 3
            else:
                # The lower lashes barely show in the paintings.
                lengths = scale * 0.001 * (1.6 + 1.4 * np.sin(np.pi * s) ** 1.2) * rng.uniform(0.8, 1.1, count)
                first, last, clump = np.radians(-10.0), np.radians(-42.0), 2

            def bend(t, start, first=first, last=last):
                elevation = first + (last - first) * t ** 0.85
                return math.cos(elevation) * start + math.sin(elevation) * UP

            fibres = strands.polyline(roots, horizontal, lengths, bend, points=8)
            groups = np.arange(count) // clump
            tips = fibres[:, -1].copy()
            for group in np.unique(groups):
                members = groups == group
                tips[members] = 0.45 * tips[members] + 0.55 * tips[members].mean(axis=0)
            pull = np.linspace(0.0, 1.0, 8)[None, :, None] ** 2
            fibres += pull * (tips - fibres[:, -1])[:, None, :]
            rows[row].append(fibres)
    return {
        # As fine as real lashes: the liner under them draws the edge of the lid, and with lashes thick enough to draw
        # it themselves the third gate's eyes looked heavy and doll-like beside both paintings.
        "upper": (np.concatenate(rows["upper"]), strands.taper(0.000075 * scale, 0.000018 * scale, 8)),
        "lower": (np.concatenate(rows["lower"]), strands.taper(0.000040 * scale, 0.000010 * scale, 8)),
    }
