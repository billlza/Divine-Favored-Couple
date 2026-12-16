"""The skin's pores as a tileable tangent-space normal map, made in numpy for the bake (``stages/s40_bake.py``).

The skin shader (``lib/skin.py``) raises its surface by a height that is the pores' pits and a finer noise, and bends its
normal by that height with a Bump node. At the textures' sizes a pore is two or three pixels across, too small to bake
without aliasing (journal, 2026-11-22, section 83), so the bake leaves the pores out and they are drawn here instead, on
a square tile the runtime repeats over the skin: the same pits, as deep, as far apart and bending the normal as much.

The shader's pores are the cells of Blender's three-dimensional Voronoi pattern, one point placed at random in each unit
cell of the skin's object space scaled by PORE_CELLS_PER_METRE, and a pit at each point: the height is a smoothstep of
the distance to the nearest point (``PIT``). The skin cuts that pattern as a surface cuts a volume, so the tile is a
plane through the same kind of pattern: a lattice of CELLS by CELLS cells that repeats across the tile's edges, LAYERS
cells deep about the plane, with the nearest point searched for, as Blender does, among the 27 cells about each place.

Everything here is a function of its arguments and SEED, so the tile is the same array every time it is made.
"""
import numpy as np

from .ease import smoothstep
from .paths import require

# The skin shader's pores (``lib/skin.py``), at life size: one Voronoi cell every 1/2300 m, about 0.43 mm across; a pit at
# each cell's point that rises to the skin's level by 0.30 of a cell from it, from 0.06 of a cell; and of the height the
# shader bends its normal by, the pores' share and the finer noise's. The Bump node bends the normal by the height's
# slope times BUMP_DISTANCE, at BUMP_STRENGTH; a larger head has larger pores, further apart, and a longer distance.
PORE_CELLS_PER_METRE = 2300.0
PIT = (0.06, 0.30)
PORE_SHARE = 0.60
FINE_SHARE = 0.40
BUMP_STRENGTH = 0.24
BUMP_DISTANCE = 0.00016
# The tile: SIZE pixels square (the runtime's size for it, plan B.2), across CELLS cells, so a cell is eight pixels and a
# pit's slope, which rises over a quarter of a cell, spans two; LAYERS cells deep about the plane it cuts, which holds
# every cell Blender's search reaches from it; the plane at this height in its middle layer, in cells.
SIZE = 512
CELLS = 64
LAYERS = 3
PLANE = 0.5
SEED = 20261122


def points(cells, layers, rng):
    """One point in each cell of a lattice ``cells`` square and ``layers`` deep, uniformly at random within it, in cell
    units: an array (layers, cells, cells, 3) of x, y and z, the cell's (k, j, i) corner plus the point's place in it."""
    k, j, i = np.meshgrid(np.arange(layers), np.arange(cells), np.arange(cells), indexing="ij")
    corner = np.stack([i, j, k], axis=-1).astype(np.float64)
    return corner + rng.random((layers, cells, cells, 3))


def nearest(size, cells, lattice, plane):
    """The distance, in cells, from the centre of each pixel of a tile ``size`` square across ``cells`` cells to the
    nearest point of ``lattice`` (``points``), searched for in the 27 cells about the pixel's own: the lattice repeats
    across the tile's edges, and the tile lies at height ``plane`` in its middle layer. Rows run along y, columns x."""
    layers = lattice.shape[0]
    require(lattice.shape == (layers, cells, cells, 3) and layers == LAYERS and 0.0 <= plane < 1.0,
            f"A lattice {cells} cells square and {LAYERS} deep, cut in its middle layer, not {lattice.shape} at {plane}")
    require(size % cells == 0, f"A tile of {size} pixels holds a whole number of cells, not {cells}")
    centres = (np.arange(size) + 0.5) * cells / size
    x, y = np.meshgrid(centres, centres)
    z = LAYERS // 2 + plane
    column, row = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    best = np.full((size, size), np.inf)
    for dk in (-1, 0, 1):
        for dj in (-1, 0, 1):
            for di in (-1, 0, 1):
                j, i = row + dj, column + di
                # A cell beyond an edge is the one at the far edge, moved by a whole tile.
                found = lattice[LAYERS // 2 + dk, j % cells, i % cells]
                dx = found[..., 0] + (i - i % cells) - x
                dy = found[..., 1] + (j - j % cells) - y
                best = np.minimum(best, np.sqrt(dx * dx + dy * dy + (found[..., 2] - z) ** 2))
    return best


def heights(distance):
    """The pores' share of the skin's height at each place ``distance`` cells from the nearest point: PORE_SHARE of the
    pit's smoothstep, from 0 at the bottom of a pit to PORE_SHARE where the skin is level."""
    return PORE_SHARE * smoothstep(np.asarray(distance, dtype=np.float64), PIT[0], PIT[1])


def bent(height, pitch, scale):
    """The tangent-space normal at each pixel of the tile ``height`` (``heights``), bent as the Bump node bends it:
    the flat normal less the height's slope times BUMP_DISTANCE, made unit, then mixed with the flat normal by
    BUMP_STRENGTH and made unit again. ``pitch`` is the width of a pixel in metres and ``scale`` the head's size relative
    to life size, which lengthens the bump's distance as it does in the shader.

    The slope is taken across each pixel's two neighbours, wrapping round the tile's edges. Its first row is the top
    of the picture, where v is greatest, so a step down the rows is a step down in v.
    """
    require(height.ndim == 2 and height.shape[0] == height.shape[1] and pitch > 0.0 and scale > 0.0,
            "A square tile of heights, and a pixel and a head of some size")
    along_u = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) / (2.0 * pitch)
    along_v = (np.roll(height, 1, axis=0) - np.roll(height, -1, axis=0)) / (2.0 * pitch)
    distance = BUMP_DISTANCE * scale
    bumped = np.stack([-distance * along_u, -distance * along_v, np.ones_like(height)], axis=-1)
    bumped /= np.linalg.norm(bumped, axis=-1, keepdims=True)
    mixed = BUMP_STRENGTH * bumped + (1.0 - BUMP_STRENGTH) * np.array([0.0, 0.0, 1.0])
    return mixed / np.linalg.norm(mixed, axis=-1, keepdims=True)


def span(scale):
    """How wide the tile is on the skin, in metres, on a head ``scale`` times life size: CELLS of the shader's cells."""
    return CELLS / PORE_CELLS_PER_METRE * scale


def normal_map(scale, size=SIZE, cells=CELLS, seed=SEED):
    """The pores' tile for a head ``scale`` times life size: an array (size, size, 3) of unit tangent-space normals, x
    along u, y along v and z out of the skin, its first row the top of the picture. Its two edges of each pair meet as
    any two neighbouring rows or columns do, so it repeats without a seam."""
    lattice = points(cells, LAYERS, np.random.default_rng(seed))
    return bent(heights(nearest(size, cells, lattice, PLANE)), span(scale) / size, scale)
