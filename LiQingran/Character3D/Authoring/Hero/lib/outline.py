"""A surface measured as a distance from a vertical axis at every height and bearing, by exact level sections.

The garments are laid on the body as a radius about one vertical axis (``lib/garments.py``), and the hair rests on the
body and its outer garments measured the same way (``groom.HeadField.dressed``). Both are measured on exact level
sections of the surface's triangles rather than by casting rays at the mesh: a ray cast through a vertex or along an
edge can slip between the two triangles beside it (2 of 480 rays did on a closed tube of 120 sides), while a section is
chained edge by edge and closed by construction, and a ray is tested against it by the signs of its ends alone.

- ``section``: the level section of a surface of triangles, a segment for each triangle cut by the level. Each crossing
  is worked out once for the edge it lies on, so the two triangles that share an edge share its crossing to the bit; a
  corner at the level counts as above it. Each segment runs from the crossing of the edge that goes down through the
  level, in its triangle's order of corners, to that of the edge that goes up: round a surface turned outwards it runs
  anticlockwise seen from above, and the segments chain into loops by the edges they cross.
- ``Section.closed``: the section of a surface some of whose triangles were left out (the arms), its gaps closed with
  chords between the ends the left-out triangles left open.
- ``reach``: how far a ray from a point at each bearing goes to the nearest and to the furthest crossing of a section.
- ``Outline``: the furthest crossings about an axis over a table of heights and bearings, read as
  ``groom.HeadField.dressed`` reads a torso: ``radius(bearing, height)`` and ``floor``.

Bearings are those of ``groom.HeadField``: 0 straight ahead (-y), growing towards the wearer's left (+x).
"""
import itertools
import math
from dataclasses import dataclass

import numpy as np

from .paths import require

# How far past the bearings of a segment's ends a ray is still tested against it, in radians: only to choose what is
# tested, which the signs of the ends then decide exactly, so that a bearing worked out to the last bit as one of an
# end's is never left out.
SLACK = 1e-9
# The most open chains the left-out triangles may leave in one level's section. The arms leave two, one each side; the
# chords that close them are chosen by trying every order of the chains (``Section.closed``), 720 orders at six.
MOST_GAPS = 6


def bearing_of(dx, dy):
    """The bearing of the level direction ``(dx, dy)``: 0 towards -y, a quarter turn towards +x."""
    return np.arctan2(dx, -dy)


def heading(bearing):
    """The level unit direction of ``bearing``, ``(..., 2)``."""
    bearing = np.asarray(bearing, dtype=np.float64)
    return np.stack([np.sin(bearing), -np.cos(bearing)], axis=-1)


def edge_keys(first, second, count):
    """One number for each edge between the vertices ``first`` and ``second`` of a surface of ``count`` vertices, the
    same whichever way the edge is run along."""
    first, second = np.asarray(first, dtype=np.int64), np.asarray(second, dtype=np.int64)
    return np.minimum(first, second) * count + np.maximum(first, second)


@dataclass(frozen=True, eq=False)
class Section:
    """Level segments ``starts`` to ``ends`` (``(n, 2)``), each from the triangle ``triangles`` (-1 for a chord), from
    the crossing of the edge ``inward`` to that of the edge ``outward`` (``edge_keys`` of the surface)."""
    starts: np.ndarray
    ends: np.ndarray
    triangles: np.ndarray
    inward: np.ndarray
    outward: np.ndarray

    def __len__(self):
        return len(self.starts)

    @staticmethod
    def polygon(corners):
        """The section that runs round the polygon ``corners`` ``(n, 2)``, in their order, as chords."""
        corners = np.asarray(corners, dtype=np.float64)
        order = np.arange(len(corners), dtype=np.int64)
        return Section(starts=corners, ends=np.roll(corners, -1, axis=0), triangles=np.full(len(corners), -1, dtype=np.int64),
                       inward=order, outward=np.roll(order, -1))

    def hull(self):
        """The section that runs round the convex hull of this one, anticlockwise from above."""
        return Section.polygon(convex_hull(np.concatenate([self.starts, self.ends])))

    def _following(self):
        """The segment that goes on from each segment's end, or -1 at the end of an open chain."""
        if len(self) == 0:
            return np.zeros(0, dtype=np.int64)
        order = np.argsort(self.inward, kind="stable")
        ordered = self.inward[order]
        require(bool(np.all(ordered[1:] != ordered[:-1])) and len(np.unique(self.outward)) == len(self),
                "Two segments of a level section start or end on the same edge: the surface is not closed and turned one way there")
        place = np.minimum(np.searchsorted(ordered, self.outward), len(self) - 1)
        return np.where(ordered[place] == self.outward, order[place], -1)

    def chains(self):
        """The section's segments in order along each chain: ``(open, closed)``, lists of index arrays, the open chains
        from their first segment."""
        following = self._following()
        has_before = np.zeros(len(self), dtype=bool)
        has_before[following[following >= 0]] = True
        seen = np.zeros(len(self), dtype=bool)
        opened, closed = [], []
        for first in [int(i) for i in np.flatnonzero(~has_before)] + list(range(len(self))):
            if seen[first]:
                continue
            chain, current = [], first
            while current >= 0 and not seen[current]:
                seen[current] = True
                chain.append(current)
                current = int(following[current])
            (closed if current == first else opened).append(np.array(chain, dtype=np.int64))
        return opened, closed

    def closed(self, removed, centre):
        """This section of a surface some of whose triangles were left out, its gaps closed with chords, and the chords'
        lengths. ``removed`` holds the ``edge_keys`` of the left-out triangles' edges; ``centre`` is the axis.

        Every open end must lie on an edge of a left-out triangle; the ends are joined, each chain's last end to a
        chain's first, so that the chords are as short as they can be in all; and every loop that takes a chord must go
        once round the axis. A loop with a chord beside the axis would be a piece of skin left alone among the left-out
        triangles, on an arm, which no chord may join to the body.
        """
        opened, _ = self.chains()
        if not opened:
            return self, np.zeros(0)
        require(len(opened) <= MOST_GAPS, f"The section has {len(opened)} open chains, more than the {MOST_GAPS} gaps the "
                                          "left-out triangles may leave")
        removed = np.asarray(removed, dtype=np.int64)
        last = np.array([chain[-1] for chain in opened])
        first = np.array([chain[0] for chain in opened])
        stray = ~np.isin(self.outward[last], removed) | ~np.isin(self.inward[first], removed)
        require(not stray.any(), f"{int(stray.sum())} open chains of the section end on edges that no left-out triangle has: "
                                 "the surface is open there")
        apart = np.linalg.norm(self.ends[last][:, None, :] - self.starts[first][None, :, :], axis=2)
        joined = min(itertools.permutations(range(len(opened))), key=lambda order: sum(apart[k, j] for k, j in enumerate(order)))
        joined = np.array(joined, dtype=np.int64)
        chords = Section(starts=self.ends[last], ends=self.starts[first[joined]], triangles=np.full(len(opened), -1, dtype=np.int64),
                         inward=self.outward[last], outward=self.inward[first[joined]])
        result = Section(*(np.concatenate([getattr(self, name), getattr(chords, name)])
                           for name in ("starts", "ends", "triangles", "inward", "outward")))
        still_open, loops = result.chains()
        require(not still_open, "The section is still open after its gaps were closed")
        for loop in loops:
            if (result.triangles[loop] < 0).any():
                turns = _turns(result.starts[loop], result.ends[loop], centre)
                require(turns == 1, f"A loop of the section that a chord closes goes {turns} times round the axis: a piece of "
                                    "skin was left alone among the left-out triangles")
        return result, apart[np.arange(len(opened)), joined]


def upper_hull(x, y):
    """Which of the points ``(x, y)``, ``x`` rising, lie on their upper hull, from left to right: those that no line
    between two others passes above."""
    kept = []
    for i in range(len(x)):
        while len(kept) >= 2:
            a, b = kept[-2], kept[-1]
            if (x[b] - x[a]) * (y[i] - y[a]) - (y[b] - y[a]) * (x[i] - x[a]) >= 0.0:
                kept.pop()
            else:
                break
        kept.append(i)
    return np.array(kept, dtype=np.int64)


def convex_hull(points):
    """The corners of the convex hull of the level points ``points`` ``(n, 2)``, anticlockwise from above."""
    points = np.unique(np.asarray(points, dtype=np.float64), axis=0)
    require(len(points) >= 3, "A convex hull needs three points or more")
    lower = upper_hull(points[:, 0], -points[:, 1])
    upper = upper_hull(points[:, 0], points[:, 1])
    corners = points[np.concatenate([lower, upper[::-1][1:-1]])]
    require(len(corners) >= 3, "The points lie on one line")
    return corners


def centre_of_area(corners):
    """The centre of area of the polygon ``corners`` ``(n, 2)``, anticlockwise from above: unlike the corners' mean, it
    is not drawn towards where they crowd, and that of a convex polygon lies inside it."""
    corners = np.asarray(corners, dtype=np.float64)
    following = np.roll(corners, -1, axis=0)
    cross = corners[:, 0] * following[:, 1] - following[:, 0] * corners[:, 1]
    twice_area = float(cross.sum())
    require(twice_area > 0.0, "A polygon's corners run anticlockwise from above, round an area")
    return ((corners + following) * cross[:, None]).sum(axis=0) / (3.0 * twice_area)


def _turns(starts, ends, centre):
    """How many times the loop of segments ``starts`` to ``ends`` goes anticlockwise round ``centre``, seen from above."""
    before = np.arctan2(starts[:, 1] - centre[1], starts[:, 0] - centre[0])
    after = np.arctan2(ends[:, 1] - centre[1], ends[:, 0] - centre[0])
    swept = np.mod(after - before + math.pi, 2.0 * math.pi) - math.pi
    return int(round(float(swept.sum()) / (2.0 * math.pi)))


def section(points, triangles, height):
    """The level section at ``height`` of the surface of ``triangles`` ``(T, 3)`` over ``points`` ``(V, 3)``: a segment
    for each triangle with corners both at or above the level and below it."""
    points = np.asarray(points, dtype=np.float64)
    triangles = np.asarray(triangles, dtype=np.int64)
    require(points.ndim == 2 and points.shape[1] == 3 and bool(np.isfinite(points).all()), "A surface's points are finite (V, 3)")
    require(math.isfinite(height), "A level is a finite height")
    above = points[:, 2] >= height
    corners = above[triangles]
    count = corners.sum(axis=1)
    cut = np.flatnonzero((count == 1) | (count == 2))
    first, second = triangles[cut], np.roll(triangles[cut], -1, axis=1)
    first_above, second_above = corners[cut], np.roll(corners[cut], -1, axis=1)
    rows = np.arange(len(cut))
    down = np.argmax(first_above & ~second_above, axis=1)
    up = np.argmax(~first_above & second_above, axis=1)
    keys = edge_keys(first, second, len(points))
    inward, outward = keys[rows, down], keys[rows, up]
    edges, where = np.unique(np.concatenate([inward, outward]), return_inverse=True)
    low, high = edges // len(points), edges % len(points)
    upper = np.where(above[low], low, high)
    lower = np.where(above[low], high, low)
    share = (points[upper, 2] - height) / (points[upper, 2] - points[lower, 2])
    crossing = points[upper, :2] + share[:, None] * (points[lower, :2] - points[upper, :2])
    return Section(starts=crossing[where[:len(cut)]], ends=crossing[where[len(cut):]], triangles=cut, inward=inward, outward=outward)


@dataclass(frozen=True, eq=False)
class Reach:
    """Along a ray at each bearing: how far to the nearest crossing and to the furthest, the triangle of the furthest
    (-1 for a chord), and whether the ray crosses at all. A ray that crosses nothing has ``near`` +inf, ``far`` -inf and
    ``triangle`` -2: never a number that could pass for a distance."""
    near: np.ndarray
    far: np.ndarray
    triangle: np.ndarray
    hit: np.ndarray


def reach(cut, centre, bearings):
    """How far level rays from ``centre`` at ``bearings`` (radians, from -pi to pi) go to the crossings of the section
    ``cut``. Whether a ray crosses a segment is decided by the signs of the segment's ends against the ray's line, an end
    on the line counting as on its left, and the crossing must lie ahead of ``centre``."""
    bearings = np.asarray(bearings, dtype=np.float64)
    centre = np.asarray(centre, dtype=np.float64)
    require(bearings.ndim == 1 and bool(np.all(np.abs(bearings) <= math.pi)), "Bearings are a list of angles from -pi to pi")
    count = len(bearings)
    near, far = np.full(count, np.inf), np.full(count, -np.inf)
    triangle = np.full(count, -2, dtype=np.int64)
    if len(cut) == 0 or count == 0:
        return Reach(near=near, far=far, triangle=triangle, hit=np.zeros(count, dtype=bool))
    require(bool(np.isfinite(cut.starts).all()) and bool(np.isfinite(cut.ends).all()) and bool(np.isfinite(centre).all()),
            "A section's segments and the axis are finite points")
    start, end = cut.starts - centre, cut.ends - centre
    begin = bearing_of(start[:, 0], start[:, 1])
    span = np.mod(bearing_of(end[:, 0], end[:, 1]) - begin + math.pi, 2.0 * math.pi) - math.pi
    require(bool(np.all(np.abs(span) < math.pi - 1e-6)), "A segment of the section passes through the axis the rays start from")
    low = begin + np.minimum(span, 0.0) - SLACK
    high = begin + np.maximum(span, 0.0) + SLACK
    order = np.argsort(bearings, kind="stable")
    ordered = bearings[order]
    pieces = [(low, high), (low + 2.0 * math.pi, high + 2.0 * math.pi), (low - 2.0 * math.pi, high - 2.0 * math.pi)]
    segment, ray = [], []
    for lower, upper in pieces:
        first = np.searchsorted(ordered, lower, side="left")
        last = np.searchsorted(ordered, upper, side="right")
        many = np.maximum(last - first, 0)
        segment.append(np.repeat(np.arange(len(cut)), many))
        ray.append(order[np.repeat(first, many) + np.arange(int(many.sum())) - np.repeat(np.cumsum(many) - many, many)])
    segment, ray = np.concatenate(segment), np.concatenate(ray)
    direction = heading(bearings)[ray]
    side_start = direction[:, 0] * start[segment, 1] - direction[:, 1] * start[segment, 0]
    side_end = direction[:, 0] * end[segment, 1] - direction[:, 1] * end[segment, 0]
    crosses = (side_start >= 0.0) != (side_end >= 0.0)
    segment, ray, side_start, side_end, direction = (value[crosses] for value in (segment, ray, side_start, side_end, direction))
    share = side_start / (side_start - side_end)
    spot = start[segment] + share[:, None] * (end[segment] - start[segment])
    distance = np.einsum("ij,ij->i", spot, direction)
    ahead = distance > 0.0
    segment, ray, distance = segment[ahead], ray[ahead], distance[ahead]
    np.minimum.at(near, ray, distance)
    np.maximum.at(far, ray, distance)
    last = np.lexsort((distance, ray))
    final = last[np.r_[ray[last][1:] != ray[last][:-1], True]] if len(last) else last
    triangle[ray[final]] = cut.triangles[segment[final]]
    return Reach(near=near, far=far, triangle=triangle, hit=np.isfinite(far))


@dataclass(frozen=True, eq=False)
class Table:
    """Distances from a vertical axis, ``radii`` ``(H, B)``, at the evenly spaced ``heights`` and the bearings
    ``bearings(B)``, every one finite and more than nothing."""
    heights: np.ndarray
    radii: np.ndarray

    def __post_init__(self):
        rows, _ = self.radii.shape
        require(rows >= 2 and len(self.heights) == rows, "A table has a row of radii for each of two heights or more")
        steps = np.diff(self.heights)
        require(bool(np.all(steps > 0.0)) and bool(np.allclose(steps, steps[0], rtol=1e-9, atol=0.0)),
                "A table's heights rise in even steps")
        require(bool(np.isfinite(self.radii).all()) and bool(np.all(self.radii > 0.0)),
                "Every radius of a table is a finite distance: a ray that crossed nothing leaves none")

    @staticmethod
    def bearings(count):
        """``count`` bearings evenly round from -pi, the columns of a table of that many."""
        return -math.pi + 2.0 * math.pi * np.arange(count) / count

    @property
    def floor(self):
        """The lowest height a field dressed on the table starts from: a row above its lowest, as
        ``groom.HeadField.dressed`` reads down to half its own step below it."""
        return float(self.heights[0] + (self.heights[1] - self.heights[0]))

    def radius(self, bearing, height):
        """The radius at ``bearing`` and ``height``, between the table's, which broadcast against each other: linear
        between heights and between bearings, round the turn. A height outside the table is refused rather than read
        from its edge."""
        bearing, height = np.broadcast_arrays(np.asarray(bearing, dtype=np.float64), np.asarray(height, dtype=np.float64))
        require(bool(np.isfinite(bearing).all()) and bool(np.isfinite(height).all()), "A table is read at finite bearings and heights")
        rows, columns = self.radii.shape
        row = (height - self.heights[0]) / (self.heights[1] - self.heights[0])
        outside = (row < 0.0) | (row > rows - 1)
        # The reason is worded only when there is one: the heights outside have a lowest and a highest only then.
        if outside.any():
            raise RuntimeError(f"The table is read at {int(outside.sum())} heights outside the {float(self.heights[0]):.4f} to "
                               f"{float(self.heights[-1]):.4f} it holds, from {float(height[outside].min()):.4f} to "
                               f"{float(height[outside].max()):.4f}")
        low = np.minimum(np.floor(row).astype(np.int64), rows - 2)
        up = row - low
        column = (bearing + math.pi) * columns / (2.0 * math.pi)
        whole = np.floor(column)
        across = column - whole
        left = whole.astype(np.int64) % columns
        right = (left + 1) % columns
        r = self.radii
        return ((1.0 - up) * ((1.0 - across) * r[low, left] + across * r[low, right])
                + up * ((1.0 - across) * r[low + 1, left] + across * r[low + 1, right]))


@dataclass(frozen=True, eq=False)
class Outline(Table):
    """The furthest crossings of a surface's level sections from the vertical axis through ``(0, axis_y)`` (``Table``).
    The sections' segments are kept (``segments`` ``(S, 2, 2)``, those of the height ``i`` from ``offsets[i]`` to
    ``offsets[i + 1]``), so that the outline can be measured again about another axis (``about``)."""
    axis_y: float
    segments: np.ndarray
    offsets: np.ndarray

    def __post_init__(self):
        super().__post_init__()
        require(math.isfinite(self.axis_y), "An outline's axis is at a finite y")
        require(self.segments.ndim == 3 and self.segments.shape[1:] == (2, 2) and bool(np.isfinite(self.segments).all()),
                "An outline's segments are (S, 2, 2): two finite ends each")
        require(len(self.offsets) == len(self.heights) + 1 and self.offsets[0] == 0 and self.offsets[-1] == len(self.segments)
                and bool(np.all(np.diff(self.offsets) >= 0)), "An outline's segments are listed height by height")

    def cut(self, row):
        """The section the outline measured at its height ``row``, its chords among its segments."""
        pieces = self.segments[self.offsets[row]:self.offsets[row + 1]]
        unknown = np.full(len(pieces), -1, dtype=np.int64)
        return Section(starts=pieces[:, 0], ends=pieces[:, 1], triangles=unknown, inward=unknown, outward=unknown)

    def about(self, axis_y):
        """The outline measured again about the vertical axis through ``(0, axis_y)``, from the same sections."""
        columns = self.radii.shape[1]
        bearings = Table.bearings(columns)
        radii = np.empty_like(self.radii)
        for row in range(len(self.heights)):
            found = reach(self.cut(row), np.array([0.0, axis_y]), bearings)
            missed = np.flatnonzero(~found.hit)
            require(len(missed) == 0, f"About the axis at y = {axis_y:.4f}, {len(missed)} level rays at {float(self.heights[row]):.4f} "
                                      "cross nothing: the axis is outside the section there")
            radii[row] = found.far
        return Outline(heights=self.heights.copy(), radii=radii, axis_y=float(axis_y), segments=self.segments.copy(),
                       offsets=self.offsets.copy())


def measure(sections, heights, columns, axis_y):
    """The outline of the level ``sections`` taken at ``heights``, about the axis through ``(0, axis_y)`` at ``columns``
    bearings, and the triangle each furthest crossing lies on (-1 a chord), ``(H, columns)``. Every ray must cross."""
    bearings = Table.bearings(columns)
    radii = np.empty((len(heights), columns))
    triangles = np.empty((len(heights), columns), dtype=np.int64)
    for row, (cut, height) in enumerate(zip(sections, heights)):
        found = reach(cut, np.array([0.0, axis_y]), bearings)
        missed = np.flatnonzero(~found.hit)
        require(len(missed) == 0, f"At {height:.4f}, {len(missed)} level rays from the axis cross nothing, the first at "
                                  f"{math.degrees(bearings[missed[0]]) if len(missed) else 0.0:.1f} degrees")
        radii[row], triangles[row] = found.far, found.triangle
    segments = np.concatenate([np.stack([cut.starts, cut.ends], axis=1) for cut in sections]).reshape(-1, 2, 2)
    offsets = np.concatenate([[0], np.cumsum([len(cut) for cut in sections])]).astype(np.int64)
    return Outline(heights=np.asarray(heights, dtype=np.float64), radii=radii, axis_y=float(axis_y), segments=segments,
                   offsets=offsets), triangles


def connected(triangles):
    """A label for each of ``triangles`` ``(T, 3)``: two that share an edge, or are joined by a chain of others that do,
    have the same."""
    triangles = np.asarray(triangles, dtype=np.int64)
    keys = edge_keys(triangles, np.roll(triangles, -1, axis=1), int(triangles.max()) + 1).ravel()
    owner = np.repeat(np.arange(len(triangles)), 3)
    order = np.argsort(keys, kind="stable")
    keys, owner = keys[order], owner[order]
    shared = np.flatnonzero(keys[1:] == keys[:-1])
    first, second = owner[shared], owner[shared + 1]
    label = np.arange(len(triangles))
    while True:
        before = label.copy()
        lowest = np.minimum(label[first], label[second])
        np.minimum.at(label, first, lowest)
        np.minimum.at(label, second, lowest)
        label = label[label]
        if np.array_equal(label, before):
            return label


@dataclass(frozen=True, eq=False)
class Without:
    """The outline of a closed surface measured with some of its triangles left out, and what shows that they were:

    - ``chord``: whether each furthest crossing lies on a chord across a gap the left-out triangles left;
    - ``chords``: the longest chord at each height, 0 where there is none;
    - ``on_left_out``: how many furthest crossings lie on a left-out triangle, which must be none;
    - ``beyond``: how far each furthest crossing lies past the nearest crossing of the left-out triangles on the same
      ray, -inf where the ray crosses none of them.
    """
    outline: Outline
    chord: np.ndarray
    chords: np.ndarray
    on_left_out: int
    beyond: np.ndarray


def without(points, triangles, left_out, heights, columns, axis_y):
    """The outline about the axis through ``(0, axis_y)`` of the closed surface of ``triangles`` over ``points``, with
    the triangles ``left_out`` (a mask) left out, at ``heights`` and ``columns`` bearings (``Outline``).

    What is kept must be one piece: a patch of it alone among the left-out triangles, on an arm, could be joined to the
    body by chords. The left-out triangles are measured too, on the same rays, so that the caller can show that no
    furthest crossing lies on one of them or beyond where the ray first meets them.
    """
    points = np.asarray(points, dtype=np.float64)
    triangles = np.asarray(triangles, dtype=np.int64)
    left_out = np.asarray(left_out, dtype=bool)
    require(left_out.shape == (len(triangles),), "The left-out triangles are a mask of the surface's triangles")
    kept, dropped = np.flatnonzero(~left_out), triangles[left_out]
    pieces = len(np.unique(connected(triangles[kept])))
    require(pieces == 1, f"What is kept of the surface falls into {pieces} pieces: a part of it is alone among the left-out triangles")
    removed = np.unique(edge_keys(dropped, np.roll(dropped, -1, axis=1), len(points)))
    centre = np.array([0.0, axis_y])
    bearings = Table.bearings(columns)
    sections, longest, nearest = [], [], []
    for height in heights:
        cut = section(points, triangles[kept], height)
        cut = Section(starts=cut.starts, ends=cut.ends, triangles=kept[cut.triangles], inward=cut.inward, outward=cut.outward)
        cut, lengths = cut.closed(removed, centre)
        sections.append(cut)
        longest.append(float(lengths.max()) if len(lengths) else 0.0)
        nearest.append(reach(section(points, dropped, height), centre, bearings).near)
    result, furthest = measure(sections, heights, columns, axis_y)
    nearest = np.array(nearest)
    on_left_out = int(left_out[furthest[furthest >= 0]].sum())
    beyond = np.where(np.isfinite(nearest), result.radii - nearest, -np.inf)
    return Without(outline=result, chord=furthest == -1, chords=np.array(longest), on_left_out=on_left_out, beyond=beyond)
