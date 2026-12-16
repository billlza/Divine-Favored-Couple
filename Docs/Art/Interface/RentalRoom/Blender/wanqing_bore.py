"""Closed bamboo tube with six rolled openings. Local +Z follows the tube, +X faces the fingers."""

import math
from itertools import pairwise
from typing import NamedTuple

import numpy as np

LENGTH = .505
STOPS = tuple(grip + step for grip in (.158, .254) for step in (-.021, 0., .021))
RADII = (.0034,) * 3 + (.003,) * 3
# The outer tangent must stay under the finger pad during the start of a lift.
BEVEL = .00007
SIDES = 64
# Reserve a rectangular window about each stop, then connect its edges to concentric rings.
HALF_COLUMNS = SIDES // 8
HALF_ROWS = 6
HALF_LENGTH = .0064
RIM_COUNT = 4 * (HALF_COLUMNS + HALF_ROWS)


class Surface(NamedTuple):
    vertices: np.ndarray
    faces: np.ndarray
    slots: np.ndarray
    uv: np.ndarray


def outer_radius(z):
    return np.interp(z, (0., .014, .065, .34, LENGTH), (.00875, .0102, .0091, .00865, .0082))


def _inner_radius(z):
    return np.interp(z, (0., .024, LENGTH), (.00645, .0064, .0064))


def _strip(a, b):
    """Connect corresponding rings once, reusing the vertices along the closing edge."""
    return np.column_stack((a, np.roll(a, -1), np.roll(b, -1), b))


def _grid(rows):
    side = np.roll(rows, -1, axis=1)
    return np.stack((rows[:-1], side[:-1], side[1:], rows[1:]), axis=-1)


def _wrap(vertices, faces):
    """Unroll along the back seam. End grain uses a planar chart."""
    z = vertices[:, 2]
    u = .5 + np.arctan2(vertices[:, 1], vertices[:, 0]) / math.tau
    chart = np.column_stack((u, (z - z.min()) / np.ptp(z)))[faces]
    around = chart[:, :, 0]
    around[(np.ptp(around, axis=1) > .5)[:, None] & (around < .5)] += 1.
    ends = np.ptp(z[faces], axis=1) < 1e-8
    diameter = 2 * np.linalg.norm(vertices[:, :2], axis=1).max()
    chart[ends] = .5 + vertices[faces[ends], :2] / diameter
    return chart


def _lathe(r, z, sides):
    theta = np.arange(sides) * (math.tau / sides) - math.pi
    x, y = r[:, None] * np.cos(theta), r[:, None] * np.sin(theta)
    return np.stack((x, y, np.broadcast_to(z[:, None], x.shape)), axis=-1)


def collar(profile, sides):
    """Revolve a closed meridian without duplicating the first row."""
    radius, z = np.array(profile).T
    vertices = _lathe(radius, z, sides).reshape(-1, 3)
    rows = np.arange(len(vertices)).reshape(-1, sides)
    faces = _grid(np.vstack((rows, rows[0]))).reshape(-1, 4)
    return Surface(vertices, faces, np.zeros(len(faces), dtype=np.int32), _wrap(vertices, faces))


def _stations():
    """Long spans need support between the rings. Never extend a hole edge into the next opening."""
    landmarks = (0., .00024, .014, .024, .065, .34, LENGTH - .00024, LENGTH)
    windows = [np.linspace(z - HALF_LENGTH, z + HALF_LENGTH, 2 * HALF_ROWS + 1) for z in STOPS]
    keys = np.unique(np.concatenate((landmarks, *windows)))
    intervals = np.ceil(np.diff(keys) / .0075).astype(int)
    segments = [np.linspace(a, b, steps, endpoint=False) for a, b, steps in zip(keys[:-1], keys[1:], intervals, strict=True)]
    return np.concatenate([*segments, [LENGTH]])


def _window(row):
    x, y = HALF_COLUMNS, HALF_ROWS
    # Walk counterclockwise in the unrolled chart, starting at the lower left.
    columns = np.r_[np.arange(-x, x), np.full(2 * y, x), np.arange(x, -x, -1), np.full(2 * y, -x)]
    rows = np.r_[np.full(2 * x, -y), np.arange(-y, y), np.full(2 * x, y), np.arange(y, -y, -1)]
    direction = np.column_stack((columns / x, rows / y))
    direction /= np.linalg.norm(direction, axis=1)[:, None]
    return row + rows, SIDES // 2 + columns, direction


def _lip(direction, centre, size, inside):
    """Round off the sharp edge in the axial section of the transverse opening."""
    angles = np.linspace(0., math.pi / 2, 4)[:, None]
    offset = size + BEVEL * (1 - np.sin(angles))
    y, z = offset * direction[:, 0], centre + offset * direction[:, 1]
    skin = _inner_radius(z) if inside else outer_radius(z)
    cut = BEVEL * (1 - np.cos(angles))
    x = np.sqrt(skin ** 2 - y ** 2) + (cut if inside else -cut)
    return np.stack((x, y, z), axis=-1)


def _blend(bounds, lip, radius):
    """Keep the support loops on the tapered cylinder, even near the corners of the patch."""
    rows = []
    for fraction in (.25, .5, .75):
        y, z = (bounds[:, 1:] * (1 - fraction) + lip[:, 1:] * fraction).T
        rows.append(np.column_stack((np.sqrt(radius(z) ** 2 - y ** 2), y, z)))
    return rows


def tube():
    z = _stations()
    skins = np.stack([_lathe(radius(z), z, SIDES) for radius in (outer_radius, _inner_radius)])
    vertices = [skins.reshape(-1, 3)]
    next_vertex = len(vertices[0])
    index = np.arange(next_vertex).reshape(skins.shape[:3])
    keep = np.ones((len(z) - 1, SIDES), dtype=bool)
    faces, slots, walls = [], [], []
    turn = np.linspace(.32, .68, RIM_COUNT + 1)

    def connect(a, b, interior=False):
        faces.append(_strip(a, b))
        slots.append(np.full(len(a), int(interior), dtype=np.int32))

    for centre, radius in zip(STOPS, RADII, strict=True):
        mid = int(np.argmin(abs(z - centre)))
        lo, hi = mid - HALF_ROWS, mid + HALF_ROWS
        if not np.allclose(z[[lo, hi]], [centre - HALF_LENGTH, centre + HALF_LENGTH], rtol=0, atol=1e-10):
            raise ValueError("Opening crosses a profile break")
        keep[lo:hi, SIDES // 2 - HALF_COLUMNS:SIDES // 2 + HALF_COLUMNS] = False
        row, col, direction = _window(mid)
        outer = _lip(direction, centre, radius, False)
        inner = _lip(direction, centre, radius, True)
        lead = _blend(skins[0, row, col], outer[0], outer_radius)
        trail = _blend(skins[1, row, col], inner[0], _inner_radius)
        barrel = np.linspace(outer[-1], inner[-1], 6)[1:-1]
        tunnel = np.concatenate((outer, barrel, inner[::-1]))
        patch = np.concatenate((lead, tunnel, trail[::-1]))
        ids = next_vertex + np.arange(len(patch) * RIM_COUNT).reshape(-1, RIM_COUNT)
        vertices.append(patch.reshape(-1, 3))
        next_vertex += patch.size // 3
        rings = np.vstack((index[0, row, col], ids, index[1, row, col]))
        # Unroll the wall about its own axis, including both quarter-rounds.
        # Axial distance avoids a pinched tangent where the direction of the cut turns.
        arc = np.linalg.norm(np.diff(tunnel, axis=0), axis=2).mean(axis=1)
        height = (centre + np.r_[0., np.cumsum(arc)]) / LENGTH
        start = len(lead) + 1
        for i, (a, b) in enumerate(pairwise(rings)):
            j = i - start
            if 0 <= j < len(arc):
                walls.append((len(faces), height[j], height[j + 1]))
            connect(a, b, j >= len(outer) - 1)

    for end in (0, -1):
        first, second = (0, 1) if end == -1 else (1, 0)
        connect(index[first, end], index[second, end])
    for side in (0, 1):
        sheet = _grid(index[side])[keep]
        faces.append(sheet[:, ::-1] if side else sheet)
        slots.append(np.full(len(sheet), side, dtype=np.int32))

    # Remove the unused lattice points inside the six cut-outs.
    used, inverse = np.unique(np.concatenate(faces), return_inverse=True)
    points = np.concatenate(vertices)[used]
    quads = inverse.reshape(-1, 4)
    uv = _wrap(points, quads)
    starts = np.cumsum([0, *map(len, faces)])
    for strip, low, high in walls:
        chart = uv[starts[strip]:starts[strip + 1]]
        chart[:, :, 0] = np.column_stack((turn[:-1], turn[1:], turn[1:], turn[:-1]))
        chart[:, :, 1] = (low, low, high, high)
    return Surface(points, quads, np.concatenate(slots), uv)


def contact_rims(vertices):
    """The tangent between the outside and each round-over is the actual stopping edge."""
    x, y, z = vertices.T
    surface = (x > 0) & (np.abs(np.hypot(x, y) - outer_radius(z)) < 2.e-7)
    rings = []
    for centre, radius in zip(STOPS, RADII, strict=True):
        on_edge = np.abs(np.hypot(y, z - centre) - (radius + BEVEL)) < 2.e-7
        ids = np.flatnonzero(surface & on_edge)
        if len(ids) != RIM_COUNT:
            raise ValueError(f"Incomplete finger hole at {centre} m")
        angle = np.sort(np.arctan2(z[ids] - centre, y[ids]))
        if np.diff(np.r_[angle, angle[0] + math.tau]).max() > .18:
            raise ValueError(f"Unmeasured arc at {centre} m")
        rings.append(ids)
    return rings


def verify_shell(vertices, faces, *, openings):
    """A closed tube is a torus. Each transverse opening adds another handle."""
    size = len(vertices)
    if not np.isfinite(vertices).all() or len(np.unique(vertices, axis=0)) != size:
        raise ValueError("Non-finite or coincident vertices in turned mesh")
    if faces.ndim != 2 or faces.shape[1] != 4 or not np.array_equal(np.unique(faces), np.arange(size)):
        raise ValueError("Incomplete quad lattice")
    start = faces.ravel().astype(np.int64)
    end = np.roll(faces, -1, axis=1).ravel()
    forward = np.sort(start * size + end)
    if (np.diff(forward) == 0).any() or not np.array_equal(forward, np.sort(end * size + start)):
        raise ValueError("Open or misoriented edge on turned mesh")
    if size - len(faces) != -2 * openings:
        raise ValueError("Unexpected number of openings in turned mesh")
    quads = vertices[faces].astype(np.float64)
    sides = np.roll(quads, -1, axis=1) - quads
    corners = np.cross(sides, np.roll(sides, -1, axis=1))
    if (np.einsum("ijk,ik->ij", corners, corners.mean(axis=1)) <= 0).any():
        raise ValueError("Inverted corner on turned mesh")
    # Both diagonals must be safe. The game and the authoring tool can choose different ones.
    side_lengths = np.square(sides).sum(axis=2)
    diagonal = np.square(sides + np.roll(sides, -1, axis=1)).sum(axis=2)
    longest = np.maximum(diagonal, np.maximum(side_lengths, np.roll(side_lengths, -1, axis=1)))
    if (longest > 24 * np.linalg.norm(corners, axis=2)).any():
        raise ValueError("Sliver triangle on turned mesh")
    volume = np.einsum("ijk,ijk->", corners[:, ::2], quads[:, ::2]) / 6
    if volume <= 0:
        raise ValueError("Inside-out turned mesh")
