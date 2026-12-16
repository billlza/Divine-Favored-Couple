"""The tangent frame of a mesh's UVs as MikkTSpace defines it (Mikkelsen, "Simulation of wrinkled surfaces revisited",
2008): for each corner, the unit tangent along u and the sign of the bitangent along v. Pure numpy.

The figure's normal maps are baked in the frame MikkTSpace gives the triangles Cycles renders, Blender's own split of
each face (``Mesh.loop_triangles``), with the normals the mesh is shaded with: this module's, which the mesh holds for
the bake (``baking.bake_frame``, ``shading.emitted_normal``) and which is written with it, for the runtime to draw the
maps on those triangles in the same frame (``stages/s40_bake.py``). Blender computes such a frame itself
(``Mesh.calc_tangents``), but neither for those triangles, as it hands MikkTSpace the faces, which it splits along their
shorter diagonal in UV (on the figure, 11,452 of its 22,994 faces of four corners the other way from Blender's split,
which turns the tangents of some corners by up to 0.42 radians), nor the same to the last bit twice: in Blender 5.2.1
between 7,000 and 11,000 of the figure's 91,976 corners come out up to 1.8e-7 apart from one call to the next, as its
threads add up the triangles about a vertex in no fixed order (journal, section 98), and its own bake of a normal map
takes the normal into a frame it works out so afresh each time (section 99). ``frame`` takes the triangles it is given
and adds them up in one order, in double precision, and so gives the same bytes every time; on the same triangles it
agrees with Blender's to within what ``tests/test_figure_skin.py`` allows.

MikkTSpace, as Blender implements it:

- corners with the same position, normal and UV are one vertex (``welded``);
- each triangle has a tangent, the direction in which u grows across it, and an orientation: whether its UVs run round
  it the way its corners do;
- about each welded vertex, the triangles that reach one another across the edges they share there, and whose
  orientations agree, make a group; the group's tangent is the sum of its triangles' tangents, each laid flat on the
  vertex's normal and weighed by the triangle's angle at the vertex, also measured flat on the normal and taken from
  its cosine as Blender takes it (``fast_acos``), made unit;
- the bitangent's sign is +1 where the orientation is kept and -1 where the UVs are mirrored.

What is supported is what the figure is: triangles none of which is degenerate in its positions or its UVs, and edges
shared by two triangles at most, which run along it opposite ways. Anything else is refused, rather than given a frame
that MikkTSpace would make by rules this does not follow.
"""
from collections import namedtuple

import numpy as np

from . import connected
from .paths import require

# A frame for each corner: ``tangent`` (C, 3), unit, and ``sign`` (C,), +1 or -1; the bitangent is
# ``sign * cross(normal, tangent)``.
Frame = namedtuple("Frame", "tangent sign")
UNIT = 1e-5                 # how far from unit length a corner's normal may be
NEXT, PREVIOUS = [1, 2, 0], [2, 0, 1]


def welded(points, corners, uv, normals):
    """The welded vertex of each corner: corners whose position, normal and UV are equal in single precision, as Blender
    compares them (0 and -0 alike), share an index, the lowest such corner's rank among the distinct ones."""
    values = np.concatenate([np.asarray(points, dtype=np.float32)[corners], np.asarray(normals, dtype=np.float32),
                             np.asarray(uv, dtype=np.float32)], axis=1)
    # -0 + 0 is +0, so a zero of either sign is compared as one.
    values = np.ascontiguousarray(values + np.float32(0.0))
    rows = values.view(np.dtype((np.void, values.dtype.itemsize * values.shape[1]))).ravel()
    return np.unique(rows, return_inverse=True)[1].ravel()


def _flat(vectors, normals):
    """``vectors`` with their part along the unit ``normals`` taken away."""
    return vectors - np.einsum("...i,...i->...", vectors, normals)[..., None] * normals


def _unit_or_zero(vectors):
    """``vectors`` made unit, those of no length left as they are, as MikkTSpace leaves them."""
    length = np.linalg.norm(vectors, axis=-1, keepdims=True)
    return np.divide(vectors, length, out=np.zeros_like(vectors), where=length > 0.0)


def fast_acos(cosine):
    """The angle whose cosine is ``cosine`` (clipped to [-1, 1]), as Blender's MikkTSpace weighs a triangle by it:
    OpenImageIO's approximation, within 4.6e-5 radians of the angle. Weighed by the true angle, the figure's tangents lie
    up to 3.2e-5 radians from Blender's on the same triangles, 6.2e-6 at the 99th percentile; weighed by this, 8.8e-6 and
    9.7e-8 (journal, section 98)."""
    cosine = np.asarray(cosine, dtype=np.float64)
    size = np.minimum(np.abs(cosine), 1.0)
    angle = np.sqrt(1.0 - size) * (1.5707963267 + size * (-0.213300989 + size * (0.077980478 + size * -0.02164095)))
    return np.where(cosine < 0.0, np.pi - angle, angle)


def frame(points, corners, uv, normals, triangles):
    """MikkTSpace's frame for the corners of a mesh drawn as ``triangles`` (T, 3), each three of its corners in the order
    they run round it. ``points`` are the mesh's vertices, ``corners`` the vertex of each corner, and ``uv`` and
    ``normals`` each corner's UV and unit normal. Every corner must lie on a triangle, and the triangles a corner lies on
    (two where a face of four corners is split) must fall in one group, as they do unless a face is folded over in its
    UVs. Returns a ``Frame``."""
    points = np.asarray(points, dtype=np.float32)
    corners, triangles = np.asarray(corners), np.asarray(triangles)
    uv, normals = np.asarray(uv, dtype=np.float32), np.asarray(normals, dtype=np.float32)
    count = len(corners)
    require(points.ndim == 2 and points.shape[1] == 3 and corners.ndim == 1 and corners.dtype.kind in "iu"
            and bool(np.all((corners >= 0) & (corners < len(points)))), "Each corner is one of the vertices")
    require(uv.shape == (count, 2) and normals.shape == (count, 3), "A UV and a normal for each corner")
    require(bool(np.all(np.isfinite(points))) and bool(np.all(np.isfinite(uv))) and bool(np.all(np.isfinite(normals))),
            "Finite positions, UVs and normals")
    require(bool(np.all(np.abs(np.linalg.norm(normals.astype(np.float64), axis=1) - 1.0) <= UNIT)), "Unit normals")
    require(triangles.ndim == 2 and triangles.shape[1] == 3 and triangles.dtype.kind in "iu"
            and bool(np.all((triangles >= 0) & (triangles < count))), "Triangles of three of the corners")
    require(bool(np.all(np.bincount(triangles.ravel(), minlength=count) > 0)), "Every corner lies on a triangle")
    weld = welded(points, corners, uv, normals)[triangles]
    require(bool(np.all((weld != weld[:, NEXT]))), "No triangle has two corners at one welded vertex")

    # Each triangle's tangent and orientation, from its edges and the UVs along them.
    position = points[corners[triangles]].astype(np.float64)
    texture = uv[triangles].astype(np.float64)
    d1, d2 = position[:, 1] - position[:, 0], position[:, 2] - position[:, 0]
    t21, t31 = texture[:, 1] - texture[:, 0], texture[:, 2] - texture[:, 0]
    area = t21[:, 0] * t31[:, 1] - t21[:, 1] * t31[:, 0]
    along_u = t31[:, 1, None] * d1 - t21[:, 1, None] * d2
    along_v = t21[:, 0, None] * d2 - t31[:, 0, None] * d1
    require(bool(np.all(area != 0.0)) and bool(np.all(np.linalg.norm(np.cross(d1, d2), axis=1) > 0.0))
            and bool(np.all(np.linalg.norm(along_u, axis=1) > 0.0)) and bool(np.all(np.linalg.norm(along_v, axis=1) > 0.0)),
            "No triangle is degenerate in its positions or its UVs")
    kept = area > 0.0
    tangent = along_u * (np.where(kept, 1.0, -1.0) / np.linalg.norm(along_u, axis=1))[:, None]

    # What each triangle adds at each of its corners: its tangent flat on the corner's normal, made unit, weighed by its
    # angle there between its two edges, flat on the normal too.
    normal = normals[triangles].astype(np.float64)
    laid = _unit_or_zero(_flat(tangent[:, None, :], normal))
    before = _unit_or_zero(_flat(position[:, PREVIOUS] - position, normal))
    after = _unit_or_zero(_flat(position[:, NEXT] - position, normal))
    angle = fast_acos(np.einsum("...i,...i->...", before, after))
    added = (angle[..., None] * laid).reshape(-1, 3)

    # The triangle across each edge, edge i running from corner i to the next, found by the same edge running the other
    # way in it, between the same welded vertices.
    vertices = int(weld.max()) + 1
    forward = (weld.astype(np.int64) * vertices + weld[:, NEXT]).ravel()
    backward = (weld[:, NEXT].astype(np.int64) * vertices + weld).ravel()
    order = np.argsort(forward, kind="stable")
    ranked = forward[order]
    require(bool(np.all(np.diff(ranked) != 0)),
            "No two triangles run along an edge the same way, as three or more on one edge, or two facing apart, would")
    at = np.minimum(np.searchsorted(ranked, backward), len(ranked) - 1)
    across = np.where(ranked[at] == backward, order[at], -1).reshape(-1, 3)

    # About its welded vertex, each triangle's corner reaches the corner there of the triangle across each of the two
    # edges it lies on: across edge i, where the other runs from the next corner to it, that is the end of the other's
    # edge; across edge i - 1, the start of it.
    wedge = np.arange(3 * len(triangles))
    triangle, corner = wedge // 3, wedge % 3
    leaving = across[triangle, corner]
    arriving = across[triangle, np.asarray(PREVIOUS)[corner]]
    pairs = np.concatenate([np.stack([wedge, 3 * (leaving // 3) + (leaving % 3 + 1) % 3], axis=1)[leaving >= 0],
                            np.stack([wedge, arriving], axis=1)[arriving >= 0]])
    pairs = pairs[kept[pairs[:, 0] // 3] == kept[pairs[:, 1] // 3]]
    group = np.unique(connected.components(len(wedge), pairs), return_inverse=True)[1].ravel()

    summed = np.zeros((int(group.max()) + 1, 3))
    np.add.at(summed, group, added)
    length = np.linalg.norm(summed, axis=1)
    require(bool(np.all(length > 0.0)), "Every group's tangents add up to a direction")
    corner_of = triangles.ravel()
    chosen = np.empty(count, dtype=np.int64)
    chosen[corner_of] = group
    require(bool(np.all(chosen[corner_of] == group)), "The triangles a corner lies on fall in one group")
    first = np.empty(len(summed), dtype=np.int64)
    first[group] = triangle
    return Frame(summed[chosen] / length[chosen, None], np.where(kept[first[chosen]], 1.0, -1.0))
