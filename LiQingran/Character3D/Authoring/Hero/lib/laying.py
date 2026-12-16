"""The hair laid over the outfit below the jaw, decided on the garments' own triangles. Plain numpy.

The garments the hair may lie on are kept as the triangles they are drawn with (``Cloth``; ``heroine.build`` gives it
those of the garments ``garments.cloth_outline`` measures, as Blender splits their faces). A point lies inside them when
the level ray from the garments' axis through it meets a garment further out: ``Cloth.furthest`` takes each triangle's
exact level section at the point's own height and tests the ray against it by the signs of its ends, as
``outline.reach`` does, so that the answer is the garments' own and not the cloth's outline read between the heights and
bearings it was measured at, which by the bow's loops falls up to 35 mm short (journal, section 132).

A piece of hair is held whole, as Blender draws it: between two points of a strand the curve Blender draws through them
(``CATMULL_ROM``), and a triangle of a card's face. A piece is held by the convex hull of its corners, the curve's four
control points or the triangle's three, which holds all of it: it is clear when the nearest the hull comes to the axis
is at least ``cards.CLEAR`` further out than the furthest any garment reaches over every height and bearing it covers
(``Cloth.highest``, the exact greatest over the triangles' parts within them, found at the corners of those parts). A
piece that is not is halved, the curve where its middle is, or quartered, and its parts held again, down to
``FINEST``; one still not clear there is moved out by what it lacks. So every point of every strand as drawn and of
every face below the jaw ends at least ``cards.CLEAR`` outside the garments, and a piece is moved at most what its
finest parts' boxes add to that.

Points are moved only along their level ray from the axis, so that their height and bearing stay, and only below the
jaw: above it the hair is the head's. What each point must move is spread along its strand and over its card
(``spread``): two neighbouring points' moves differ by at most ``STEEPEST`` times the distance between them, so that the
hair bends over what it is laid on rather than breaking round it. No point moves further than ``LAID_FURTHEST``, and no
span or edge changes its length by more than ``STRETCH`` of it; hair that would have to is refused.
"""
import math
from dataclasses import dataclass, replace

import numpy as np

from . import cards, outline
from .paths import require

# The furthest a point of the hair is moved to lay it over the garments, for a head of life size (it scales with the
# head). On the dressed heroine H, whose head is 0.975 of life size, her locks as grown lay up to 20.3 mm inside the
# garments at their points and 29.9 mm along the curves drawn through them, by the bow's loops, while they fell to the
# waist band; laid whole, they moved up to 31.7 mm (journal, section 132). Hair deeper than this was not grown over the
# cloth at all, and is refused. Cut at the collarbone the locks are not moved, and the furthest any of her hair is moved
# is 2.5 mm, the edge of a card of her back hair (journal, 2026-12-04): the bound stays where the long locks set it.
LAID_FURTHEST = 0.040
# The most two neighbouring points' moves may differ, for each metre between them: a strand laid over the bow's loop
# leans out of its fall by at most atan(0.25), 14 degrees, over the loop and back, rather than stepping out where it
# meets it, as the locks did when each point was laid on its own: 118 neighbours' moves then differed by more than
# 5 mm, 33 by more than 10 mm (journal, section 132).
STEEPEST = 0.25
# The most a span of a strand or an edge of a card may grow or shrink, as a share of its length: hair does not stretch.
# Moved out along rays that part, a piece also widens with how far it goes; on her the most was 19.2% for a span of a
# strand and 24.9% for an edge of a card while her locks fell to the waist band (journal, section 132), and is 2.2% and
# 3.7% since they were cut at the collarbone (journal, 2026-12-04, the second step; 12.9% for a card's edge on the garments
# before they were remade).
STRETCH = 0.30
# The finest part of a span or a card's face held whole, at life size. A part this size that is not clear moves its
# corners out by what its box lacks, which is more than the part itself lacks by at most how far the garments rise
# across a box this size.
FINEST = 0.002
# The most passes of measuring and moving: each moves what the last left inside, and parts beside the moved points.
PASSES = 16
# The cells the garments' triangles are filed in, by height and by bearing, metres and radians.
CELL_HEIGHT = 0.010
CELL_COLUMNS = 180
# How far past a triangle's bearings it is still filed: only to choose what is tested, which the signs then decide.
SLACK = 1e-9
# How far outside a box's side, in radians, a point still counts as on it: a box of no width, a straight piece of hair
# falling plumb, holds the points at its bearing whatever the last bit of their sines and cosines.
ON_SIDE = 1e-12
# The most pairs of a query and a triangle worked on at once, which bounds the memory a measure takes.
PAIRS = 500_000
# The curve Blender draws a strand of hair curves as, between each two of its points: a Catmull-Rom curve, uniform, its
# first and last points standing in for the points before and after the strand's ends. Between the points ``(P1, P2)``
# with ``P0`` before and ``P3`` after them it is the cubic Bezier curve whose control points these weights take from
# ``(P0, P1, P2, P3)``: P1, P1 + (P2 - P0) / 6, P2 - (P3 - P1) / 6 and P2, as Blender 5.2's evaluated curves are, to
# 1.2e-8 m on a strand of six points (journal, section 132). Laid with its straight spans held, the locks' curves as
# Blender draws them still lay inside the garments, by up to 2.6 mm (journal, section 132).
CATMULL_ROM = np.array([[0.0, 1.0, 0.0, 0.0], [-1.0 / 6.0, 1.0, 1.0 / 6.0, 0.0], [0.0, 1.0 / 6.0, 1.0, -1.0 / 6.0],
                        [0.0, 0.0, 1.0, 0.0]])


def below(points, jaw):
    """Which of ``points`` ``(..., 3)`` the hair is laid over the garments at: those below ``jaw``."""
    return np.asarray(points)[..., 2] < jaw


def _cross(first, second):
    return first[..., 0] * second[..., 1] - first[..., 1] * second[..., 0]


def _dot(first, second):
    return first[..., 0] * second[..., 0] + first[..., 1] * second[..., 1]


def _section(corners, level):
    """The level section at ``level`` ``(P,)`` of each triangle ``corners`` ``(P, 3, 3)``, as ``outline.section`` cuts it
    (a corner at the level counts as above it): whether it is cut, and its two ends ``(P, 2)`` where it is; and every
    edge's crossing ``(P, 3, 2)`` with whether that edge is crossed ``(P, 3)``."""
    following = np.roll(corners, -1, axis=1)
    above = corners[:, :, 2] >= level[:, None]
    crossed = above != np.roll(above, -1, axis=1)
    upper = np.where(above[:, :, None], corners, following)
    lower = np.where(above[:, :, None], following, corners)
    fall = upper[:, :, 2] - lower[:, :, 2]
    share = np.divide(upper[:, :, 2] - level[:, None], fall, out=np.zeros_like(fall), where=crossed)
    crossing = upper[:, :, :2] + share[:, :, None] * (lower[:, :, :2] - upper[:, :, :2])
    cut = crossed.sum(axis=1) == 2
    first = np.argmax(crossed, axis=1)
    second = 2 - np.argmax(crossed[:, ::-1], axis=1)
    rows = np.arange(len(corners))
    return cut, crossing[rows, first], crossing[rows, second], crossing, crossed


def _ray(start, end, heading):
    """How far the level ray from the axis along ``heading`` ``(P, 2)`` goes to the segment ``start`` to ``end``, by the
    signs of its ends against the ray's line, an end on the line counting as on its left, as ``outline.reach`` decides
    it; -inf where it does not cross it ahead of the axis."""
    side_start, side_end = _cross(heading, start), _cross(heading, end)
    crosses = (side_start >= 0.0) != (side_end >= 0.0)
    share = np.divide(side_start, side_start - side_end, out=np.zeros_like(side_start), where=crosses)
    distance = _dot(start + share[:, None] * (end - start), heading)
    return np.where(crosses & (distance > 0.0), distance, -np.inf)


@dataclass(frozen=True, eq=False)
class Cloth:
    """The garments' triangles, ``corners`` ``(T, 3, 3)``, about the vertical axis through ``(0, axis_y)``, filed by the
    cells of heights and bearings each covers (``order``, the triangles cell by cell, from ``starts``), with the furthest
    each triangle reaches from the axis (``reach``, at a corner) and the furthest the garments reach within each cell
    (``tops``, ``Cloth.highest`` of its box)."""
    corners: np.ndarray
    axis_y: float
    lowest: float
    rows: int
    order: np.ndarray
    starts: np.ndarray
    reach: np.ndarray
    tops: np.ndarray

    @staticmethod
    def made(corners, axis_y):
        """The cloth of the triangles ``corners`` ``(T, 3, 3)`` about the axis through ``(0, axis_y)``. A triangle that
        the axis passes through, or that goes half round it, has no bearings to be filed by, and is refused."""
        corners = np.asarray(corners, dtype=np.float64)
        require(corners.ndim == 3 and corners.shape[1:] == (3, 3) and len(corners) > 0 and bool(np.isfinite(corners).all()),
                "A cloth is triangles (T, 3, 3) of finite corners, one or more")
        require(math.isfinite(axis_y), "A cloth's axis is at a finite y")
        flat = corners[:, :, :2] - (0.0, axis_y)
        bearing = outline.bearing_of(flat[..., 0], flat[..., 1])
        spread = np.mod(bearing[:, 1:] - bearing[:, :1] + math.pi, 2.0 * math.pi) - math.pi
        low = bearing[:, 0] + np.minimum(0.0, spread.min(axis=1)) - SLACK
        high = bearing[:, 0] + np.maximum(0.0, spread.max(axis=1)) + SLACK
        wide = np.flatnonzero(high - low >= math.pi - 1e-6)
        require(len(wide) == 0, f"{len(wide)} triangles of the cloth go half round its axis or through it")
        heights = corners[:, :, 2]
        lowest = float(heights.min())
        rows = int(math.floor((float(heights.max()) - lowest) / CELL_HEIGHT)) + 1
        first_row = np.floor((heights.min(axis=1) - lowest) / CELL_HEIGHT).astype(np.int64)
        last_row = np.floor((heights.max(axis=1) - lowest) / CELL_HEIGHT).astype(np.int64)
        first_column = _column(low)
        last_column = first_column + (_column(high) - first_column) % CELL_COLUMNS
        columns = last_column - first_column + 1
        many = (last_row - first_row + 1) * columns
        triangle = np.repeat(np.arange(len(corners)), many)
        step = np.arange(int(many.sum())) - np.repeat(np.cumsum(many) - many, many)
        row = np.repeat(first_row, many) + step // np.repeat(columns, many)
        column = (np.repeat(first_column, many) + step % np.repeat(columns, many)) % CELL_COLUMNS
        cell = row * CELL_COLUMNS + column
        order = np.argsort(cell, kind="stable")
        filed = Cloth(corners=corners, axis_y=float(axis_y), lowest=lowest, rows=rows, order=triangle[order],
                      starts=np.searchsorted(cell[order], np.arange(rows * CELL_COLUMNS + 1)),
                      reach=np.hypot(flat[..., 0], flat[..., 1]).max(axis=1), tops=np.zeros(0))
        row, column = np.divmod(np.arange(rows * CELL_COLUMNS), CELL_COLUMNS)
        bottom, side = lowest + row * CELL_HEIGHT, -math.pi + column * (2.0 * math.pi / CELL_COLUMNS)
        return replace(filed, tops=filed.highest(bottom, bottom + CELL_HEIGHT, side, side + 2.0 * math.pi / CELL_COLUMNS))

    def about(self, points):
        """``points`` ``(N, 3)`` as their offsets ``(N, 2)`` from the axis, level, and their distances from it."""
        offset = np.asarray(points, dtype=np.float64)[:, :2] - (0.0, self.axis_y)
        return offset, np.hypot(offset[:, 0], offset[:, 1])

    def _cells(self, first_row, last_row, first_column, last_column):
        """For each query, the cells of the rows ``first_row`` to ``last_row`` and the columns ``first_column`` to
        ``last_column`` round the turn: ``(query, cell)`` pairs. Rows outside the cloth's have none."""
        first_row, last_row = np.maximum(first_row, 0), np.minimum(last_row, self.rows - 1)
        rows = np.maximum(last_row - first_row + 1, 0)
        columns = last_column - first_column + 1
        cells = rows * columns
        query = np.repeat(np.arange(len(cells)), cells)
        step = np.arange(int(cells.sum())) - np.repeat(np.cumsum(cells) - cells, cells)
        row = first_row[query] + step // columns[query]
        column = (first_column[query] + step % columns[query]) % CELL_COLUMNS
        return query, row * CELL_COLUMNS + column

    def _pairs(self, first_row, last_row, first_column, last_column, floor):
        """The queries in ranges whose pairs of a query and a triangle filed in one of its cells number at most
        ``PAIRS`` (but for a single query with more): for each range, its start and the pairs, ``(query, triangle)``,
        queries counted from the range's start, a triangle once for each of its cells the query reads, but for those that
        reach no further from the axis than the query's ``floor``."""
        query, cell = self._cells(first_row, last_row, first_column, last_column)
        filed = self.starts[cell + 1] - self.starts[cell]
        total = np.cumsum(np.bincount(query, weights=filed, minlength=len(first_row)))
        begin = 0
        while begin < len(first_row):
            reached = total[begin - 1] if begin else 0.0
            end = max(int(np.searchsorted(total, reached + PAIRS, side="right")), begin + 1)
            end = min(end, len(first_row))
            mine = slice(int(np.searchsorted(query, begin)), int(np.searchsorted(query, end)))
            start, many = self.starts[cell[mine]], filed[mine]
            step = np.arange(int(many.sum())) - np.repeat(np.cumsum(many) - many, many)
            asked, triangle = np.repeat(query[mine] - begin, many), self.order[np.repeat(start, many) + step]
            reaching = self.reach[triangle] > floor[begin:end][asked]
            yield begin, end, asked[reaching], triangle[reaching]
            begin = end

    def furthest(self, points, floor=None):
        """For each of ``points`` ``(N, 3)``, how far from the axis the furthest garment the level ray through it meets
        lies, at its own height: -inf where the ray meets none. A point on the axis has no level ray, and is refused.
        With ``floor`` ``(N,)``, triangles that reach no further than a point's floor are left out for it: where the
        answer is more than the floor it is the same, and where it is not, it is at most the floor."""
        points = np.asarray(points, dtype=np.float64)
        offset, radius = self.about(points)
        require(bool(np.all(radius > 0.0)), "A point of the hair lies on the cloth's axis, which has no level ray out")
        heading = offset / radius[:, None]
        row = np.floor((points[:, 2] - self.lowest) / CELL_HEIGHT).astype(np.int64)
        column = _column(outline.bearing_of(offset[:, 0], offset[:, 1]))
        result = np.full(len(points), -np.inf)
        floor = np.full(len(points), -np.inf) if floor is None else np.asarray(floor, dtype=np.float64)
        for begin, end, query, triangle in self._pairs(row, row, column, column, floor):
            corners = self.corners[triangle] - (0.0, self.axis_y, 0.0)
            cut, start, stop, _, _ = _section(corners, points[begin:end, 2][query])
            reach = np.where(cut, _ray(start, stop, heading[begin:end][query]), -np.inf)
            np.maximum.at(result[begin:end], query, reach)
        return result

    def highest(self, low, high, first, last, floor=None):
        """For each box of heights ``low`` to ``high`` and of bearings from ``first`` round to ``last`` (radians, ``last``
        at most half a turn on), the furthest from the axis any garment reaches within it: -inf where none does. It is
        the greatest of each triangle's part within the box, which, the distance from the axis being convex, lies at a
        corner of that part: a corner of the triangle, where an edge crosses the box's top or bottom or one of its
        sides, or where a ray along a corner of the box meets the triangle. ``floor`` leaves out triangles as
        ``furthest`` does."""
        low, high, first, last = (np.asarray(value, dtype=np.float64) for value in (low, high, first, last))
        floor = np.full(len(low), -np.inf) if floor is None else np.asarray(floor, dtype=np.float64)
        require(bool(np.all(high >= low)) and bool(np.all(last >= first)) and bool(np.all(last - first < math.pi)),
                "A box's heights rise and its bearings go less than half round")
        first_row = np.floor((low - self.lowest) / CELL_HEIGHT).astype(np.int64)
        last_row = np.floor((high - self.lowest) / CELL_HEIGHT).astype(np.int64)
        first_column = _column(first)
        last_column = first_column + (_column(last) - first_column) % CELL_COLUMNS
        heads = outline.heading(np.stack([first, last], axis=1))
        result = np.full(len(low), -np.inf)
        for begin, end, query, triangle in self._pairs(first_row, last_row, first_column, last_column, floor):
            corners = self.corners[triangle] - (0.0, self.axis_y, 0.0)
            top = _box_top(corners, low[begin:end][query], high[begin:end][query], heads[begin:end][query])
            np.maximum.at(result[begin:end], query, top)
        return result

    def below_top(self, low, high, first, last):
        """For each box as ``highest`` takes it, the greatest of the ``tops`` of the cells it covers: never less than
        ``highest`` gives, and quicker."""
        first_row = np.floor((np.asarray(low) - self.lowest) / CELL_HEIGHT).astype(np.int64)
        last_row = np.floor((np.asarray(high) - self.lowest) / CELL_HEIGHT).astype(np.int64)
        first_column = _column(first)
        last_column = first_column + (_column(last) - first_column) % CELL_COLUMNS
        query, cell = self._cells(first_row, last_row, first_column, last_column)
        result = np.full(len(first_row), -np.inf)
        np.maximum.at(result, query, self.tops[cell])
        return result


def _column(bearing):
    """The cell column of each of ``bearing`` (radians), round the turn."""
    return np.floor((np.asarray(bearing) + math.pi) * CELL_COLUMNS / (2.0 * math.pi)).astype(np.int64) % CELL_COLUMNS


def _box_top(corners, low, high, heads):
    """For each triangle ``corners`` ``(P, 3, 3)``, level offsets about the axis, the furthest from it any point of the
    triangle lies whose height is from ``low`` to ``high`` and whose bearing is between ``heads[:, 0]`` and
    ``heads[:, 1]`` ``(P, 2, 2)``, anticlockwise less than half round: -inf where none is."""
    first, last = heads[:, 0], heads[:, 1]
    middle = first + last

    def within(spot):
        # A point on a side of the box is within it, its bearing worked out to the last bit or not.
        slack = ON_SIDE * np.hypot(spot[:, 0], spot[:, 1])
        return (_cross(first, spot) >= -slack) & (_cross(spot, last) >= -slack) & (_dot(spot, middle) > 0.0)

    best = np.full(len(corners), -np.inf)

    def take(value, keep):
        np.maximum(best, np.where(keep, value, -np.inf), out=best)

    for k in range(3):
        spot, height = corners[:, k, :2], corners[:, k, 2]
        take(np.hypot(spot[:, 0], spot[:, 1]), (height >= low) & (height <= high) & within(spot))
    for level in (low, high):
        cut, start, end, crossing, crossed = _section(corners, level)
        for k in range(3):
            spot = crossing[:, k]
            take(np.hypot(spot[:, 0], spot[:, 1]), crossed[:, k] & within(spot))
        for head in (first, last):
            take(np.where(cut, _ray(start, end, head), -np.inf), cut)
    following = np.roll(corners, -1, axis=1)
    for head in (first, last):
        sides = _cross(head[:, None, :], corners[:, :, :2])
        after = np.roll(sides, -1, axis=1)
        crossed = (sides >= 0.0) != (after >= 0.0)
        share = np.divide(sides, sides - after, out=np.zeros_like(sides), where=crossed)
        spot = corners + share[:, :, None] * (following - corners)
        along = _dot(spot[:, :, :2], head[:, None, :])
        keep = crossed & (along > 0.0) & (spot[:, :, 2] >= low[:, None]) & (spot[:, :, 2] <= high[:, None])
        take(np.where(keep, along, -np.inf).max(axis=1), keep.any(axis=1))
    return best


@dataclass(frozen=True)
class Laid:
    """What laying a strand set or a card over the garments did: how many of its points it moved, the furthest, in
    metres; the steepest difference between two neighbouring points' moves for each metre between them; the most a
    span or an edge grew or shrank, as a share of its length; and the passes of measuring and moving it took."""
    points: int
    furthest: float
    steepest: float
    stretch: float
    passes: int


def _bearing_spread(offsets):
    """The bearings ``(N, K)`` of the level offsets ``offsets`` ``(N, K, 2)`` about the axis, as the first of each and
    how far the others lie from it, the shorter way round: the first, the least and the most."""
    bearing = outline.bearing_of(offsets[..., 0], offsets[..., 1])
    spread = np.mod(bearing - bearing[:, :1] + math.pi, 2.0 * math.pi) - math.pi
    return bearing[:, 0], spread.min(axis=1), spread.max(axis=1)


def _nearest_on_segment(start, end):
    """How near the axis each level segment ``start`` to ``end`` ``(N, 2)``, offsets from it, comes."""
    along = end - start
    length = _dot(along, along)
    share = np.clip(np.divide(-_dot(start, along), length, out=np.zeros_like(length), where=length > 0.0), 0.0, 1.0)
    spot = start + share[:, None] * along
    return np.hypot(spot[:, 0], spot[:, 1])


def _lacking(cloth, corners, owner, owners, jaw, margin, finest):
    """How far each of ``owners`` pieces of hair lacks of lying ``margin`` outside the garments below ``jaw``: the
    pieces ``corners`` ``(N, K, 3)``, the convex hull of each, three corners a face and four a curve's control points,
    each part of the piece ``owner``. A piece is clear when the nearest its hull comes to the
    axis is ``margin`` further out than the furthest the garments reach over its heights and bearings, by the cells'
    greatest first and the triangles' own next; one that is not is cut in two or in four (``_halved``) and its parts held
    again, down to ``finest`` across, where what it lacks is its owner's."""
    lacking = np.zeros(owners)
    pairs = [(first, second) for first in range(corners.shape[1]) for second in range(first + 1, corners.shape[1])]
    while len(corners):
        low = corners[:, :, 2].min(axis=1)
        keep = low < jaw
        corners, owner, low = corners[keep], owner[keep], low[keep]
        if not len(corners):
            break
        high = np.minimum(corners[:, :, 2].max(axis=1), jaw)
        offsets = corners[:, :, :2] - (0.0, cloth.axis_y)
        first, least, most = _bearing_spread(offsets)
        require(bool(np.all(most - least < math.pi - 1e-6)), "A piece of the hair goes half round the cloth's axis")
        # The hull's level shadow is the hull of its corners' shadows, whose edges are among the segments between them:
        # the nearest it comes to the axis, which lies outside it, is the nearest any of them comes.
        nearest = np.minimum.reduce([_nearest_on_segment(offsets[:, first_corner], offsets[:, second_corner])
                                     for first_corner, second_corner in pairs])
        box = (low, high, first + least, first + most)
        across = np.max([np.linalg.norm(corners[:, first_corner] - corners[:, second_corner], axis=1)
                         for first_corner, second_corner in pairs], axis=0)
        short = cloth.below_top(*box) + margin - nearest
        # A piece longer than a cell is cut before its triangles are read: its cells' greatest is the furthest the
        # garments reach anywhere near it, and its parts' cells nearer each.
        near = np.flatnonzero((short > 0.0) & (across <= CELL_HEIGHT))
        exact = np.zeros(len(corners))
        exact[near] = cloth.highest(*(value[near] for value in box), floor=nearest[near] - margin) + margin - nearest[near]
        short = np.where(across <= CELL_HEIGHT, exact, short)
        failing = short > 0.0
        fine = failing & (across <= finest)
        np.maximum.at(lacking, owner[fine], short[fine])
        split = failing & ~fine
        corners, owner = _halved(corners[split]), np.repeat(owner[split], 4 if corners.shape[1] == 3 else 2)
    return lacking


def _halved(corners):
    """Each piece ``corners`` ``(N, K, 3)`` cut into its halves, a curve (its four control points) where it is halfway
    along, by de Casteljau's construction, or into its quarters, a face (its three corners), by its edges' middles."""
    if corners.shape[1] == 4:
        a, b, c, d = corners[:, 0], corners[:, 1], corners[:, 2], corners[:, 3]
        ab, bc, cd = 0.5 * (a + b), 0.5 * (b + c), 0.5 * (c + d)
        abc, bcd = 0.5 * (ab + bc), 0.5 * (bc + cd)
        middle = 0.5 * (abc + bcd)
        return np.stack([np.stack([a, ab, abc, middle], axis=1), np.stack([middle, bcd, cd, d], axis=1)], axis=1).reshape(-1, 4, 3)
    a, b, c = corners[:, 0], corners[:, 1], corners[:, 2]
    ab, bc, ca = 0.5 * (a + b), 0.5 * (b + c), 0.5 * (c + a)
    return np.stack([np.stack(parts, axis=1) for parts in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))], axis=1).reshape(-1, 3, 3)


def _leaning(offsets):
    """For each piece of corners' level offsets ``(N, K, 2)``, the least share of a corner's outward move that reaches
    any point of the piece outwards: the cosine of the bearings the piece spans."""
    _, least, most = _bearing_spread(offsets)
    return np.cos(most - least)


def _spread_along(required, gaps):
    """``required`` ``(S, P)`` raised as little as makes no two neighbours along a strand differ by more than
    ``STEEPEST`` times ``gaps`` ``(S, P - 1)``, the distances between them."""
    spread = required.copy()
    for k in range(1, spread.shape[1]):
        np.maximum(spread[:, k], spread[:, k - 1] - STEEPEST * gaps[:, k - 1], out=spread[:, k])
    for k in range(spread.shape[1] - 2, -1, -1):
        np.maximum(spread[:, k], spread[:, k + 1] - STEEPEST * gaps[:, k], out=spread[:, k])
    return spread


def _spread_over(required, edges, lengths):
    """``required`` ``(V,)`` raised as little as makes no two ends of ``edges`` ``(E, 2)`` differ by more than
    ``STEEPEST`` times their ``lengths``."""
    spread = required.copy()
    while True:
        reached = spread.copy()
        np.maximum.at(reached, edges[:, 0], spread[edges[:, 1]] - STEEPEST * lengths)
        np.maximum.at(reached, edges[:, 1], spread[edges[:, 0]] - STEEPEST * lengths)
        if np.array_equal(reached, spread):
            return spread
        spread = reached


def _settle(what, cloth, points, pieces, weights, moved_at, moving, spread, jaw, scale):
    """Moves ``points`` ``(N, 3)`` out along their level rays until each below ``jaw`` and every one of ``pieces``
    ``(M, J)`` lies clear of the garments by ``cards.CLEAR`` at ``scale``: each piece the hull of the corners ``weights``
    ``(K, J)`` take from its points, of which those at its places ``moved_at`` are moved out by what it lacks. ``spread``
    raises what each point must move so that its neighbours' moves differ little enough. Returns the moves and the
    passes taken."""
    margin, finest, furthest = cards.CLEAR * scale, FINEST * scale, LAID_FURTHEST * scale
    offsets, radius = cloth.about(points[moving])
    require(bool(np.all(radius > 0.0)), "A point of the hair lies on the cloth's axis, which has no level ray out")
    outward = np.zeros((len(points), 2))
    outward[moving] = offsets / radius[:, None]
    moves = np.zeros(len(points))
    required = moves.copy()
    required[moving] = np.maximum(cloth.furthest(points[moving], floor=radius - margin) + margin - radius, 0.0)
    live = np.flatnonzero(moving[pieces].any(axis=1))
    for passes in range(1, PASSES + 1):
        now = points.copy()
        now[:, :2] += moves[:, None] * outward
        corners = np.einsum("kj,mjd->mkd", weights, now[pieces[live]])
        short = _lacking(cloth, corners, np.arange(len(live)), len(live), jaw, margin, finest)
        lacking = np.flatnonzero(short > 0.0)
        share = _leaning(corners[lacking, :, :2] - (0.0, cloth.axis_y))
        require(bool(np.all(share > 0.5)), f"A piece of the {what} spans more than a sixth of a turn about the cloth's axis")
        for k in moved_at:
            ends = pieces[live[lacking], k]
            np.maximum.at(required, ends, moves[ends] + short[lacking] / share)
        if np.all(required <= moves):
            return moves, passes
        raised = spread(np.maximum(required, moves))
        above = ~moving & (raised > 0.0)
        require(not above.any(), f"The {what} would be moved above the jaw, by up to {1000.0 * raised[above].max(initial=0.0):.1f} mm, "
                                 f"to lie over the garments below it")
        deepest = float(raised.max())
        require(deepest <= furthest, f"A point of the {what} lies {deepest * 1000.0:.1f} mm inside the garments, deeper than the "
                                     f"{furthest * 1000.0:.1f} mm it may be moved to lay it over them")
        changed = raised > moves
        moves, required = raised, raised.copy()
        live = live[changed[pieces[live]].any(axis=1)]
    raise RuntimeError(f"The {what} still lies inside the garments after {PASSES} passes of laying it over them")


def _report(points, laid, moves, pairs):
    """``Laid`` of moving ``points`` to ``laid`` by ``moves``, neighbours being ``pairs`` ``(E, 2)``."""
    before = np.linalg.norm(points[pairs[:, 0]] - points[pairs[:, 1]], axis=1)
    after = np.linalg.norm(laid[pairs[:, 0]] - laid[pairs[:, 1]], axis=1)
    require(bool(np.all(before > 0.0)), "Two neighbouring points of the hair lie on one another")
    steepest = float((np.abs(moves[pairs[:, 0]] - moves[pairs[:, 1]]) / before).max(initial=0.0))
    stretch = float((np.abs(after - before) / before).max(initial=0.0))
    return int(np.count_nonzero(moves)), float(moves.max(initial=0.0)), steepest, stretch


def strands(positions, cloth, jaw, scale):
    """``positions`` ``(S, P, 3)``, a strand set's points, laid over ``cloth`` (``Cloth``) below ``jaw``, the head
    ``scale`` times life size: every point below the jaw and the curve Blender draws between each two neighbours
    (``CATMULL_ROM``) where any of the four points it is drawn by lies there clear of the garments by ``cards.CLEAR``, its
    moves spread along its strand. Returns the points laid, how far each moved, ``(S, P)``, and ``Laid``."""
    positions = np.asarray(positions, dtype=np.float64)
    require(positions.ndim == 3 and positions.shape[1] >= 2 and positions.shape[2] == 3 and bool(np.isfinite(positions).all()),
            "A strand set is finite points (S, P, 3), two or more a strand")
    count, length, _ = positions.shape
    flat = positions.reshape(-1, 3)
    index = np.arange(count * length).reshape(count, length)
    spans = np.stack([index[:, :-1].ravel(), index[:, 1:].ravel()], axis=1)
    # Each span's four points, those before and after it its own ends at the strand's ends.
    padded = np.concatenate([index[:, :1], index, index[:, -1:]], axis=1)
    drawn = np.stack([padded[:, step:step + length - 1].ravel() for step in range(4)], axis=1)
    gaps = np.linalg.norm(np.diff(positions, axis=1), axis=2)

    def spread(required):
        return _spread_along(required.reshape(count, length), gaps).ravel()

    moves, passes = _settle("hair", cloth, flat, drawn, CATMULL_ROM, (1, 2), below(flat, jaw), spread, jaw, scale)
    laid = flat.copy()
    laid[:, :2] += moves[:, None] * np.divide(flat[:, :2] - (0.0, cloth.axis_y), cloth.about(flat)[1][:, None],
                                              out=np.zeros((len(flat), 2)), where=moves[:, None] > 0.0)
    return _finished("hair", flat, laid, moves, spans, passes, (count, length))


def mesh(points, triangles, cloth, jaw, scale):
    """``points`` ``(V, 3)`` of a hair card whose faces are ``triangles`` ``(F, 3)``, laid over ``cloth`` (``Cloth``)
    below ``jaw``, the head ``scale`` times life size: every point below the jaw and every face with a corner there
    clear of the garments by ``cards.CLEAR``, its moves spread over the card's edges. Returns the points laid, how far
    each moved, ``(V,)``, and ``Laid``."""
    points = np.asarray(points, dtype=np.float64)
    triangles = np.asarray(triangles, dtype=np.int64)
    require(points.ndim == 2 and points.shape[1] == 3 and bool(np.isfinite(points).all()), "A card's points are finite (V, 3)")
    require(triangles.ndim == 2 and triangles.shape[1] == 3 and bool(np.all((triangles >= 0) & (triangles < len(points)))),
            "A card's faces are triangles (F, 3) of its points")
    edges = np.unique(np.sort(np.concatenate([triangles[:, [0, 1]], triangles[:, [1, 2]], triangles[:, [2, 0]]]), axis=1), axis=0)
    lengths = np.linalg.norm(points[edges[:, 0]] - points[edges[:, 1]], axis=1)

    def spread(required):
        return _spread_over(required, edges, lengths)

    moves, passes = _settle("card", cloth, points, triangles, np.eye(3), (0, 1, 2), below(points, jaw), spread, jaw, scale)
    laid = points.copy()
    laid[:, :2] += moves[:, None] * np.divide(points[:, :2] - (0.0, cloth.axis_y), cloth.about(points)[1][:, None],
                                              out=np.zeros((len(points), 2)), where=moves[:, None] > 0.0)
    return _finished("card", points, laid, moves, edges, passes, (len(points),))


def _finished(what, points, laid, moves, pairs, passes, shape):
    """The laid points, the moves and ``Laid``, ``shape`` theirs, once the spans or edges ``pairs`` are seen to have
    kept their lengths within ``STRETCH``."""
    moved, furthest, steepest, stretch = _report(points, laid, moves, pairs)
    require(stretch <= STRETCH, f"Laying the {what} over the garments would make a span or an edge {100.0 * stretch:.0f}% longer or "
                                f"shorter, more than the {100.0 * STRETCH:.0f}% it may")
    return (laid.reshape(*shape, 3), moves.reshape(shape),
            Laid(points=moved, furthest=furthest, steepest=steepest, stretch=stretch, passes=passes))
