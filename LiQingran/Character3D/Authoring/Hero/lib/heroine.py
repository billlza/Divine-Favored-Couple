"""The heroine whole in Blender, as the figure's review shows her (``stages/s69_figure.py``), and the props she carries.

``build`` makes her: her figure, its skin procedural and smoothed, with the rest of her head (``head.on_figure``); the
outfit of ``s60_outfit`` (``dress.piece_object``) in its fabrics (``fabric.material``); her hair grown on the outfit's
cloth (``clothed.fields``, ``lookdev.grow``) and laid over the garments' triangles as Blender draws them
(``clothed.groom_laid_over``, ``lib/laying.py``), as the strands look development renders (``lookdev.dress``); the
ornaments its knot and her ear lobes hold; and the pendant, hung on the outfit's socket (``garments.SOCKET``).
``with_cards`` adds the hair's cards of the first level of detail (``haircards.make``), whose pictures it writes, laid
over the garments as the strands are (``laying.mesh``). ``lineup_objects`` lays the sword in its scabbard and the flute
beside her (``lib/showing.py``). ``set_picture`` sets the scene as a picture of the review draws it, ``counted`` counts what a
frame draws of each of her parts (``faces``), and ``save`` writes the file with the pictures it reads packed into it.
Import only inside Blender.
"""
from dataclasses import dataclass, replace
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix

from . import budget, clothed, dress, fabric, figure, garments, groom, haircards, head, laying, lookdev, ornaments, showing, silverwork
from . import scene as stage
from .paths import require

# Her objects fall in these groups: the figure (her skin, the inside of her mouth, her teeth, eyes, brows and lashes),
# the outfit's pieces, the hair cards (``with_cards``), the hair's strands, the ornaments, and the pendant.
GROUPS = ("figure", "outfit", "cards", "strands", "ornaments", "pendant")
# The parts of the table of faces (``budget.table``), each the objects of a group, or those of the figure's named.
FIGURE_PARTS = {"skin": ("Skin",), "mouth and teeth": ("GumsTongue", "Teeth"), "eyes": ("Eye_L", "Eye_R")}
# The props of the lineup, by the part of the table of faces they are counted in.
PROP_PARTS = {"flute": ("Flute",), "sword and scabbard": ("Sword", "Scabbard")}
# The pendant and the props are made at life size, and their materials sized for it (``ornaments.materials``).
LIFE_SIZE = 1.0
# The garments the hair is laid over: all but the shoes, those ``garments.cloth_outline`` measures.
LAID_ON = garments.LAYERS + garments.SLEEVES
# The groups of her objects, and the lineup's props, that a picture of the review draws or leaves out (``showing.Look``).
SHOWN = ("lineup", "strands", "cards")
# The kinds of Blender's data (``bpy.data``) the file she is saved in may hold, none of which reads another file: her
# scene with its collections, objects, meshes, hair curves, shape keys, materials and node groups, cameras, lights and
# world; the atlas's pictures, held to their own rules (``save``); and what every file holds to be opened in Blender,
# its windows, screens and workspaces, the default palette and the default line style. A library, a movie clip, a sound,
# a font, a text, a volume or a cache file is refused.
SAVED_KINDS = frozenset({"scenes", "collections", "objects", "meshes", "hair_curves", "shape_keys", "materials", "node_groups",
                         "cameras", "lights", "worlds", "images", "window_managers", "screens", "workspaces", "palettes",
                         "linestyles"})


@dataclass(frozen=True, eq=False)
class Heroine:
    """What ``build`` makes: her ``objects``, ``{group: {name: object}}`` for each of GROUPS but the cards, which
    ``with_cards`` adds; the head base's vertices as the figure holds them (``points``); the head's fields dressed in the
    outfit (``fields``, ``clothed.fields``), whose cloth the hair rests on; the garments the hair is laid over, LAID_ON,
    as the triangles Blender draws them with (``cloth``, ``laying.Cloth``); the groom, laid over them (``groomed``); what
    laying each strand set and each card did (``laid``, ``{object name: laying.Laid}``); and the head's size relative to
    life size (``scale``)."""
    objects: dict
    points: np.ndarray
    fields: object
    cloth: laying.Cloth
    groomed: object
    laid: dict
    scale: float


def build(made, vertices, offsets, sitter, outfit, pendant, destination):
    """The heroine as a render draws her, her objects in collections of their own under ``destination``: the figure
    ``made``, with ``vertices``, ``offsets`` and ``sitter`` as ``head.on_figure`` takes them; dressed in ``outfit``
    (``garments.Outfit``); and the pendant ``pendant`` (``props.Prop``) on its socket. Returns a ``Heroine``, which holds
    no hair cards yet: they write pictures, which ``with_cards`` does once the scene is seen to have been built cleanly."""
    collections = {name: stage.collection(name.capitalize(), destination) for name in ("figure", "outfit", "hair", "pendant")}
    objects = {"figure": {name: obj for name, (obj, _) in
                          head.on_figure(made, vertices, offsets, sitter, collections["figure"], bare=False, smoothed=True).items()}}
    # The head base's vertices as the figure holds them, as ``head.figure_skin`` lays the skin on them: the hair is grown
    # on these, where its skin is.
    posed, globes = sitter.posed()
    points = figure.blended(posed, made, vertices, offsets)
    worn = [fabric.material(name) for name in garments.MATERIALS]
    objects["outfit"] = {name: dress.piece_object(outfit.pieces[name], collections["outfit"], worn) for name in garments.PIECES}
    # The hair is laid over the garments as they are drawn: Blender splits a quad that does not lie flat along the
    # diagonal it chooses, which is not always the one ``fit.triangulate`` takes (journal, section 132).
    cloth = laying.Cloth.made(np.concatenate([points_of(objects["outfit"][name])[triangle_corners(objects["outfit"][name])]
                                              for name in LAID_ON]), outfit.cloth.axis_y)
    base = sitter.base
    fields = clothed.fields(base.model, points, sitter.sizes["head"], base.ears, globes, outfit)
    groomed, laid = clothed.groom_laid_over(lookdev.grow(sitter, points, globes, fields.cloth), cloth, fields.cloth.jaw,
                                            sitter.sizes["head"])
    for name, done in laid.items():
        print(laid_line("HAIR", name, done))
    hair = {name: obj for name, (obj, _) in lookdev.dress(groomed, sitter, points, collections["hair"]).items()}
    strands = {f"Hair_{name}" for name in groomed.strands}
    objects["strands"] = {name: obj for name, obj in hair.items() if name in strands}
    objects["ornaments"] = {name: obj for name, obj in hair.items() if name not in strands}
    objects["pendant"] = shown(pendant.pieces, collections["pendant"])
    for obj in objects["pendant"].values():
        obj.matrix_world = Matrix(outfit.socket.tolist())
    for group, found in objects.items():
        unrenamed(found, f"the {group}")
    return Heroine(objects=objects, points=points, fields=fields, cloth=cloth, groomed=groomed,
                   laid={f"Hair_{name}": done for name, done in laid.items()}, scale=sitter.sizes["head"])


def with_cards(her, sitter, atlas):
    """``her`` (``Heroine``) with the cards of the first level of detail of her hair (``haircards.make``), made of her
    groom on the dressed cloth it rests on, and their faces laid over the garments as her strands are (``laying.mesh``,
    on the triangles Blender draws them with); their pictures are written into ``atlas``, and read from there.
    ``sitter`` is the subject she was built with."""
    require("cards" not in her.objects, "Her hair cards are made once")
    base = sitter.base
    made = haircards.make(her.groomed, her.fields.cloth, her.points, groom.scalp_triangles(base.model, base.region("scalp")), atlas,
                          (0,))
    cards = {name: obj for name, (obj, _) in made.levels[0].items()}
    unrenamed(cards, "the cards")
    laid = {}
    for name, obj in cards.items():
        require(np.array_equal(placed(obj), np.eye(4)), f"{name} is not made where it lies")
        points, _, laid[name] = laying.mesh(points_of(obj), triangle_corners(obj), her.cloth, her.fields.cloth.jaw, her.scale)
        obj.data.vertices.foreach_set("co", points.astype(np.float32).ravel())
        obj.data.update()
        print(laid_line("CARDS", name, laid[name]))
    return replace(her, objects={**her.objects, "cards": cards}, laid={**her.laid, **laid})


def laid_line(what, name, done):
    """The line the build prints of laying ``name``, a strand set or a card, over the garments (``done``,
    ``laying.Laid``)."""
    return (f"{what} {name}: {done.points} points laid over the garments, by up to {1000.0 * done.furthest:.2f} mm; "
            f"neighbours' moves differ by up to {done.steepest:.3f} of the length between them, and a span or an edge "
            f"changes by up to {100.0 * done.stretch:.1f}% of its length; {done.passes} passes")


def unrenamed(found, what):
    """Refuses ``found`` (``{name: object}``), the objects of ``what``, unless each kept the name it was made under:
    Blender renames an object made under a name another already has."""
    renamed = sorted(f"{name} as {obj.name}" for name, obj in found.items() if obj.name != name)
    require(not renamed, f"Blender renamed objects of {what}: {', '.join(renamed)}")


def shown(pieces, destination):
    """An object for each of ``pieces`` (``{name: silverwork.Piece}``) in ``destination``, in its finish's material at
    life size (``ornaments.objects``). Returns ``{name: object}``."""
    worn = ornaments.materials(dict.fromkeys(piece.finish for piece in pieces.values()), LIFE_SIZE)
    return {name: obj for name, (obj, _) in ornaments.objects(pieces, destination, worn).items()}


def lineup_objects(made, floor, destination):
    """The props of the lineup (``showing.PLACES``) lying beside her, from ``made`` (``props.made``), her soles at the
    height ``floor``, in ``destination``. Returns ``{prop: {name: object}}``."""
    wanted = [name for names, _ in showing.PLACES.values() for name in names]
    lying = showing.places({name: silverwork.points(made[name].pieces) for name in wanted}, floor)
    result = {}
    for name in wanted:
        result[name] = shown(made[name].pieces, destination)
        for obj in result[name].values():
            obj.matrix_world = Matrix(lying[name].tolist())
    return result


def toggled(her, lying):
    """The objects a picture of the review draws or leaves out, by the groups of SHOWN: the props of the lineup
    ``lying`` (``lineup_objects``), and her hair's strands and its cards (``with_cards``)."""
    return {"lineup": [obj for found in lying.values() for obj in found.values()], "strands": list(her.objects["strands"].values()),
            "cards": list(her.objects["cards"].values())}


def set_picture(scene, groups, look, camera, size):
    """Sets every part of the scene a picture of the review depends on, whatever the picture before it left: the
    objects of ``groups`` (``{group: [object]}``, each of SHOWN, as ``toggled`` gives them) drawn or left out as ``look``
    (``showing.Look``) says, the film transparent or not, ``camera`` the scene's, and the picture ``size`` pixels, wide
    by high."""
    require(set(groups) == set(SHOWN), f"A picture draws or leaves out {list(SHOWN)}, not {sorted(groups)}")
    drawn = {"lineup": look.lineup, "strands": look.strands, "cards": look.cards}
    for group, objects in groups.items():
        for obj in objects:
            obj.hide_render = not drawn[group]
    scene.render.film_transparent = look.transparent
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = size


def faces(obj):
    """The polygons of the mesh object ``obj`` as it is made, before any modifier subdivides it for a render, and the
    triangles they make (``budget.Count``)."""
    _faced(obj)
    totals = np.empty(len(obj.data.polygons), dtype=np.int64)
    obj.data.polygons.foreach_get("loop_total", totals)
    return budget.Count(polygons=len(totals), triangles=int((totals - 2).sum()))


def counted(heroine, props_shown):
    """Her parts for the table of faces (``budget.table``), each the sum of its objects' ``faces``: the figure's
    (FIGURE_PARTS), the garments, the hair cards, the ornaments and the pendant, each a part, and the props of the lineup
    ``props_shown`` (``lineup_objects``) by PROP_PARTS. Every mesh is counted once; threads, the tassels' among them, are
    not faces."""
    figure_objects = heroine.objects["figure"]
    meshes = {name for name, obj in figure_objects.items() if obj.type == "MESH"}
    named = {name for names in FIGURE_PARTS.values() for name in names}
    require(named == meshes, f"The figure's meshes are {sorted(meshes)}, not those its parts name, {sorted(named)}")
    groups = {part: [figure_objects[name] for name in names] for part, names in FIGURE_PARTS.items()}
    groups.update({"garments": list(heroine.objects["outfit"].values()), "hair cards": list(heroine.objects["cards"].values()),
                   "ornaments": [obj for obj in heroine.objects["ornaments"].values() if obj.type == "MESH"],
                   "pendant": [obj for obj in heroine.objects["pendant"].values() if obj.type == "MESH"]})
    groups.update({part: [obj for name in names for obj in props_shown[name].values() if obj.type == "MESH"]
                   for part, names in PROP_PARTS.items()})
    result = {}
    for part, objects in groups.items():
        found = [faces(obj) for obj in objects]
        result[part] = budget.Count(polygons=sum(count.polygons for count in found), triangles=sum(count.triangles for count in found))
    return result


def _faced(obj):
    require(obj.type == "MESH", f"{obj.name} is a {obj.type.lower()}, which has no faces")


def placed(obj):
    """Where ``obj`` lies in the world, its 4 x 4 matrix, as the scene is now: an object's own ``matrix_world`` is brought
    up to date only when the scene is evaluated, and until then one placed by its location since reads where it was made,
    as the eyes do (journal, section 132)."""
    return np.array(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world)


def points_of(obj):
    """Where the points of the mesh or curves object ``obj`` lie, ``(N, 3)``, its vertices or its curves' points as it is
    made, taken by its place in the world (``placed``)."""
    if obj.type == "MESH":
        found, name = obj.data.vertices, "co"
    else:
        require(obj.type == "CURVES", f"{obj.name} is a {obj.type.lower()}, neither a mesh nor curves")
        found, name = obj.data.points, "position"
    flat = np.empty(3 * len(found), dtype=np.float64)
    found.foreach_get(name, flat)
    matrix = placed(obj)
    return flat.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3]


def triangle_corners(obj):
    """The triangles the mesh object ``obj`` is drawn with as it is made, as Blender splits its faces, each its three
    vertices ``(T, 3)``."""
    _faced(obj)
    obj.data.calc_loop_triangles()
    corners = np.empty(3 * len(obj.data.loop_triangles), dtype=np.int64)
    obj.data.loop_triangles.foreach_get("vertices", corners)
    return corners.reshape(-1, 3)


def kinds():
    """Every kind of Blender's data in the open file, ``{name: collection}``, as ``bpy.data`` names them: each of its
    collections of a kind of ID, but ``all_ids``, which holds them all."""
    return {held.identifier: getattr(bpy.data, held.identifier) for held in bpy.data.bl_rna.properties
            if held.type == "COLLECTION" and held.fixed_type.identifier != "ID"
            and issubclass(getattr(bpy.types, held.fixed_type.identifier), bpy.types.ID)}


def save(path, atlas):
    """Writes the open file to ``path``, where nothing is yet, with the pictures it reads packed into it, so that it opens
    on its own, set as a picture of the review draws her (``set_picture``), through a camera. It may hold only the kinds
    of data SAVED_KINDS names, no scene of it may edit strips, which read their films, pictures and sounds from other
    files, and the only pictures it may hold are the hair cards' atlas (``haircards.PICTURES``), read from their files in
    the folder ``atlas`` and unchanged since: each is packed, and its packed bytes must be its file's. A file saved over is
    kept beside the new one, as ``<name>1``, and is refused."""
    path, atlas = Path(path), Path(atlas).resolve()
    require(not path.exists(follow_symlinks=False), f"{path} is there already")
    require(bpy.context.scene.camera is not None, f"The scene {bpy.context.scene.name} has no camera to be opened through")
    held = sorted(kind for kind, found in kinds().items() if len(found) > 0 and kind not in SAVED_KINDS)
    require(not held, f"The file holds {', '.join(held)}, which it may not")
    for scene in bpy.data.scenes:
        require(scene.sequence_editor is None or len(scene.sequence_editor.strips_all) == 0, f"The scene {scene.name} edits strips")
    names = sorted(Path(image.filepath).name for image in bpy.data.images)
    require(names == sorted(haircards.PICTURES), f"The file reads the pictures {names}, not just the atlas's {sorted(haircards.PICTURES)}")
    for image in bpy.data.images:
        source = Path(bpy.path.abspath(image.filepath)).resolve()
        require(image.source == "FILE", f"The picture {image.name} is not read from a file but {image.source.lower()}")
        require(source.parent == atlas, f"The picture {image.name} is read from {source}, not from the atlas's folder {atlas}")
        require(not image.is_dirty, f"The picture {image.name} was changed since it was read from {source}")
        image.pack()
        require(image.packed_file.data == source.read_bytes(), f"The picture {image.name} packed is not its file {source}")
    bpy.ops.wm.save_as_mainfile(filepath=str(path), check_existing=False, compress=True)
