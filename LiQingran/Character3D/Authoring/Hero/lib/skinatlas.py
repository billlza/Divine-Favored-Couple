"""The skin's surface as materials and as textures: which material each face of a skin object wears, and where on
which texture each face of the figure's skin is baked.

A skin object is the head's own skin, as the look-development stage builds it, or the figure's (``lib/figure.py``),
which holds the head's skin, the bridge across the neck and the body in one surface. Both wear the head's skin and the
inside of the mouth on the head's faces, and the figure the body's skin on the rest (``lib/head.py``).

The figure's skin is baked into two sets of textures (``stages/s40_bake.py``; journal, section 96). The
head's holds the face, the head base's UV tile 1001, as the head base lays it out. The body's holds the body and the
bridge, as the body generator lays them out, and the islands of the head base's tile 1002 (``islands``): the back of
the head with the neck down to the seam; the inside of the mouth with the inner faces of the lips; and each eye's
socket with the margins of its lids. Each is moved into the space the generator's head, cut away at the neck, left free
(``placement``), turned and shrunk on its own, until its faces along its edge have as many pixels to a metre as the
skin it meets there (``matched``; journal, section 103): the back of the head as the bridge along the seam, so that
the seam at the base of the neck lies within one texture at one density, and the baked detail, and the pores' tile the
runtime repeats over each set, are as fine on either side of it; the mouth and the eyes as the face along their edges
in the head set's normal map, which is as large as the body set's maps. The pores' tile is repeated once over each set,
by the set's mean density (``bake.description``): on the islands that meet the face, as dense as the face along their
edges, its cells are smaller than on the face beside them, by 6.5 times along the lips and the lids (journal, section
105).

Pure numpy, so that the tests can check it without Blender.
"""
from collections import namedtuple

import numpy as np

from . import connected, figure, ict
from .paths import require

# The material slots of a skin object, in order: the head's skin, the inside of the mouth, which the gums and the tongue
# wear too, and the body's skin, which only the figure's skin has.
SKIN, MOUTH, BODY = 0, 1, 2


def slots(first, body):
    """The material slot of each face of a skin object: BODY for a face of the body's, MOUTH for a face of the head's
    whose first corner is a vertex of the head base's mouth socket (``ict.REGIONS``), as the look-development stage has
    always told the inside of the mouth from the skin, and SKIN for every other face.

    ``first`` holds, for each face, the head base's vertex its first corner is, or -1 where that is none of the head
    base's; ``body`` whether each face is the body's. Every face of the head's skin begins at one of the head base's
    vertices, and no face of the body in the mouth socket: what does otherwise is refused.
    """
    first, body = np.asarray(first), np.asarray(body)
    require(first.ndim == 1 and first.shape == body.shape and body.dtype == bool and first.dtype.kind == "i",
            "A skin's faces have one first vertex and one flag of the body's for each face")
    require(bool(np.all((first >= -1) & (first < ict.VERTEX_COUNT))),
            "A skin's faces begin at the head base's vertices, or at -1 for none of them")
    start, stop = ict.REGIONS["mouth_socket"]
    mouth = (first >= start) & (first < stop)
    require(not bool(np.any(mouth & body)), "A face of the body begins at a vertex of the head base's mouth socket")
    require(bool(np.all(body | (first >= 0))), "A face of the head's skin begins at a vertex that is none of the head base's")
    return np.where(body, BODY, np.where(mouth, MOUTH, SKIN)).astype(np.int32)


# The texture sets, by the index ``sets`` gives each face: the head's, and the body's.
HEAD_SET, BODY_SET = 0, 1
SET_NAMES = ("head", "body")
# The body set's textures are 2048 pixels square (plan B.2), and the placement is found on a grid of their pixels. A
# GUTTER of pixels at that size lies between each island of the head base's tile and every island of the body, every
# other island of the tile and the texture's edge: the bake's margin fills it from both sides, so that a texel of one
# island never lies within four texels of the other's at the fourth mip level.
BODY_SIZE = 2048
GUTTER = 8
# How finely an island of the head base's tile is drawn, in pixels across the tile, before it is shrunk onto that grid.
DRAWN = 4096

# How an island of tile 1002 is moved into the body set: turned ``turns`` quarter turns anticlockwise about the tile's
# centre, then shrunk by ``scale`` and moved by ``offset``, in the body set's UV.
Placement = namedtuple("Placement", "scale turns offset")
# Where each face of the figure is baked: its material slot (``slots``), its texture set (HEAD_SET or BODY_SET), each
# corner's UV in its set's texture, the island of tile 1002 each face lies in (``islands``; -1 for every face of tile
# 1001 and of the body), and the placement that moved each island, in the islands' order.
Layout = namedtuple("Layout", "slot texture_set uv island placements")


def tiles(uv, starts):
    """The UV tile each face lies in, from its corners' UV ``uv`` and its first corners ``starts`` (with the end after
    the last): 0 for tile 1001, u in [0, 1], and 1 for tile 1002, u in [1, 2], v in [0, 1] for both. A face that crosses
    from one tile to another is refused."""
    uv, starts = np.asarray(uv, dtype=np.float64), np.asarray(starts)
    require(uv.ndim == 2 and uv.shape[1] == 2 and starts[0] == 0 and starts[-1] == len(uv), "Per-corner UVs and the faces' first corners")
    require(bool(np.all((uv[:, 0] >= 0.0) & (uv[:, 0] <= 2.0) & (uv[:, 1] >= 0.0) & (uv[:, 1] <= 1.0))),
            "Every UV lies in tile 1001 or 1002")
    face = np.repeat(np.arange(len(starts) - 1), np.diff(starts))
    centre = np.zeros(len(starts) - 1)
    np.add.at(centre, face, uv[:, 0])
    tile = np.floor(centre / np.diff(starts)).astype(np.int64)
    require(bool(np.all((uv[:, 0] >= tile[face]) & (uv[:, 0] <= tile[face] + 1.0))), "A face crosses from one UV tile to another")
    return tile


def sets(slot, tile):
    """The texture set of each face, from its material slot ``slot`` (``slots``) and UV tile ``tile`` (``tiles``):
    HEAD_SET for the head's skin in tile 1001, the face, and BODY_SET for every other face. The body's faces lie in
    tile 1001, as the generator lays them out, and the inside of the mouth in tile 1002: anything else is refused."""
    slot, tile = np.asarray(slot), np.asarray(tile)
    require(slot.shape == tile.shape and bool(np.all(np.isin(tile, (0, 1)))), "A slot and a tile for each face")
    require(bool(np.all(tile[slot == BODY] == 0)) and bool(np.all(tile[slot == MOUTH] == 1)),
            "The body's faces lie in tile 1001 and the inside of the mouth in tile 1002")
    return np.where((slot == SKIN) & (tile == 0), HEAD_SET, BODY_SET).astype(np.int32)


def triangles(uv, starts, chosen):
    """The UV triangles (count, 3, 2) of the ``chosen`` faces, each face cut into a fan from its first corner."""
    uv, starts, chosen = np.asarray(uv, dtype=np.float64), np.asarray(starts), np.asarray(chosen, dtype=bool)
    found = list(_fans(starts, chosen, lambda corner: uv[corner]))
    return np.concatenate(found) if found else np.zeros((0, 3, 2))


def footprint(tris, size):
    """The pixels of a grid ``size`` square over the unit square that any part of the triangles ``tris`` (count, 3, 2)
    lies in, as booleans (row, column): a row for each step in v and a column for each step in u.

    Every pixel a triangle covers is marked, however small or thin it is: the pixels whose centres it holds, the pixels
    of points along its edges no more than half a pixel apart, and then every pixel next to one of those, which holds
    whatever a triangle covers between them. A triangle reaching past the grid is drawn only where it is on it.
    """
    grid = np.zeros((size, size), dtype=bool)
    pixels = np.asarray(tris, dtype=np.float64) * size
    for a, b, c in pixels:
        for start, end in ((a, b), (b, c), (c, a)):
            steps = int(np.ceil(2.0 * np.abs(end - start).max())) + 1
            along = start + np.linspace(0.0, 1.0, steps + 1)[:, None] * (end - start)
            _mark(grid, np.floor(along[:, 1]).astype(np.int64), np.floor(along[:, 0]).astype(np.int64))
        low, high = np.floor(np.minimum(np.minimum(a, b), c)).astype(np.int64), np.ceil(np.maximum(np.maximum(a, b), c)).astype(np.int64)
        u, v = np.meshgrid(np.arange(low[0], high[0] + 1) + 0.5, np.arange(low[1], high[1] + 1) + 0.5)
        sides = [(q[0] - p[0]) * (v - p[1]) - (q[1] - p[1]) * (u - p[0]) for p, q in ((a, b), (b, c), (c, a))]
        least, most = np.minimum(np.minimum(sides[0], sides[1]), sides[2]), np.maximum(np.maximum(sides[0], sides[1]), sides[2])
        inside = (least >= 0.0) | (most <= 0.0)
        _mark(grid, np.floor(v[inside]).astype(np.int64), np.floor(u[inside]).astype(np.int64))
    return dilated(grid, 1)


def _mark(grid, rows, columns):
    on = (rows >= 0) & (rows < grid.shape[0]) & (columns >= 0) & (columns < grid.shape[1])
    grid[rows[on], columns[on]] = True


def dilated(grid, reach):
    """``grid`` with every pixel within ``reach`` pixels of a marked one marked too, along rows, columns and diagonals."""
    grid = np.asarray(grid, dtype=bool)
    for _ in range(reach):
        grown = grid.copy()
        grown[1:] |= grid[:-1]
        grown[:-1] |= grid[1:]
        grid = grown.copy()
        grown[:, 1:] |= grid[:, :-1]
        grown[:, :-1] |= grid[:, 1:]
        grid = grown
    return grid


def turned(uv, turns):
    """The UVs ``uv`` of tile 1002, moved to [0, 1] and turned ``turns`` quarter turns anticlockwise about its centre."""
    moved = np.asarray(uv, dtype=np.float64) - np.array([1.0, 0.0])
    for _ in range(turns % 4):
        moved = np.stack([1.0 - moved[..., 1], moved[..., 0]], axis=-1)
    return moved


def placed(uv, placement):
    """The UVs ``uv`` of tile 1002 where ``placement`` puts them in the body set."""
    return placement.scale * turned(uv, placement.turns) + np.asarray(placement.offset)


def shrunk(drawn, scale, size):
    """The pixels of a grid ``size`` square that the unit square drawn finely as ``drawn`` (``footprint``) covers once
    shrunk by ``scale`` from its corner: every pixel that any part of any marked fine pixel falls in."""
    fine = drawn.shape[0]
    ratio = scale * size / fine
    # A fine pixel smaller than a pixel of the grid falls in no more than the pixels its four corners fall in.
    require(ratio < 1.0, f"A tile drawn finer than the grid it is shrunk onto, not {fine} pixels across onto {scale * size}")
    extent = int(np.ceil(scale * size)) + 1
    grid = np.zeros((extent, extent), dtype=bool)
    rows, columns = np.nonzero(drawn)
    for row_edge in (0.0, 1.0 - 1e-9):
        for column_edge in (0.0, 1.0 - 1e-9):
            grid[np.floor((rows + row_edge) * ratio).astype(np.int64), np.floor((columns + column_edge) * ratio).astype(np.int64)] = True
    return grid


def islands(made, chosen):
    """The island of the UV layout each of the ``chosen`` faces of the figure ``made`` lies in, -1 for every other
    face: faces that share a corner, one of the figure's vertices at one UV, lie in one island. The islands are numbered
    in the order of their first faces."""
    sizes = np.diff(made.starts)
    face_of = np.repeat(np.arange(len(sizes)), sizes)
    chosen = np.asarray(chosen, dtype=bool)
    require(chosen.shape == sizes.shape, "One choice for each face")
    picked = np.flatnonzero(chosen[face_of])
    # A corner, by its vertex and the bits of its UV, a zero of either sign as one (-0 + 0 is +0); each joins its face to
    # the face of the first corner like it.
    keys = np.concatenate([np.asarray(made.corners, dtype=np.int64)[picked, None],
                           np.ascontiguousarray(np.asarray(made.uv, dtype=np.float64)[picked] + 0.0).view(np.int64)], axis=1)
    _, first, same = np.unique(keys, axis=0, return_index=True, return_inverse=True)
    labels = connected.components(len(sizes), np.stack([face_of[picked], face_of[picked[first]][same.ravel()]], axis=1))
    island = np.full(len(sizes), -1, dtype=np.int64)
    island[chosen] = np.unique(labels[chosen], return_inverse=True)[1].ravel()
    return island


def free_places(taken, island):
    """Where ``island`` can be laid on ``taken`` without covering any of its marked pixels: booleans (row, column)
    over the places its first pixel can take with the whole of it on the grid."""
    size = taken.shape[0]
    height, width = island.shape
    if height > size or width > size:
        return np.zeros((0, 0), dtype=bool)
    shape = (size + height, size + width)
    product = np.fft.rfft2(taken.astype(np.float64), shape) * np.conj(np.fft.rfft2(island.astype(np.float64), shape))
    covered = np.fft.irfft2(product, shape)[:size - height + 1, :size - width + 1]
    return covered < 0.5


def placement(taken, tile, scale, size=BODY_SIZE, gutter=GUTTER, drawn=DRAWN):
    """Where an island of tile 1002, shrunk by ``scale``, is laid in the body set, with ``gutter`` pixels between it and
    whatever is there and the texture's edges: turned by the fewest quarter turns at which it fits, at the first place
    that is free in the order of the rows, then the columns. An island that fits nowhere is refused.

    ``taken`` is the grid of the body set's pixels that are taken (the ``footprint`` of what is laid there), and
    ``tile`` the island's UV triangles in tile 1002 (``triangles``). The island is drawn finely over the square that
    holds it from its lowest corner, ``drawn`` pixels to the tile's width, as every pixel it touches (``footprint``),
    shrunk onto the grid (``shrunk``), cut to the rows and columns it covers and grown by the gutter; grown so, it is
    laid only where all of it is on the grid, which keeps the gutter between the island and the texture's edges.
    """
    require(0.0 < scale <= 1.0 and gutter >= 2, f"An island shrunk by a scale in (0, 1], not {scale}, and a gutter of two pixels or more")
    for turns in range(4):
        local = turned(tile, turns).reshape(-1, 2)
        low = local.min(axis=0)
        span = float((local.max(axis=0) - low).max())
        fine = footprint((turned(tile, turns) - low) / span, int(np.ceil(drawn * span)))
        grid = shrunk(fine, scale * span, size)
        rows, columns = np.nonzero(grid)
        island = dilated(np.pad(grid[:rows.max() + 1, :columns.max() + 1], gutter), gutter)
        free = free_places(taken, island)
        if free.any():
            row, column = np.argwhere(free)[0]
            # The island's square about it begins a gutter into the place found.
            return Placement(float(scale), turns, (float(column + gutter) / size - scale * float(low[0]),
                                                   float(row + gutter) / size - scale * float(low[1])))
    raise RuntimeError(f"An island of tile 1002 shrunk by {scale} fits nowhere in the space left free")


def matched(made, island):
    """The scale at which the faces of the island ``island`` of tile 1002 (booleans over the figure ``made``'s faces;
    ``islands``) have, where they meet the rest of the skin, as many pixels to a metre as the faces they meet there, in
    a texture of the same size.

    The island that holds the seam, the back of the head with the neck, is measured along the seam: its faces with a
    corner on the head's open edge (``figure.Figure.loop``), which must be all the head's faces with one, against the
    bridge's. Every other, the inside of the mouth with the inner lips or an eye's socket with the margins of its lids,
    is measured along its edge in the head base: its faces with a corner that a face of tile 1001 has too, against those
    faces of the face. An island that meets neither is refused."""
    sizes = np.diff(made.starts)
    face_of = np.repeat(np.arange(len(sizes)), sizes)
    island = np.asarray(island, dtype=bool)

    def touching(vertices):
        found = np.zeros(len(sizes), dtype=bool)
        np.logical_or.at(found, face_of, np.isin(made.corners, vertices))
        return found

    seam = touching(made.loop)
    if np.any(island & seam):
        require(np.array_equal(island & seam, seam & (made.material == figure.HEAD)),
                "The head's faces along the seam lie in one island of tile 1002")
        near, across = island & seam, seam & (made.material == figure.BODY)
    else:
        face = (tiles(made.uv, made.starts) == 0) & (made.material == figure.HEAD)
        edge = np.intersect1d(made.corners[island[face_of]], made.corners[face[face_of]])
        require(edge.size > 0, "An island of tile 1002 meets neither the seam nor the face")
        near, across = island & touching(edge), face & touching(edge)
    return (density(made.points, made.corners, made.starts, made.uv, across, BODY_SIZE)
            / density(made.points, made.corners, made.starts, made.uv, near, BODY_SIZE))


def _area(tris):
    """The area of the UV triangles ``tris`` (count, 3, 2), in units of UV squared."""
    one, other = tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
    return 0.5 * float(np.abs(one[:, 0] * other[:, 1] - one[:, 1] * other[:, 0]).sum())


def density(points, corners, starts, uv, chosen, size):
    """How many pixels of a texture ``size`` square the ``chosen`` faces have to a metre of the skin, on average over
    their area: the square root of their area in the texture, in pixels, over their area on the skin."""
    points = np.asarray(points, dtype=np.float64)
    skin = sum(0.5 * float(np.linalg.norm(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), axis=1).sum())
               for tris in _fans(starts, chosen, lambda corner: points[corners[corner]]))
    require(skin > 0.0, "No skin to measure")
    return float(np.sqrt(_area(triangles(uv, starts, chosen)) * size * size / skin))


def _fans(starts, chosen, value):
    """For each fan triangle of the ``chosen`` faces, ``value`` of its three corners, in batches by the faces' sizes."""
    sizes = np.diff(starts)
    for size in np.unique(sizes[chosen]):
        first = starts[:-1][chosen & (sizes == size)]
        for corner in range(1, size - 1):
            yield np.stack([value(first), value(first + corner), value(first + corner + 1)], axis=1)


def layout(made):
    """Where each face of the figure ``made`` is baked (``Layout``): its slot, its texture set, and its corners' UVs in
    that set, each island of tile 1002 (``islands``) shrunk to the density of the skin it meets (``matched``) and laid in
    the body set where ``placement`` finds room for it, the largest in the body set first, each beside the body and the
    islands laid before it."""
    first = made.head_vertex[made.corners[made.starts[:-1]]]
    slot = slots(first, made.material == figure.BODY)
    tile = tiles(made.uv, made.starts)
    texture_set = sets(slot, tile)
    island = islands(made, tile == 1)
    count = int(island.max()) + 1
    scales = [matched(made, island == index) for index in range(count)]
    order = sorted(range(count), key=lambda index: (-scales[index] ** 2 * _area(triangles(made.uv, made.starts, island == index)), index))
    uv = np.asarray(made.uv, dtype=np.float64).copy()
    taken = footprint(triangles(uv, made.starts, (texture_set == BODY_SET) & (island < 0)), BODY_SIZE)
    corner_island = np.repeat(island, np.diff(made.starts))
    placements = [None] * count
    for index in order:
        placements[index] = placement(taken, triangles(made.uv, made.starts, island == index), scales[index])
        chosen = corner_island == index
        uv[chosen] = placed(uv[chosen], placements[index])
        taken |= footprint(triangles(uv, made.starts, island == index), BODY_SIZE)
    return Layout(slot, texture_set, uv, island, tuple(placements))


def bake_slots(found):
    """The materials the bake gives the figure's faces, one for each pair of a material slot and a texture set that
    some face has (``Layout``), in order, and the index of each face's pair: a face is baked by its slot's shader into
    its set's texture, and one material bakes into one texture."""
    pairs = sorted(set(zip(found.slot.tolist(), found.texture_set.tolist())))
    index = {pair: number for number, pair in enumerate(pairs)}
    return pairs, np.array([index[pair] for pair in zip(found.slot.tolist(), found.texture_set.tolist())], dtype=np.int32)
