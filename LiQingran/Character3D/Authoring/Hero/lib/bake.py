"""What the figure's bake makes (``stages/s40_bake.py``) and how its files are to be read.

The skin is baked into two texture sets (``skinatlas``), the head's and the body's, each a set of maps (MAPS) at the sizes
the runtime's tests pin (plan B.2): the base colour, in sRGB, and the normal in the tangent space of the mesh's UVs,
for both; the roughness and three masks for the head's alone. The iris is baked into a texture of its own, and the
pores are drawn into a tile the runtime repeats over the skin (``micro``). The masks are:

- roughness: the shader's, as it reaches its surface;
- cavity: the skin's own occlusion within ``skin.FOLD_REACH``, 1 where nothing is near and less in the folds, which the
  shader darkens the colour by;
- thickness: the share of rays cast into the skin that travel ``skin.THICKNESS_REACH`` without meeting it again, 1
  where it is thick and less where light could pass through it;
- curvature: how sharply the skin bends (``curvature``), 1 at CURVATURE_FULL or more.

Every map but the colour is data, stored linearly (``texture``, ``encoded``). The mesh the textures are baked for is
stored with them (``write_mesh``, ``read_mesh``): the figure, the triangles Blender split its faces into, which the bake
was made on and the runtime is to draw, and the frame of the normal maps on them (``tangents``), the very frame the
normal is baked in (``shading.emitted_normal``), so that the runtime decodes it as it was encoded. The document
(``description``, read by ``read_description``) says all of this for the runtime, with where the UVs of each face lie
and how the pores' tile is to be repeated. Pure numpy.
"""
import io
from collections import namedtuple

import numpy as np

from . import document, fit, micro, skinatlas, texture
from .paths import require

KIND = "hero.bake"
VERSION = 1
# What a map holds, which says how it is stored (``encoded``) and what it holds where no face is baked (EMPTY): a
# colour; a normal, packed as a normal map stores it, there one straight out of the surface; or a mask.
COLOUR, NORMAL, MASK = "colour", "normal", "mask"
EMPTY = {COLOUR: (0.0, 0.0, 0.0), NORMAL: (0.5, 0.5, 1.0), MASK: (0.0, 0.0, 0.0)}
# A map of the skin: its name, the texture sets it is baked for with its size in pixels in each, its colour space, and
# what it holds. Each is baked as the light a material gives (``baking.bake``).
Map = namedtuple("Map", "name sizes space holds")
# The body's set is as large as the texture its islands were packed into (``skinatlas.BODY_SIZE``).
MAPS = (
    Map("base_color", {skinatlas.HEAD_SET: 4096, skinatlas.BODY_SET: skinatlas.BODY_SIZE}, "sRGB", COLOUR),
    Map("normal", {skinatlas.HEAD_SET: 2048, skinatlas.BODY_SET: skinatlas.BODY_SIZE}, "Non-Color", NORMAL),
    Map("roughness", {skinatlas.HEAD_SET: 2048}, "Non-Color", MASK),
    Map("cavity", {skinatlas.HEAD_SET: 2048}, "Non-Color", MASK),
    Map("thickness", {skinatlas.HEAD_SET: 2048}, "Non-Color", MASK),
    Map("curvature", {skinatlas.HEAD_SET: 2048}, "Non-Color", MASK),
)
# The iris's texture (plan B.2), square on the eye's local x and z, on which the iris is drawn (``eyes.iris_material``),
# IRIS_SPAN times as wide as the iris, so that the limbus, where the iris has faded to black, lies inside it.
IRIS_SIZE = 1024
IRIS_SPAN = 1.125
# The iris's texture as a map: a colour in no texture set of the skin's, stored as the skin's colour is (``encoded``).
IRIS = Map("iris", {}, "sRGB", COLOUR)
# How long a baked normal may be: no longer than unit, as each pixel's is the mean of its samples' unit normals, give or
# take single precision (``texture.SLACK``); and, for all but SHORT_SHARE of the pixels, no shorter by more than
# NORMAL_SLACK, as where the skin bends it sharply within a pixel the mean is shorter (on the figure at 512 pixels with
# four samples, 19 of the body set's pixels from 0.018 to 0.987, in the armpits and at the tips of the toes, every other
# from 0.992; journal, section 99). And none may be shorter than NORMAL_LEAST: its samples' normals would all but cancel,
# as they do not even where the skin folds most sharply within a pixel, whereas where its frame has no length, or the
# mesh holds none, the bake gives a normal of none (``shading.emitted_normal``).
NORMAL_SLACK = 0.02
SHORT_SHARE = 0.01
NORMAL_LEAST = 1e-3
# Samples spread over each pixel of a bake: enough that what varies within a pixel is averaged, as a bake on the CPU
# of a pattern finer than a pixel showed (journal, section 96).
SAMPLES = 16
# The pixels every bake fills beyond the faces, from the faces beside them, at each map's own size: as wide as the
# gutter the body's islands keep between them (``skinatlas.GUTTER``), so that every gap between two islands is filled from
# both sides of it, and wide enough for a mipmap three halvings down to keep the colour of the skin at its edges.
MARGIN = 8
# Curvature, the rate at which the skin's normal turns along it, in radians per metre, at which the mask is full: that of
# a radius of 2.5 mm, as sharp as the rim of the nostril and the edge of the lips bend.
CURVATURE_FULL = 400.0
FILES = {"iris": "iris_base_color.png", "micro": "micro_normal.png", "mesh": "mesh.npz", "document": "bake.json"}
# The fields of the document (``description``), in the order it is written, each of which its reader requires and no
# other (``read_description``).
Description = namedtuple("Description", "sets faces tile_1002 normal rows masks micro_normal iris samples margin_pixels")
# The mesh the textures are baked for (``write_mesh``): the figure's ``points``, ``corners`` and ``starts`` as
# figure.npz has them; ``triangles``, three corners each, as Blender split the faces, which the bake was made on and
# the runtime is to draw; ``uv`` per corner in its set's texture and ``texture_set`` and ``slot`` per face
# (``skinatlas.Layout``); and per corner the unit ``normal`` the mesh is shaded with and the ``tangent`` and
# ``bitangent_sign`` of the normal maps' frame (``tangents.frame``), in single precision, as the runtime draws them.
# The points and the UVs are finite numbers, the UVs within their texture, and the indices integers.
Mesh = namedtuple("Mesh", "points corners starts triangles uv texture_set slot normal tangent bitangent_sign")
# How far from unit length a stored normal or tangent may be, and how far from square to the normal a tangent.
UNIT = 1e-5


def file_name(texture_set, name):
    """The file of the map ``name`` of a texture set (``skinatlas.HEAD_SET`` or ``skinatlas.BODY_SET``)."""
    return f"{skinatlas.SET_NAMES[texture_set]}_{name}.png"


def curvature(points, corners, starts):
    """How sharply the surface bends at each vertex, in radians per metre: the angle between its normal and its
    neighbour's (``fit.vertex_normals``, over the faces cut into fans) over the length of the edge between them,
    averaged over its edges. On a sphere it is one over the radius, and on a cylinder one over twice the radius, the
    mean of how sharply it bends across and along. A vertex on no face, or whose faces cancel, and an edge of no length
    are refused."""
    points, corners, starts = np.asarray(points, dtype=np.float64), np.asarray(corners), np.asarray(starts)
    normals = fit.vertex_normals(points, fit.triangulate(corners, starts[:-1]))
    require(bool(np.all(np.linalg.norm(normals, axis=1) > 0.5)), "A vertex with no face, or whose faces cancel")
    pairs = _edges(corners, starts)
    length = np.linalg.norm(points[pairs[:, 0]] - points[pairs[:, 1]], axis=1)
    require(bool(np.all(length > 0.0)), "An edge of no length")
    turned = np.arccos(np.clip(np.einsum("ij,ij->i", normals[pairs[:, 0]], normals[pairs[:, 1]]), -1.0, 1.0))
    rate = turned / length
    total, count = np.zeros(len(points)), np.zeros(len(points))
    for side in (0, 1):
        np.add.at(total, pairs[:, side], rate)
        np.add.at(count, pairs[:, side], 1.0)
    return total / count


def _edges(corners, starts):
    """Every edge of the faces ``corners`` and ``starts`` once, as pairs of vertices, the lower first, in order, each
    face's corners going round it as ``fit.following`` has them (``ict.edges`` lists the source mesh's so)."""
    return np.unique(np.sort(np.stack([corners, corners[fit.following(starts)]], axis=1), axis=1), axis=0)


def curvature_mask(rates):
    """The curvature mask of the rates ``rates`` (``curvature``): 0 where the skin is flat, 1 at CURVATURE_FULL or more."""
    return np.clip(np.asarray(rates, dtype=np.float64) / CURVATURE_FULL, 0.0, 1.0)


def encoded(map_, values):
    """The PNG file of the baked ``values`` (rows, columns, channels) of ``map_``: the colour in sRGB, the normal as it is
    baked, each component from 0 to 1, and each mask from one channel of the three it is baked in alike. A map whose
    values are all one is refused, as no skin is, and so are normals that are not a bake's (NORMAL_SLACK, NORMAL_LEAST)."""
    values = np.asarray(values, dtype=np.float64)[..., :3]
    low, high = values.min(), values.max()
    require(bool(low < high), f"The {map_.name} map is baked all alike, {low}")
    if map_.holds == COLOUR:
        return texture.png(texture.quantized(texture.srgb(values)))
    if map_.holds == NORMAL:
        length = np.linalg.norm(2.0 * values - 1.0, axis=-1)
        require(bool(length.min() >= NORMAL_LEAST), f"A baked normal of {length.min()} long: where it was baked, the frame had no "
                                                    "length, or the mesh held none")
        if length.max() > 1.0 + texture.SLACK or np.quantile(length, SHORT_SHARE) < 1.0 - NORMAL_SLACK:
            raise RuntimeError(f"Baked normals are no longer than unit and nearly all within {NORMAL_SLACK} of it, not from "
                               f"{length.min()} to {length.max()} long, {np.quantile(length, SHORT_SHARE)} at the {SHORT_SHARE} quantile")
        return texture.png(texture.quantized(values))
    require(map_.holds == MASK, f"A map holds a colour, a normal or a mask, not {map_.holds!r}")
    require(np.array_equal(values[..., 0], values[..., 1]) and np.array_equal(values[..., 0], values[..., 2]),
            f"The {map_.name} mask is not baked as a grey")
    return texture.png(texture.quantized(values[..., 0]))


def write_mesh(made, found, triangles, normal, frame):
    """The npz file of the mesh the textures are baked for (``Mesh``): the figure ``made`` laid out as ``found``
    (``skinatlas.layout``), drawn as ``triangles``, with the corner ``normal``s it is shaded with and the ``frame`` of its
    normal maps (``tangents.frame``)."""
    mesh = Mesh(points=made.points, corners=made.corners, starts=made.starts, triangles=np.asarray(triangles, dtype=np.int32),
                uv=found.uv, texture_set=found.texture_set, slot=found.slot, normal=np.asarray(normal, dtype=np.float32),
                tangent=frame.tangent.astype(np.float32), bitangent_sign=frame.sign.astype(np.float32))
    _check(mesh)
    stream = io.BytesIO()
    np.savez_compressed(stream, **mesh._asdict())
    return stream.getvalue()


def read_mesh(source):
    """The ``Mesh`` in the npz file at ``source`` (a path, or the file's bytes), refused unless it holds every array, and
    no other, of the sizes and in the ranges ``Mesh`` gives."""
    with np.load(io.BytesIO(source) if isinstance(source, bytes) else source, allow_pickle=False) as pack:
        require(set(pack.files) == set(Mesh._fields), f"A baked mesh holds {sorted(Mesh._fields)}, not {sorted(pack.files)}")
        mesh = Mesh(**{name: pack[name] for name in Mesh._fields})
    _check(mesh)
    return mesh


def _check(mesh):
    """Refuses ``mesh`` unless its arrays fit one another and hold what ``Mesh`` says they do."""
    points, corners, starts = mesh.points, mesh.corners, mesh.starts
    require(all(getattr(mesh, name).dtype.kind in "iu" for name in ("corners", "starts", "triangles", "texture_set", "slot"))
            and points.dtype.kind == "f" and mesh.uv.dtype.kind == "f"
            and all(getattr(mesh, name).dtype == np.float32 for name in ("normal", "tangent", "bitangent_sign")),
            "A baked mesh's indices are integers, its points and UVs numbers, and its frame in single precision")
    require(bool(np.all(np.isfinite(points))) and bool(np.all(np.isfinite(mesh.uv)))
            and bool(np.all((mesh.uv >= 0.0) & (mesh.uv <= 1.0))), "A baked mesh's points are finite and its UVs within their texture")
    count, faces = len(corners), len(starts) - 1
    require(points.ndim == 2 and points.shape[1] == 3 and corners.ndim == 1 and starts.ndim == 1 and faces > 0
            and starts[0] == 0 and starts[-1] == count and bool(np.all(np.diff(starts) >= 3))
            and bool(np.all((corners >= 0) & (corners < len(points)))), "A baked mesh's faces are of its points")
    triangles = mesh.triangles
    require(triangles.ndim == 2 and triangles.shape[1] == 3 and bool(np.all((triangles >= 0) & (triangles < count)))
            and _splits(starts, triangles), "A baked mesh's triangles split each face into its corners less two")
    require(mesh.uv.shape == (count, 2) and mesh.normal.shape == (count, 3) and mesh.tangent.shape == (count, 3)
            and mesh.bitangent_sign.shape == (count,), "A UV, a normal, a tangent and a sign for each corner of a baked mesh")
    require(mesh.texture_set.shape == (faces,) and mesh.slot.shape == (faces,)
            and bool(np.all(np.isin(mesh.texture_set, range(len(skinatlas.SET_NAMES)))))
            and bool(np.all(np.isin(mesh.slot, (skinatlas.SKIN, skinatlas.MOUTH, skinatlas.BODY)))),
            "A set and a slot for each face of a baked mesh")
    normal, tangent = mesh.normal.astype(np.float64), mesh.tangent.astype(np.float64)
    require(bool(np.all(np.abs(np.linalg.norm(normal, axis=1) - 1.0) <= UNIT))
            and bool(np.all(np.abs(np.linalg.norm(tangent, axis=1) - 1.0) <= UNIT))
            and bool(np.all(np.abs(np.einsum("ij,ij->i", normal, tangent)) <= UNIT))
            and bool(np.all(np.isin(mesh.bitangent_sign, (-1.0, 1.0)))),
            "A baked mesh's normals and tangents are unit and square to each other, and its bitangent signs are 1 or -1")


def _splits(starts, triangles):
    """Whether ``triangles`` (corners, three each) split each face (``starts``) into its corners less two, as Blender
    splits a face: three corners of one face each, as many as the face's corners less two, each side of each face run
    along once, the way the face winds, and every other edge run along twice, once each way, as a diagonal between two
    of its triangles."""
    starts, triangles = np.asarray(starts, dtype=np.int64), np.asarray(triangles, dtype=np.int64)
    count, faces = int(starts[-1]), len(starts) - 1
    face_of = np.repeat(np.arange(faces), np.diff(starts))[triangles]
    if not (np.all(face_of == face_of[:, :1]) and np.all(triangles != np.roll(triangles, 1, axis=1))
            and np.array_equal(np.bincount(face_of[:, 0], minlength=faces), np.diff(starts) - 2)):
        return False
    # Each edge run from one corner to the next, by its two corners; the sides of the faces, each from a corner to the
    # one after it, round to the first.
    sides = np.arange(count) * count + fit.following(starts)
    run = triangles.ravel() * count + np.roll(triangles, -1, axis=1).ravel()
    diagonal = ~np.isin(run, sides)
    back = np.roll(triangles, -1, axis=1).ravel()[diagonal] * count + triangles.ravel()[diagonal]
    return bool(np.unique(run).size == run.size and np.all(np.isin(sides, run)) and np.all(np.isin(back, run[diagonal])))


def repeated(first, second):
    """The files of a bake made twice (``stages/s40_bake.py``), each pass's by name as bytes, ``first`` and ``second``:
    ``first``, refused unless both hold the same files with the same bytes. The refusal names each file that differs
    and, where the mesh does (FILES["mesh"]), the arrays it differs in and by how much (``mesh_differences``)."""
    differing = sorted(name for name in set(first) | set(second) if first.get(name) != second.get(name))
    mesh = FILES["mesh"]
    within = mesh_differences(first[mesh], second[mesh]) if mesh in differing and mesh in first and mesh in second else {}
    require(not differing, f"The two bakes differ in {differing}" + (f", the mesh in {within}" if within else ""))
    return first


def mesh_differences(first, second):
    """The arrays in which two baked meshes' npz files ``first`` and ``second`` (bytes) differ, by name, with the largest
    difference between them, for a message."""
    one, other = read_mesh(first), read_mesh(second)
    return {name: float(np.max(np.abs(a.astype(np.float64) - b.astype(np.float64)))) if a.shape == b.shape else "shape"
            for name, a, b in zip(Mesh._fields, one, other) if a.shape != b.shape or not np.array_equal(a, b)}


def repeat(size, density, span):
    """How many times the pores' tile, ``span`` metres wide on the skin, is repeated across a unit of the UV of a texture
    ``size`` pixels wide that has ``density`` pixels to a metre of the skin."""
    require(size > 0 and density > 0.0 and span > 0.0, "A texture, a density and a tile of some size")
    return size / density / span


def iris_half_width(diameter):
    """Half the width of the iris's texture, in metres, for an iris ``diameter`` metres across (IRIS_SPAN)."""
    return 0.5 * IRIS_SPAN * diameter


def normal_size(texture_set):
    """The size of the normal map of ``texture_set``, at which its density is measured and its pores' tile repeated."""
    return next(map_.sizes[texture_set] for map_ in MAPS if map_.name == "normal")


def moved_islands(found):
    """How each island of tile 1002 was moved into the body set by the layout ``found`` (``skinatlas.layout``), in the
    islands' order: its number of faces, and its placement's scale, quarter turns and offset."""
    return [{"faces": int(np.count_nonzero(found.island == index)), "scale": placement.scale, "quarter_turns": placement.turns,
             "offset": list(placement.offset)} for index, placement in enumerate(found.placements)]


def description(found, densities, scale, iris_half_width):
    """The document that tells the runtime how to read what the bake makes. ``found`` is the figure's layout
    (``skinatlas.layout``), ``densities`` each set's pixels to a metre of the skin at the size of its normal map
    (``normal_size``), ``scale`` the head's size relative to life size and ``iris_half_width`` half the width of the
    iris's texture in metres."""
    span = micro.span(scale)
    sets = {}
    for texture_set, name in enumerate(skinatlas.SET_NAMES):
        size = normal_size(texture_set)
        sets[name] = {
            "maps": {map_.name: {"file": file_name(texture_set, map_.name), "size": map_.sizes[texture_set], "space": map_.space}
                     for map_ in MAPS if texture_set in map_.sizes},
            "pixels_per_metre": {"size": size, "density": densities[texture_set]},
            "micro_normal_repeat": repeat(size, densities[texture_set], span),
        }
    return Description(
        sets=sets,
        faces=f"{FILES['mesh']}: texture_set per face ({', '.join(f'{index} {name}' for index, name in enumerate(skinatlas.SET_NAMES))}),"
              f" slot per face ({skinatlas.SKIN} skin, {skinatlas.MOUTH} inside of the mouth, {skinatlas.BODY} body), uv per corner in"
              " its set's texture, and triangles, three corners each, as the faces were split for the bake, to be drawn so",
        tile_1002={"islands": moved_islands(found), "gutter_pixels": skinatlas.GUTTER, "size": skinatlas.BODY_SIZE},
        normal="tangent space of the uv per corner on the triangles of mesh.npz, with its MikkTSpace tangents and bitangent"
               " signs (bitangent = sign * cross(normal, tangent)): x along u, y along v, z out of the skin, each component from"
               " -1 to 1 stored from 0 to 1; encoded so that normalize(x * tangent + y * bitangent + z * normal), with the"
               " tangent and the normal interpolated across each triangle and not normalized first, is the skin's normal;"
               " each pixel the mean of its samples' unit vectors, shorter than unit where the skin folds within it",
        rows="the first row of every image is the top, where v is 1",
        masks={"roughness": "the skin shader's roughness",
               "cavity": "the skin's occlusion within the fold reach: 1 open, less in the folds",
               "thickness": "the share of rays into the skin that leave it no sooner than the thickness reach: 1 thick",
               "curvature": f"the turn of the normal along the skin over {CURVATURE_FULL} radians per metre, at most 1"},
        micro_normal=micro_entry(scale),
        iris={"file": FILES["iris"], "size": IRIS_SIZE, "space": IRIS.space, "half_width_metres": iris_half_width,
              "axes": "u along the eye's local +x and v along its local +z, centred on its optical axis, its local -y"},
        samples=SAMPLES,
        margin_pixels=MARGIN,
    )._asdict()


def micro_entry(scale):
    """The document's entry for the pores' tile (``micro``) of a head ``scale`` times life size: its file, its size in
    pixels, the width it spans on the skin in metres and its colour space."""
    return {"file": FILES["micro"], "size": micro.SIZE, "span_metres": micro.span(scale), "space": "Non-Color"}


def write_description(path, found, densities, scale, iris_half_width):
    """Writes the document (``description``, of the same arguments) at ``path``, as a KIND of VERSION."""
    document.write(path, {"format": KIND, "version": VERSION, **description(found, densities, scale, iris_half_width)})


def read_description(path):
    """The document at ``path`` that ``write_description`` wrote: one that is not a KIND of VERSION, lacks any of its
    fields or has another is refused (``document.load``)."""
    return document.load(path, KIND, VERSION, required=Description._fields)
