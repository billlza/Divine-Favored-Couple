"""The hero's figure: her head and the generator's body joined at the neck into one surface.

``neck.fit`` sets the head on the generator's neck, and ``neck.cut`` takes the generator's head and neck away and leaves
the body open along a ring of its edges, the edge, a row of quads below where the head's open loop lies. The two necks
do not coincide: the fit leaves the loop up to about 8 mm off the generator's surface, and a bridge laid across the gap
as it is creases where it meets the head and where it meets the body (journal, 2026-11-22, section 84). So the join is
made on the generator's own surface, in three steps:

- ``Strip`` is that surface over the neck: the generator's quads from the edge up, ROWS rows of as many vertices as the
  edge has, column by column, each quad split into four triangles about its centre so that the surface is as symmetric
  as the body. A point on it has grid coordinates: its column, from 0 at the front of the midline round towards the
  subject's left to the edge's count back at the front, the back of the midline halfway; and its row, 0 on the edge, 1
  on the ring the cut takes away and so on up. ``locate`` finds a point's; ``at`` gives the point at grid coordinates
  and its UV there on one side of the midline, along which the body's UV map may be cut.
- ``blend`` moves the head's last rings onto the strip: the loop all the way and each ring above it less (``falloff``),
  so that the head's neck turns into the generator's where they meet and is its own again a few rings up.
- ``bridge`` joins the loop, which then lies on the strip, to the edge. A ring of as many vertices as the loop lies on
  the strip INTERIOR of the way up from the edge to the loop; quads join the loop to it, and triangles join it to the
  edge's fewer vertices (``zipper``), chosen on the subject's left and mirrored to the right. Every vertex of the bridge
  lies on the surface the cut took away, so the bridge follows the generator's neck and is as symmetric as it is.

``assemble`` makes the head's skin, the bridge and what the cut leaves of the body one surface, which must be closed,
with every face turned the same way.

Pure numpy, so that the tests can check it without Blender.
"""
from dataclasses import dataclass

import numpy as np

from . import fit, ict, neck
from .paths import require

ROWS = 7                # rows of vertices the strip holds, the edge's first: the rings ``blend`` moves lie below its top
INTERIOR = 0.5          # how far up from the edge to the loop the bridge's interior ring lies, in rows
MIDLINE_COLUMN = 1e-9   # how far, in columns, the loop's vertices on the midline may lie from the strip's midline
ON_STRIP = 1e-9         # how far from the strip, in metres, a point may lie and still be on it
WITHIN = 1e-6           # how far inside the strip's edge and top row, in rows, the points blend moves to must lie
GAP = 0.002             # how near the loop may come to the edge, in metres, and leave the bridge room between them
SMALLEST_ANGLE = 10.0   # no corner of the bridge's faces may be smaller, in degrees
BLEND_TURN = 45.0       # the furthest the blend may turn a face of the head's skin, in degrees; it turns the hero's 27.3 at most
UV_SEAM = 1e-6          # how far apart a vertex's UVs in two quads on one side of the midline may be and still be one
# How far the figure's vertices of the head may lie from a posed head moved by the blend's offsets, in metres: each
# offset was stored as the difference of the two, and adding it back may round differently in the last place.
REJOINED = 1e-12
LEFT, RIGHT = "left", "right"   # the subject's sides of the midline: columns 0 to the middle, and the middle to the last
UPPER, LOWER = "upper", "lower"   # the steps of ``zipper``: along the line of points it joins from, and along the other
HEAD, BODY = 0, 1       # the figure's materials: the head's skin, and the body's, of which the bridge is part
# Where each corner of a quad of the strip lies in it, (row, column) from its first corner, the quad's lower edge first.
CELL = ((0, 0), (0, 1), (1, 1), (1, 0))


def falloff(level, count):
    """How far ``blend`` moves a vertex of the ring ``level`` of ``count`` (the loop's is 0) to the strip: one less the
    smoothstep of ``level / count``, so the loop all the way and a ring ``count`` up not at all, the head's shape turning
    smoothly from the generator's into its own between."""
    x = level / count
    return 1.0 - (3.0 * x * x - 2.0 * x ** 3)


def _barycentric(p, a, b, c):
    """The barycentric coordinates ``(n, 3)`` of each point of ``p`` in the triangle (a, b, c) paired with it, for
    points in the triangle's plane, in any number of dimensions. The triangles must have area."""
    v0, v1, v2 = b - a, c - a, p - a
    d00, d01, d11 = np.einsum("ij,ij->i", v0, v0), np.einsum("ij,ij->i", v0, v1), np.einsum("ij,ij->i", v1, v1)
    d20, d21 = np.einsum("ij,ij->i", v2, v0), np.einsum("ij,ij->i", v2, v1)
    area = d00 * d11 - d01 * d01
    v = (d11 * d20 - d01 * d21) / area
    w = (d00 * d21 - d01 * d20) / area
    return np.column_stack([1.0 - v - w, v, w])


def _normal(polygon):
    """The unit normal of the polygon ``polygon`` ``(k, 3)``, by Newell's method: its corners' order turns it."""
    ahead = np.roll(polygon, -1, axis=0)
    normal = np.array([np.sum((polygon[:, 1] - ahead[:, 1]) * (polygon[:, 2] + ahead[:, 2])),
                       np.sum((polygon[:, 2] - ahead[:, 2]) * (polygon[:, 0] + ahead[:, 0])),
                       np.sum((polygon[:, 0] - ahead[:, 0]) * (polygon[:, 1] + ahead[:, 1]))])
    length = float(np.linalg.norm(normal))
    require(length > 0.0, "A face of the bridge has no area")
    return normal / length


def _corner_angles(polygon):
    """The angle at each corner of the polygon ``polygon`` ``(k, 3)``, in degrees."""
    ahead = np.roll(polygon, -1, axis=0) - polygon
    behind = np.roll(polygon, 1, axis=0) - polygon
    lengths = np.linalg.norm(ahead, axis=1) * np.linalg.norm(behind, axis=1)
    require(bool(np.all(lengths > 0.0)), "Two corners of a face of the bridge are one point")
    return np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", ahead, behind) / lengths, -1.0, 1.0)))


def _triangle_normals(points, faces, what):
    """The unit normal of each triangle of ``faces`` over ``points``; ``what`` names them, for a refusal."""
    normals = np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]])
    lengths = np.linalg.norm(normals, axis=1, keepdims=True)
    require(bool(np.all(lengths > 0.0)), f"A triangle of {what} has no area")
    return normals / lengths


def _along(points, line):
    """The nearest point to each of ``points`` of the line through ``line`` ``(m, 3)``, in order: the points, the segment
    each lies on, how far along it from its start (0 to 1) and how far it is. Of two segments as near, the first."""
    start, ab = line[:-1], np.diff(line, axis=0)
    share = np.clip(np.einsum("psj,sj->ps", points[:, None, :] - start[None], ab) / np.einsum("sj,sj->s", ab, ab), 0.0, 1.0)
    spots = start[None] + share[..., None] * ab[None]
    apart = np.linalg.norm(spots - points[:, None, :], axis=2)
    segment = apart.argmin(axis=1)
    every = np.arange(len(points))
    return spots[every, segment], segment, share[every, segment], apart[every, segment]


@dataclass(frozen=True)
class Strip:
    """The generator's surface over the neck as a grid (the module's docstring)."""
    rows: np.ndarray        # (R, n) the generator's vertices, row by row from the edge up, column by column
    points: np.ndarray      # (R n + (R - 1) n, 3) where the triangles' corners lie: each of ``rows``, then each quad's centre
    triangles: np.ndarray   # (4 (R - 1) n, 3) indices into ``points``, four to a quad, round it from its lower edge
    grid: np.ndarray        # (T, 3, 2) the grid coordinates of each triangle's corners
    uv: np.ndarray          # (T, 3, 2) the UV of each triangle's corners

    @property
    def columns(self):
        return self.rows.shape[1]

    @property
    def top(self):
        """The top row's number."""
        return self.rows.shape[0] - 1

    @staticmethod
    def of(quads, uv, points, cut, count=ROWS):
        """The strip of ``count`` rows of the body made of ``quads`` over ``points``, from the edge of ``cut`` up; ``uv``
        ``(Q, 4, 2)`` is the UV of each quad's corners.

        The ring the cut takes away lies over the edge column by column, and each row above it is found a vertex at a
        time, ``neck.straight_on`` from the two below. Each row must be a ring of the body's edges, no vertex in two
        rows, each quad of the grid one of the body's and turned as the grid is, and every vertex's UV one on either
        side of the midline: a neck that is no such grid of quads, or whose UV map is cut elsewhere, is refused.
        """
        quads = np.asarray(quads, dtype=np.int64)
        points = np.asarray(points, dtype=np.float64)
        uv = np.asarray(uv, dtype=np.float64)
        require(uv.shape == quads.shape + (2,), "Every corner of the body's quads has a UV")
        require(count >= 2, "The strip holds the edge and the ring above it at least")
        neighbours, quads_at = neck.adjacency(quads)
        rows = [np.asarray(cut.edge, dtype=np.int64), np.asarray(cut.ring, dtype=np.int64)]
        columns = len(rows[0])
        require(len(rows[1]) == columns and columns % 2 == 0,
                "The edge and the ring the cut takes away have as many vertices, and an even number")
        for below, above in zip(rows[0].tolist(), rows[1].tolist()):
            require(above in neighbours[below],
                    f"Vertex {above} of the ring the cut takes away does not lie over vertex {below} of the edge")
        while len(rows) < count:
            rows.append(np.array([neck.straight_on(quads, neighbours, quads_at, below, here, f"The column of the neck from vertex {foot}")
                                  for foot, below, here in zip(rows[0].tolist(), rows[-2].tolist(), rows[-1].tolist())],
                                 dtype=np.int64))
        rows = np.stack(rows)
        require(len(np.unique(rows)) == rows.size, "The strip's rows run into one another: the neck is no grid of quads there")
        listed = rows.tolist()
        for number, row in enumerate(listed):
            for j in range(columns):
                ahead = row[(j + 1) % columns]
                require(ahead in neighbours[row[j]],
                        f"Row {number} of the strip is no ring of the body's edges: vertices {row[j]} and {ahead} share none")
        quad_of = {frozenset(quad): index for index, quad in enumerate(quads.tolist())}
        cell_uv = np.empty((count - 1, columns, 4, 2))
        for k in range(count - 1):
            for j in range(columns):
                cell = [listed[k + up][(j + along) % columns] for up, along in CELL]
                index = quad_of.get(frozenset(cell))
                require(index is not None, f"Vertices {cell} of the strip are no quad of the body")
                quad = quads[index].tolist()
                turn = quad.index(cell[0])
                require(quad[turn:] + quad[:turn] == cell, f"Quad {index} of the body is turned the other way from the strip")
                cell_uv[k, j] = uv[index][[(turn + corner) % 4 for corner in range(4)]]
        middle = columns // 2
        for side, span in ((LEFT, range(middle)), (RIGHT, range(middle, columns))):
            seen = {}
            for k in range(count - 1):
                for j in span:
                    for corner, (up, along) in enumerate(CELL):
                        vertex = listed[k + up][(j + along) % columns]
                        known = seen.setdefault(vertex, cell_uv[k, j, corner])
                        require(float(np.abs(known - cell_uv[k, j, corner]).max()) <= UV_SEAM,
                                f"Vertex {vertex} of the strip has two UVs on the subject's {side} of the midline: "
                                "the body's UV map is cut there")
        placed = points[rows]
        centres = (placed[:-1] + np.roll(placed[:-1], -1, axis=1) + np.roll(placed[1:], -1, axis=1) + placed[1:]) / 4.0
        triangles, grid, corner_uv = [], [], []
        for k in range(count - 1):
            for j in range(columns):
                centre = count * columns + k * columns + j
                for corner in range(4):
                    ends = (CELL[corner], CELL[(corner + 1) % 4])
                    triangles.append([(k + up) * columns + (j + along) % columns for up, along in ends] + [centre])
                    grid.append([(j + along, k + up) for up, along in ends] + [(j + 0.5, k + 0.5)])
                    corner_uv.append([cell_uv[k, j, corner], cell_uv[k, j, (corner + 1) % 4], cell_uv[k, j].mean(axis=0)])
        return Strip(rows=rows, points=np.concatenate([placed.reshape(-1, 3), centres.reshape(-1, 3)]),
                     triangles=np.array(triangles, dtype=np.int64), grid=np.array(grid, dtype=np.float64), uv=np.array(corner_uv))

    def locate(self, points):
        """The nearest point of the strip to each of ``points``, its grid coordinates ``(n, 2)`` and how far it is."""
        found, which, distance = neck.nearest(points, self.points, self.triangles)
        corners = self.points[self.triangles[which]]
        weights = _barycentric(found, corners[:, 0], corners[:, 1], corners[:, 2])
        return found, np.einsum("nk,nkd->nd", weights, self.grid[which]), distance

    def midline(self, points):
        """The nearest point to each of ``points`` of the strip's midline, the column of its vertices on the front of
        it (column 0) or the one behind (the middle), whichever is nearer: the points, their grid coordinates and how far
        each is."""
        points = np.asarray(points, dtype=np.float64)
        found, grid, distance = np.empty_like(points), np.empty((len(points), 2)), np.full(len(points), np.inf)
        for column in (0, self.columns // 2):
            spots, segment, share, apart = _along(points, self.points[np.arange(self.top + 1) * self.columns + column])
            nearer = apart < distance
            found[nearer], distance[nearer] = spots[nearer], apart[nearer]
            grid[nearer] = np.column_stack([np.full(int(nearer.sum()), float(column)), segment[nearer] + share[nearer]])
        return found, grid, distance

    def at(self, grid, side):
        """The point of the strip at each of the grid coordinates ``grid`` ``(n, 2)``, and its UV there on the subject's
        ``side`` of the midline: LEFT for the columns from 0 to the middle, RIGHT for those from the middle to the last,
        which is the front of the midline again. A column on the other side, or a row off the strip, is refused."""
        grid = np.asarray(grid, dtype=np.float64)
        require(side in (LEFT, RIGHT), f"{side!r} is no side of the midline")
        require(grid.ndim == 2 and grid.shape[1] == 2 and bool(np.isfinite(grid).all()), "Grid coordinates are finite (n, 2) pairs")
        middle = self.columns // 2
        low, high = (0, middle) if side == LEFT else (middle, self.columns)
        require(bool(np.all((grid[:, 0] >= low) & (grid[:, 0] <= high))),
                f"Columns {grid[:, 0].min():.3f} to {grid[:, 0].max():.3f} do not all lie on the subject's {side}, from {low} to {high}")
        require(bool(np.all((grid[:, 1] >= 0.0) & (grid[:, 1] <= self.top))),
                f"Rows {grid[:, 1].min():.3f} to {grid[:, 1].max():.3f} do not all lie on the strip, from 0 to {self.top}")
        column = np.clip(np.floor(grid[:, 0]), low, high - 1).astype(np.int64)
        row = np.clip(np.floor(grid[:, 1]), 0, self.top - 1).astype(np.int64)
        u, v = grid[:, 0] - column, grid[:, 1] - row
        quarter = np.select([(v <= u) & (v <= 1.0 - u), (u >= v) & (u >= 1.0 - v), (v >= u) & (v >= 1.0 - u)], [0, 1, 2], default=3)
        which = 4 * (row * self.columns + column) + quarter
        corners = self.grid[which]
        weights = _barycentric(grid, corners[:, 0], corners[:, 1], corners[:, 2])
        return (np.einsum("nk,nkd->nd", weights, self.points[self.triangles[which]]),
                np.einsum("nk,nkd->nd", weights, self.uv[which]))


def blend(head, rings, faces, strip):
    """``head`` with the rings ``rings`` of its skin (``neck.rings_above``, the loop's first) moved onto ``strip``: each
    vertex of ring ``level`` ``falloff(level, len(rings))`` of the way to its nearest point there. A vertex on the
    midline goes to the nearest point of the strip's midline instead (``Strip.midline``): where the neck is rounded
    along the midline, a point inside it may lie as near to the strip on one side of the midline as on the other, and
    the figure is to stay as symmetric as the head and the body are.

    Each of those points must lie within the strip, WITHIN above the edge and below the top row, on either of which it
    lies where the strip ends rather than where the generator's neck is nearest, and no further than the fit allows
    (``neck.FIT_WORST``); and no triangle of ``faces``, the head's skin, may turn further than BLEND_TURN.
    """
    head = np.asarray(head, dtype=np.float64)
    moved = head.copy()
    for level, ring in enumerate(rings):
        found, grid, distance = strip.locate(head[ring])
        centred = np.abs(head[ring, 0]) <= neck.MIDLINE
        found[centred], grid[centred], distance[centred] = strip.midline(head[ring][centred])
        require(bool(np.all((grid[:, 1] > WITHIN) & (grid[:, 1] < strip.top - WITHIN))),
                f"Ring {level} of the head's neck comes nearest the strip at rows {grid[:, 1].min():.3f} to "
                f"{grid[:, 1].max():.3f}, not all within it, between 0 and {strip.top}")
        require(float(distance.max()) <= neck.FIT_WORST,
                f"Ring {level} of the head's neck lies {1000 * distance.max():.2f} mm from the generator's, "
                f"more than {1000 * neck.FIT_WORST:.0f}")
        moved[ring] += falloff(level, len(rings)) * (found - head[ring])
    faces = np.asarray(faces, dtype=np.int64)
    cosine = np.einsum("ij,ij->i", _triangle_normals(head, faces, "the head's skin"), _triangle_normals(moved, faces, "the blended skin"))
    turned = float(np.degrees(np.arccos(np.clip(cosine, -1.0, 1.0))).max())
    require(turned <= BLEND_TURN, f"The blend turns a face of the head's skin {turned:.1f} degrees, more than {BLEND_TURN:.0f}")
    return moved


def _smallest(a, b, c):
    return float(_corner_angles(np.array([a, b, c])).min())


def zipper(upper, lower):
    """The triangles that join the line of points ``upper`` to the line ``lower``, each ``(k, 3)`` and run the same way,
    the first of each paired and the last: each triangle has two neighbouring points of one line and one of the other,
    and in order they run from the first pair to the last (a path through the grid of pairs, Fuchs, Kedem and Uselton,
    1977). Of all such, those whose smallest angle is largest, and of those the one whose triangles' smallest angles add
    up to most; of two as good, the one that steps along ``upper`` first.

    Returns the steps, UPPER or LOWER for each triangle in order, and the smallest angle, in degrees. The best that can
    be had from each pair on to the last is worked out first, from the last pair back, and the path then walked from the
    first pair on, along ``upper`` wherever that is as good.
    """
    upper, lower = np.asarray(upper, dtype=np.float64), np.asarray(lower, dtype=np.float64)
    p, q = len(upper) - 1, len(lower) - 1
    require(p >= 1 and q >= 1, "Each line to be joined has two points at least")
    # The smallest angle of the triangle each step makes: along the upper line from (a, b), and along the lower.
    on_upper = np.array([[_smallest(upper[a], upper[a + 1], lower[b]) for b in range(q + 1)] for a in range(p)])
    on_lower = np.array([[_smallest(upper[a], lower[b], lower[b + 1]) for b in range(q)] for a in range(p + 1)])
    # The largest smallest angle from each pair on.
    best = np.full((p + 1, q + 1), -np.inf)
    best[p, q] = np.inf
    for a in range(p, -1, -1):
        for b in range(q, -1, -1):
            if a < p:
                best[a, b] = max(best[a, b], min(on_upper[a, b], best[a + 1, b]))
            if b < q:
                best[a, b] = max(best[a, b], min(on_lower[a, b], best[a, b + 1]))
    bound = best[0, 0]
    # The largest sum of smallest angles from each pair on, by triangles none of whose smallest angle is below the bound.
    total = np.full((p + 1, q + 1), -np.inf)
    total[p, q] = 0.0
    for a in range(p, -1, -1):
        for b in range(q, -1, -1):
            if a < p and on_upper[a, b] >= bound:
                total[a, b] = max(total[a, b], on_upper[a, b] + total[a + 1, b])
            if b < q and on_lower[a, b] >= bound:
                total[a, b] = max(total[a, b], on_lower[a, b] + total[a, b + 1])
    steps, a, b = [], 0, 0
    while (a, b) != (p, q):
        if a < p and on_upper[a, b] >= bound and on_upper[a, b] + total[a + 1, b] == total[a, b]:
            steps.append(UPPER)
            a += 1
        else:
            steps.append(LOWER)
            b += 1
    return steps, float(bound)


@dataclass(frozen=True)
class Bridge:
    """What joins the loop to the edge, its vertices numbered as ``bridge`` says."""
    interior: np.ndarray    # (n, 3) the interior ring, in the loop's order
    corners: np.ndarray     # (C,) the faces' corners, face by face
    starts: np.ndarray      # (F + 1,) where each face's corners begin in ``corners``, and where the last ends
    uv: np.ndarray          # (C, 2) each corner's UV, the body's
    smallest: float         # the smallest angle of the triangles, in degrees
    gap: float              # how near the loop comes to the edge, in metres


def bridge(loop, strip):
    """The faces that join ``loop``, the head's open edge in order ``from_front``, once ``blend`` has laid it on
    ``strip``, to the edge of the body, row 0 of ``strip``.

    The bridge's vertices are numbered the loop's first, 0 to n - 1, then the interior ring's in the same order, n to
    2n - 1, then the edge's, 2n to 2n + m - 1. The head's faces run along the loop in its order and the body's along
    the edge the other way, so each face's corners run so that the figure is turned one way: outwards, which each face
    is checked to be against the strip it lies on. Each corner's UV is the body's there, on the face's side of the
    midline.
    """
    loop = np.asarray(loop, dtype=np.float64)
    size, columns = len(loop), strip.columns
    require(size % 2 == 0 and size >= columns, f"The loop has {size} vertices: an even number, and no fewer than the edge's {columns}")
    half, middle = size // 2, columns // 2
    _, grid, distance = strip.locate(loop)
    require(float(distance.max()) <= ON_STRIP, f"The loop lies {distance.max():.3g} m off the strip: blend lays it there")
    front = grid[0, 0] if grid[0, 0] < middle else grid[0, 0] - columns
    require(abs(front) <= MIDLINE_COLUMN and abs(grid[half, 0] - middle) <= MIDLINE_COLUMN,
            f"The loop crosses the midline at columns {grid[0, 0]:.3f} and {grid[half, 0]:.3f}, not at 0 and {middle}")
    # The loop's columns on either side, front to back on the left and back to front on the right, the midline's exact.
    left = np.concatenate([[0.0], grid[1:half, 0], [float(middle)]])
    right = np.concatenate([[float(middle)], grid[half + 1:, 0], [float(columns)]])
    require(bool(np.all(np.diff(left) > 0.0) and np.all(np.diff(right) > 0.0)),
            "The loop does not run round the strip a column after the last on either side of the midline")
    rows = grid[:, 1]
    edge = strip.points[:columns]
    gap = float(_along(loop, np.vstack([edge, edge[:1]]))[3].min())
    require(gap >= GAP, f"The loop comes {1000 * gap:.2f} mm from the body's edge, nearer than {1000 * GAP:.0f}")
    interior = np.empty((size, 3))
    interior[:half + 1] = strip.at(np.column_stack([left, INTERIOR * rows[:half + 1]]), LEFT)[0]
    interior[half + 1:] = strip.at(np.column_stack([right[1:-1], INTERIOR * rows[half + 1:]]), RIGHT)[0]
    every = np.concatenate([loop, interior, edge])
    faces = [([(i + 1) % size, i, size + i, size + (i + 1) % size], LEFT if i < half else RIGHT) for i in range(size)]
    for face, _ in faces:
        angles = _corner_angles(every[face])
        require(float(angles.min()) >= SMALLEST_ANGLE,
                f"A quad of the bridge, {face}, has a corner of {angles.min():.1f} degrees, less than {SMALLEST_ANGLE:.0f}")
    steps, smallest = zipper(interior[:half + 1], edge[:middle + 1])
    require(smallest >= SMALLEST_ANGLE,
            f"The bridge's triangles have a corner of {smallest:.1f} degrees at best, less than {SMALLEST_ANGLE:.0f}")
    a = b = 0
    zipped = []
    for step in steps:
        if step == UPPER:
            zipped.append([size + a + 1, size + a, 2 * size + b])
            a += 1
        else:
            zipped.append([size + a, 2 * size + b, 2 * size + b + 1])
            b += 1

    def mirror(number):
        """The vertex that is the mirror image of the interior ring's or the edge's vertex ``number``: the triangles
        hold no other."""
        if number < 2 * size:
            return size + (2 * size - number) % size
        return 2 * size + (columns - (number - 2 * size)) % columns

    faces += [(face, LEFT) for face in zipped] + [([mirror(number) for number in reversed(face)], RIGHT) for face in zipped]
    centres = np.array([every[face].mean(axis=0) for face, _ in faces])
    _, which, _ = neck.nearest(centres, strip.points, strip.triangles)
    outward = _triangle_normals(strip.points, strip.triangles[which], "the strip")
    turned = [float(_normal(every[face]) @ normal) for (face, _), normal in zip(faces, outward)]
    require(min(turned) > 0.0, f"{sum(value <= 0.0 for value in turned)} faces of the bridge face into the neck")
    # The column of each vertex of the loop, the interior ring and the edge on either side of the midline, the vertices
    # on the midline on both.
    ring_columns = {LEFT: {index: left[index] for index in range(half + 1)},
                    RIGHT: {(half + index) % size: right[index] for index in range(half + 1)}}
    edge_columns = {LEFT: {index: float(index) for index in range(middle + 1)},
                    RIGHT: {(middle + index) % columns: float(middle + index) for index in range(middle + 1)}}

    def place(number, side):
        """The grid coordinates of the bridge's vertex ``number``, seen from ``side`` of the midline."""
        if number < 2 * size:
            return ring_columns[side][number % size], (1.0 if number < size else INTERIOR) * rows[number % size]
        return edge_columns[side][number - 2 * size], 0.0

    uv = [strip.at(np.array([place(number, side) for number in face]), side)[1] for face, side in faces]
    return Bridge(interior=interior, corners=np.array([number for face, _ in faces for number in face], dtype=np.int64),
                  starts=np.concatenate([[0], np.cumsum([len(face) for face, _ in faces])]).astype(np.int64),
                  uv=np.concatenate(uv), smallest=smallest, gap=gap)


@dataclass(frozen=True)
class Figure:
    """The head's skin, the bridge and what the cut leaves of the body, one surface, in the head's frame."""
    points: np.ndarray       # (V, 3) the skin's vertices, then the bridge's interior ring, then the body's
    corners: np.ndarray      # (C,) each face's corners, face by face
    starts: np.ndarray       # (F + 1,) where each face's corners begin in ``corners``, and where the last ends
    uv: np.ndarray           # (C, 2) each corner's UV: the head base's on the head's skin, the body's on the rest
    material: np.ndarray     # (F,) HEAD or BODY
    head_vertex: np.ndarray  # (V,) the head base's vertex each one is, or -1
    body_vertex: np.ndarray  # (V,) the generator's vertex each one is, or -1
    loop: np.ndarray         # (n,) the head's open edge, in its order (``neck.from_front``)
    interior: np.ndarray     # (n,) the bridge's interior ring, in the loop's order


def _closed(corners, starts, count):
    """Refuses the surface of ``count`` vertices whose faces' corners are ``corners``, beginning at ``starts``, unless
    it is closed and turned one way: every edge run along by two faces, once each way."""
    ahead = corners[fit.following(starts)]
    forward, backward = corners * count + ahead, ahead * count + corners
    _, times = np.unique(forward, return_counts=True)
    require(int(times.max()) == 1, f"{int((times > 1).sum())} edges of the figure are run along the same way by two faces: "
                                   "those faces are turned opposite ways")
    open_edges = int((~np.isin(backward, forward)).sum())
    require(open_edges == 0, f"The figure is open along {open_edges} edges")


def assemble(model, head, loop, cut, quads, uv, points, joined):
    """The figure: the skin of the head base ``model`` with its vertices at ``head`` (``blend``), whose open edge is
    ``loop``; the bridge ``joined``; and the quads of the body ``quads`` over ``points`` that ``cut`` leaves, with
    their UVs ``uv`` ``(Q, 4, 2)``."""
    head, points = np.asarray(head, dtype=np.float64), np.asarray(points, dtype=np.float64)
    quads = np.asarray(quads, dtype=np.int64)
    used, skin_corners, skin_starts, skin_uv = ict.part_arrays(model, ict.PARTS["Skin"])
    gone = np.zeros(len(points), dtype=bool)
    gone[cut.removed] = True
    keep = ~gone[quads].any(axis=1)
    require(np.array_equal(quads[keep], cut.quads), "The quads the cut leaves are not the body's quads that keep every corner")
    kept = np.unique(quads[keep])
    size, skin = len(loop), len(used)
    head_number = np.full(len(head), -1, dtype=np.int64)
    head_number[used] = np.arange(skin)
    body_number = np.full(len(points), -1, dtype=np.int64)
    body_number[kept] = skin + size + np.arange(len(kept))
    require(bool(np.all(head_number[loop] >= 0)), "The loop is not on the head's skin")
    require(bool(np.all(body_number[cut.edge] >= 0)), "The edge is not on what the cut leaves of the body")
    numbering = np.concatenate([head_number[loop], skin + np.arange(size), body_number[cut.edge]])
    corners = np.concatenate([skin_corners.astype(np.int64), numbering[joined.corners], body_number[quads[keep]].ravel()])
    starts = np.concatenate([skin_starts, len(skin_corners) + joined.starts[:-1],
                             len(skin_corners) + len(joined.corners) + 4 * np.arange(int(keep.sum())), [0]]).astype(np.int64)
    starts[-1] = len(corners)
    count = skin + size + len(kept)
    _closed(corners, starts, count)
    faces = len(starts) - 1
    material = np.full(faces, BODY, dtype=np.int8)
    material[:len(skin_starts)] = HEAD
    return Figure(points=np.concatenate([head[used], joined.interior, points[kept]]), corners=corners, starts=starts,
                  uv=np.concatenate([skin_uv, joined.uv, uv[keep].reshape(-1, 2)]).astype(np.float64), material=material,
                  head_vertex=np.concatenate([used, np.full(size + len(kept), -1)]).astype(np.int64),
                  body_vertex=np.concatenate([np.full(skin + size, -1), kept]).astype(np.int64),
                  loop=head_number[loop], interior=skin + np.arange(size, dtype=np.int64))


def write(path, made, vertices, offsets, joined):
    """Writes the figure ``made`` to ``path``, as stages/s13_hero_figure.py makes it: its arrays, by the names of its
    fields; the head base's vertices the blend moved, ``vertices``, and how far it moved each, ``offsets``, as
    ``blend_vertices`` and ``blend_offsets``; and the smallest angle of the bridge ``joined`` and how near its loop comes
    to the body's edge, as ``bridge_smallest`` and ``bridge_gap``."""
    np.savez_compressed(
        path,
        points=made.points, corners=made.corners, starts=made.starts, uv=made.uv, material=made.material,
        head_vertex=made.head_vertex, body_vertex=made.body_vertex,
        loop=made.loop, interior=made.interior,
        blend_vertices=vertices, blend_offsets=offsets,
        bridge_smallest=np.float64(joined.smallest), bridge_gap=np.float64(joined.gap),
    )


def read(path):
    """The figure ``write`` wrote to ``path``, and the head base's vertices the blend moved with how far it moved each,
    which a head posed otherwise is moved by too (``blended``). A file that lacks an array, whose arrays do not fit
    together, or which holds what no figure does is refused."""
    with np.load(path, allow_pickle=False) as pack:
        wanted = [*Figure.__dataclass_fields__, "blend_vertices", "blend_offsets"]
        missing = sorted(set(wanted) - set(pack.files))
        require(not missing, f"{path} lacks {missing}")
        made = Figure(**{name: pack[name] for name in Figure.__dataclass_fields__})
        vertices, offsets = pack["blend_vertices"], pack["blend_offsets"]
    integral = ("corners", "starts", "material", "head_vertex", "body_vertex", "loop", "interior")
    require(all(getattr(made, name).dtype.kind in "iu" for name in integral) and vertices.dtype.kind in "iu",
            "The figure's faces, materials and vertices, and the blend's vertices, are integers")
    count, corners, faces = len(made.points), len(made.corners), len(made.starts) - 1
    require(faces > 0 and made.starts[0] == 0 and made.starts[-1] == corners and bool(np.all(np.diff(made.starts) >= 3)),
            "The figure's faces do not fit its corners")
    require(made.points.shape == (count, 3) and made.uv.shape == (corners, 2) and made.material.shape == (faces,)
            and made.head_vertex.shape == made.body_vertex.shape == (count,)
            and bool(np.all((made.corners >= 0) & (made.corners < count))),
            "The figure's corners, UVs, materials and vertices do not fit together")
    require(vertices.ndim == 1 and offsets.shape == (len(vertices), 3), "The blend's vertices and offsets do not fit together")
    require(all(values.dtype.kind == "f" and bool(np.all(np.isfinite(values))) for values in (made.points, made.uv, offsets)),
            "The figure's points and UVs, and the blend's offsets, are finite numbers")
    require(bool(np.all(np.isin(made.material, (HEAD, BODY)))), "Each of the figure's faces is the head's or the body's")
    require(bool(np.all((made.head_vertex >= -1) & (made.head_vertex < ict.VERTEX_COUNT))) and bool(np.all(made.body_vertex >= -1)),
            "Each of the figure's vertices is a vertex of the head base's or -1, and of the generator's or -1")
    require(made.loop.ndim == 1 and len(made.loop) >= 3 and made.interior.shape == made.loop.shape
            and bool(np.all((made.loop >= 0) & (made.loop < count))) and bool(np.all((made.interior >= 0) & (made.interior < count))),
            "The figure's loop and the bridge's interior ring are rings of its vertices, as long as each other")
    require(bool(np.all((vertices >= 0) & (vertices < ict.VERTEX_COUNT))) and len(np.unique(vertices)) == len(vertices),
            "The blend's vertices are distinct vertices of the head base")
    return made, vertices, offsets


def blended(head, made, vertices, offsets):
    """The head base's vertices ``head`` moved at ``vertices`` by ``offsets``, as the blend moved the head the figure
    ``made`` was made of: the head as the figure holds it, when ``head`` is posed as that head was. Refused unless every
    vertex of the figure's that is one of the head base's lies where this puts it, within REJOINED."""
    moved = np.asarray(head, dtype=np.float64).copy()
    moved[vertices] += offsets
    on_head = made.head_vertex >= 0
    apart = float(np.abs(made.points[on_head] - moved[made.head_vertex[on_head]]).max())
    require(apart <= REJOINED, f"The figure's head lies up to {apart:.3g} m from the head given, moved by the blend")
    return moved
