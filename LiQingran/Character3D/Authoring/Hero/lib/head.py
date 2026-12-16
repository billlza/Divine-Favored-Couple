"""The head as Blender objects: the head base's parts, and the look the look development gives the head.

``build`` makes an object of each of the head base's parts asked for, and ``pose`` moves them. ``dress`` paints a skin
object, the head's own or the figure's (``lib/figure.py``), and gives each of its faces its material (``skinatlas.slots``);
``features`` makes the rest of the head that is shown with the skin: the gums and the tongue, the teeth, the eyes and,
unless the head is bare, the brows and the two rows of lashes. ``smooth`` subdivides a skin for a render;
``figure_skin`` makes the figure's skin, laid out as it is or as the bake lays it out, and ``on_figure`` makes it and
the rest of the head with it. The look-development stage (``stages/s30_lookdev.py``), the figure's
(``stages/s40_review.py``) and the bake (``stages/s40_bake.py``) build the head with them alike.
"""
from collections import namedtuple

import numpy as np

from . import eyes, facehair, figure, ict, skin, skinatlas, strands
from . import scene as stage
from .paths import require

# The brows' and the lashes' strands are drawn from streams of their own, spawned from this seed, so that a change to
# one leaves the other as it was.
SEED = 20261119
# A skin is subdivided once in the viewport and twice in a render.
SMOOTHING = (1, 2)
# The figure's skin as ``figure_skin`` makes it: the object, the head base's vertices as the figure holds them
# (``figure.blended``), the eyes' globes by side (``Subject.posed``), and the skin's materials by slot (``dress``).
Dressed = namedtuple("Dressed", "obj points globes materials")


def build(model, points, destination, parts=ict.PARTS):
    """Create the head objects. Returns name -> (object, source vertex indices)."""
    result = {}
    for name, materials in parts.items():
        used, loop_vertices, loop_starts, uv = ict.part_arrays(model, materials)
        obj = stage.mesh_object(name, points[used], loop_vertices, loop_starts, destination, uv=uv)
        result[name] = (obj, used)
    return result


def pose(parts, points):
    """Move every part to new source-model positions."""
    for obj, used in parts.values():
        stage.set_points(obj, points[used])


def dress(obj, head_vertex, body, sitter, points, baking=False):
    """Paints the skin object ``obj`` (``skin.paint``) and gives it its materials (``skin.worn``): the head's skin, the
    inside of the mouth and, if any of its faces is the body's, the body's skin, in the slots ``skinatlas.slots`` names,
    each face wearing the one it gives that face; in their bake mode if ``baking``. Returns the materials by slot: the
    inside of the mouth's is the one the gums and the tongue wear too (``features``), and from each in its bake mode the
    bake makes the materials it bakes the maps with (``baking.material_for``).

    ``head_vertex`` holds the head base's vertex each vertex of ``obj`` is, -1 for one that is none of the head base's,
    and ``body`` whether each of its faces is the body's: none of the head's own skin, and on the figure's the bridge
    and the body (``figure.BODY``). ``points`` are the head base's vertices as ``sitter`` is posed. The masks are
    painted and the skin's zones laid out (``skin.anchors``) on them, and the skin's shading, the body's with it, is
    sized by the face (``sitter.sizes``), so that the two are one skin where they meet.
    """
    mesh = obj.data
    head_vertex, body = np.asarray(head_vertex), np.asarray(body)
    require(len(head_vertex) == len(mesh.vertices) and len(body) == len(mesh.polygons),
            f"{obj.name} has {len(mesh.vertices)} vertices and {len(mesh.polygons)} faces, not the {len(head_vertex)} and "
            f"{len(body)} given")
    model, scale = sitter.base.model, sitter.sizes["face"]
    skin.paint(obj, head_vertex, model, points, sitter.base.region("scalp"))
    corners = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", corners)
    starts = np.empty(len(mesh.polygons), dtype=np.int32)
    mesh.polygons.foreach_get("loop_start", starts)
    worn = skin.worn(points, scale, baking=baking, body=bool(body.any()))
    mesh.materials.clear()
    for material in worn.values():
        mesh.materials.append(material)
    mesh.polygons.foreach_set("material_index", skinatlas.slots(head_vertex[corners[starts]], body))
    return worn


def features(sitter, points, globes, destination, interior, bare):
    """The rest of the head shown with its skin, by name, each as ``build`` gives a part (the object, and the head
    base's vertices it is made of, or None): the gums and the tongue, in the inside of the mouth's material ``interior``
    (``dress``), the teeth, an eye for each of ``globes`` (``globe.Eye`` by side), and unless ``bare`` the brows and
    the two rows of lashes. ``points`` are the head base's vertices as ``sitter`` is posed."""
    model, sizes = sitter.base.model, sitter.sizes
    parts = build(model, points, destination, parts={name: ict.PARTS[name] for name in ("GumsTongue", "Teeth")})
    stage.assign(parts["GumsTongue"][0], interior)
    stage.assign(parts["Teeth"][0], skin.teeth_material())
    materials = (eyes.outer_material(), eyes.iris_material(sitter.eye_spec))
    for side, eye in globes.items():
        parts[f"Eye_{side}"] = (eyes.build(f"Eye_{side}", eye, destination, materials), None)
    if bare:
        return parts
    # The brows and the lashes draw from streams of their own, so that a change to one leaves the other as it was.
    brow_rng, lash_rng = (np.random.default_rng(seed) for seed in np.random.SeedSequence(SEED).spawn(2))
    surface = facehair.SkinSurface(model, points)
    # Dark brown brows, a shade lighter than the hair, as the paintings show them between the wisps of the fringe.
    brow = strands.hair_material("Brows", melanin=0.90, redness=0.16, roughness=0.36)
    parts["Brows"] = (strands.curves_object("Brows", *facehair.brows(points, surface, sizes["eyes"], brow_rng), destination, brow), None)
    # Very dark brown lashes, as both paintings draw them, not black.
    lash = strands.fibre_material("Lashes", (0.020, 0.013, 0.010))
    for row, (positions, radii) in facehair.lashes(model, points, sizes["eyes"], lash_rng).items():
        parts[f"Lashes_{row}"] = (strands.curves_object(f"Lashes_{row}", positions, radii, destination, lash), None)
    return parts


def smooth(obj):
    """Subdivides the skin ``obj`` when it is drawn, as much as SMOOTHING says."""
    modifier = obj.modifiers.new("Smooth", "SUBSURF")
    modifier.levels, modifier.render_levels = SMOOTHING


def figure_skin(made, vertices, offsets, sitter, destination, uv, baking):
    """The skin of the figure ``made`` as one object named Skin, its corners at the UVs ``uv`` (the figure's own,
    ``made.uv``, or where the bake lays them out, ``skinatlas.layout``), dressed (``dress``), in its shaders' bake mode
    if ``baking``. Returns it as ``Dressed``.

    ``vertices`` are the head base's vertices the blend moved and ``offsets`` how far (``figure.read``). ``sitter`` is
    the subject whose head the figure was made with, posed as it was (``Subject.posed`` with no expression and the eyes
    straight ahead); the head base's vertices are those of that head moved by the blend (``figure.blended``, which
    refuses a head posed otherwise), so that the masks and the zones are laid on the head as the figure holds it.
    """
    posed, globes = sitter.posed()
    points = figure.blended(posed, made, vertices, offsets)
    obj = stage.mesh_object("Skin", made.points, made.corners, made.starts[:-1], destination, uv=uv)
    materials = dress(obj, made.head_vertex, made.material == figure.BODY, sitter, points, baking=baking)
    return Dressed(obj, points, globes, materials)


def on_figure(made, vertices, offsets, sitter, destination, bare, smoothed):
    """The figure ``made`` as objects, as a render draws it: its skin (``figure_skin``, on the figure's own UVs and as
    the skin shades it) and, if ``smoothed``, smoothed (``smooth``; unsmoothed, it is the mesh its textures are baked
    on), and the rest of the head (``features``), ``bare`` or not, on the head as the figure holds it. ``vertices``,
    ``offsets`` and ``sitter`` are as ``figure_skin`` takes them. Returns the objects by name, as ``build`` and
    ``features`` give them, the skin with the head base's vertex each of its vertices is (``figure.Figure.head_vertex``).
    """
    dressed = figure_skin(made, vertices, offsets, sitter, destination, made.uv, baking=False)
    if smoothed:
        smooth(dressed.obj)
    return {"Skin": (dressed.obj, made.head_vertex),
            **features(sitter, dressed.points, dressed.globes, destination, dressed.materials[skinatlas.MOUTH], bare)}
